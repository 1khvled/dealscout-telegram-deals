"""
Card & Crypto Affiliate Marketing Module (Square Algérie Partners)
Automates strategic, high-converting educational & sponsored posts for:
1. Bybit Card (100% Free Virtual Card, 0 fees, cashback, crypto/P2P funding)
2. RedotPay Card (Instant Virtual Visa, $5 welcome bonus, accepted globally)
3. Binance (P2P BaridiMob/CCP for Algeria, SEPA free deposits for France/EU)

Marketing Angles:
- Algerian Channel (@DzAliexpress0):
  Angle: Solving the payment problem for Algerians wanting to buy from AliExpress without international bank accounts.
  Highlights: Bybit is 100% FREE (0 fees, 0 subscription), instant issuance, easy funding via BaridiMob (Binance P2P).

- French Channel (@francedealsdz):
  Angle: Avoiding 2-3% bank FX fees, earning up to 10% Cashback on AliExpress purchases, spending crypto directly with Apple/Google Pay.
  Highlights: 0€ card fee, 0€ monthly fee, crypto-to-fiat real-time conversion.
"""
import os
import json
import time
import asyncio
from pathlib import Path
from typing import Optional, Tuple, Dict, Any, List
import httpx

from app.config.settings import settings
from app.utils.logger import logger, record_system_log
from app.utils.network import enforce_ipv4

enforce_ipv4()

# Partner Assets (editorial repo-bundled banners — works everywhere including CI)
ASSETS_DIR = Path(settings.BASE_DIR) / "assets"
BYBIT_IMG = ASSETS_DIR / "bybit-card-promo.jpg"
REDOTPAY_IMG = ASSETS_DIR / "redotpay-card-promo.jpg"
BINANCE_IMG = ASSETS_DIR / "binance-p2p-promo.jpg"
OKX_IMG = ASSETS_DIR / "okx-card-promo.jpg"

# Dedicated French editorial banners for @francedealsdz
BYBIT_IMG_FR = ASSETS_DIR / "bybit-card-promo-fr.jpg"
REDOTPAY_IMG_FR = ASSETS_DIR / "redotpay-card-promo-fr.jpg"
BINANCE_IMG_FR = ASSETS_DIR / "binance-p2p-promo-fr.jpg"
OKX_IMG_FR = ASSETS_DIR / "okx-card-promo-fr.jpg"

# Partner Referral URLs & Codes
BYBIT_CODE = "L9LLRP5"
BYBIT_URL = f"https://www.bybit.com/invite?ref={BYBIT_CODE}&medium=referral&utm_campaign=evergreen&share_to=Telegram"

REDOTPAY_CODE = "djbt3"
REDOTPAY_URL = f"https://url.hk/i/en/{REDOTPAY_CODE}"

BINANCE_CODE = "GRO_28502_3WGQR"
BINANCE_URL = f"https://www.binance.com/referral/earn-together/refer2earn-usdc/claim?hl=en&ref={BINANCE_CODE}&utm_source=referral_entrance"

OKX_CODE = "62BH7F6C"
OKX_URL = f"https://okx.com/join/{OKX_CODE}"

STATE_FILE_DZ = Path(settings.BASE_DIR) / "storage" / "state" / "published_state.json"
STATE_FILE_FR = Path(settings.BASE_DIR) / "storage" / "state" / "france_published_state.json"
TARGET_FRANCE_CHANNEL = os.getenv("FRANCE_TARGET_CHANNEL_ID", "@francedealsdz")


# ==============================================================================
# ALGERIAN CHANNEL COPYWRITING (Dialect / Modern Arabic - Focus on Paying on AliExpress)
# ==============================================================================

DZ_VARIANTS = [
    # Variant 0: Bybit Virtual Card (100% FREE - No opening fee, no monthly fee)
    {
        "id": "dz_bybit_card_free",
        "title": "Bybit Free Card (Algeria)",
        "image_path": str(BYBIT_IMG) if BYBIT_IMG.exists() else None,
        "cta_text": "💳 افتح بطاقة Bybit المجانية",
        "cta_url": BYBIT_URL,
        "caption": """💳 <b>بطاقة Bybit للشراء من AliExpress — مجانية 100% 🇩🇿</b>

إذا مازال ما عندكش بطاقة تشري بيها من AliExpress، بطاقة Bybit الافتراضية تفتحها في دقائق بـ 0 دج مصاريف وبدون أي اشتراك شهري.

تمشي في AliExpress وPayPal وتشحنها وحدك بـ BaridiMob من قسم P2P بسعر السكوار.

كود الدعوة: <code>L9LLRP5</code>

@DzAliexpress0 · @Alilo07BOT""",
    },

    # Variant 1: RedotPay Card (Instant Virtual Visa + $5 Welcome Bonus)
    {
        "id": "dz_redotpay_visa",
        "title": "RedotPay Visa Card (Algeria)",
        "image_path": str(REDOTPAY_IMG) if REDOTPAY_IMG.exists() else None,
        "cta_text": "🎁 سجّل في RedotPay (+5$)",
        "cta_url": REDOTPAY_URL,
        "caption": """💳 <b>بطاقة RedotPay Visa + هدية 5$ عند التسجيل</b>

بطاقة فيزا افتراضية تمشي في AliExpress وAmazon وPayPal والاشتراكات، وتشحنها بالـ USDT وقت ما تحب.

كي تسجّل بكود <code>djbt3</code> يدخلوك 5$ هدية مباشرة في الحساب.

@DzAliexpress0 · @Alilo07BOT""",
    },

    # Variant 2: Complete Toolkit - Binance P2P BaridiMob + Cards
    {
        "id": "dz_binance_p2p_guide",
        "title": "Binance P2P BaridiMob Guide (Algeria)",
        "image_path": str(BINANCE_IMG) if BINANCE_IMG.exists() else None,
        "cta_text": "🔗 افتح حساب Binance",
        "cta_url": BINANCE_URL,
        "caption": """🛒 <b>كيفاش تشحن وحدك بـ BaridiMob بلا وسطاء؟ 🇩🇿</b>

بدل ما تشري الأورو غالي عند الوسطاء، ديرها وحدك في دقيقتين:

1. افتح حساب <b>Binance</b> بكود <code>GRO_28502_3WGQR</code>
2. اشري USDT مباشرة بـ <b>BaridiMob</b> من قسم P2P
3. ابعثو لبطاقتك (Bybit ولا RedotPay) واشري من AliExpress مباشرة

@DzAliexpress0 · @Alilo07BOT""",
    },

    # Variant 3: OKX Card (Mastercard Debit, 0€ fees, Apple/Google Pay, 2%-10% cashback in USDG - EEA)
    {
        "id": "dz_okx_card",
        "title": "OKX Card Mastercard (EEA / Crypto)",
        "image_path": str(OKX_IMG) if OKX_IMG.exists() else None,
        "cta_text": "💳 افتح حساب OKX",
        "cta_url": OKX_URL,
        "caption": """💳 <b>بطاقة OKX Mastercard — 0€ مصاريف وكاشباك حتى 10%</b>

إذا عندك حساب أوروبي (EEA)، بطاقة OKX الافتراضية مربوطة مباشرة بمحفظة OKX Pay:
• 0€ إصدار و0€ اشتراك شهري
• تدعم Apple Pay وGoogle Pay
• 0% رسوم تحويل من OKX (فقط ~0.1% spread)
• كاشباك 2% على USDG (ويوصل حتى 10% للـ VIP)

كود الدعوة: <code>62BH7F6C</code>

@DzAliexpress0 · @Alilo07BOT""",
    },
]


# ==============================================================================
# FRENCH CHANNEL COPYWRITING (French - Focus on 0% FX fees, Cashback, Crypto Spend)
# ==============================================================================

FR_VARIANTS = [
    # Variant 0: Bybit Card (100% Free, Up to 10% Cashback on AliExpress, 0€ fees)
    {
        "id": "fr_bybit_card_cashback",
        "title": "Carte Bybit Cashback & 0€ Frais (France)",
        "image_path": str(BYBIT_IMG_FR) if BYBIT_IMG_FR.exists() else None,
        "cta_text": "💳 Commander ma carte Bybit gratuite",
        "cta_url": BYBIT_URL,
        "caption": """💳 <b>Carte Bybit 100% Gratuite — 0€ de frais & Cashback sur AliExpress 🇪🇺</b>

Pas d'abonnement mensuel, pas de frais de change, compatible Apple Pay / Google Pay et jusqu'à 10% de Cashback sur vos commandes.

Code parrainage : <code>L9LLRP5</code>

@francedealsdz""",
    },

    # Variant 1: RedotPay Crypto Visa Card (5$ Welcome Gift)
    {
        "id": "fr_redotpay_visa",
        "title": "Carte Visa RedotPay 5$ Offerts (France)",
        "image_path": str(REDOTPAY_IMG_FR) if REDOTPAY_IMG_FR.exists() else None,
        "cta_text": "🎁 Activer ma carte (+5$ offerts)",
        "cta_url": REDOTPAY_URL,
        "caption": """💳 <b>Carte Visa RedotPay — 5$ offerts à l'ouverture</b>

Carte Visa virtuelle utilisable tout de suite sur AliExpress, Amazon et PayPal.

Inscrivez-vous avec le code <code>djbt3</code> pour recevoir les 5$ de bienvenue.

@francedealsdz""",
    },

    # Variant 2: Binance Europe (Invest in Crypto + Stocks, P2P, Secured, 0€ SEPA)
    {
        "id": "fr_binance_invest_crypto_stocks",
        "title": "Binance Invest Crypto, Stocks & P2P (France)",
        "image_path": str(BINANCE_IMG_FR) if BINANCE_IMG_FR.exists() else None,
        "cta_text": "🔗 Créer un compte Binance",
        "cta_url": BINANCE_URL,
        "caption": """🚀 <b>Binance Europe — Dépôts SEPA 0€ & P2P 🇪🇺</b>

Pratique pour investir (Crypto & Actions), recharger vos cartes ou faire du P2P avec virements SEPA gratuits et fonds protégés (Sécurité SAFU).

Code parrainage : <code>GRO_28502_3WGQR</code>

@francedealsdz""",
    },

    # Variant 3: OKX Card Europe (Mastercard, 0€ fees, Apple/Google Pay, 2%-10% USDG cashback)
    {
        "id": "fr_okx_card",
        "title": "Carte OKX Mastercard Europe (0€ frais & Cashback)",
        "image_path": str(OKX_IMG_FR) if OKX_IMG_FR.exists() else None,
        "cta_text": "💳 Ouvrir OKX Card",
        "cta_url": OKX_URL,
        "caption": """💳 <b>Carte OKX Mastercard — 0€ de frais & jusqu'à 10% de Cashback 🇪🇺</b>

Carte de débit virtuelle liée à OKX Pay (disponible en Europe / EEA) :
• 0€ d'émission et 0€ de frais mensuels
• Apple Pay & Google Pay prêts immédiatement
• 0% de frais de change OKX (~0,1% spread)
• 2% de cashback en USDG (jusqu'à 10% VIP)

Code parrainage : <code>62BH7F6C</code>

@francedealsdz""",
    },
]


# ==============================================================================
# STATE & ELIGIBILITY MANAGEMENT (STRICT 24H ROTATION LOCK)
# ==============================================================================

async def has_recent_card_post_in_channel(channel_username: str, max_check: int = 15) -> bool:
    """
    Scrapes the public channel web preview to check if any partner ad was published recently.
    Prevents duplicate posts even across ephemeral CI/CD environments or state resets.
    """
    clean_ch = channel_username.replace("@", "").strip()
    try:
        url = f"https://t.me/s/{clean_ch}"
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
        async with httpx.AsyncClient(timeout=8.0, follow_redirects=True, headers=headers) as client:
            resp = await client.get(url)
            if resp.status_code == 200:
                from bs4 import BeautifulSoup
                soup = BeautifulSoup(resp.text, "html.parser")
                msgs = soup.find_all("div", class_="tgme_widget_message_wrap")
                for m in msgs[-max_check:]:
                    text_el = m.find("div", class_="tgme_widget_message_text")
                    if text_el:
                        t = text_el.get_text()
                        if any(k in t for k in [BYBIT_CODE, REDOTPAY_CODE, BINANCE_CODE, OKX_CODE, "Bybit", "RedotPay", "OKX"]):
                            return True
    except Exception as e:
        logger.warning(f"Live channel preview check failed for @{clean_ch}: {e}")
    return False


async def is_card_affiliate_eligible_dz(min_hours: float = 168.0) -> Tuple[bool, str]:
    """Checks whether the Algerian channel is eligible for the next day-to-day card affiliate post (strictly once every 24h)."""
    # 1. Check local state file
    if STATE_FILE_DZ.exists():
        try:
            with open(STATE_FILE_DZ, "r", encoding="utf-8") as f:
                state = json.load(f)
            last_time = state.get("last_card_affiliate_time_dz", 0.0)
            elapsed = (time.time() - last_time) / 3600.0
            if elapsed < min_hours:
                return False, f"Anti-duplicate lock: {elapsed:.1f}h since last card post (< {min_hours}h required). Skipping."
        except Exception as e:
            logger.warning(f"State read warning (DZ): {e}")

    # 2. Live channel verification (safety net against duplicate posts)
    chat_id = settings.TARGET_CHANNEL_ID or "@DzAliexpress0"
    if await has_recent_card_post_in_channel(chat_id, max_check=15):
        return False, "Anti-duplicate lock: Recent partner ad detected in live channel feed. Skipping."

    return True, f"Eligible: >= {min_hours}h since last card post"


def record_card_affiliate_published_dz(variant_idx: int):
    """Records the published timestamp and updates the variant rotation for Algeria."""
    try:
        STATE_FILE_DZ.parent.mkdir(parents=True, exist_ok=True)
        state = {}
        if STATE_FILE_DZ.exists():
            with open(STATE_FILE_DZ, "r", encoding="utf-8") as f:
                state = json.load(f)
        state["last_card_affiliate_time_dz"] = time.time()
        state["card_affiliate_variant_idx_dz"] = (variant_idx + 1) % len(DZ_VARIANTS)
        with open(STATE_FILE_DZ, "w", encoding="utf-8") as f:
            json.dump(state, f, indent=2, ensure_ascii=False)
    except Exception as e:
        logger.error(f"Failed to record card affiliate state (DZ): {e}")


async def is_card_affiliate_eligible_fr(min_hours: float = 168.0) -> Tuple[bool, str]:
    """Checks whether the French channel is eligible for the next day-to-day card affiliate post (strictly once every 24h)."""
    # 1. Check local state file
    if STATE_FILE_FR.exists():
        try:
            with open(STATE_FILE_FR, "r", encoding="utf-8") as f:
                state = json.load(f)
            last_time = state.get("last_card_affiliate_time_fr", 0.0)
            elapsed = (time.time() - last_time) / 3600.0
            if elapsed < min_hours:
                return False, f"Anti-duplicate lock: {elapsed:.1f}h since last card post (< {min_hours}h required). Skipping."
        except Exception as e:
            logger.warning(f"State read warning (FR): {e}")

    # 2. Live channel verification (safety net against duplicate posts)
    chat_id = TARGET_FRANCE_CHANNEL
    if await has_recent_card_post_in_channel(chat_id, max_check=15):
        return False, "Anti-duplicate lock: Recent partner ad detected in live channel feed. Skipping."

    return True, f"Eligible: >= {min_hours}h since last card post"


def record_card_affiliate_published_fr(variant_idx: int):
    """Records the published timestamp and updates the variant rotation for France."""
    try:
        STATE_FILE_FR.parent.mkdir(parents=True, exist_ok=True)
        state = {}
        if STATE_FILE_FR.exists():
            with open(STATE_FILE_FR, "r", encoding="utf-8") as f:
                state = json.load(f)
        state["last_card_affiliate_time_fr"] = time.time()
        state["card_affiliate_variant_idx_fr"] = (variant_idx + 1) % len(FR_VARIANTS)
        with open(STATE_FILE_FR, "w", encoding="utf-8") as f:
            json.dump(state, f, indent=2, ensure_ascii=False)
    except Exception as e:
        logger.error(f"Failed to record card affiliate state (FR): {e}")


# ==============================================================================
# PUBLISHING LOGIC
# ==============================================================================

async def publish_card_affiliate_post(
    chat_id: str,
    caption: str,
    image_path: Optional[str] = None,
    cta_text: Optional[str] = None,
    cta_url: Optional[str] = None,
) -> Tuple[bool, Optional[str], Optional[int]]:
    """Publishes a photo or text post with HTML caption and inline CTA button to Telegram."""
    enforce_ipv4()
    bot_token = (
        getattr(settings, "TELEGRAM_BOT_TOKEN", None)
        or getattr(settings, "ADMIN_BOT_TOKEN", None)
        or os.getenv("TELEGRAM_BOT_TOKEN", "")
    )
    if not bot_token:
        return False, "Missing TELEGRAM_BOT_TOKEN", None

    api_url = f"https://api.telegram.org/bot{bot_token}"
    reply_markup = (
        json.dumps({"inline_keyboard": [[{"text": cta_text, "url": cta_url}]]})
        if cta_text and cta_url
        else None
    )

    async with httpx.AsyncClient(timeout=25.0) as client:
        # If an image exists, publish via sendPhoto
        if image_path and os.path.exists(image_path):
            try:
                with open(image_path, "rb") as photo_file:
                    files = {"photo": photo_file}
                    data = {
                        "chat_id": chat_id,
                        "caption": caption,
                        "parse_mode": "HTML"
                    }
                    if reply_markup:
                        data["reply_markup"] = reply_markup
                    resp = await client.post(f"{api_url}/sendPhoto", data=data, files=files)
                if resp.status_code == 200 and resp.json().get("ok"):
                    msg_id = resp.json().get("result", {}).get("message_id")
                    return True, None, msg_id
                else:
                    logger.warning(f"sendPhoto failed ({resp.status_code}): {resp.text}. Falling back to sendMessage.")
            except Exception as e:
                logger.warning(f"sendPhoto error: {e}. Falling back to sendMessage.")

        # Fallback to sendMessage (disable raw URL web preview for a clean card look)
        try:
            data = {
                "chat_id": chat_id,
                "text": caption,
                "parse_mode": "HTML",
                "disable_web_page_preview": True,
            }
            if reply_markup:
                data["reply_markup"] = reply_markup
            resp = await client.post(f"{api_url}/sendMessage", data=data)
            if resp.status_code == 200 and resp.json().get("ok"):
                msg_id = resp.json().get("result", {}).get("message_id")
                return True, None, msg_id
            return False, resp.text, None
        except Exception as e:
            return False, str(e), None


async def post_card_affiliate_algeria(force: bool = False, variant_idx: Optional[int] = None) -> Tuple[bool, str]:
    """Posts a card affiliate marketing post to the Algerian channel (@DzAliexpress0)."""
    if not force:
        eligible, reason = await is_card_affiliate_eligible_dz(min_hours=24.0)
        if not eligible:
            return False, f"Skipped (DZ): {reason}"

    # Determine variant
    state = {}
    if STATE_FILE_DZ.exists():
        try:
            with open(STATE_FILE_DZ, "r", encoding="utf-8") as f:
                state = json.load(f)
        except Exception:
            pass

    if variant_idx is None:
        variant_idx = state.get("card_affiliate_variant_idx_dz", 0) % len(DZ_VARIANTS)

    variant = DZ_VARIANTS[variant_idx]
    chat_id = settings.TARGET_CHANNEL_ID or "@DzAliexpress0"

    success, err, msg_id = await publish_card_affiliate_post(
        chat_id=chat_id,
        caption=variant["caption"],
        image_path=variant.get("image_path"),
        cta_text=variant.get("cta_text"),
        cta_url=variant.get("cta_url"),
    )

    if success:
        record_card_affiliate_published_dz(variant_idx)
        try:
            await record_system_log(
                level="INFO",
                component="card_affiliates_dz",
                message=f"Published {variant['title']} to {chat_id} (msg #{msg_id})"
            )
        except Exception:
            pass
        return True, f"Published {variant['title']} to {chat_id} (msg #{msg_id})"
    return False, f"Failed to publish {variant['title']}: {err}"


async def post_card_affiliate_france(force: bool = False, variant_idx: Optional[int] = None) -> Tuple[bool, str]:
    """Posts a card affiliate marketing post to the French channel (@francedealsdz)."""
    if not force:
        eligible, reason = await is_card_affiliate_eligible_fr(min_hours=24.0)
        if not eligible:
            return False, f"Skipped (FR): {reason}"

    # Determine variant
    state = {}
    if STATE_FILE_FR.exists():
        try:
            with open(STATE_FILE_FR, "r", encoding="utf-8") as f:
                state = json.load(f)
        except Exception:
            pass

    if variant_idx is None:
        variant_idx = state.get("card_affiliate_variant_idx_fr", 0) % len(FR_VARIANTS)

    variant = FR_VARIANTS[variant_idx]
    chat_id = TARGET_FRANCE_CHANNEL

    success, err, msg_id = await publish_card_affiliate_post(
        chat_id=chat_id,
        caption=variant["caption"],
        image_path=variant.get("image_path"),
        cta_text=variant.get("cta_text"),
        cta_url=variant.get("cta_url"),
    )

    if success:
        record_card_affiliate_published_fr(variant_idx)
        try:
            await record_system_log(
                level="INFO",
                component="card_affiliates_fr",
                message=f"Published {variant['title']} to {chat_id} (msg #{msg_id})"
            )
        except Exception:
            pass
        return True, f"Published {variant['title']} to {chat_id} (msg #{msg_id})"
    return False, f"Failed to publish {variant['title']}: {err}"
