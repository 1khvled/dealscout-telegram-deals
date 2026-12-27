"""
AliExpress France Promo Era Notifiers & Alerts
Publishes automated alerts to @francedealsdz:
1. Warm-up alert (1 day before start): Official French promo codes, PayPal discount pro-tip, cart prep.
2. Ending alert (1 day before end): Last chance coupon deadline, card lock / PayPal reservation tip.

Strictly deduplicated: Each alert is sent exactly once per promotion event.
"""
import os
import json
import httpx
from pathlib import Path
from datetime import datetime, timezone, timedelta
from typing import Optional, Tuple, Dict, Any, List

from app.config.settings import settings
from app.aliexpress.promos import promo_tracker, PromoEvent
from app.publisher.promo_notifiers import (
    get_event_ended_image_path,
    get_event_started_image_path,
    _is_shadowed_placeholder,
    _promo_that_keeps_sale_running,
    _campaign_notifier_key,
)
from app.utils.logger import logger

TARGET_FRANCE_CHANNEL = os.getenv("FRANCE_TARGET_CHANNEL_ID", "@francedealsdz")
FRANCE_STATE_FILE_PATH = os.path.join(settings.BASE_DIR, "storage", "state", "france_published_state.json")

def load_france_state() -> Dict:
    if os.path.exists(FRANCE_STATE_FILE_PATH):
        try:
            with open(FRANCE_STATE_FILE_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Error loading France state file: {e}")
    return {"published_post_keys": [], "sent_promo_notifiers": []}

def save_france_state(state: Dict):
    os.makedirs(os.path.dirname(FRANCE_STATE_FILE_PATH), exist_ok=True)
    try:
        tmp = FRANCE_STATE_FILE_PATH + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(state, f, indent=2, ensure_ascii=False)
        if os.path.exists(FRANCE_STATE_FILE_PATH):
            os.replace(tmp, FRANCE_STATE_FILE_PATH)
        else:
            os.rename(tmp, FRANCE_STATE_FILE_PATH)
    except Exception as e:
        logger.error(f"Error saving France state file: {e}")

def is_france_notifier_already_sent(notifier_key: str) -> bool:
    state = load_france_state()
    sent = state.get("sent_promo_notifiers", [])
    return notifier_key in sent

def record_france_notifier_sent(notifier_key: str):
    state = load_france_state()
    if "sent_promo_notifiers" not in state:
        state["sent_promo_notifiers"] = []
    if notifier_key not in state["sent_promo_notifiers"]:
        state["sent_promo_notifiers"].append(notifier_key)
    save_france_state(state)

def build_france_promo_starting_alert(promo: PromoEvent, start_hour_paris: str = "09:00") -> Tuple[str, Dict[str, Any]]:
    """Builds clean, structured French warm-up / coupon announcement for @francedealsdz."""
    coupons = promo.coupon_tiers_fr if promo.coupon_tiers_fr else []
    coupon_lines = [
        f"🎟️ <b>{c['tier'].strip()} :</b> <code>{c['code'].strip()}</code>"
        for c in coupons
        if c.get("tier", "").strip() and c.get("code", "").strip()
    ]
    event_name = promo.name_fr or promo.name
    date_span = f"Du {promo.start_date.strftime('%d')} au {promo.end_date.strftime('%d %B %Y')}"

    if coupon_lines:
        lines = [
            f"🇫🇷 <b>CODES PROMO — {event_name}</b>",
            f"<i>{date_span} · Actifs dès demain à {start_hour_paris} (Paris)</i>",
            "",
            "<blockquote>" + "\n".join(coupon_lines) + "</blockquote>",
            "",
            "💳 <b>Astuce PayPal :</b> remise supplémentaire possible au paiement.",
            "💡 <i>Appliquez d'abord les plus gros codes sur votre compte avant rupture des quotas.</i>",
            "",
            "🛒 <a href=\"https://s.click.aliexpress.com/e/_c2QPADRL\">Accéder aux offres AliExpress France</a>",
            "🪙 Bot Coins : @Alilo07BOT  ·  📢 @francedealsdz",
        ]
    else:
        lines = [
            f"🇫🇷 <b>PROCHAINEMENT — {event_name}</b>",
            f"<i>{date_span} · Lancement demain à {start_hour_paris} (Paris)</i>",
            "",
            "<blockquote>🪙 Préparez vos paniers et vos pièces AliExpress pour profiter des remises dès l'ouverture.</blockquote>",
            "",
            "🪙 Bot Coins : @Alilo07BOT  ·  📢 @francedealsdz",
        ]
    return "\n".join(lines), {}


def build_france_promo_launch_alert(promo: PromoEvent, start_hour_paris: str = "09:00") -> Tuple[str, Dict[str, Any]]:
    """Builds the clean launch alert when promo officially starts for France & Europe."""
    coupons = promo.coupon_tiers_fr if promo.coupon_tiers_fr else []
    coupon_lines = [
        f"🎟️ <b>{c['tier'].strip()} :</b> <code>{c['code'].strip()}</code>"
        for c in coupons
        if c.get("tier", "").strip() and c.get("code", "").strip()
    ]
    event_name = promo.name_fr or promo.name

    if coupon_lines:
        lines = [
            f"🇫🇷 <b>C'EST PARTI — {event_name}</b>",
            f"<i>Codes promo actifs dès maintenant ({start_hour_paris} Paris)</i>",
            "",
            "<blockquote>" + "\n".join(coupon_lines) + "</blockquote>",
            "",
            "💳 <b>Rappel PayPal :</b> remise supplémentaire disponible au paiement selon éligibilité.",
            "",
            "🛒 <a href=\"https://s.click.aliexpress.com/e/_c2QPADRL\">Accéder à l'événement AliExpress</a>",
            "🪙 Bot Coins : @Alilo07BOT  ·  📢 @francedealsdz",
        ]
    else:
        lines = [
            f"🇫🇷 <b>C'EST PARTI — {event_name}</b>",
            f"<i>Offres actives dès maintenant ({start_hour_paris} Paris)</i>",
            "",
            "<blockquote>🪙 Profitez des remises pièces (Coins) et des coupons vendeurs actifs sur les sélections.</blockquote>",
            "",
            "🛒 <a href=\"https://s.click.aliexpress.com/e/_c2QPADRL\">Accéder à l'événement AliExpress</a>",
            "🪙 Bot Coins : @Alilo07BOT  ·  📢 @francedealsdz",
        ]
    return "\n".join(lines), {}


def build_france_promo_ending_alert(promo: PromoEvent, end_hour_paris: str = "08:59") -> Tuple[str, Dict[str, Any]]:
    """Builds the clean 24h ending alert for @francedealsdz."""
    event_name = promo.name_fr or promo.name
    lines = [
        f"⏳ <b>DERNIÈRES 24H — Fin de {event_name}</b>",
        f"<i>Les codes promo expirent demain à {end_hour_paris} (Paris)</i>",
        "",
        "<blockquote>❌ Tous les codes de cet événement cesseront de fonctionner dès demain matin.\n"
        "💳 <b>Astuce réservation :</b> validez votre commande en paiement en attente pour figer le prix réduit avant la fin.</blockquote>",
        "",
        "🪙 Bot Coins : @Alilo07BOT  ·  📢 @francedealsdz",
    ]
    reply_markup = {
        "inline_keyboard": [
            [{"text": "🛒 Dernières offres AliExpress France", "url": "https://s.click.aliexpress.com/e/_c2QPADRL"}],
            [{"text": "🪙 Bot Coins", "url": "https://t.me/Alilo07BOT"}, {"text": "📢 @francedealsdz", "url": "https://t.me/francedealsdz"}],
        ]
    }
    return "\n".join(lines), reply_markup


def build_france_promo_concluded_alert(promo: Optional[PromoEvent] = None) -> Tuple[str, Dict[str, Any]]:
    """Builds the clean concluded notice when a France & Europe promo event ends."""
    promo_label = f" — {promo.name_fr or promo.name}" if promo else ""
    lines = [
        f"🛑 <b>FIN DES SOLDES ALIEXPRESS{promo_label}</b>",
        "",
        "<blockquote>❌ Les codes promo de cet événement viennent d'expirer.\n"
        "💳 Si vous avez réservé une commande en attente de paiement, finalisez-la avant expiration pour conserver le tarif.</blockquote>",
        "",
        "🪙 Bot Coins : @Alilo07BOT  ·  📢 @francedealsdz",
    ]
    reply_markup = {
        "inline_keyboard": [
            [{"text": "🪙 Bot Réduction Pièces", "url": "https://t.me/Alilo07BOT"}],
            [{"text": "📢 @francedealsdz", "url": "https://t.me/francedealsdz"}],
        ]
    }
    return "\n".join(lines), reply_markup


def build_france_sunday_alert(promo: Optional[PromoEvent] = None) -> Tuple[str, Dict[str, Any]]:
    """Builds the clean, structured Sunday Flash promo bulletin for @francedealsdz."""
    coupons = (promo.coupon_tiers_fr if promo and promo.coupon_tiers_fr else [
        {"tier": "-20€ dès 199€", "code": "SUNFR20"},
        {"tier": "-30€ dès 280€", "code": "SUNFR30"},
    ])
    coupon_lines = [
        f"🎟️ <b>{c['tier'].strip()} :</b> <code>{c['code'].strip()}</code>"
        for c in coupons
        if c.get("tier", "").strip() and c.get("code", "").strip()
    ]

    lines = [
        "🇫🇷 <b>OFFRES DU DIMANCHE — CODES PROMO FLASH</b>",
        "<i>Valables aujourd'hui uniquement jusqu'à 23h59 (Paris)</i>",
        "",
        "<blockquote>" + "\n".join(coupon_lines) + "</blockquote>",
        "",
        "💳 <b>Astuce PayPal :</b> remise supplémentaire possible au paiement.",
        "⚠️ <i>Valables sur les articles expédiés vers la France, dans la limite des quotas.</i>",
        "",
        "🪙 Bot Coins : @Alilo07BOT  ·  📢 @francedealsdz",
    ]
    reply_markup = {
        "inline_keyboard": [
            [{"text": "🛍️ Voir les offres AliExpress France", "url": "https://s.click.aliexpress.com/e/_c2QPADRL"}],
            [
                {"text": "🪙 Bot Réduction Pièces", "url": "https://t.me/Alilo07BOT"},
                {"text": "📢 @francedealsdz", "url": "https://t.me/francedealsdz"},
            ],
        ]
    }
    return "\n".join(lines), reply_markup


async def send_france_promo_alert(
    text: str,
    reply_markup: Optional[Dict[str, Any]] = None,
    coupon_list: Optional[List[Dict[str, str]]] = None,
    promo_title: str = "Choice Day France",
    image_path: Optional[str] = None
) -> Tuple[bool, Optional[str], Optional[int]]:
    from app.media.renderer import media_renderer
    bot_token = settings.TELEGRAM_BOT_TOKEN or getattr(settings, "ADMIN_BOT_TOKEN", None) or os.getenv("TELEGRAM_BOT_TOKEN") or os.getenv("ADMIN_BOT_TOKEN")
    if not bot_token:
        return False, "TELEGRAM_BOT_TOKEN missing", None

    api_url = f"https://api.telegram.org/bot{bot_token}"
    card_path = image_path

    # If no explicit image_path provided, resolve dynamically based on content
    if not card_path:
        if any(kw in text for kw in ["Fin des soldes", "Dernières 24 Heures", "Cesseront de fonctionner", "Fin de l'événement"]):
            fr_end_poster = Path(settings.BASE_DIR) / "assets" / "france_event_ended.png"
            card_path = str(fr_end_poster) if fr_end_poster.exists() else get_event_ended_image_path()
        elif coupon_list:
            card_path = media_renderer.render_coupon_bulletin_card(
                coupon_list,
                promo_title=promo_title,
                channel_handle="@francedealsdz",
                is_french=True
            )
        elif any(kw in text for kw in ["Lancement officiel", "C'EST PARTI", "PROCHAINEMENT", "CODES PROMO", "OFFRES DU DIMANCHE"]):
            fr_poster = Path(settings.BASE_DIR) / "assets" / "france_promo_deals_poster.png"
            if not fr_poster.exists():
                fr_poster = Path(settings.BASE_DIR) / "assets" / "france_11_11_deals_poster.png"
            card_path = str(fr_poster) if fr_poster.exists() else get_event_started_image_path()

    try:
        async with httpx.AsyncClient(timeout=25.0) as client:
            if card_path and os.path.exists(card_path) and len(text) <= 1024:
                data_payload = {
                    "chat_id": TARGET_FRANCE_CHANNEL,
                    "caption": text,
                    "parse_mode": "HTML"
                }
                if reply_markup:
                    data_payload["reply_markup"] = json.dumps(reply_markup)
                with open(card_path, "rb") as pf:
                    resp = await client.post(
                        f"{api_url}/sendPhoto",
                        data=data_payload,
                        files={"photo": ("promo_alert_fr.png", pf, "image/png")}
                    )
            else:
                json_payload = {
                    "chat_id": TARGET_FRANCE_CHANNEL,
                    "text": text,
                    "parse_mode": "HTML",
                    "disable_web_page_preview": True
                }
                if reply_markup:
                    json_payload["reply_markup"] = reply_markup
                resp = await client.post(
                    f"{api_url}/sendMessage",
                    json=json_payload
                )
            data = resp.json()
            if resp.status_code == 200 and data.get("ok"):
                msg_id = data.get("result", {}).get("message_id")
                if msg_id:
                    try:
                        await client.post(
                            f"{api_url}/pinChatMessage",
                            json={"chat_id": TARGET_FRANCE_CHANNEL, "message_id": msg_id, "disable_notification": False}
                        )
                    except Exception as pe:
                        logger.warning(f"Failed to auto-pin France message {msg_id}: {pe}")
                return True, None, msg_id
            return False, data.get("description", "Error"), None
    except Exception as e:
        logger.error(f"Error sending France promo alert: {e}")
        return False, str(e), None


async def check_and_auto_post_france_promo_notifiers(now: Optional[datetime] = None) -> List[Dict[str, Any]]:
    """
    Autonomous engine check called on schedule:
    1. Checks if upcoming promo starts within 6h to 36h: posts France Starting Alert.
    2. Checks if active promo ends within 6h to 36h: posts France Ending Alert.
    3. Checks weekly Super Sunday flash promotions: posts France Sunday Flash Alert.
    4. Guarantees active French coupon bulletin is pinned.
    5. Automatically unpins expired bulletins.
    """
    if now is None:
        now = datetime.now(timezone.utc)

    results = []

    # 1. Weekly Sunday Flash Alert check (Super Sunday / Offres du Dimanche)
    active_fr_promo = getattr(promo_tracker, "get_active_france_promo", promo_tracker.get_active_promo)(now)
    if active_fr_promo and getattr(active_fr_promo, "is_sunday_flash", False):
        paris_now = now + timedelta(hours=1)
        sunday_key = f"FR_SUNDAY_ALERT_{paris_now.strftime('%Y%m%d')}"
        promo_key = f"FR_SUNDAY_{paris_now.strftime('%Y%m%d')}"
        if not is_france_notifier_already_sent(sunday_key):
            logger.info("Triggering France Promo Sunday Flash Alert (@francedealsdz)")
            text, markup = build_france_sunday_alert(active_fr_promo)
            success, err, msg_id = await send_france_promo_alert(
                text,
                markup,
                coupon_list=active_fr_promo.coupon_tiers_fr,
                promo_title="Offres du Dimanche"
            )
            if success:
                record_france_notifier_sent(sunday_key)
                if msg_id:
                    state = load_france_state()
                    if "pinned_promo_events" not in state:
                        state["pinned_promo_events"] = {}
                    state["pinned_promo_events"][promo_key] = msg_id
                    save_france_state(state)
                results.append({
                    "type": "france_sunday_flash_alert",
                    "promo": active_fr_promo.name,
                    "message_id": msg_id,
                    "status": "published"
                })
            else:
                logger.error(f"Failed to post France Sunday flash alert: {err}")

    # 2. General Promo Calendar checks (Choice Day, Brand Day, 11.11, etc.)
    calendar = list(promo_tracker.calendar)
    active_promos = [p for p in calendar if p.start_date <= now <= p.end_date]
    for promo in calendar:
        if now < promo.start_date:
            pass
        elif promo.start_date <= now <= promo.end_date:
            if _is_shadowed_placeholder(promo, calendar):
                logger.info(
                    f"[FR PROMO NOTIFIER] Skipping placeholder '{promo.name}': "
                    "its dates are covered by a real baseline/discovered event"
                )
                continue

            time_since_start = now - promo.start_date
            if timedelta(hours=0) <= time_since_start <= timedelta(hours=6):
                notifier_key = _campaign_notifier_key("FR_LAUNCH_ALERT", promo)
                if not is_france_notifier_already_sent(notifier_key):
                    logger.info(f"Triggering France Promo Launch Alert for {promo.name}")
                    text, markup = build_france_promo_launch_alert(promo)
                    success, err, msg_id = await send_france_promo_alert(text, markup, coupon_list=promo.coupon_tiers_fr, promo_title=promo.name_fr or promo.name)
                    if success:
                        record_france_notifier_sent(notifier_key)
                        results.append({
                            "type": "france_promo_launch_alert",
                            "promo": promo.name,
                            "message_id": msg_id,
                            "status": "published"
                        })
                    else:
                        logger.error(f"Failed to post France promo launch alert: {err}")

            promo_duration = promo.end_date - promo.start_date
            time_until_end = promo.end_date - now
            if promo_duration > timedelta(hours=36) and time_since_start < timedelta(hours=24):
                logger.info(f"[FR PROMO NOTIFIER] Day-1 guard suppressed ending alert for '{promo.name}'")
            elif timedelta(hours=0) < time_until_end <= timedelta(hours=30):
                continuing = _promo_that_keeps_sale_running(promo, active_promos)
                notifier_key = _campaign_notifier_key("FR_END_ALERT", promo)
                if continuing:
                    logger.info(
                        f"[FR PROMO NOTIFIER] Suppressed ending alert for '{promo.name}': "
                        f"'{continuing.name}' keeps the sale running until {continuing.end_date.isoformat()}"
                    )
                elif not is_france_notifier_already_sent(notifier_key):
                    logger.info(f"Triggering France Promo Ending Alert for {promo.name}")
                    text, markup = build_france_promo_ending_alert(promo)
                    success, err, msg_id = await send_france_promo_alert(text, markup, coupon_list=promo.coupon_tiers_fr, promo_title=promo.name_fr or promo.name)
                    if success:
                        record_france_notifier_sent(notifier_key)
                        results.append({
                            "type": "france_promo_ending_alert",
                            "promo": promo.name,
                            "message_id": msg_id,
                            "status": "published"
                        })
                    else:
                        logger.error(f"Failed to post France promo ending alert: {err}")

    # 3. Clean up expired pinned bulletins if promo has concluded
    try:
        await unpin_france_expired_bulletins(now)
    except Exception as e:
        logger.warning(f"Error unpinning France expired bulletins: {e}")

    # 4. Guarantee active event coupon bulletin is always pinned in France
    try:
        pinned_msg_id = await ensure_france_active_promo_coupons_pinned(now)
        if pinned_msg_id:
            results.append({
                "type": "france_active_promo_coupons_pinned",
                "message_id": pinned_msg_id,
                "status": "pinned"
            })
    except Exception as e:
        logger.warning(f"Error in ensure_france_active_promo_coupons_pinned: {e}")

    return results


async def ensure_france_active_promo_coupons_pinned(
    now: Optional[datetime] = None,
    force_post: bool = False
) -> Optional[int]:
    """
    Guarantees that during EVERY active promo event (e.g. Choice Day, Mega Brands, Super Sunday),
    an official French promo coupon bulletin is published and PINNED at the top of @francedealsdz.
    If already published and pinned for this event, verifies it remains pinned via Telegram API.
    """
    if now is None:
        now = datetime.now(timezone.utc)

    promo = getattr(promo_tracker, "get_active_france_promo", promo_tracker.get_active_promo)(now)
    if not promo or not promo.coupon_tiers_fr:
        return None

    state = load_france_state()
    pinned_promos = state.get("pinned_promo_events", {})
    promo_key = f"FR_{promo.name}_{promo.start_date.strftime('%Y%m%d')}"

    existing_msg_id = pinned_promos.get(promo_key)
    bot_token = settings.TELEGRAM_BOT_TOKEN or getattr(settings, "ADMIN_BOT_TOKEN", None) or os.getenv("TELEGRAM_BOT_TOKEN") or os.getenv("ADMIN_BOT_TOKEN")
    target = TARGET_FRANCE_CHANNEL

    # If already published for this event, re-verify it remains pinned in the channel
    if existing_msg_id and not force_post:
        try:
            api_url = f"https://api.telegram.org/bot{bot_token}"
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.post(
                    f"{api_url}/pinChatMessage",
                    json={"chat_id": target, "message_id": existing_msg_id, "disable_notification": True}
                )
                if resp.status_code == 200 and resp.json().get("ok"):
                    logger.info(f"[FRANCE PROMO PIN] Verified active promo coupon bulletin #{existing_msg_id} remains PINNED for {promo.name}")
                    return existing_msg_id
        except Exception as e:
            logger.warning(f"Error checking France pinned status: {e}")

    # Build and post the official French coupon bulletin for this active event
    logger.info(f"[FRANCE PROMO PIN] Publishing and pinning official French coupon bulletin for {promo.name}...")
    if getattr(promo, "is_sunday_flash", False):
        text, markup = build_france_sunday_alert(promo)
    else:
        text, markup = build_france_promo_launch_alert(promo)
    success, err, msg_id = await send_france_promo_alert(text, markup, coupon_list=promo.coupon_tiers_fr, promo_title=promo.name_fr or promo.name)
    if success and msg_id:
        if "pinned_promo_events" not in state:
            state["pinned_promo_events"] = {}
        state["pinned_promo_events"][promo_key] = msg_id
        save_france_state(state)
        logger.info(f"[FRANCE PROMO PIN] Successfully published & PINNED coupon bulletin for {promo.name} (Msg #{msg_id}) to {target}")
        return msg_id
    else:
        logger.error(f"[FRANCE PROMO PIN] Failed to publish & pin France coupon bulletin: {err}")
        return None


async def unpin_france_expired_bulletins(now: Optional[datetime] = None) -> List[int]:
    """
    Unpins expired France promo bulletins when their respective promotional events conclude.
    """
    if now is None:
        now = datetime.now(timezone.utc)

    state = load_france_state()
    pinned = state.get("pinned_promo_events", {})
    if not pinned:
        return []

    bot_token = settings.TELEGRAM_BOT_TOKEN or getattr(settings, "ADMIN_BOT_TOKEN", None) or os.getenv("TELEGRAM_BOT_TOKEN") or os.getenv("ADMIN_BOT_TOKEN")
    if not bot_token:
        return []

    unpinned_ids = []
    keys_to_remove = []

    active_promo = getattr(promo_tracker, "get_active_france_promo", promo_tracker.get_active_promo)(now)
    active_key = f"FR_{active_promo.name}_{active_promo.start_date.strftime('%Y%m%d')}" if active_promo else None

    api_url = f"https://api.telegram.org/bot{bot_token}"
    async with httpx.AsyncClient(timeout=15.0) as client:
        for p_key, msg_id in list(pinned.items()):
            if p_key != active_key:
                try:
                    resp = await client.post(
                        f"{api_url}/unpinChatMessage",
                        json={"chat_id": TARGET_FRANCE_CHANNEL, "message_id": msg_id}
                    )
                    logger.info(f"[FRANCE UNPIN] Unpinned expired France bulletin #{msg_id} ({p_key}): {resp.status_code}")
                except Exception as e:
                    logger.warning(f"[FRANCE UNPIN] Failed to unpin message #{msg_id}: {e}")
                keys_to_remove.append(p_key)
                unpinned_ids.append(msg_id)

    if keys_to_remove:
        for k in keys_to_remove:
            pinned.pop(k, None)
        state["pinned_promo_events"] = pinned
        save_france_state(state)

    return unpinned_ids
