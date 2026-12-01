"""Offline deterministic unit tests for app/ai/gemini_reformatter.py."""

import pytest
from unittest.mock import AsyncMock, patch

from app.ai import gemini_reformatter
from app.config.settings import settings


@pytest.mark.asyncio
async def test_gemini_reformatter_graceful_fallback_without_api_key(monkeypatch):
    monkeypatch.setattr(settings, "GEMINI_API_KEY", None)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)

    res = await gemini_reformatter.reformat_adhoc_with_gemini("نص تجريبي عن العملات", "coins_tip")
    assert res.action == "fallback"
    assert res.reason == "no_api_key"

    deal_res = await gemini_reformatter.reformat_deal_with_gemini("t", "Kootion SSD 128GB")
    assert deal_res.is_slop is False
    assert deal_res.clean_title is None


@pytest.mark.asyncio
async def test_gemini_adhoc_rejects_slop_and_rewrites_valid_tip(monkeypatch):
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "test-key")
    monkeypatch.setattr(settings, "GEMINI_REFORMAT_ENABLED", True)

    with patch.object(
        gemini_reformatter,
        "call_gemini_json",
        new=AsyncMock(return_value={"publish": False, "reason": "Store promo with dead pixels"}),
    ):
        rejected = await gemini_reformatter.reformat_adhoc_with_gemini("متجر موثوق", "coins_tip")
        assert rejected.action == "reject"

    # Valid tip rewrite must preserve {{LINK_0}} mapping, wrap promo code, and reject leaked handles
    valid_payload = {
        "publish": True,
        "kind": "coins_tip",
        "headline": "طريقة رفع تخفيض العملات في AliExpress",
        "body": "غيّر بلد الحساب إلى أستراليا ثم افتح الرابط مباشرة: {{LINK_0}}\nاستخدم كود OTSBF03 إذا ظهر لك في السلة.",
        "reason": "Actionable coins tip",
    }
    with patch.object(gemini_reformatter, "call_gemini_json", new=AsyncMock(return_value=valid_payload)):
        out = await gemini_reformatter.reformat_adhoc_with_gemini(
            "raw post https://a.aliexpress.com/_old",
            "coins_tip",
            link_mapping={"https://a.aliexpress.com/_old": "https://s.click.aliexpress.com/e/_cOUR123"},
        )
        assert out.action == "publish"
        assert "💡 <b>طريقة رفع تخفيض العملات في AliExpress</b>" in out.formatted_text
        assert "https://s.click.aliexpress.com/e/_cOUR123" in out.formatted_text
        assert "<code>OTSBF03</code>" in out.formatted_text
        assert "{{LINK_0}}" not in out.formatted_text
        assert "@DzAliexpress0" in out.formatted_text

    # Competitor leak inside Gemini response must trigger deterministic fallback
    leaked_payload = {
        "publish": True,
        "kind": "coins_tip",
        "headline": "نصيحة عملات",
        "body": "تابعوا @lodydeals للمزيد من العروض والعملات في AliExpress!",
        "reason": "leak test",
    }
    with patch.object(gemini_reformatter, "call_gemini_json", new=AsyncMock(return_value=leaked_payload)):
        out2 = await gemini_reformatter.reformat_adhoc_with_gemini("raw", "coins_tip")
        assert out2.action == "fallback"
        assert out2.reason == "gemini_output_failed_validation"


@pytest.mark.asyncio
async def test_gemini_deal_polish_guards_models_and_prices(monkeypatch):
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "test-key")
    monkeypatch.setattr(settings, "GEMINI_REFORMAT_ENABLED", True)

    # Good rewrite preserves model & specs
    with patch.object(
        gemini_reformatter,
        "call_gemini_json",
        new=AsyncMock(
            return_value={
                "is_slop": False,
                "clean_title": "Kootion X15 SSD SATA3 128GB",
                "hook": "قرص تخزين سريع بسعر لافار 🔥",
                "reason": "clean",
            }
        ),
    ):
        res = await gemini_reformatter.reformat_deal_with_gemini(
            "تخفيض لـ [2026 New] Kootion X15 SSD SATA3 128GB",
            "Kootion X15 SSD SATA3 128GB",
            language="ar",
        )
        assert res.clean_title == "Kootion X15 SSD SATA3 128GB"
        assert res.clean_hook == "قرص تخزين سريع بسعر لافار 🔥"

    # Bad rewrite that drops '128GB' and sneaks a fake price into hook must be stripped by deterministic guard
    with patch.object(
        gemini_reformatter,
        "call_gemini_json",
        new=AsyncMock(
            return_value={
                "is_slop": False,
                "clean_title": "Kootion SSD",
                "hook": "فقط بـ 5$ اليوم!",
                "reason": "dropped model and hallucinated price",
            }
        ),
    ):
        bad = await gemini_reformatter.reformat_deal_with_gemini("raw", "Kootion X15 SSD 128GB")
        assert bad.clean_title is None
        assert bad.clean_hook is None
