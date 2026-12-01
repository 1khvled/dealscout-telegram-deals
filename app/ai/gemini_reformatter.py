"""Gemini AI Studio integration for slop filtering and clean Telegram post reformatting.

Uses the Gemini Interactions API (v1) with `gemini-3.5-flash-lite` (free tier)
and automatic fallback to `gemini-3.1-flash-lite` on transient rate/capacity errors.
Every LLM output is strictly schema-parsed and deterministically verified so URLs,
prices, coupon codes, and brand/model specs can never be altered or leaked.
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

import httpx

from app.ai.adhoc_posts import FOOTER
from app.aliexpress.parser import is_competitor_branded_code
from app.aliexpress.urls import COMPETITOR_CHANNELS, check_competitor_contamination
from app.config.settings import settings
from app.utils.logger import logger

INTERACTIONS_URL = "https://generativelanguage.googleapis.com/v1/interactions"
DEFAULT_GEMINI_MODEL = "gemini-3.5-flash-lite"
FALLBACK_GEMINI_MODELS = ("gemini-3.1-flash-lite",)

_COMPETITOR_BLOCKLIST = tuple(
    sorted(
        {
            *(c.lower() for c in COMPETITOR_CHANNELS),
            "zedstoresve_bot",
            "coinsdiscountbot",
            "lodycouponsbot",
            "ecksdealsbot",
            "bnd_hot_deals",
            "tiktok.com",
            "facebook.com/share",
            "instagram.com/reel",
        }
    )
)


@dataclass
class GeminiAdhocResult:
    """Result of Gemini slop gate & reformatting for an ad-hoc post."""

    action: str  # "publish" | "reject" | "fallback"
    kind: Optional[str] = None
    formatted_text: Optional[str] = None
    reason: str = ""


@dataclass
class GeminiDealPolishResult:
    """Result of Gemini slop check & title/hook polish for a priced deal."""

    is_slop: bool = False
    clean_title: Optional[str] = None
    clean_hook: Optional[str] = None
    reason: str = ""


def _get_api_config() -> Tuple[Optional[str], str]:
    enabled = bool(getattr(settings, "GEMINI_REFORMAT_ENABLED", True))
    if not enabled:
        return None, DEFAULT_GEMINI_MODEL
    api_key = (
        getattr(settings, "GEMINI_API_KEY", None)
        or os.getenv("GEMINI_API_KEY")
        or ""
    ).strip() or None
    model = (
        getattr(settings, "GEMINI_MODEL", None)
        or os.getenv("GEMINI_MODEL")
        or DEFAULT_GEMINI_MODEL
    ).strip() or DEFAULT_GEMINI_MODEL
    return api_key, model


def _extract_interaction_text(payload: Dict[str, Any]) -> str:
    """Extract concatenated model text from Gemini Interactions API response."""
    chunks: List[str] = []
    for step in payload.get("steps") or []:
        if not isinstance(step, dict):
            continue
        if step.get("type") not in ("model_output", "output", None):
            continue
        for item in step.get("content") or []:
            if isinstance(item, dict) and item.get("text"):
                chunks.append(str(item["text"]))
    return "".join(chunks).strip()


def _parse_json_object(raw_output: str) -> Optional[Dict[str, Any]]:
    if not raw_output:
        return None
    cleaned = raw_output.strip()
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", cleaned, flags=re.IGNORECASE | re.DOTALL).strip()
    try:
        parsed = json.loads(cleaned)
        return parsed if isinstance(parsed, dict) else None
    except Exception:
        m = re.search(r"\{.*\}", cleaned, flags=re.DOTALL)
        if not m:
            return None
        try:
            parsed = json.loads(m.group(0))
            return parsed if isinstance(parsed, dict) else None
        except Exception:
            return None


async def call_gemini_json(
    prompt: str,
    timeout: float = 12.0,
) -> Optional[Dict[str, Any]]:
    """Call Gemini Interactions API expecting a JSON object response; returns None on unavailability."""
    api_key, primary_model = _get_api_config()
    if not api_key:
        return None

    models_to_try: List[str] = [primary_model]
    for fb in FALLBACK_GEMINI_MODELS:
        if fb not in models_to_try:
            models_to_try.append(fb)

    headers = {"x-goog-api-key": api_key, "Content-Type": "application/json"}
    async with httpx.AsyncClient(timeout=timeout) as client:
        for model in models_to_try:
            try:
                resp = await client.post(
                    INTERACTIONS_URL,
                    headers=headers,
                    json={
                        "model": model,
                        "input": prompt,
                        "store": False,
                    },
                )
                if resp.status_code == 200:
                    text = _extract_interaction_text(resp.json())
                    parsed = _parse_json_object(text)
                    if parsed is not None:
                        return parsed
                    logger.debug(f"Gemini ({model}) returned non-JSON output: {text[:160]}")
                    return None
                if resp.status_code in (429, 500, 502, 503, 504):
                    logger.debug(f"Gemini ({model}) transient HTTP {resp.status_code}, trying fallback")
                    continue
                logger.warning(f"Gemini ({model}) HTTP {resp.status_code}: {resp.text[:200]}")
                return None
            except Exception as exc:
                logger.debug(f"Gemini ({model}) request error: {exc}")
                continue
    return None


def _contains_forbidden_brand_or_url(text: str, allowed_urls: Tuple[str, ...] = ()) -> bool:
    is_contam, _ = check_competitor_contamination(text or "", "")
    if is_contam:
        return True
    low = (text or "").lower()
    if any(b in low for b in _COMPETITOR_BLOCKLIST):
        return True
    # Any external @mention other than our own channels
    for handle in re.findall(r"@([A-Za-z0-9_]{3,})", text or ""):
        if handle.lower() not in ("dzaliexpress0", "alilo07bot", "francedealsdz"):
            return True
    # Any URL not explicitly present in allowed_urls or our Telegram bot/channel
    for u in re.findall(r"https?://[^\s<>\"]+|t\.me/[^\s<>\"]+", text or "", re.IGNORECASE):
        u_clean = u.rstrip(".,;)")
        u_low = u_clean.lower()
        if any(a.lower() in u_low for a in allowed_urls if a):
            continue
        if "t.me/dzaliexpress0" in u_low or "t.me/alilo07bot" in u_low or "t.me/francedealsdz" in u_low:
            continue
        return True
    return False


async def reformat_adhoc_with_gemini(
    raw_text: str,
    detected_kind: str,
    link_mapping: Optional[Dict[str, str]] = None,
    fallback_url: Optional[str] = None,
) -> GeminiAdhocResult:
    """Gate out sloppy/merchant posts and rewrite valid ad-hoc tips/news via Gemini."""
    api_key, _ = _get_api_config()
    if not api_key:
        return GeminiAdhocResult(action="fallback", kind=detected_kind, reason="no_api_key")

    mapping = link_mapping or {}
    placeholder_to_url: Dict[str, str] = {}
    masked_text = raw_text or ""
    for idx, (orig_u, new_u) in enumerate(mapping.items()):
        token = f"{{{{LINK_{idx}}}}}"
        placeholder_to_url[token] = new_u
        masked_text = masked_text.replace(orig_u, token)

    prompt = (
        "You are the strict quality gatekeeper and editor for the Algerian Telegram channel @DzAliexpress0.\n"
        "Review this non-product candidate post and respond ONLY with a single JSON object (no markdown fences):\n"
        "{\n"
        '  "publish": true or false,\n'
        '  "kind": "coins_tip" | "shipping_notice" | "promo_news",\n'
        '  "headline": "concise natural Arabic 1-line headline without emojis or tatweel",\n'
        '  "body": "clean natural Arabic/Algerian Darija Telegram body preserving any {{LINK_N}} placeholders and real promo codes",\n'
        '  "reason": "short English reason"\n'
        "}\n\n"
        "REJECT (publish=false) immediately if the post is ANY of:\n"
        "- An ad/recommendation for a specific store or merchant (e.g. trusted shop, Samsung screens with pixels/defects, store review).\n"
        "- A truncated quote ending in '...' or '…', incomplete sentence, TikTok/Instagram/Facebook reel promotion, giveaway, or competitor chatter.\n"
        "- Something lacking clear, actionable value for AliExpress shoppers in Algeria.\n\n"
        "APPROVE (publish=true) ONLY if it is genuinely useful AliExpress platform-wide info (coins/country trick, customs/shipping/postal update, AliExpress promo/coupon schedule, or card payment guide).\n"
        "When rewriting:\n"
        "- Remove ALL competitor channel names, bot lines, dangling ':', tatweel elongation (ـــ), repeated filler lines, and standalone emoji lines.\n"
        "- Never invent prices, URLs, or promo codes. Keep exact {{LINK_N}} tokens intact.\n\n"
        f"Candidate text (pre-classified as {detected_kind}):\n{masked_text[:1800]}"
    )

    data = await call_gemini_json(prompt)
    if not data:
        return GeminiAdhocResult(action="fallback", kind=detected_kind, reason="gemini_unavailable")

    if data.get("publish") is False:
        return GeminiAdhocResult(
            action="reject",
            kind=detected_kind,
            reason=str(data.get("reason") or "gemini_rejected_slop")[:160],
        )

    headline = re.sub(r"[\u0640\s]+", " ", str(data.get("headline") or "")).strip()
    headline = re.sub(r"^[📢💡📦🔥🚨⚡✔️✅\s]+", "", headline).strip()
    body = str(data.get("body") or "").strip()

    for token, target_u in placeholder_to_url.items():
        if token in body:
            body = body.replace(token, target_u)
    # Remove any hallucinated/unmapped placeholders
    body = re.sub(r"\{\{LINK_\d+\}\}", "", body).strip()

    # Keep exact promo code formatting safe and strip accidental HTML injection tags
    headline = re.sub(r"<[^>]+>", "", headline)
    body = re.sub(r"<(?!/?(?:b|i|code)\b)[^>]+>", "", body)
    body = re.sub(r"\n{3,}", "\n\n", body).strip()

    for code in set(re.findall(r"\b([A-Z]{2,6}[0-9]{2,6}[A-Z0-9]*)\b", body)):
        if not is_competitor_branded_code(code):
            body = re.sub(rf"(?<!<code>)\b{code}\b(?!</code>)", f"<code>{code}</code>", body)

    allowed = tuple(mapping.values()) + ((fallback_url,) if fallback_url else ())
    combined_check = f"{headline}\n{body}"
    if (
        len(headline) < 5
        or len(body) < 20
        or len(combined_check) > 1400
        or not re.search(r"[\u0600-\u06FF]", combined_check)
        or _contains_forbidden_brand_or_url(combined_check, allowed_urls=allowed)
    ):
        return GeminiAdhocResult(action="fallback", kind=detected_kind, reason="gemini_output_failed_validation")

    kind = str(data.get("kind") or detected_kind)
    if kind not in ("coins_tip", "shipping_notice", "promo_news"):
        kind = detected_kind
    icon = {"coins_tip": "💡", "shipping_notice": "📦"}.get(kind, "📢")

    # Avoid repeating headline verbatim if Gemini echoed it as line 1 of body
    body_lines = body.splitlines()
    if body_lines and re.sub(r"[\W_]+", "", body_lines[0]) == re.sub(r"[\W_]+", "", headline):
        body = "\n".join(body_lines[1:]).strip()

    formatted = f"{icon} <b>{headline}</b>"
    if body:
        formatted += f"\n\n{body}"
    if fallback_url and fallback_url not in formatted and not any(v in formatted for v in mapping.values()):
        formatted += f"\n\n🔗 <b>رابط مباشر ⤵️</b>\n{fallback_url}"
    formatted = f"{formatted}\n\n{FOOTER}".strip()

    return GeminiAdhocResult(
        action="publish",
        kind=kind,
        formatted_text=formatted,
        reason=str(data.get("reason") or "ok")[:120],
    )


def _preserves_core_model_tokens(original_title: str, candidate_title: str) -> bool:
    """Verify Gemini didn't drop model codes/capacities (e.g. G300, 128GB, Pad 10) from title."""
    if not original_title or not candidate_title:
        return False
    orig_alnum = {
        t.lower()
        for t in re.findall(r"[A-Za-z0-9]{2,}", original_title)
        if any(c.isdigit() for c in t) and not re.fullmatch(r"202[0-9]", t)
    }
    cand_low = candidate_title.lower()
    for tok in orig_alnum:
        if tok not in cand_low:
            return False
    return True


def _is_safe_hook(hook: str) -> bool:
    if not hook or len(hook) < 6 or len(hook) > 110 or "\n" in hook:
        return False
    if re.search(r"[$€]|https?://|t\.me/|@", hook, re.IGNORECASE):
        return False
    # Never let Gemini invent coupon codes inside the hook
    if re.search(r"\b[A-Z]{2,}[0-9]{2,}[A-Z0-9]*\b", hook):
        return False
    if any(b in hook.lower() for b in _COMPETITOR_BLOCKLIST):
        return False
    return True


async def reformat_deal_with_gemini(
    raw_text: str,
    extracted_title: str,
    language: str = "ar",
    region: str = "algeria",
) -> GeminiDealPolishResult:
    """Clean noisy product titles, write a fresh slop-free hook, and flag obvious non-deal slop."""
    api_key, _ = _get_api_config()
    if not api_key:
        return GeminiDealPolishResult()

    if language == "fr":
        lang_desc = f"natural French for a European ({region}) AliExpress deals channel (@francedealsdz)"
        hook_rule = "Write a short, punchy 1-line French teaser (max 80 chars, 1 emoji max, NO prices, NO codes, NO links)."
    else:
        lang_desc = "authentic Algerian shopping Arabic/Darija for @DzAliexpress0"
        hook_rule = "Write a short, punchy 1-line Algerian Darija hook (max 80 chars, e.g. سعر ممتاز / لافار شابة, NO prices, NO codes, NO links)."

    prompt = (
        f"You are an editor writing {lang_desc}.\n"
        "Inspect this candidate deal post and extracted title. Respond ONLY with JSON (no markdown):\n"
        "{\n"
        '  "is_slop": false or true,\n'
        '  "clean_title": "clean concise product name keeping exact brand, model, RAM/storage/specs without AliExpress SEO spam",\n'
        '  "hook": "1-line teaser following rule",\n'
        '  "reason": "short English note"\n'
        "}\n\n"
        "Set is_slop=true ONLY if this is NOT a real product deal (e.g., dead-pixel store ad, truncated quote ending in '…', giveaway, pure chatter, or spam).\n"
        "Rules for clean_title:\n"
        "- Remove SEO fluff ('World Premiere', 'New Arrival', 'Free Shipping', tatweel, store names, 'CHollo!', 'OFERTA!').\n"
        "- NEVER drop or change brand names, model numbers, wattage, GB/TB, or screen sizes.\n"
        f"- {hook_rule}\n\n"
        f"Extracted title: {extracted_title}\n"
        f"Source post:\n{(raw_text or '')[:1000]}"
    )

    data = await call_gemini_json(prompt, timeout=10.0)
    if not data:
        return GeminiDealPolishResult()

    is_slop = bool(data.get("is_slop") is True)
    clean_title = re.sub(r"[\u0640\s]+", " ", str(data.get("clean_title") or "")).strip()
    clean_title = re.sub(r"<[^>]+>", "", clean_title).strip(" -|•")
    if not (4 <= len(clean_title) <= 115) or not _preserves_core_model_tokens(extracted_title, clean_title):
        clean_title = None

    clean_hook = re.sub(r"\s+", " ", str(data.get("hook") or "")).strip()
    clean_hook = re.sub(r"<[^>]+>", "", clean_hook)
    if not _is_safe_hook(clean_hook):
        clean_hook = None

    return GeminiDealPolishResult(
        is_slop=is_slop,
        clean_title=clean_title,
        clean_hook=clean_hook,
        reason=str(data.get("reason") or "")[:120],
    )


__all__ = [
    "GeminiAdhocResult",
    "GeminiDealPolishResult",
    "call_gemini_json",
    "reformat_adhoc_with_gemini",
    "reformat_deal_with_gemini",
]
