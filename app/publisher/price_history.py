"""
Historical Price Intelligence Engine for DealScout DZ.

Compares incoming deal prices against historical sightings stored in
`storage/state/published_state.json` (`channel_published_deals` across all
monitored channels, including lodydeals, aniscoupons, zedstoreonline, ecksdeal,
bnddeals, etc.) plus `published_product_prices`.

Never exposes competitor channel names in public-facing badges.
"""
from dataclasses import dataclass
from datetime import datetime, timezone
import json
import re
import statistics
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from app.config.settings import settings

STATE_FILE_DZ = Path(settings.BASE_DIR) / "storage" / "state" / "published_state.json"

_AR_MONTHS = {
    1: "جانفي", 2: "فيفري", 3: "مارس", 4: "أفريل",
    5: "ماي", 6: "جوان", 7: "جويلية", 8: "أوت",
    9: "سبتمبر", 10: "أكتوبر", 11: "نوفمبر", 12: "ديسمبر",
}

_STOP_WORDS = {
    "the", "and", "for", "with", "new", "original", "global", "version", "edition",
    "official", "store", "free", "shipping", "price", "deal", "sale", "hot", "best",
    "cpu", "processor", "desktop", "gaming", "box", "tray", "only", "fast",
    "جديد", "معالج", "هاتف", "سماعة", "ساعة", "عرض", "تخفيض", "سعر", "نسخة",
    "عالمية", "أصلي", "اصلي", "الأصلي", "الاصلي", "من", "في", "على", "مع", "بسعر",
    "بتردد", "جيجاهرتز", "ثماني", "النواة", "وستة", "عشر", "الأكثر", "مبيعا",
}

# Variant tokens that MUST match if present on either side so we never mix models
_VARIANT_TOKENS = {
    "pro", "max", "plus", "ultra", "mini", "lite", "fe", "se", "ti", "super",
    "x3d", "xt", "gt", "gtx", "rtx", "g", "x", "f", "k", "kf", "ks", "u",
    "nfc", "5g", "4g", "oled", "amoled", "wifi", "lte",
}

_TOKEN_SYNONYMS = {
    "r7": "7",
    "r5": "5",
    "r9": "9",
    "r3": "3",
}


@dataclass
class PriceHistoryInsight:
    is_all_time_low: bool = False
    is_lower_than_median: bool = False
    previous_low: Optional[float] = None
    previous_low_ts: Optional[float] = None
    previous_low_date_ar: str = ""
    previous_low_date_fr: str = ""
    previous_median: Optional[float] = None
    seen_count: int = 0
    drop_usd: float = 0.0
    drop_pct: float = 0.0
    badge_ar: str = ""
    badge_fr: str = ""
    matched_by: str = ""


def _clean_tokens(text: str) -> List[str]:
    low = (text or "").lower()
    # Normalize Ryzen shorthand like "r7 5700x" -> "ryzen 7 5700x"
    low = re.sub(r"\br([3579])\b", r"\1", low)
    # Strip punctuation/symbols keeping Arabic, Latin, digits
    tokens = re.findall(r"[a-z0-9]+|[\u0600-\u06ff]+", low)
    out: List[str] = []
    for tok in tokens:
        if tok in _STOP_WORDS:
            continue
        if len(tok) == 1 and not tok.isdigit():
            continue
        out.append(_TOKEN_SYNONYMS.get(tok, tok))
    return out


def _extract_spec_tokens(title: str) -> frozenset:
    """Extracts storage, RAM, wattage, and kit capacity specs so 256GB never matches 1TB and 45W never matches 65W."""
    low = (title or "").lower()
    specs = set()
    # Storage / RAM capacities (GB / Go / TB / جيغا / جيجا / تيرا)
    for num, unit in re.findall(r"(\d+(?:\.\d+)?)\s*(gb|go|tb|to|جيغا|جيجا|تيرا)\b", low):
        norm_unit = "tb" if unit in ("tb", "to", "تيرا") else "gb"
        specs.add(f"{num}{norm_unit}")
    # RAM/Storage slash combos like 8/256, 4/128, 12/512
    for a, b in re.findall(r"\b(\d{1,2})\s*/\s*(\d{2,4})(?:gb|go)?\b", low):
        specs.add(f"{a}/{b}")
    # Kit multipliers like 2x8, 8gx2, 8gbx2
    for a, b in re.findall(r"\b(\d{1,2})\s*(?:gb|go|g)?\s*[x×]\s*(\d{1,2})\s*(?:gb|go|g)?\b", low):
        lo, hi = sorted([int(a), int(b)])
        specs.add(f"kit:{lo}x{hi}")
    # Wattage (e.g. 33w, 45w, 65w, 67w, 100w, 120w)
    for num in re.findall(r"\b(\d{2,4})\s*(?:w|واط)\b", low):
        specs.add(f"{num}w")
    return frozenset(specs)


def _model_signature(title: str) -> Tuple[frozenset, frozenset, frozenset, frozenset]:
    """
    Extracts:
      - core_tokens: meaningful alphanumeric/word tokens
      - model_codes: tokens containing digits (e.g. '5700x', '14', '7800x3d')
      - variants: strict suffix/tier words ('pro', 'plus', 'ultra', 'mini', '5g', ...)
      - specs: capacity/RAM/wattage specs ('256gb', '1tb', '8/256', '65w')
    """
    toks = _clean_tokens(title)
    tok_set = frozenset(toks)
    specs = _extract_spec_tokens(title)
    model_codes = frozenset(
        t for t in toks
        if any(ch.isdigit() for ch in t)
        and len(t) >= 2
        and not re.fullmatch(r"\d+(?:hz|w|v|m|cm|mm|g|gb|go|tb|mah|dpi|khz|mhz|mbs|mbps|db|ansi|ml)", t)
    )
    variants = frozenset(t for t in toks if t in _VARIANT_TOKENS)
    return tok_set, model_codes, variants, specs


def _titles_match_strict(target_title: str, cand_title: str) -> bool:
    """Strict model- and spec-level matching to avoid false cross-variant price comparisons."""
    t_all, t_models, t_vars, t_specs = _model_signature(target_title)
    c_all, c_models, c_vars, c_specs = _model_signature(cand_title)
    if not t_all or not c_all:
        return False

    # 1. Explicit tier/variant parity (pro/max/ultra/plus/mini/lite/ti/x3d/xt...)
    key_tiers = {"pro", "max", "plus", "ultra", "mini", "lite", "fe", "se", "ti", "super", "x3d", "xt", "gt"}
    if (t_vars & key_tiers) != (c_vars & key_tiers):
        return False

    # 2. Capacity / RAM / Wattage parity (so 256GB never compares to 1TB, 45W never compares to 65W)
    if t_specs and c_specs and t_specs != c_specs:
        return False
    if (bool(t_specs) != bool(c_specs)) and any(u in s for s in (t_specs | c_specs) for u in ("tb", "gb", "w", "/")):
        return False

    # 3. Exact model-code parity (5700x != 5700g != 5600x)
    if t_models or c_models:
        if not (t_models and c_models):
            return False
        t_alnum = {m for m in t_models if any(c.isalpha() for c in m)}
        c_alnum = {m for m in c_models if any(c.isalpha() for c in m)}
        if t_alnum or c_alnum:
            if t_alnum != c_alnum:
                return False
        else:
            if t_models != c_models:
                return False

    # 4. Brand/product word overlap (require strong overlap AND reject unrelated nouns like webcam vs hub)
    alpha_t = {t for t in t_all if any(c.isalpha() for c in t) and len(t) >= 2}
    alpha_c = {t for t in c_all if any(c.isalpha() for c in t) and len(t) >= 2}
    if not alpha_t or not alpha_c:
        return False
    inter = alpha_t & alpha_c
    if len(inter) < 2 and not (t_models and len(inter) >= 1):
        return False
    min_len = min(len(alpha_t), len(alpha_c))
    union_len = len(alpha_t | alpha_c)
    # Require >= 0.70 coverage of shorter title AND >= 0.45 overall Jaccard (unless exact alphanumeric model matches)
    has_strong_alnum = bool({m for m in t_models if any(c.isalpha() for c in m)})
    min_jaccard = 0.35 if has_strong_alnum else 0.55
    return (len(inter) / float(min_len)) >= 0.70 and (len(inter) / float(union_len)) >= min_jaccard


def _fmt_price(val: float) -> str:
    """Formats price cleanly without ugly .00 (e.g. 77.0 -> '77', 4.60 -> '4.6', 18.47 -> '18.47')."""
    s = f"{float(val):.2f}".rstrip("0").rstrip(".")
    return s


def _format_month_year(ts: Optional[float]) -> Tuple[str, str]:
    if not ts:
        return "", ""
    try:
        dt = datetime.fromtimestamp(float(ts), tz=timezone.utc)
        now_year = datetime.now(timezone.utc).year
        month_ar = _AR_MONTHS.get(dt.month, "")
        # Natural Darija: omit current year if same year, include year if past year
        ar = f"{month_ar} {dt.year}".strip() if dt.year != now_year else month_ar
        fr = f"{dt.month:02d}/{dt.year}"
        return ar, fr
    except Exception:
        return "", ""


def _load_state_records(state: Optional[dict] = None) -> Tuple[dict, dict]:
    if state is None:
        if not STATE_FILE_DZ.exists():
            return {}, {}
        try:
            with open(STATE_FILE_DZ, "r", encoding="utf-8") as f:
                state = json.load(f)
        except Exception:
            return {}, {}
    return (
        state.get("channel_published_deals", {}) or {},
        state.get("published_product_prices", {}) or {},
    )


def check_historical_price(
    product_id: Optional[str],
    title: str,
    current_price: Optional[float],
    min_age_seconds: float = 3600.0,
    min_drop_usd: float = 1.0,
    min_drop_pct: float = 2.0,
    state: Optional[dict] = None,
) -> PriceHistoryInsight:
    """
    Compares `current_price` against historical sightings of the same product
    (by exact `product_id` or strict variant-safe title matching).

    Example: Ryzen 7 5700X seen at $95.00 earlier, now $92.00
             -> drop_usd=$3.00 (3.2% >= 2.0%) -> is_all_time_low=True!
    """
    if not current_price or current_price <= 0:
        return PriceHistoryInsight()

    cpd, prod_prices = _load_state_records(state=state)
    now = time.time()
    p_str = str(product_id).strip() if product_id else ""

    matches: List[Tuple[float, Optional[float], str]] = []  # (price, ts, match_type)

    # 1. Scan channel_published_deals (4,400+ historical sightings across all channels)
    for entry in cpd.values():
        if not isinstance(entry, dict):
            continue
        hist_price = entry.get("price")
        if not isinstance(hist_price, (int, float)) or hist_price <= 0:
            continue
        hist_ts = entry.get("timestamp")
        if hist_ts and (now - float(hist_ts)) < min_age_seconds:
            continue

        # Outlier guard: ignore accessories/cases/coupons wrongly tagged with product name
        ratio = float(hist_price) / float(current_price)
        if ratio < 0.35 or ratio > 3.5:
            continue

        e_pid = str(entry.get("product_id") or "").strip()
        e_title = str(entry.get("title") or "").strip()
        if p_str and e_pid and e_pid == p_str:
            matches.append((float(hist_price), float(hist_ts) if hist_ts else None, "product_id"))
        elif title and e_title and _titles_match_strict(title, e_title):
            matches.append((float(hist_price), float(hist_ts) if hist_ts else None, "title"))

    # 2. Fallback to published_product_prices map if exact product_id wasn't in cpd
    if p_str and not any(m[2] == "product_id" for m in matches):
        pp = prod_prices.get(p_str)
        if isinstance(pp, (int, float)) and pp > 0:
            ratio = float(pp) / float(current_price)
            if 0.35 <= ratio <= 3.5:
                matches.append((float(pp), None, "product_price_map"))

    if not matches:
        return PriceHistoryInsight()

    # Prefer exact product_id matches if we have them, else title matches
    id_matches = [m for m in matches if m[2] in ("product_id", "product_price_map")]
    active_matches = id_matches if id_matches else matches

    prices = [m[0] for m in active_matches]
    min_entry = min(active_matches, key=lambda x: x[0])
    prev_low, prev_low_ts, match_type = min_entry
    prev_median = float(statistics.median(prices))

    drop_usd = round(prev_low - float(current_price), 2)
    drop_pct = round((drop_usd / prev_low) * 100.0, 1) if prev_low > 0 else 0.0
    date_ar, date_fr = _format_month_year(prev_low_ts)

    is_atl = drop_usd >= min_drop_usd and drop_pct >= min_drop_pct
    # For title-only matches, cap unrealistic >40% drops (usually a different kit/accessory)
    if match_type == "title" and drop_pct > 40.0:
        is_atl = False
    is_below_med = float(current_price) < prev_median - min_drop_usd

    badge_ar = ""
    badge_fr = ""
    if is_atl:
        p_str_fmt = _fmt_price(prev_low)
        when_ar = f" في {date_ar}" if date_ar else ""
        when_fr = f" ({date_fr})" if date_fr else ""
        badge_ar = f"📉 <b>أقل سعر لحد الآن</b> · كان بـ <b>{p_str_fmt}$</b>{when_ar}"
        badge_fr = f"📉 <b>Prix le plus bas</b> · était à <b>{p_str_fmt}$</b>{when_fr}"

    return PriceHistoryInsight(
        is_all_time_low=is_atl,
        is_lower_than_median=is_below_med,
        previous_low=round(prev_low, 2),
        previous_low_ts=prev_low_ts,
        previous_low_date_ar=date_ar,
        previous_low_date_fr=date_fr,
        previous_median=round(prev_median, 2),
        seen_count=len(active_matches),
        drop_usd=drop_usd,
        drop_pct=drop_pct,
        badge_ar=badge_ar,
        badge_fr=badge_fr,
        matched_by=match_type,
    )
