"""Autonomous promo-end post updater & concluded notifier lifecycle.

When an AliExpress promo event ends (e.g. Black Friday / Cyber Monday / Choice Day
cutoff at 09:00 DZ / 08:00 UTC):
1. Publishes the official promo-concluded notice once per ended event and unpins
   expired coupon bulletins.
2. Automatically modifies old deal posts published during that promo window on both
   @DzAliexpress0 and @francedealsdz (`editMessageCaption` / `editMessageText` fallback),
   stripping final-day urgency phrases and prepending an explicit expired-promo banner.
3. Also supports tagging active same-day deals with final-day urgency so followers know
   coupons expire the next morning, then cleanly replacing that tag once ended.
"""

from __future__ import annotations

import asyncio
import html
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import httpx
from bs4 import BeautifulSoup

from app.aliexpress.parser import extract_telegram_html_text, find_message_text_div
from app.aliexpress.promos import PromoEvent, promo_tracker
from app.config.settings import settings
from app.publisher.promo_notifiers import (
    _campaign_notifier_key,
    build_promo_concluded_alert,
    get_event_ended_image_path,
    send_promo_alert_to_channel,
)
from app.publisher.promo_notifiers_fr import (
    build_france_promo_concluded_alert,
    load_france_state,
    save_france_state,
    send_france_promo_alert,
    unpin_france_expired_bulletins,
)
from app.publisher.state_tracker import load_persistent_state, save_persistent_state
from app.utils.logger import logger

FINAL_DAY_LINE_RE = re.compile(
    r"(?:اليوم\s*الأخير\s*(?:للتخفيضات|في\s*التخفيضات|للعروض)"
    r"|[اآأ]خر\s*يوم\s*(?:للتخفيضات|في\s*التخفيضات|للعروض)"
    r"|dernier\s+jour\s+des\s+promos)",
    re.IGNORECASE,
)

ENDED_MARKERS = (
    "[انتهت فترة التخفيضات",
    "[انتهى العرض",
    "[Fin des soldes",
    "[Offre terminée",
)


def strip_final_day_urgency_lines(text: str) -> str:
    """Remove final-day urgency lines before marking a post as promo-ended."""
    kept: List[str] = []
    for line in (text or "").splitlines():
        no_tatweel = re.sub(r"\u0640+", "", line)
        if FINAL_DAY_LINE_RE.search(no_tatweel):
            continue
        kept.append(line)
    cleaned = "\n".join(kept).strip()
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    return cleaned


def _format_preserved_body(raw_text: str) -> str:
    """Escape plain scraped body safely for Telegram HTML while tagging promo codes."""
    escaped = html.escape(raw_text.strip())
    lines_out: List[str] = []
    for line in escaped.splitlines():
        if (
            "http://" not in line
            and "https://" not in line
            and "t.me/" not in line
            and re.search(r"(?:كوبون|كود|قسيمة|coupon|code\s*promo|code\s*:)", line, re.IGNORECASE)
        ):
            line = re.sub(r"\b([A-Z]{2,6}[0-9]{2,6}[A-Z0-9]*)\b", r"<code>\1</code>", line)
        lines_out.append(line)
    return "\n".join(lines_out)


def _extract_safe_telegram_html(t_div) -> str:
    """Extract safe Telegram HTML preserving inline <a href>, <b>, <i>, <code> without breaking links."""
    if not t_div:
        return ""
    html_raw = t_div.decode_contents() if hasattr(t_div, "decode_contents") else str(t_div)
    html_raw = re.sub(r"<(?:br|/p|/div|/blockquote)[^>]*>", "\n", html_raw, flags=re.IGNORECASE)
    html_raw = re.sub(r"</?tg-emoji[^>]*>", "", html_raw, flags=re.IGNORECASE)
    soup = BeautifulSoup(html_raw, "html.parser")

    ALLOWED_TAGS = {"a", "b", "i", "code"}

    def _render(node) -> str:
        if getattr(node, "name", None) is None:
            return html.escape(str(node))
        name = node.name.lower()
        inner = "".join(_render(c) for c in node.children)
        if name == "a" and node.get("href"):
            href = re.sub(r"(?:%D9%80|\u0640)+", "", node["href"].strip(), flags=re.IGNORECASE)
            if href.startswith(("http://", "https://")):
                return f'<a href="{html.escape(href, quote=True)}">{inner}</a>'
            return inner
        if name in ALLOWED_TAGS and name != "a":
            return f"<{name}>{inner}</{name}>"
        return inner

    out = "".join(_render(c) for c in soup.contents)
    out = re.sub(r"\n{3,}", "\n\n", out)
    return out.strip()


def _truncate_safe_html(text: str, max_len: int) -> str:
    """Truncate HTML cleanly at `max_len` without splitting tags or leaving unclosed <a>/<b>/<i>/<code>."""
    if len(text) <= max_len:
        return text
    cut = text[: max(1, max_len - 3)].rstrip()
    # Do not cut inside an open '<...>' tag
    last_lt = cut.rfind("<")
    last_gt = cut.rfind(">")
    if last_lt > last_gt:
        cut = cut[:last_lt].rstrip()
    for tag in ("a", "b", "i", "code"):
        opens = len(re.findall(rf"<{tag}(?:\s[^>]*)?>", cut, re.IGNORECASE))
        closes = len(re.findall(rf"</{tag}>", cut, re.IGNORECASE))
        if opens > closes:
            last_open = cut.rfind(f"<{tag}")
            if last_open != -1:
                cut = cut[:last_open].rstrip()
    return cut + "..."


def build_promo_ended_caption(
    existing_text: Optional[str],
    title: str = "",
    price: Optional[float] = None,
    is_french: bool = False,
    max_len: int = 980,
    preserve_html: bool = False,
) -> str:
    """Build updated ended-sale caption preserving existing deal details within `max_len`."""
    if existing_text and any(m in existing_text for m in ENDED_MARKERS):
        return _truncate_safe_html(existing_text, max_len)

    if is_french:
        header = (
            "🛑 <b>[Fin des soldes / Offre terminée]</b>\n"
            "❌ <i>Les codes promo et le tarif promotionnel de cette offre ont expiré.</i>"
        )
        fallback_footer = "📢 <i>Suivez @francedealsdz pour les prochains bons plans France & Europe</i>"
        price_unit = "€"
    else:
        header = (
            "🛑 <b>[انتهت فترة التخفيضات / انتهى العرض]</b>\n"
            "❌ <i>انتهت صلاحية الكوبونات والسعر الترويجي بانتهاء التخفيضات.</i>"
        )
        fallback_footer = "📢 <i>تابع @DzAliexpress0 للعروض والتخفيضات القادمة ✨</i>"
        price_unit = "$"

    body_source = strip_final_day_urgency_lines(existing_text or "")
    if not body_source and title:
        safe_title = html.escape(title.strip())
        p_line = f"💰 <b>{price:g}{price_unit}</b>\n" if price else ""
        body_source = f"{safe_title}\n{p_line}\n{fallback_footer}".strip()
        combined = f"{header}\n\n{body_source}"
    elif body_source:
        preserved = body_source if preserve_html else _format_preserved_body(body_source)
        combined = f"{header}\n\n{preserved}"
    else:
        combined = f"{header}\n\n{fallback_footer}"

    return _truncate_safe_html(combined, max_len)


def build_final_day_tagged_caption(
    existing_text: str,
    is_french: bool = False,
    max_len: int = 980,
    preserve_html: bool = False,
) -> Optional[str]:
    """Prepend today's final-day banner to an active post caption if missing."""
    if not existing_text or any(m in existing_text for m in ENDED_MARKERS):
        return None
    if FINAL_DAY_LINE_RE.search(re.sub(r"\u0640+", "", existing_text)):
        return None
    banner = (
        "⏳ <b>Dernier jour des promos — Fin demain matin 🚨🚨</b>"
        if is_french
        else "<b>اليـــوم الأخيـــر للتخفيضـــات 🚨🚨</b>"
    )
    preserved = existing_text if preserve_html else _format_preserved_body(existing_text)
    combined = f"{banner}\n\n{preserved}"
    return _truncate_safe_html(combined, max_len)


async def fetch_live_post_text_and_buttons(
    client: httpx.AsyncClient,
    channel: str,
    msg_id: int,
) -> Tuple[Optional[str], bool, Optional[Dict[str, Any]]]:
    """Fetch existing post safe HTML, media-caption flag, and optional inline keyboard via embed."""
    clean_ch = channel.lstrip("@")
    try:
        resp = await client.get(f"https://t.me/{clean_ch}/{msg_id}?embed=1", timeout=12.0)
        if resp.status_code != 200:
            return None, True, None
        soup = BeautifulSoup(resp.text, "html.parser")
        block = soup.select_one("div.tgme_widget_message") or soup
        t_div = find_message_text_div(block)
        has_photo = bool(block.select_one(".tgme_widget_message_photo_wrap, .tgme_widget_message_video_player"))
        raw_html = _extract_safe_telegram_html(t_div) if t_div else None

        rows: List[List[Dict[str, str]]] = []
        for row_el in soup.select(".tgme_widget_message_inline_row"):
            row_btns = []
            for a in row_el.select("a.tgme_widget_message_inline_button"):
                href = (a.get("href") or "").strip()
                label = a.get_text(strip=True)
                if href and label:
                    row_btns.append({"text": label, "url": href})
            if row_btns:
                rows.append(row_btns)
        markup = {"inline_keyboard": rows} if rows else None
        return raw_html, has_photo, markup
    except Exception as exc:
        logger.debug(f"Could not fetch live embed for {clean_ch}/{msg_id}: {exc}")
        return None, True, None


async def _edit_telegram_post(
    client: httpx.AsyncClient,
    token: str,
    channel: str,
    msg_id: int,
    new_caption: str,
    reply_markup: Optional[Dict[str, Any]] = None,
) -> str:
    """Return 'ok' | 'deleted' | 'rate_limited' | 'error'."""
    api_url = f"https://api.telegram.org/bot{token}"
    base_payload: Dict[str, Any] = {
        "chat_id": channel,
        "message_id": msg_id,
        "parse_mode": "HTML",
    }
    if reply_markup:
        base_payload["reply_markup"] = reply_markup

    try:
        cap_payload = {**base_payload, "caption": new_caption}
        r = await client.post(f"{api_url}/editMessageCaption", json=cap_payload, timeout=15.0)
        data = r.json() if r.headers.get("content-type", "").startswith("application/json") else {}
        desc = str(data.get("description") or "").lower()

        if r.status_code == 200 and data.get("ok"):
            return "ok"
        if "message is not modified" in desc:
            return "ok"
        if r.status_code == 429 or "too many requests" in desc:
            return "rate_limited"

        # Text-only messages require editMessageText instead of editMessageCaption
        if "there is no caption" in desc or "no media" in desc or "message has no caption" in desc:
            txt_payload = {**base_payload, "text": new_caption, "disable_web_page_preview": True}
            r2 = await client.post(f"{api_url}/editMessageText", json=txt_payload, timeout=15.0)
            data2 = r2.json() if r2.headers.get("content-type", "").startswith("application/json") else {}
            desc2 = str(data2.get("description") or "").lower()
            if r2.status_code == 200 and data2.get("ok"):
                return "ok"
            if "message is not modified" in desc2:
                return "ok"
            if r2.status_code == 429 or "too many requests" in desc2:
                return "rate_limited"
            if "message to edit not found" in desc2 or "message_id_invalid" in desc2:
                return "deleted"
            logger.debug(f"editMessageText failed for {channel}/{msg_id}: {data2}")
            return "error"

        if "message to edit not found" in desc or "message_id_invalid" in desc:
            return "deleted"
        logger.debug(f"editMessageCaption failed for {channel}/{msg_id}: {data}")
        return "error"
    except Exception as exc:
        logger.debug(f"Telegram edit exception for {channel}/{msg_id}: {exc}")
        return "error"


async def process_ended_promo_lifecycle(
    channel_kind: str = "algeria",
    now: Optional[datetime] = None,
    bot_token: Optional[str] = None,
    channel_id: Optional[str] = None,
    max_edits_per_run: int = 25,
    lookback_hours: float = 48.0,
) -> Dict[str, Any]:
    """On promo end, publish official concluded post + batch-modify old channel posts."""
    if now is None:
        now = datetime.now(timezone.utc)

    is_french = channel_kind.lower() == "france"
    ended_promo: Optional[PromoEvent] = promo_tracker.get_recently_ended_promo(
        now=now, max_hours_after=48.0
    )
    if not ended_promo:
        return {"ended_promo": None, "concluded_posted": False, "edited": 0, "remaining": 0}

    token = (
        bot_token
        or getattr(settings, "TELEGRAM_BOT_TOKEN", None)
        or getattr(settings, "ADMIN_BOT_TOKEN", None)
        or os.getenv("TELEGRAM_BOT_TOKEN", "")
        or os.getenv("ADMIN_BOT_TOKEN", "")
    )
    if not token:
        return {"ended_promo": ended_promo.name, "concluded_posted": False, "edited": 0, "remaining": 0}

    if is_french:
        target_ch = channel_id or getattr(settings, "FRANCE_TARGET_CHANNEL_ID", None) or os.getenv("FRANCE_TARGET_CHANNEL_ID", "@francedealsdz")
        state = load_france_state()
    else:
        target_ch = channel_id or getattr(settings, "TARGET_CHANNEL_ID", None) or os.getenv("TARGET_CHANNEL_ID", "@DzAliexpress0")
        state = load_persistent_state()

    sent_notifiers: List[str] = state.setdefault("sent_promo_notifiers", [])
    concluded_key = _campaign_notifier_key(
        "FR_CONCLUDED_ALERT" if is_french else "CONCLUDED_ALERT", ended_promo
    )
    posts_done_key = _campaign_notifier_key(
        "FR_PROMO_POSTS_ENDED" if is_french else "PROMO_POSTS_ENDED", ended_promo
    )

    concluded_posted = False
    if concluded_key not in sent_notifiers:
        if is_french:
            text, markup = build_france_promo_concluded_alert(ended_promo)
            fr_end_img = Path(settings.BASE_DIR) / "assets" / "france_event_ended.png"
            img_path = str(fr_end_img) if fr_end_img.exists() else get_event_ended_image_path()
            ok, err, mid = await send_france_promo_alert(
                text=text,
                reply_markup=markup,
                promo_title=ended_promo.name_fr or ended_promo.name,
                image_path=img_path,
            )
            try:
                await unpin_france_expired_bulletins(now=now)
            except Exception:
                pass
        else:
            text, markup = build_promo_concluded_alert(ended_promo)
            ok, err, mid = await send_promo_alert_to_channel(
                text=text,
                reply_markup=markup,
                bot_token=token,
                channel_id=target_ch,
                promo_title=ended_promo.name,
                image_path=get_event_ended_image_path(),
            )

        if ok:
            if is_french:
                state = load_france_state()
            else:
                state = load_persistent_state()
            sent_notifiers = state.setdefault("sent_promo_notifiers", [])
            if concluded_key not in sent_notifiers:
                sent_notifiers.append(concluded_key)
            if is_french:
                save_france_state(state)
            else:
                save_persistent_state(state)
            concluded_posted = True
            logger.info(f"[PROMO LIFECYCLE] Concluded alert posted to {target_ch} (#{mid}) for {ended_promo.name}")
        else:
            logger.warning(f"[PROMO LIFECYCLE] Failed concluded alert for {target_ch}: {err}")

    if posts_done_key in sent_notifiers:
        return {
            "ended_promo": ended_promo.name,
            "concluded_posted": concluded_posted,
            "edited": 0,
            "remaining": 0,
        }

    # Window covering active deals posted right before promo end
    win_start = max(
        ended_promo.start_date.timestamp(),
        ended_promo.end_date.timestamp() - lookback_hours * 3600.0,
    )
    win_end = ended_promo.end_date.timestamp()

    records_dict = (
        state.get("published_deals_history", {})
        if is_french
        else state.get("channel_published_deals", {})
    )
    candidates: List[Tuple[str, Dict[str, Any]]] = []
    for k, info in records_dict.items():
        if not isinstance(info, dict):
            continue
        mid = info.get("channel_msg_id")
        ts = info.get("timestamp") or 0.0
        status = str(info.get("status") or "ACTIVE").upper()
        if not isinstance(mid, int) or mid <= 0:
            continue
        if status in ("PROMO_ENDED", "EXPIRED", "DELETED"):
            continue
        if win_start <= ts <= win_end:
            candidates.append((k, info))

    # Edit newest posts first so top of channel reflects expiration immediately
    candidates.sort(key=lambda item: int(item[1].get("channel_msg_id", 0)), reverse=True)
    batch = candidates[:max_edits_per_run]
    edited_count = 0
    remaining = len(candidates)

    if batch:
        now_ts = now.timestamp()
        async with httpx.AsyncClient(headers={"User-Agent": "Mozilla/5.0"}, follow_redirects=True, timeout=15.0) as client:
            for key, info in batch:
                mid = int(info["channel_msg_id"])
                fetched = await fetch_live_post_text_and_buttons(client, target_ch, mid)
                if isinstance(fetched, tuple) and len(fetched) == 3:
                    live_text, has_photo, markup = fetched
                    preserve_html = True
                else:
                    live_text, markup = fetched
                    has_photo = True
                    preserve_html = False
                price_val = info.get("price_eur") if is_french else info.get("price")
                new_caption = build_promo_ended_caption(
                    existing_text=live_text,
                    title=str(info.get("title") or ""),
                    price=price_val,
                    is_french=is_french,
                    max_len=980 if has_photo else 3900,
                    preserve_html=preserve_html,
                )
                outcome = await _edit_telegram_post(
                    client, token, target_ch, mid, new_caption, reply_markup=markup
                )
                if outcome == "ok":
                    info["status"] = "PROMO_ENDED"
                    info["promo_ended_at"] = now_ts
                    edited_count += 1
                    remaining = max(0, remaining - 1)
                elif outcome == "deleted":
                    info["status"] = "DELETED"
                    remaining = max(0, remaining - 1)
                elif outcome == "rate_limited":
                    logger.warning(f"[PROMO LIFECYCLE] Rate-limited while editing {target_ch}; remaining={remaining}")
                    break
                await asyncio.sleep(0.25)

    if remaining == 0 and posts_done_key not in sent_notifiers:
        sent_notifiers.append(posts_done_key)

    if is_french:
        save_france_state(state)
    else:
        save_persistent_state(state)

    if edited_count > 0:
        logger.info(
            f"[PROMO LIFECYCLE] Modified {edited_count} ended-promo post(s) in {target_ch} "
            f"(remaining={remaining}) for '{ended_promo.name}'"
        )

    return {
        "ended_promo": ended_promo.name,
        "concluded_posted": concluded_posted,
        "edited": edited_count,
        "remaining": remaining,
    }


async def tag_recent_active_posts_final_day(
    channel_kind: str = "algeria",
    now: Optional[datetime] = None,
    bot_token: Optional[str] = None,
    channel_id: Optional[str] = None,
    max_edits: int = 12,
    hours_back: float = 4.0,
) -> int:
    """Optionally prepend final-day banner to active posts published in the last `hours_back`."""
    if now is None:
        now = datetime.now(timezone.utc)
    if not promo_tracker.get_ending_promo(now=now):
        return 0

    is_french = channel_kind.lower() == "france"
    token = (
        bot_token
        or getattr(settings, "TELEGRAM_BOT_TOKEN", None)
        or getattr(settings, "ADMIN_BOT_TOKEN", None)
        or os.getenv("TELEGRAM_BOT_TOKEN", "")
        or os.getenv("ADMIN_BOT_TOKEN", "")
    )
    if not token:
        return 0

    if is_french:
        target_ch = channel_id or getattr(settings, "FRANCE_TARGET_CHANNEL_ID", None) or os.getenv("FRANCE_TARGET_CHANNEL_ID", "@francedealsdz")
        state = load_france_state()
        records = state.get("published_deals_history", {})
    else:
        target_ch = channel_id or getattr(settings, "TARGET_CHANNEL_ID", None) or os.getenv("TARGET_CHANNEL_ID", "@DzAliexpress0")
        state = load_persistent_state()
        records = state.get("channel_published_deals", {})

    cutoff = now.timestamp() - hours_back * 3600.0
    candidates = [
        (k, v)
        for k, v in records.items()
        if isinstance(v, dict)
        and isinstance(v.get("channel_msg_id"), int)
        and (v.get("timestamp") or 0.0) >= cutoff
        and str(v.get("status") or "ACTIVE").upper() == "ACTIVE"
        and not v.get("final_day_tagged")
        and not str(v.get("product_id") or "").startswith(("COUPONS_", "EVENT_", "ADHOC_", "TAJMI3AT_"))
    ]
    candidates.sort(key=lambda item: int(item[1]["channel_msg_id"]), reverse=True)
    edited = 0

    async with httpx.AsyncClient(headers={"User-Agent": "Mozilla/5.0"}, follow_redirects=True, timeout=15.0) as client:
        for _, info in candidates[:max_edits]:
            mid = int(info["channel_msg_id"])
            fetched = await fetch_live_post_text_and_buttons(client, target_ch, mid)
            if isinstance(fetched, tuple) and len(fetched) == 3:
                live_text, has_photo, markup = fetched
                preserve_html = True
            else:
                live_text, markup = fetched
                has_photo = True
                preserve_html = False
            if not live_text:
                continue
            new_cap = build_final_day_tagged_caption(
                live_text,
                is_french=is_french,
                max_len=980 if has_photo else 3900,
                preserve_html=preserve_html,
            )
            if not new_cap:
                info["final_day_tagged"] = True
                continue
            outcome = await _edit_telegram_post(client, token, target_ch, mid, new_cap, reply_markup=markup)
            if outcome == "ok":
                info["final_day_tagged"] = True
                edited += 1
            elif outcome == "rate_limited":
                break
            await asyncio.sleep(0.25)

    if edited > 0:
        if is_french:
            save_france_state(state)
        else:
            save_persistent_state(state)
    return edited


__all__ = [
    "build_promo_ended_caption",
    "build_final_day_tagged_caption",
    "process_ended_promo_lifecycle",
    "strip_final_day_urgency_lines",
    "tag_recent_active_posts_final_day",
]
