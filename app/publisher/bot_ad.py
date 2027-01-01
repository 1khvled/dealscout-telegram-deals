"""
Coins & Bot Educational Reminders (Randomized Rotation)
Publishes high-converting, value-packed reminders to @DzAliexpress0:
1. PC / Laptop Shopper Guide: How to easily get max Coins discounts on computers using @Alilo07BOT.
2. Daily Coins Habit & Future Sales Reservoir: Reminding shoppers to claim daily coins before big promo events.
3. Windows/PC Automated Daily Collector: Highlighting the 1-command open-source script on GitHub.

Throttled to run at randomized intervals (every 48–72 hours) during active Algerian shopping hours.
"""
import os
import asyncio
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Optional, Tuple, Dict, Any, List
import json
import httpx

try:
    from sqlalchemy import select
    from app.db.session import db_context
    from app.db.models import Deal, TelegramPost
    HAS_DB = True
except (ImportError, Exception):
    HAS_DB = False

from app.config.settings import settings
from app.publisher.state_tracker import (
    load_persistent_state,
    is_coin_reminder_eligible,
    record_coin_reminder_published
)
from app.utils.logger import logger, record_system_log
from app.utils.network import enforce_ipv4

# --- VARIANT 0: PC & Laptop Shoppers Guide ---
POST_PC_GUIDE = """💻 <b>إذا تشري من البيسي (PC) راك تضيع في تخفيض العملات</b>

المتصفح في الحاسوب ما يطلعلكش خصم العملات كامل كيما في تطبيق الهاتف.

باش ما تخلصش زايد:
- انسخ رابط المنتج من المتصفح
- ابعثو لبوت @Alilo07BOT في تيليغرام (Web ولا Desktop)
- يعطيك رابط العملات مباشرة، افتحو من الهاتف ولا امسح الـ QR code واشري بأقل سعر

بوت التخفيض: @Alilo07BOT
@DzAliexpress0"""

COINS_CHECKIN_ADMITAD_URL = (
    "https://rzekl.com/g/1e8d11449476594aab7116525dc3e8/"
    "?ulp=https%3A%2F%2Fm.aliexpress.com%2Fp%2Fcoin-index%2Findex.html%3F_immersiveMode%3Dtrue"
)
COINS_CHECKIN_PORTALS_URL = "https://s.click.aliexpress.com/e/_c3x48G4K"

# --- VARIANT 1: Daily Coins Habit & Future Sales Reservoir ---
POST_DAILY_COINS = f"""🪙 <b>ما تنساش تلمّ العملات كل يوم قبل التخفيضات</b>

بزاف ناس يستناو حتى نهار الـ Choice Day ولا التخفيضات ويلقاو رصيد العملات 0، ويضيع عليهم خصم يوصل حتى 40% - 60%.

افتح تطبيق AliExpress 5 ثواني كل يوم ولمّ عملاتك من خانة <b>Coins</b> — في شهر تلمّ أكثر من 2000 قطعة وتنقص بيهم 15$ حتى 40$ في الشرايات الجايين.

ووقت الشراء ابعث أي رابط لبوت @Alilo07BOT باش يخرجلك أعلى نسبة تخفيض بالعملات.

جمع عملاتك من هنا 👇👇
<a href="{COINS_CHECKIN_ADMITAD_URL}">اضغط هنا لجمع العملات من AliExpress 🪙</a>
رابط بديل {COINS_CHECKIN_PORTALS_URL}

@DzAliexpress0"""

REMINDER_VARIANTS: List[Dict[str, Any]] = [
    {
        "id": "pc_guide",
        "caption": POST_PC_GUIDE,
        "buttons": [
            [{"text": "🪙 فتح بوت تخفيض العملات", "url": "https://t.me/Alilo07BOT"}],
            [{"text": "📢 قناة الصفقات المعتمدة", "url": "https://t.me/DzAliexpress0"}]
        ]
    },
    {
        "id": "daily_coins",
        "caption": POST_DAILY_COINS,
        "buttons": [
            [{"text": "🪙 ادخل لجمع العملات اليومية", "url": COINS_CHECKIN_ADMITAD_URL}],
            [{"text": "🪙 تخفيض أي رابط بالعملات", "url": "https://t.me/Alilo07BOT"}],
            [{"text": "📢 قناة الصفقات المعتمدة", "url": "https://t.me/DzAliexpress0"}]
        ]
    }
]

def get_next_coin_reminder_variant(variant_idx: Optional[int] = None) -> Tuple[Dict[str, Any], int]:
    """Returns a randomly selected educational coin reminder variant."""
    import random
    if variant_idx is not None:
        idx = variant_idx % len(REMINDER_VARIANTS)
    else:
        idx = random.randint(0, len(REMINDER_VARIANTS) - 1)
    return REMINDER_VARIANTS[idx], idx

async def post_bot_advertisement(force: bool = False, variant_idx: Optional[int] = None) -> Tuple[bool, Optional[str]]:
    """
    Publishes the rotating Coin & PC guide educational reminder to @DzAliexpress0.
    Enforces randomized 48–72h cooldown unless force=True.
    """
    if not force:
        eligible, reason = await is_coin_reminder_eligible(min_hours=168.0)
        if not eligible:
            return False, reason

    now = datetime.now(timezone.utc)
    variant, used_idx = get_next_coin_reminder_variant(variant_idx)

    # Prepare banner image
    banner_path = settings.BASE_DIR / "assets" / "bot_promo_banner.jpg"
    if not banner_path.exists():
        banner_path = settings.BASE_DIR / "assets" / "logo.png"

    enforce_ipv4()
    bot_token = (
        getattr(settings, "TELEGRAM_BOT_TOKEN", None)
        or getattr(settings, "ADMIN_BOT_TOKEN", None)
        or os.getenv("TELEGRAM_BOT_TOKEN", "")
    )
    target_channel = (
        getattr(settings, "TARGET_CHANNEL_ID", None)
        or getattr(settings, "TELEGRAM_CHANNEL", None)
        or os.getenv("TARGET_CHANNEL_ID", "@DzAliexpress0")
    )
    if not bot_token or not target_channel:
        return False, "Bot credentials not configured"

    reply_markup = {"inline_keyboard": variant["buttons"]}
    reply_markup_json = json.dumps(reply_markup)

    api_url = f"https://api.telegram.org/bot{bot_token}"
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            if banner_path.exists():
                with open(banner_path, "rb") as f:
                    data = {
                        "chat_id": target_channel,
                        "caption": variant["caption"],
                        "parse_mode": "HTML",
                        "reply_markup": reply_markup_json
                    }
                    files = {"photo": f}
                    resp = await client.post(f"{api_url}/sendPhoto", data=data, files=files)
            else:
                data = {
                    "chat_id": target_channel,
                    "text": variant["caption"],
                    "parse_mode": "HTML",
                    "reply_markup": reply_markup_json,
                    "disable_web_page_preview": True
                }
                resp = await client.post(f"{api_url}/sendMessage", data=data)

            result = resp.json()
            if resp.status_code == 200 and result.get("ok"):
                msg_id = result.get("result", {}).get("message_id")

                # Record in persistent state (rotates index and randomizes next cooldown)
                record_coin_reminder_published()

                # Record in DB (if available)
                if HAS_DB:
                    try:
                        async with db_context() as session:
                            deal = Deal(
                                product_id=f"COIN_REMINDER_{variant['id'].upper()}_{now.strftime('%Y%m%d')}",
                                original_url="https://t.me/Alilo07BOT",
                                normalized_url="https://t.me/Alilo07BOT",
                                affiliate_url="https://t.me/Alilo07BOT",
                                title=f"تذكير عملات وبوت ({variant['id']})",
                                quality_score=100,
                                status="PUBLISHED"
                            )
                            session.add(deal)
                            await session.flush()

                            post = TelegramPost(
                                deal_id=deal.id,
                                telegram_message_id=msg_id,
                                channel_id=str(target_channel),
                                status="PUBLISHED",
                                published_at=now,
                                permalink=f"https://t.me/{str(target_channel).lstrip('@')}/{msg_id}"
                            )
                            session.add(post)
                            await session.commit()
                    except Exception as db_err:
                        logger.warning(f"DB recording skipped: {db_err}")

                logger.info(f"Published educational Coin Reminder ({variant['id']}) to {target_channel} (msg #{msg_id})")
                await record_system_log("INFO", "publisher", f"Published coin reminder ({variant['id']}) to {target_channel} (msg #{msg_id})")
                return True, f"Published variant '{variant['id']}' (Msg #{msg_id})"
            else:
                err = result.get("description", f"HTTP {resp.status_code}")
                logger.error(f"Failed to publish coin reminder: {err}")
                return False, err

    except Exception as e:
        logger.exception(f"Exception publishing coin reminder: {e}")
        return False, str(e)
