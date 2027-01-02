"""
Monthly Coupon-Claiming Guide Promo (@DzAliexpress0)
Explains why big AliExpress coupons ($40 / $50) sell out in the first minutes of
Day 1 at 09:00 AM (DZ time), while smaller coupons ($2 / $7) usually remain available.

Runs automatically once every 30 days (720h) with a live-channel anti-spam check.
"""
import json
import os
import time
from pathlib import Path
from typing import Tuple

import httpx

from app.config.settings import settings
from app.utils.logger import logger, record_system_log
from app.utils.network import enforce_ipv4

enforce_ipv4()

STATE_FILE_DZ = Path(settings.BASE_DIR) / "storage" / "state" / "published_state.json"
IMAGE_PATH = Path(settings.BASE_DIR) / "assets" / "coupon-guide-9am-promo.jpg"
DEFAULT_COOLDOWN_HOURS = 720.0  # 30 days (~1x/month)

COUPON_GUIDE_CAPTION = """🎫 <b>شبيبة… جماعة لي تقلك «ما مشاوليش الكوبونات»!</b>

علابالي بزاف راهم جدد معنا ✅

⏰ الحجز يبدا <b>نهار لول تاع التخفيضات على 9:00 صباحاً</b> — تتعطل غير 5 دقايق، الكوبونات الكبار (<b>$40 / $50</b>) يخلصو في الثواني الأولى!
⚡ لي يحب يربحهم: وجّد حسابك قبل 09:00 ودخل احجز كل كوبون فوراً… تغفل تتغفل 😅
🟢 الكوبونات الصغار (<b>$2 / $7</b>) يمشيو عادي مدة أطول، وزيدهم تخفيض النقاط في @Alilo07BOT تربح سعر أحسن.
🔁 مرّة على مرّة يرجعو الكبار، وكل ما يبان تحديث رانا ننبهوكم هنا.

📌 فعّل الإشعارات باش ما تفوتكش الدقيقة اللولة
🌐 جميع الأكواد والصفقات: https://dealscoutdz.vercel.app"""

COUPON_GUIDE_KEYBOARD = {
    "inline_keyboard": [
        [
            {"text": "🌐 الأكواد والصفقات الحية", "url": "https://dealscoutdz.vercel.app"},
            {"text": "🪙 بوت تخفيض النقاط", "url": "https://t.me/Alilo07BOT"},
        ]
    ]
}


async def has_recent_coupon_guide_in_channel(chat_id: str, max_check: int = 25) -> bool:
    clean_ch = chat_id.lstrip("@")
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(f"https://t.me/s/{clean_ch}")
            if resp.status_code == 200:
                from bs4 import BeautifulSoup
                soup = BeautifulSoup(resp.text, "html.parser")
                for m in soup.find_all("div", class_="tgme_widget_message_wrap")[-max_check:]:
                    text_el = m.find("div", class_="tgme_widget_message_text")
                    if text_el:
                        t = text_el.get_text()
                        if "ما مشاوليش الكوبونات" in t or "9:00 صباحاً" in t and "تغفل تتغفل" in t:
                            return True
    except Exception as e:
        logger.warning(f"Coupon guide live preview check failed for @{clean_ch}: {e}")
    return False


async def is_coupon_guide_eligible(min_hours: float = DEFAULT_COOLDOWN_HOURS) -> Tuple[bool, str]:
    if STATE_FILE_DZ.exists():
        try:
            with open(STATE_FILE_DZ, "r", encoding="utf-8") as f:
                state = json.load(f)
            last_time = float(state.get("last_coupon_guide_promo_time_dz", 0.0) or 0.0)
            elapsed = (time.time() - last_time) / 3600.0
            if last_time > 0 and elapsed < min_hours:
                return False, f"Coupon guide cooldown active: {elapsed:.1f}h (< {min_hours}h)."
        except Exception as e:
            logger.warning(f"Coupon guide state read warning: {e}")

    chat_id = settings.TARGET_CHANNEL_ID or "@DzAliexpress0"
    if await has_recent_coupon_guide_in_channel(chat_id, max_check=25):
        return False, "Coupon guide anti-spam guard: already visible in recent feed."

    return True, f"Eligible: >= {min_hours}h since last coupon guide"


def record_coupon_guide_published(msg_id: int) -> None:
    try:
        STATE_FILE_DZ.parent.mkdir(parents=True, exist_ok=True)
        state = {}
        if STATE_FILE_DZ.exists():
            with open(STATE_FILE_DZ, "r", encoding="utf-8") as f:
                state = json.load(f)
        state["last_coupon_guide_promo_time_dz"] = time.time()
        state["last_coupon_guide_msg_id_dz"] = int(msg_id)
        with open(STATE_FILE_DZ, "w", encoding="utf-8") as f:
            json.dump(state, f, indent=2, ensure_ascii=False)
    except Exception as e:
        logger.error(f"Failed to record coupon guide state: {e}")


async def post_coupon_guide_promo(
    force: bool = False,
    min_hours: float = DEFAULT_COOLDOWN_HOURS,
) -> Tuple[bool, str]:
    """Publishes the 9 AM coupon-claiming guide banner + Darija caption to @DzAliexpress0."""
    if not force:
        eligible, reason = await is_coupon_guide_eligible(min_hours=min_hours)
        if not eligible:
            return False, reason

    bot_token = (
        getattr(settings, "TELEGRAM_BOT_TOKEN", None)
        or os.getenv("TELEGRAM_BOT_TOKEN", "")
    )
    if not bot_token:
        return False, "Missing TELEGRAM_BOT_TOKEN"

    chat_id = settings.TARGET_CHANNEL_ID or "@DzAliexpress0"
    try:
        async with httpx.AsyncClient(timeout=25.0) as client:
            if IMAGE_PATH.exists():
                with open(IMAGE_PATH, "rb") as photo_file:
                    resp = await client.post(
                        f"https://api.telegram.org/bot{bot_token}/sendPhoto",
                        data={
                            "chat_id": chat_id,
                            "caption": COUPON_GUIDE_CAPTION,
                            "parse_mode": "HTML",
                            "reply_markup": json.dumps(COUPON_GUIDE_KEYBOARD),
                        },
                        files={"photo": (IMAGE_PATH.name, photo_file, "image/jpeg")},
                    )
            else:
                resp = await client.post(
                    f"https://api.telegram.org/bot{bot_token}/sendMessage",
                    json={
                        "chat_id": chat_id,
                        "text": COUPON_GUIDE_CAPTION,
                        "parse_mode": "HTML",
                        "disable_web_page_preview": True,
                        "reply_markup": COUPON_GUIDE_KEYBOARD,
                    },
                )
            data = resp.json()
            if data.get("ok"):
                msg_id = data["result"]["message_id"]
                record_coupon_guide_published(msg_id)
                await record_system_log(
                    "INFO",
                    "coupon_guide_promo",
                    f"Published 9AM coupon guide to {chat_id} (msg #{msg_id})",
                )
                return True, f"Published coupon guide #{msg_id} to {chat_id}"
            return False, f"Telegram API error: {data.get('description')}"
    except Exception as e:
        return False, f"Coupon guide publish error: {type(e).__name__}: {e}"
