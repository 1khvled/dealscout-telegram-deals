"""Deterministic handler for unexpected / ad-hoc competitor posts ("out of nowhere").

Handles linkless or non-product AliExpress news, coins/country tips, payment/card
updates, and shipping/customs notices without leaking competitor branding or
misreading numbers as fake product prices.
"""

import re
from typing import Dict, Optional, Sequence

from app.aliexpress.parser import (
    extract_prices,
    is_competitor_branded_code,
    is_spam_or_non_deal,
)

FOOTER = (
    "🤖 بوت تخفيض النقاط: https://t.me/Alilo07BOT\n\n"
    "📢 قناة الصفقات الرسمية: @DzAliexpress0\n"
    "https://t.me/DzAliexpress0"
)

# Personal, giveaway, or channel-housekeeping chatter that we must never repost
IGNORE_CH_NOISE = (
    "مسابقة", "قرعة", "سحب", "مبروك للفائز", "مبروك للفائزين",
    "تواصل معي", "ابلوكيه", "نصاب", "شكون يبيع", "ادعمونا",
    "تفاعلوا", "وصلونا", "شكراً على", "شكرا على", "متابعينا",
    "عيدكم", "رمضان", "جمعة مباركة",
)

# Merchant store showcase / unpriced defect-listing noise — NEVER adhoc news/tips
STORE_SHOWCASE_NOISE = (
    "رابط المتجر", "متجر موثوق", "مختص في بيع", "مختصة في بيع",
    "شاشات اصلية", "شاشات أصلية", "فيها نقاط", "العيوب لي فيها",
    "تعليقات ايجابية", "تعليقات إيجابية", "لمحة عن المتجر",
)

COMPETITOR_PROMO_KWS = (
    "قناتنا", "قناة التليغرام", "قناة التيليغرام", "للمزيد من العروض",
    "بوت تخفيض", "بوت العملات", "بوت مطور", "بوت الطلب", "بوت الشراء",
    "تتبع الطرود", "لمحة عن المتجر", "البوت",
    "coinsdiscountbot", "lodycouponsbot", "ecksdealsbot", "zedstoresve_bot", "bnd_hot_deals",
    "t.me/lodydeals", "t.me/aniscoupons", "t.me/zedstoreonline",
    "t.me/ecksdeal", "t.me/bnddeals", "t.me/couponsglobal",
    "tiktok.com", "facebook.com/share", "instagram.com/reel",
)

ALI_RELEVANCE_KWS = (
    "aliexpress", "علي إكسبريس", "علي اكسبريس", "علي اكسبرس",
    "عملات", "العملات", "coins", "خصم النقاط", "تخفيض النقاط", "نقاط العملات", "نقاط علي",
    "كوبون", "كوبونات", "كود", "قسيمة",
    "تخفيض", "تخفيضات", "السلة", "شحن", "جمارك", "توصيل",
    "choice", "bundle", "باندل", "superdeals",
)

COINS_TIP_KWS = (
    "عملات", "العملات", "coins", "تخفيض العملات", "خصم العملات",
    "خصم النقاط", "تخفيض النقاط", "نقاط العملات", "نقاط علي",
    "كندا", "أستراليا", "استراليا", "بلد الحساب", "تغيير البلد",
)
SHIPPING_KWS = ("شحن", "جمارك", "توصيل", "طرد", "طرود", "بريد", "الجزائرية", "ecotrack", "yalidine")


def _clean_adhoc_lines(raw_text: str, link_mapping: Optional[Dict[str, str]] = None) -> list[str]:
    """Strip competitor channel/bot promos, social links, tatweel, and repeated filler lines."""
    mapping = link_mapping or {}
    lines: list[str] = []
    seen_non_empty: set[str] = set()
    for raw_line in (raw_text or "").splitlines():
        line = re.sub(r'(?<!ل)\u0640+', '', raw_line).strip()
        if not line:
            lines.append("")
            continue
        low = line.lower()
        if any(b in low for b in COMPETITOR_PROMO_KWS):
            continue
        if re.search(r'(?:https?://)?t\.me/(?!DzAliexpress0|Alilo07BOT)[A-Za-z0-9_]+', line, re.I):
            # If the previous kept line ended with ':' introducing this dropped bot/channel link, drop it too.
            while lines and not lines[-1]:
                lines.pop()
            if lines and lines[-1].rstrip().endswith(":"):
                lines.pop()
            continue
        line = re.sub(
            r'@(?:lodydeals|aniscoupons|zedstoreonline|ecksdeal|bnddeals|couponsglobal)\b',
            '@DzAliexpress0',
            line,
            flags=re.IGNORECASE,
        )
        for orig_u, new_u in mapping.items():
            if orig_u in line:
                line = line.replace(orig_u, new_u)
        norm_dedup = re.sub(r'\s+', ' ', line).strip()
        # Deduplicate repeated link-label / filler lines while keeping short numeric/emoji formatting distinct
        if len(norm_dedup) >= 8 and norm_dedup in seen_non_empty and not re.search(r'https?://', norm_dedup):
            continue
        seen_non_empty.add(norm_dedup)
        lines.append(line)
    return lines


def classify_adhoc_post(raw_text: str) -> Optional[str]:
    """Return 'coins_tip', 'shipping_notice', 'promo_news', or None."""
    if not raw_text:
        return None
    is_spam, _ = is_spam_or_non_deal(raw_text)
    if is_spam:
        return None

    norm_full = re.sub(r'(?<!ل)\u0640+', '', raw_text).strip()
    lower_full = norm_full.lower()

    # Reject truncated Telegram reply-preview snippets or explicit merchant store showcases
    if norm_full.rstrip().endswith("\u2026") or norm_full.rstrip().endswith("..."):
        return None
    if any(k in lower_full for k in STORE_SHOWCASE_NOISE):
        return None
    if re.search(r'aliexpress\.com/store/|businesstype=storedetail|vm\.tiktok\.com|instagram\.com/reel', lower_full):
        return None

    # Strip competitor footers/bot promos AND URLs before length/relevance/kind checks
    # so competitor footers like "تتبع الطرود" never trigger classification.
    cleaned_body = "\n".join(_clean_adhoc_lines(norm_full))
    non_url = re.sub(r'https?://\S+|s\.click\.\S+|a\.aliexpress\.com/\S+|t\.me/\S+', '', cleaned_body, flags=re.IGNORECASE).strip()
    if len(non_url) < 40:
        return None
    lower = non_url.lower()

    if any(k in lower for k in IGNORE_CH_NOISE):
        return None
    # Never hijack priced product deals
    if re.search(r'(?:تخفيض|عرض)\s+لـ', non_url) or any(w in lower for w in ("السعر", "prix", "price")):
        return None
    usd_price, _ = extract_prices(norm_full)
    if usd_price is not None:
        return None

    if not any(k in lower for k in ALI_RELEVANCE_KWS):
        return None

    words = [w for w in re.split(r'\s+', non_url) if len(w) >= 2]
    if len(words) < 8:
        return None

    if any(k in lower for k in SHIPPING_KWS):
        return "shipping_notice"
    if any(k in lower for k in COINS_TIP_KWS):
        return "coins_tip"
    return "promo_news"


def format_adhoc_post(
    raw_text: str,
    kind: str,
    link_mapping: Optional[Dict[str, str]] = None,
    fallback_url: Optional[str] = None,
) -> str:
    """Clean competitor mentions/links, wrap promo codes, and format cleanly."""
    mapping = link_mapping or {}
    lines = _clean_adhoc_lines(raw_text, link_mapping=mapping)

    body = "\n".join(lines).strip()
    body = re.sub(r'\n{3,}', '\n\n', body)

    # Wrap non-competitor promo codes in <code> tags
    for code in set(re.findall(r'\b([A-Z]{2,6}[0-9]{2,6}[A-Z0-9]*)\b', body)):
        if not is_competitor_branded_code(code):
            body = re.sub(rf'(?<!<code>)\b{code}\b(?!</code>)', f'<code>{code}</code>', body)

    # Bold the first meaningful text line as a clean header (merging leading emoji-only line if needed)
    split_lines = [l for l in body.splitlines()]
    if split_lines:
        if len(split_lines) >= 2 and not re.search(r'[A-Za-z0-9\u0600-\u06FF]', split_lines[0]):
            split_lines = [f"{split_lines[0]} {split_lines[1]}"] + split_lines[2:]
        first = re.sub(r'^[📢💡📦🔥🚨⚡✔️✅\s]+', '', split_lines[0]).strip()
        icon = {"coins_tip": "💡", "shipping_notice": "📦"}.get(kind, "📢")
        split_lines[0] = f"{icon} <b>{first}</b>"
        body = "\n".join(split_lines)

    if fallback_url and fallback_url not in body and not any(v in body for v in mapping.values()):
        body += f"\n\n🔗 <b>رابط مباشر ⤵️</b>\n{fallback_url}"

    return f"{body}\n\n{FOOTER}".strip()


__all__ = ["classify_adhoc_post", "format_adhoc_post"]
