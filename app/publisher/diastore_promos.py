"""
DiaStore (@DiaSTORE1BOT) Periodic Channel Marketing Module
Automatically rotates clean, high-converting Algerian Arabic promo posts for
DiaStore (220+ instant-delivery digital subscriptions: MS Office 365, LinkedIn Career,
Duolingo, Surfshark/ExpressVPN/Proton VPN, Notion Plus, ChatGPT, Canva, Spotify, etc.)
with BaridiMob, Edahabia/CIB, and USDT payment support.

Runs gently "from time to time" (default: once every 36 hours, plus live-feed anti-spam guard).
"""
import json
import os
import time
from pathlib import Path
from typing import Optional, Tuple

import httpx

from app.config.settings import settings
from app.utils.logger import logger, record_system_log
from app.utils.network import enforce_ipv4

enforce_ipv4()

DIASTORE_BOT_USERNAME = "@DiaSTORE1BOT"
DIASTORE_BOT_URL = "https://t.me/DiaSTORE1BOT"
STATE_FILE_DZ = Path(settings.BASE_DIR) / "storage" / "state" / "published_state.json"
ASSETS_DIR = Path(settings.BASE_DIR) / "assets"
DIASTORE_PROMO_IMAGE = ASSETS_DIR / "diastore-promo.jpg"
DIASTORE_LOGO_IMAGE = ASSETS_DIR / "diastore-logo.jpg"


def get_diastore_image_path() -> Optional[Path]:
    """Prefers custom AI promo banner (`diastore-promo.jpg`) if added, else falls back to `diastore-logo.jpg`."""
    for candidate in (
        DIASTORE_PROMO_IMAGE,
        ASSETS_DIR / "diastore-promo.png",
        DIASTORE_LOGO_IMAGE,
    ):
        if candidate.exists():
            return candidate
    return None

DIASTORE_VARIANTS = [
    {
        "id": "diastore_general_showcase",
        "title": "DiaStore General Subscriptions Showcase",
        "cta_text": "⚡ افتح متجر DiaStore",
        "cta_url": DIASTORE_BOT_URL,
        "caption": """⚡ <b>اشتراكات أصلية بأرخص الأسعار في الجزائر — بوت DiaStore 🇩🇿</b>

بدل ما تخلص 15$ في الشهر، كل الاشتراكات متوفرة أوتوماتيكياً داخل البوت بتسليم فوري:

- Google Gemini AI Pro
- LinkedIn Career (3 أشهر) — 0.95$
- MS Office 365 Plus (سنة) — 1.20$
- Duolingo Super — 1.49$
- Surfshark / Proton / ExpressVPN — ابتداءً من 1.94$
- Notion Plus (سنة) — 2.93$ و +220 اشتراك آخر

الدفع بـ BaridiMob، الذهبية/CIB ولا USDT والتسليم فوري 24/7.

البوت: @DiaSTORE1BOT""",
    },
    {
        "id": "diastore_students_freelancers",
        "title": "DiaStore Students & Freelancers Pack",
        "cta_text": "🎓 ادخل لـ DiaStore",
        "cta_url": DIASTORE_BOT_URL,
        "caption": """🎓 <b>للطلبة والفريلانسرز — اشتراكات الدراسة والخدمة بأقل من 3$</b>

في بوت <b>DiaStore</b> تلقى كلش جاهز وبتسليم فوري:
Office 365 سنة كاملة، Google Gemini، LinkedIn Career، Notion Plus، Duolingo، Canva وCapCut.

تشحن بـ BaridiMob ولا الذهبية (CIB) ولا USDT وتستلم طلبك في ثواني.

البوت: @DiaSTORE1BOT""",
    },
    {
        "id": "diastore_vpn_privacy",
        "title": "DiaStore VPN & Privacy Offers",
        "cta_text": "🛡️ تصفح اشتراكات الـ VPN",
        "cta_url": DIASTORE_BOT_URL,
        "caption": """🛡️ <b>اشتراكات VPN أصلية بأقل من حق قهوة</b>

- Surfshark VPN — 1.94$
- ExpressVPN — 2.03$
- Proton VPN Plus (10 أجهزة) — 2.25$

تسليم فوري بعد الدفع مباشرة عبر BaridiMob أو الذهبية أو USDT.

البوت: @DiaSTORE1BOT""",
    },
    {
        "id": "diastore_ai_productivity",
        "title": "DiaStore AI & Productivity Tools",
        "cta_text": "🚀 تصفح +220 اشتراك في DiaStore",
        "cta_url": DIASTORE_BOT_URL,
        "caption": """🤖 <b>أكثر من 220 اشتراك رقمي بتسليم فوري 24/7</b>

Google Gemini، ChatGPT، Office 365، LinkedIn، Notion، Spotify، Duolingo وVPNs بأسعار الجملة داخل بوت واحد.

الدفع بـ BaridiMob، الذهبية/CIB ولا USDT.

افتح البوت: @DiaSTORE1BOT""",
    },
]


async def has_recent_diastore_post_in_channel(chat_id: str, max_check: int = 18) -> bool:
    """Checks the live channel preview to ensure DiaStore hasn't been promoted too recently."""
    clean_ch = chat_id.lstrip("@")
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(f"https://t.me/s/{clean_ch}")
            if resp.status_code == 200:
                from bs4 import BeautifulSoup

                soup = BeautifulSoup(resp.text, "html.parser")
                msgs = soup.find_all("div", class_="tgme_widget_message_wrap")
                for m in msgs[-max_check:]:
                    text_el = m.find("div", class_="tgme_widget_message_text")
                    if text_el:
                        t = text_el.get_text()
                        if "DiaStore" in t or "DiaSTORE1BOT" in t:
                            return True
    except Exception as e:
        logger.warning(f"Live channel DiaStore preview check failed for @{clean_ch}: {e}")
    return False


async def is_diastore_promo_eligible(min_hours: float = 36.0) -> Tuple[bool, str]:
    """Checks whether the channel is eligible for the next periodic DiaStore promo."""
    if STATE_FILE_DZ.exists():
        try:
            with open(STATE_FILE_DZ, "r", encoding="utf-8") as f:
                state = json.load(f)
            last_time = state.get("last_diastore_promo_time_dz", 0.0)
            elapsed = (time.time() - last_time) / 3600.0
            if elapsed < min_hours:
                return False, f"DiaStore cooldown active: {elapsed:.1f}h since last promo (< {min_hours}h)."
        except Exception as e:
            logger.warning(f"DiaStore state read warning: {e}")

    chat_id = settings.TARGET_CHANNEL_ID or "@DzAliexpress0"
    if await has_recent_diastore_post_in_channel(chat_id, max_check=18):
        return False, "DiaStore anti-spam guard: recent promo already visible in channel feed."

    return True, f"Eligible: >= {min_hours}h since last DiaStore promo"


def get_next_diastore_variant_idx() -> int:
    if STATE_FILE_DZ.exists():
        try:
            with open(STATE_FILE_DZ, "r", encoding="utf-8") as f:
                state = json.load(f)
            return int(state.get("diastore_promo_variant_idx_dz", 0)) % len(DIASTORE_VARIANTS)
        except Exception:
            pass
    return 0


def record_diastore_promo_published(variant_idx: int) -> None:
    try:
        STATE_FILE_DZ.parent.mkdir(parents=True, exist_ok=True)
        state = {}
        if STATE_FILE_DZ.exists():
            with open(STATE_FILE_DZ, "r", encoding="utf-8") as f:
                state = json.load(f)
        state["last_diastore_promo_time_dz"] = time.time()
        state["diastore_promo_variant_idx_dz"] = (variant_idx + 1) % len(DIASTORE_VARIANTS)
        with open(STATE_FILE_DZ, "w", encoding="utf-8") as f:
            json.dump(state, f, indent=2, ensure_ascii=False)
    except Exception as e:
        logger.error(f"Failed to record DiaStore promo state: {e}")


async def post_diastore_promo_algeria(
    force: bool = False,
    min_hours: float = 36.0,
) -> Tuple[bool, str]:
    """Publishes the next rotating DiaStore promo post to @DzAliexpress0 if eligible."""
    if not force:
        eligible, reason = await is_diastore_promo_eligible(min_hours=min_hours)
        if not eligible:
            return False, reason

    bot_token = (
        getattr(settings, "TELEGRAM_BOT_TOKEN", None)
        or os.getenv("TELEGRAM_BOT_TOKEN", "")
    )
    if not bot_token:
        return False, "Missing TELEGRAM_BOT_TOKEN"

    chat_id = settings.TARGET_CHANNEL_ID or "@DzAliexpress0"
    idx = get_next_diastore_variant_idx()
    variant = DIASTORE_VARIANTS[idx]
    reply_markup = {
        "inline_keyboard": [
            [{"text": variant["cta_text"], "url": variant["cta_url"]}]
        ]
    }
    img_path = get_diastore_image_path()

    try:
        async with httpx.AsyncClient(timeout=25.0) as client:
            if img_path is not None:
                api_url = f"https://api.telegram.org/bot{bot_token}/sendPhoto"
                with open(img_path, "rb") as photo_file:
                    files = {"photo": (img_path.name, photo_file, "image/jpeg")}
                    data_form = {
                        "chat_id": chat_id,
                        "caption": variant["caption"],
                        "parse_mode": "HTML",
                        "reply_markup": json.dumps(reply_markup),
                    }
                    resp = await client.post(api_url, data=data_form, files=files)
            else:
                api_url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
                payload = {
                    "chat_id": chat_id,
                    "text": variant["caption"],
                    "parse_mode": "HTML",
                    "disable_web_page_preview": True,
                    "reply_markup": reply_markup,
                }
                resp = await client.post(api_url, json=payload)

            data = resp.json()
            if data.get("ok"):
                msg_id = data["result"]["message_id"]
                record_diastore_promo_published(idx)
                await record_system_log(
                    "INFO",
                    "diastore_promos",
                    f"Published DiaStore promo '{variant['id']}' to {chat_id} (msg #{msg_id})",
                )
                return True, f"Published DiaStore promo #{msg_id} ({variant['id']}) to {chat_id}"
            return False, f"Telegram API error: {data.get('description')}"
    except Exception as e:
        return False, f"DiaStore publish error: {type(e).__name__}: {e}"
