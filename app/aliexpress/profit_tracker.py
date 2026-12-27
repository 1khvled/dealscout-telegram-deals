"""
Unified Affiliate Profit & Order Tracker (AliExpress Portals API + Admitad API).

Fetches live orders, commissions, and balances from BOTH affiliate networks:
1. AliExpress Portals API (`aliexpress.affiliate.order.list`)
2. Admitad OAuth2 API (`/me/balance/extended/` + `/statistics/actions/`)

Persists seen order IDs in `storage/state/profit_tracker_state.json` and sends
instant Telegram alerts via @DealscoutadminBOT whenever a new purchase occurs.
"""
from __future__ import annotations

import asyncio
import datetime as dt
import hashlib
import hmac
import html
import json
import os
import time
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import httpx

from app.aliexpress.admitad import AdmitadClient, DEFAULT_ADMITAD_SCOPES
from app.config.settings import settings
from app.utils.logger import logger

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
STATE_FILE = ROOT_DIR / "storage" / "state" / "profit_tracker_state.json"

DEFAULT_ADMIN_IDS = (5625295907, 1759675108)
AE_SYNC_URL = "https://api-sg.aliexpress.com/sync"
ADMITAD_STATS_SCOPES = f"{DEFAULT_ADMITAD_SCOPES} statistics"


@dataclass
class AffiliateOrder:
    uid: str               # e.g. "ae:8217596078730853" or "adm:12345678"
    source: str            # "aliexpress" | "admitad"
    order_id: str
    title: str
    amount_usd: float
    commission_usd: float
    commission_rate: str
    status: str            # "pending" | "confirmed" | "cancelled"
    raw_status: str
    created_at: str
    country: str = ""
    currency: str = "USD"
    product_url: str = ""


def get_all_admin_ids() -> List[int]:
    """Returns deduplicated list of authorized Telegram admin IDs."""
    ids: List[int] = list(DEFAULT_ADMIN_IDS)
    for raw in (
        os.getenv("ADMIN_USER_ID", ""),
        getattr(settings, "ADMIN_USER_ID", "") or "",
        os.getenv("ADMIN_USER_IDS", ""),
    ):
        for part in str(raw).split(","):
            part = part.strip()
            if part.isdigit():
                val = int(part)
                if val not in ids:
                    ids.append(val)
    return ids


def get_admin_bot_token() -> str:
    return (
        os.getenv("ADMIN_BOT_TOKEN", "").strip()
        or str(getattr(settings, "ADMIN_BOT_TOKEN", "") or "").strip()
        or os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
        or str(getattr(settings, "TELEGRAM_BOT_TOKEN", "") or "").strip()
    )


def _sign_ae_params(params: Dict[str, str], app_secret: str) -> str:
    sorted_str = "".join(f"{k}{params[k]}" for k in sorted(params))
    return hmac.new(
        app_secret.encode("utf-8"),
        sorted_str.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest().upper()


async def fetch_aliexpress_orders(days: int = 30) -> Tuple[List[AffiliateOrder], Optional[str]]:
    """Fetches orders from AliExpress Portals API across Payment Completed & Buyer Confirmed Receipt."""
    app_key = (
        os.getenv("ALIEXPRESS_AFFILIATE_APP_KEY", "").strip()
        or str(getattr(settings, "ALIEXPRESS_AFFILIATE_APP_KEY", "") or "").strip()
    )
    app_secret = (
        os.getenv("ALIEXPRESS_AFFILIATE_APP_SECRET", "").strip()
        or str(getattr(settings, "ALIEXPRESS_AFFILIATE_APP_SECRET", "") or "").strip()
    )
    if not app_key or not app_secret:
        return [], "AliExpress Portals API keys not configured"

    now_dt = dt.datetime.now(dt.timezone.utc)
    start_s = (now_dt - dt.timedelta(days=days)).strftime("%Y-%m-%d %H:%M:%S")
    end_s = now_dt.strftime("%Y-%m-%d %H:%M:%S")

    statuses_to_query = [
        ("Payment Completed", "pending"),
        ("Buyer Confirmed Receipt", "confirmed"),
    ]

    by_uid: Dict[str, AffiliateOrder] = {}
    errors: List[str] = []

    async with httpx.AsyncClient(timeout=20.0) as client:
        for ae_status, norm_status in statuses_to_query:
            for page in range(1, 4):
                params = {
                    "app_key": app_key,
                    "method": "aliexpress.affiliate.order.list",
                    "sign_method": "sha256",
                    "timestamp": str(int(time.time() * 1000)),
                    "start_time": start_s,
                    "end_time": end_s,
                    "status": ae_status,
                    "page_no": str(page),
                    "page_size": "50",
                }
                params["sign"] = _sign_ae_params(params, app_secret)
                try:
                    resp = await client.post(AE_SYNC_URL, data=params)
                    data = resp.json()
                except Exception as exc:
                    errors.append(f"AE {ae_status}: {type(exc).__name__}")
                    break

                err_resp = data.get("error_response")
                if err_resp:
                    errors.append(f"AE {ae_status}: {err_resp.get('msg') or err_resp.get('code')}")
                    break

                result = (
                    data.get("aliexpress_affiliate_order_list_response", {})
                    .get("resp_result", {})
                    .get("result", {})
                )
                raw_orders = result.get("orders", {}).get("order", [])
                if isinstance(raw_orders, dict):
                    raw_orders = [raw_orders]
                if not raw_orders:
                    break

                for o in raw_orders:
                    oid = str(o.get("sub_order_id") or o.get("order_number") or o.get("order_id") or "")
                    if not oid:
                        continue
                    uid = f"ae:{oid}"
                    # AliExpress Portals returns monetary values in cents (e.g. 1877 -> $18.77, 131 -> $1.31)
                    paid_cents = float(o.get("paid_amount") or 0)
                    comm_cents = float(
                        o.get("estimated_finished_commission")
                        if norm_status == "confirmed" and o.get("estimated_finished_commission") is not None
                        else (o.get("estimated_paid_commission") or 0)
                    )
                    item = AffiliateOrder(
                        uid=uid,
                        source="aliexpress",
                        order_id=oid,
                        title=str(o.get("product_title") or f"AliExpress #{o.get('product_id', '')}").strip(),
                        amount_usd=round(paid_cents / 100.0, 2),
                        commission_usd=round(comm_cents / 100.0, 2),
                        commission_rate=str(o.get("commission_rate") or ""),
                        status=norm_status,
                        raw_status=str(o.get("order_status") or ae_status),
                        created_at=str(o.get("paid_time") or o.get("created_time") or ""),
                        country=str(o.get("ship_to_country") or ""),
                        currency=str(o.get("settled_currency") or "USD"),
                        product_url=str(o.get("product_detail_url") or ""),
                    )
                    # Confirmed overrides pending for the same order ID
                    if uid not in by_uid or norm_status == "confirmed":
                        by_uid[uid] = item

                total_pages = int(result.get("total_page_no") or 1)
                if page >= total_pages:
                    break

    orders = sorted(by_uid.values(), key=lambda x: x.created_at, reverse=True)
    return orders, ("; ".join(errors) if errors and not orders else None)


async def fetch_admitad_data(days: int = 30) -> Tuple[List[AffiliateOrder], Dict[str, float], Optional[str]]:
    """Fetches balance (/me/balance/extended/) and actions (/statistics/actions/) from Admitad API."""
    client_id = (
        os.getenv("ADMITAD_CLIENT_ID", "").strip()
        or str(getattr(settings, "ADMITAD_CLIENT_ID", "") or "").strip()
    )
    client_secret = (
        os.getenv("ADMITAD_CLIENT_SECRET", "").strip()
        or str(getattr(settings, "ADMITAD_CLIENT_SECRET", "") or "").strip()
    )
    if not client_id or not client_secret:
        return [], {"balance": 0.0, "processing": 0.0, "today": 0.0, "stalled": 0.0}, "Admitad keys not configured"

    admitad = AdmitadClient(
        client_id=client_id,
        client_secret=client_secret,
        scopes=ADMITAD_STATS_SCOPES,
    )

    bal_summary = {"balance": 0.0, "processing": 0.0, "today": 0.0, "stalled": 0.0}
    orders: List[AffiliateOrder] = []
    errors: List[str] = []

    try:
        bal_rows = await admitad.get_balance(extended=True)
        for row in bal_rows:
            cur = str(row.get("currency") or "USD").upper()
            if cur in ("USD", "EUR", ""):
                bal_summary["balance"] += float(row.get("balance") or 0)
                bal_summary["processing"] += float(row.get("processing") or 0)
                bal_summary["today"] += float(row.get("today") or 0)
                bal_summary["stalled"] += float(row.get("stalled") or 0)
    except Exception as exc:
        errors.append(f"Admitad balance: {exc}")

    try:
        end_d = dt.date.today()
        start_d = end_d - dt.timedelta(days=days)
        payload = await admitad._request(
            "GET",
            "/statistics/actions/",
            params={
                "date_start": start_d.strftime("%d.%m.%Y"),
                "date_end": end_d.strftime("%d.%m.%Y"),
                "limit": 100,
            },
        )
        results = payload.get("results", []) if isinstance(payload, dict) else []
        for a in results:
            aid = str(a.get("action_id") or a.get("id") or "")
            if not aid:
                continue
            raw_st = str(a.get("status") or "pending").lower()
            if raw_st == "approved":
                norm_st = "confirmed"
            elif raw_st == "declined":
                norm_st = "cancelled"
            else:
                norm_st = "pending"

            payment = float(a.get("payment") or 0)
            cart = float(a.get("cart") or 0)
            rate_str = f"{(payment / cart * 100):.1f}%" if cart > 0 else ""
            orders.append(
                AffiliateOrder(
                    uid=f"adm:{aid}",
                    source="admitad",
                    order_id=aid,
                    title=str(a.get("advcampaign_name") or "Admitad Order").strip(),
                    amount_usd=round(cart, 2),
                    commission_usd=round(payment, 2),
                    commission_rate=rate_str,
                    status=norm_st,
                    raw_status=raw_st,
                    created_at=str(a.get("action_date") or ""),
                    country="",
                    currency=str(a.get("currency") or "USD"),
                )
            )
    except Exception as exc:
        errors.append(f"Admitad actions: {exc}")

    orders.sort(key=lambda x: x.created_at, reverse=True)
    return orders, bal_summary, ("; ".join(errors) if errors else None)


async def collect_profit_summary(days: int = 30) -> Dict[str, Any]:
    """Fetches both affiliate APIs concurrently and aggregates totals."""
    (ae_orders, ae_err), (adm_orders, adm_bal, adm_err) = await asyncio.gather(
        fetch_aliexpress_orders(days=days),
        fetch_admitad_data(days=days),
    )

    today_prefix = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")

    ae_pending = round(sum(o.commission_usd for o in ae_orders if o.status == "pending"), 2)
    ae_confirmed = round(sum(o.commission_usd for o in ae_orders if o.status == "confirmed"), 2)
    ae_total = round(ae_pending + ae_confirmed, 2)
    ae_today = round(
        sum(o.commission_usd for o in ae_orders if o.status != "cancelled" and o.created_at.startswith(today_prefix)),
        2,
    )
    ae_sales = round(sum(o.amount_usd for o in ae_orders if o.status != "cancelled"), 2)

    adm_confirmed = round(adm_bal.get("balance", 0.0), 2)
    adm_pending = round(adm_bal.get("processing", 0.0), 2)
    adm_today = round(adm_bal.get("today", 0.0), 2)
    adm_orders_comm = round(sum(o.commission_usd for o in adm_orders if o.status != "cancelled"), 2)
    adm_total = round(max(adm_confirmed + adm_pending, adm_orders_comm), 2)
    adm_sales = round(sum(o.amount_usd for o in adm_orders if o.status != "cancelled"), 2)

    all_orders = sorted(ae_orders + adm_orders, key=lambda x: x.created_at, reverse=True)

    return {
        "days": days,
        "fetched_at": dt.datetime.now(dt.timezone(dt.timedelta(hours=1))).strftime("%Y-%m-%d %H:%M"),
        "aliexpress": {
            "orders_count": len(ae_orders),
            "sales_usd": ae_sales,
            "pending_usd": ae_pending,
            "confirmed_usd": ae_confirmed,
            "today_usd": ae_today,
            "total_usd": ae_total,
            "error": ae_err,
        },
        "admitad": {
            "orders_count": len(adm_orders),
            "sales_usd": adm_sales,
            "pending_usd": adm_pending,
            "confirmed_usd": adm_confirmed,
            "today_usd": adm_today,
            "total_usd": adm_total,
            "error": adm_err,
        },
        "combined": {
            "orders_count": len(ae_orders) + len(adm_orders),
            "sales_usd": round(ae_sales + adm_sales, 2),
            "pending_usd": round(ae_pending + adm_pending, 2),
            "confirmed_usd": round(ae_confirmed + adm_confirmed, 2),
            "today_usd": round(ae_today + adm_today, 2),
            "total_usd": round(ae_total + adm_total, 2),
        },
        "orders": all_orders,
    }


def format_profit_report(summary: Dict[str, Any], dzd_rate: float = 265.0) -> Tuple[str, Dict[str, Any]]:
    ae = summary["aliexpress"]
    adm = summary["admitad"]
    comb = summary["combined"]
    days = summary.get("days", 30)
    total_dzd = int(round(comb["total_usd"] * dzd_rate))

    ae_warn = f"\n⚠️ <i>{html.escape(ae['error'])}</i>" if ae.get("error") else ""
    adm_warn = f"\n⚠️ <i>{html.escape(adm['error'])}</i>" if adm.get("error") else ""

    text = (
        f"💰 <b>DealScout Affiliate Profits ({days}d)</b>\n\n"
        f"<blockquote>"
        f"🏆 <b>Total Profit:</b> <b>${comb['total_usd']:.2f}</b> (~{total_dzd:,} DA)\n"
        f"📅 <b>Today:</b> <code>${comb['today_usd']:.2f}</code>\n"
        f"✅ <b>Confirmed:</b> <code>${comb['confirmed_usd']:.2f}</code>  •  ⏳ <b>Pending:</b> <code>${comb['pending_usd']:.2f}</code>\n"
        f"🛒 <b>Orders:</b> <code>{comb['orders_count']}</code>  •  💵 <b>Sales Vol:</b> <code>${comb['sales_usd']:.2f}</code>"
        f"</blockquote>\n\n"
        f"🟠 <b>AliExpress Portals API</b>\n"
        f"• Profit: <b>${ae['total_usd']:.2f}</b> (✅ ${ae['confirmed_usd']:.2f} | ⏳ ${ae['pending_usd']:.2f})\n"
        f"• Orders: <code>{ae['orders_count']}</code> • Sales: <code>${ae['sales_usd']:.2f}</code>{ae_warn}\n\n"
        f"🟣 <b>Admitad API</b>\n"
        f"• Profit: <b>${adm['total_usd']:.2f}</b> (✅ ${adm['confirmed_usd']:.2f} | ⏳ ${adm['pending_usd']:.2f})\n"
        f"• Orders: <code>{adm['orders_count']}</code> • Today: <code>${adm['today_usd']:.2f}</code>{adm_warn}\n\n"
        f"🕒 <i>Updated: {summary['fetched_at']} (DZ)</i>"
    )
    markup = {
        "inline_keyboard": [
            [
                {"text": "🔄 Refresh Profits", "callback_data": "profit_refresh"},
                {"text": "🧾 Recent Orders", "callback_data": "profit_orders"},
            ]
        ]
    }
    return text, markup


def format_recent_orders(summary: Dict[str, Any], limit: int = 10) -> Tuple[str, Dict[str, Any]]:
    orders: List[AffiliateOrder] = summary.get("orders", [])[:limit]
    if not orders:
        text = "🧾 <b>Recent Affiliate Orders (30d)</b>\n\nNo orders recorded yet on AliExpress Portals or Admitad."
    else:
        lines = [f"🧾 <b>Recent Affiliate Orders (Last {len(orders)})</b>\n"]
        for o in orders:
            src_icon = "🟠 AE" if o.source == "aliexpress" else "🟣 Admitad"
            st_icon = "✅" if o.status == "confirmed" else ("❌" if o.status == "cancelled" else "⏳")
            short_title = html.escape(o.title[:52] + ("…" if len(o.title) > 52 else ""))
            rate = f" ({o.commission_rate})" if o.commission_rate else ""
            ctry = f" 🌍{o.country}" if o.country else ""
            lines.append(
                f"{st_icon} <b>+${o.commission_usd:.2f}</b>{rate} • {src_icon}{ctry}\n"
                f"   <i>{short_title}</i>\n"
                f"   💵 Sale: <code>${o.amount_usd:.2f}</code> • 🕒 <code>{o.created_at[:16]}</code>"
            )
        comb = summary["combined"]
        lines.append(f"\n💰 <b>Combined 30d Profit:</b> <b>${comb['total_usd']:.2f}</b>")
        text = "\n".join(lines)

    markup = {
        "inline_keyboard": [
            [
                {"text": "💰 Back to Profits", "callback_data": "profit_refresh"},
                {"text": "🔄 Refresh Orders", "callback_data": "profit_orders"},
            ]
        ]
    }
    return text, markup


def format_new_order_alert(order: AffiliateOrder, summary: Dict[str, Any]) -> str:
    src_label = "🟠 AliExpress Portals" if order.source == "aliexpress" else "🟣 Admitad"
    st_label = "✅ Confirmed" if order.status == "confirmed" else "⏳ Pending"
    comb = summary["combined"]
    short_title = html.escape(order.title[:110] + ("…" if len(order.title) > 110 else ""))
    rate = f" ({order.commission_rate})" if order.commission_rate else ""
    ctry = f"\n🌍 <b>Country:</b> <code>{html.escape(order.country)}</code>" if order.country else ""
    return (
        f"💸 <b>NEW AFFILIATE SALE!</b>\n\n"
        f"<blockquote>"
        f"📡 <b>Source:</b> {src_label}\n"
        f"📦 <b>Item:</b> {short_title}\n"
        f"💵 <b>Order Amount:</b> <code>${order.amount_usd:.2f}</code>\n"
        f"💰 <b>Your Profit:</b> <b>+${order.commission_usd:.2f}</b>{rate}\n"
        f"📊 <b>Status:</b> {st_label}{ctry}\n"
        f"🆔 <b>Order:</b> <code>{html.escape(order.order_id)}</code>"
        f"</blockquote>\n\n"
        f"🏆 <b>Total Profit (30d):</b> <b>${comb['total_usd']:.2f}</b> "
        f"(AE: ${summary['aliexpress']['total_usd']:.2f} | Admitad: ${summary['admitad']['total_usd']:.2f})"
    )


def _load_state() -> Dict[str, Any]:
    if STATE_FILE.exists():
        try:
            return json.loads(STATE_FILE.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"seen_order_uids": [], "last_checked_at": None}


def _save_state(state: Dict[str, Any]) -> None:
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    # Keep last 500 seen order UIDs
    seen = state.get("seen_order_uids", [])
    if len(seen) > 500:
        state["seen_order_uids"] = seen[-500:]
    STATE_FILE.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")


async def send_to_all_admins(text: str, reply_markup: Optional[Dict[str, Any]] = None) -> int:
    token = get_admin_bot_token()
    if not token:
        logger.warning("[PROFIT TRACKER] No ADMIN_BOT_TOKEN configured.")
        return 0
    sent = 0
    async with httpx.AsyncClient(timeout=10.0) as client:
        for chat_id in get_all_admin_ids():
            payload: Dict[str, Any] = {
                "chat_id": chat_id,
                "text": text,
                "parse_mode": "HTML",
                "disable_web_page_preview": True,
            }
            if reply_markup:
                payload["reply_markup"] = reply_markup
            try:
                resp = await client.post(f"https://api.telegram.org/bot{token}/sendMessage", json=payload)
                if resp.status_code == 200 and resp.json().get("ok"):
                    sent += 1
                else:
                    logger.warning(f"[PROFIT TRACKER] Failed DM to {chat_id}: {resp.text[:160]}")
            except Exception as exc:
                logger.warning(f"[PROFIT TRACKER] DM error to {chat_id}: {exc}")
    return sent


async def check_and_notify_new_orders(days: int = 30, notify_on_first_run: bool = False) -> Dict[str, Any]:
    """
    Polls both AliExpress Portals and Admitad for orders.
    Sends instant Telegram sale alerts for any unseen orders, then saves state.
    """
    state = _load_state()
    seen_set = set(state.get("seen_order_uids", []))
    is_first_run = not STATE_FILE.exists()

    summary = await collect_profit_summary(days=days)
    all_orders: List[AffiliateOrder] = summary["orders"]

    new_orders = [o for o in all_orders if o.uid not in seen_set and o.status != "cancelled"]
    alerts_sent = 0

    if new_orders and (not is_first_run or notify_on_first_run):
        # Send oldest-first so chat chronology is natural
        for order in reversed(new_orders):
            msg = format_new_order_alert(order, summary)
            sent = await send_to_all_admins(msg)
            if sent > 0:
                alerts_sent += 1

    # Mark all current orders as seen
    for o in all_orders:
        if o.uid not in seen_set:
            seen_set.add(o.uid)
            state.setdefault("seen_order_uids", []).append(o.uid)

    state["last_checked_at"] = dt.datetime.now(dt.timezone.utc).isoformat()
    state["last_combined_total_usd"] = summary["combined"]["total_usd"]
    state["last_aliexpress_total_usd"] = summary["aliexpress"]["total_usd"]
    state["last_admitad_total_usd"] = summary["admitad"]["total_usd"]

    # Auto-detect when SHEIN Many GEOs is approved on Admitad and notify admins once
    shein_approved = False
    if not state.get("shein_approved_notified"):
        try:
            admitad = AdmitadClient()
            if admitad.is_configured:
                wid, camp = await admitad.find_shein_campaign()
                sample = await admitad.generate_shein_deeplink(
                    "https://www.shein.com/p-123456.html",
                    website_id=wid,
                    campaign_id=int(camp["id"]),
                )
                if sample:
                    shein_approved = True
                    state["shein_approved_notified"] = True
                    state["shein_approved_at"] = dt.datetime.now(dt.timezone.utc).isoformat()
                    await send_to_all_admins(
                        "🎉 <b>SHEIN APPROVED &amp; LIVE!</b>\n\n"
                        f"<blockquote>✅ Campaign: <b>{html.escape(str(camp.get('name', 'SHEIN Many GEOs')))}</b>\n"
                        f"🌐 Ad Space ID: <code>{wid}</code>\n"
                        f"🤖 <b>@Alilo07BOT</b> is now auto-generating SHEIN affiliate links!</blockquote>"
                    )
        except Exception:
            pass

    _save_state(state)

    return {
        "new_orders": len(new_orders),
        "alerts_sent": alerts_sent,
        "shein_approved": shein_approved,
        "combined_total_usd": summary["combined"]["total_usd"],
        "aliexpress_total_usd": summary["aliexpress"]["total_usd"],
        "admitad_total_usd": summary["admitad"]["total_usd"],
    }
