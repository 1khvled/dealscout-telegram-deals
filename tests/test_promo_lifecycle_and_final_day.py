"""Tests for final-day urgency hook injection and promo-end post modification lifecycle."""

from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, PropertyMock, patch

import pytest

from app.ai.generator import FINAL_DAY_BANNER_AR, caption_generator, format_competitor_to_lody_1to1
from app.ai.generator_fr import france_caption_generator
from app.aliexpress.promos import PromoEvent, PromoTracker
from app.publisher import promo_end_updater, state_tracker
from app.publisher.promo_end_updater import (
    build_final_day_tagged_caption,
    build_promo_ended_caption,
    process_ended_promo_lifecycle,
    strip_final_day_urgency_lines,
)


def _sample_promo(ended: bool = False) -> PromoEvent:
    if ended:
        return PromoEvent(
            name="11.11 Global Shopping Festival Novembre 2026",
            name_ar="تخفيضات الجمعة البيضاء Black Friday 🖤",
            name_fr="Black Friday & Cyber Monday AliExpress 🖤",
            start_date=datetime(2026, 11, 19, 8, 0, 0, tzinfo=timezone.utc),
            end_date=datetime(2026, 12, 4, 7, 59, 59, tzinfo=timezone.utc),
            banner_tag="Black Friday",
            is_major=True,
            coupon_tiers=[{"tier": "4/24$", "code": "OTSBF04"}],
            source="discovered",
        )
    return PromoEvent(
        name="11.11 Global Shopping Festival Novembre 2026",
        name_ar="تخفيضات الجمعة البيضاء Black Friday 🖤",
        name_fr="Black Friday & Cyber Monday AliExpress 🖤",
        start_date=datetime(2026, 11, 19, 8, 0, 0, tzinfo=timezone.utc),
        end_date=datetime(2026, 12, 4, 7, 59, 59, tzinfo=timezone.utc),
        banner_tag="Black Friday",
        is_major=True,
        coupon_tiers=[{"tier": "4/24$", "code": "OTSBF04"}],
        source="discovered",
    )


def test_promo_tracker_final_day_and_recently_ended():
    promo = _sample_promo()
    recurring_choice = PromoEvent(
        name="Choice Day Décembre 2026",
        name_ar="تخفيضات Choice Day",
        start_date=datetime(2026, 12, 1, 7, 0, 0, tzinfo=timezone.utc),
        end_date=datetime(2026, 12, 8, 6, 59, 59, tzinfo=timezone.utc),
        banner_tag="Choice",
        is_major=True,
        coupon_tiers=[],
        source="recurring",
    )
    tracker = PromoTracker()
    with patch.object(PromoTracker, "get_all_promos", return_value=[promo, recurring_choice]):
        now_final_day = datetime(2026, 12, 3, 18, 30, 0, tzinfo=timezone.utc)
        ending = tracker.get_ending_promo(now=now_final_day)
        assert ending is not None
        assert ending.name == promo.name
        assert tracker.is_promo_final_day(now=now_final_day) is not None
        assert tracker.get_recently_ended_promo(now=now_final_day) is None

        now_after_end = datetime(2026, 12, 4, 8, 5, 0, tzinfo=timezone.utc)
        assert tracker.get_ending_promo(now=now_after_end) is None
        ended = tracker.get_recently_ended_promo(now=now_after_end)
        assert ended is not None
        assert ended.name == promo.name


@pytest.mark.asyncio
async def test_final_day_banner_added_to_dz_and_fr_captions():
    promo = _sample_promo()
    with patch("app.aliexpress.promos.promo_tracker.is_promo_final_day", return_value=promo):
        cap_dz = format_competitor_to_lody_1to1(
            raw_text="اليـــوم الأخيـــر للتخفيضـــات 🚨🚨\nتخفيض لـ Kootion SSD 256GB\nالسعر: 22.3$\nكوبون 4/24$ : OTSBF04",
            affiliate_url="https://s.click.aliexpress.com/e/_cOUR1",
            coupon_code="OTSBF04",
            extracted_title="Kootion SSD 256GB",
            usd_price=22.3,
        )
        assert "اليـــوم الأخيـــر للتخفيضـــات 🚨🚨" in cap_dz

        cap_gen = await caption_generator.generate(
            title="ORETON M.2 SSD 256GB",
            usd_price=22.3,
            affiliate_url="https://s.click.aliexpress.com/e/_cOUR2",
            coupon_code="OTSBF04",
            raw_text="تخفيض لـ ORETON M.2 SSD 256GB",
        )
        assert FINAL_DAY_BANNER_AR in cap_gen

        cap_fr = await france_caption_generator.generate(
            title="Nubia Pad Pro Snapdragon",
            eur_price=249.0,
            usd_price=None,
            affiliate_url="https://s.click.aliexpress.com/e/_cOURFR",
            coupon_code="FRBF40",
            raw_text="اخر ساعات التخفيضات Nubia Pad Pro",
        )
        assert "Dernier jour des promos" in cap_fr

        # Cheap Coins-only deal ($12.50, no coupon, no final-day signal) must NOT get final-day spam banner
        cap_coins_only = format_competitor_to_lody_1to1(
            raw_text="تخفيض ممتاز لـ Baseus Bass EP10 NC\nالسعر : 12.5$\nرابط https://s.click.aliexpress.com/e/_cOLD\nخصم النقاط",
            affiliate_url="https://s.click.aliexpress.com/e/_cOUR3",
            coupon_code=None,
            extracted_title="Baseus Bass EP10 NC",
            usd_price=12.5,
        )
        assert "اليـــوم الأخيـــر للتخفيضـــات" not in cap_coins_only
        assert "اليوم الأخير للتخفيضات" not in cap_coins_only


def test_smart_final_day_window_and_early_hype_guard():
    promo = _sample_promo()  # ends 2026-12-04 07:59:59 UTC
    tracker = PromoTracker()
    with patch.object(PromoTracker, "get_all_promos", return_value=[promo]):
        # 28h before end -> NOT final day yet (window is strictly 24h)
        now_28h_left = datetime(2026, 12, 3, 3, 30, 0, tzinfo=timezone.utc)
        assert tracker.get_ending_promo(now=now_28h_left) is None

        # Early hype on Day 2 (48h+ remaining) must NOT falsely trigger final-day banner
        now_day2 = datetime(2026, 12, 2, 10, 0, 0, tzinfo=timezone.utc)
        assert tracker.is_promo_final_day(now=now_day2, raw_text="آخر يوم للتخفيضات") is None


def test_build_promo_ended_caption_replaces_final_day_tag():
    live_tagged = build_final_day_tagged_caption(
        "تخفيض ممتاز لـ Kootion SSD 256GB\nالسعر : 22.3$\nكوبون 4/24$ : OTSBF04\nhttps://s.click.aliexpress.com/e/_c1",
        is_french=False,
    )
    assert live_tagged is not None
    assert "اليـــوم الأخيـــر للتخفيضـــات" in live_tagged

    stripped = strip_final_day_urgency_lines(live_tagged)
    assert "اليـــوم الأخيـــر" not in stripped

    ended_ar = build_promo_ended_caption(live_tagged, title="Kootion SSD 256GB", price=22.3, is_french=False)
    assert "[انتهت فترة التخفيضات / انتهى العرض]" in ended_ar
    assert "اليـــوم الأخيـــر" not in ended_ar
    assert "Kootion SSD 256GB" in ended_ar
    assert len(ended_ar) <= 985

    ended_fr = build_promo_ended_caption(
        "⏳ Dernier jour des promos — Fin demain matin 🚨🚨\n✅ Nubia Pad Pro\n💰 Prix : 249.00€",
        title="Nubia Pad Pro",
        price=249.0,
        is_french=True,
    )
    assert "[Fin des soldes / Offre terminée]" in ended_fr
    assert "Dernier jour des promos" not in ended_fr
    assert "Nubia Pad Pro" in ended_fr


@pytest.mark.asyncio
async def test_process_ended_promo_lifecycle_modifies_dz_and_fr_old_posts(tmp_path, monkeypatch):
    dz_state_file = tmp_path / "published_state.json"
    fr_state_file = tmp_path / "france_published_state.json"
    monkeypatch.setattr(state_tracker, "STATE_FILE_PATH", str(dz_state_file))
    monkeypatch.setattr(promo_end_updater, "load_persistent_state", state_tracker.load_persistent_state)
    monkeypatch.setattr(promo_end_updater, "save_persistent_state", state_tracker.save_persistent_state)

    from app.publisher import promo_notifiers_fr
    monkeypatch.setattr(promo_notifiers_fr, "FRANCE_STATE_FILE_PATH", str(fr_state_file))

    ts_active = datetime(2026, 12, 3, 18, 0, 0, tzinfo=timezone.utc).timestamp()
    ts_old_other_month = datetime(2026, 11, 2, 12, 0, 0, tzinfo=timezone.utc).timestamp()

    state_tracker.save_persistent_state(
        {
            "sent_promo_notifiers": [],
            "channel_published_deals": {
                "aniscoupons:36400": {
                    "channel_msg_id": 4754,
                    "product_id": "1005008518280704",
                    "title": "CUSU CV3500 1TB",
                    "price": 177.6,
                    "timestamp": ts_active,
                    "status": "ACTIVE",
                },
                "lodydeals:46000": {
                    "channel_msg_id": 3100,
                    "product_id": "1005000000000001",
                    "title": "Very Old Deal",
                    "price": 10.0,
                    "timestamp": ts_old_other_month,
                    "status": "ACTIVE",
                },
            },
        }
    )
    promo_notifiers_fr.save_france_state(
        {
            "sent_promo_notifiers": [],
            "published_deals_history": {
                "1005012:france": {
                    "channel_msg_id": 634,
                    "title": "Nubia Pad Pro",
                    "price_eur": 249.0,
                    "timestamp": ts_active,
                    "region": "france",
                }
            },
        }
    )

    ended_promo = _sample_promo(ended=True)
    now_after = datetime(2026, 12, 4, 8, 5, 0, tzinfo=timezone.utc)

    with patch.object(promo_end_updater.promo_tracker, "get_recently_ended_promo", return_value=ended_promo), \
         patch.object(promo_end_updater, "send_promo_alert_to_channel", new=AsyncMock(return_value=(True, None, 4760))) as mock_dz_concl, \
         patch.object(promo_end_updater, "send_france_promo_alert", new=AsyncMock(return_value=(True, None, 636))) as mock_fr_concl, \
         patch.object(promo_end_updater, "unpin_france_expired_bulletins", new=AsyncMock(return_value=0)), \
         patch.object(promo_end_updater, "fetch_live_post_text_and_buttons", new=AsyncMock(return_value=("اليـــوم الأخيـــر للتخفيضـــات 🚨🚨\nتخفيض ممتاز لـ CUSU CV3500", None))), \
         patch.object(promo_end_updater, "_edit_telegram_post", new=AsyncMock(return_value="ok")) as mock_edit:

        res_dz = await process_ended_promo_lifecycle(
            channel_kind="algeria", now=now_after, bot_token="TOK", channel_id="@DzAliexpress0"
        )
        assert res_dz["concluded_posted"] is True
        assert res_dz["edited"] == 1
        assert res_dz["remaining"] == 0
        mock_dz_concl.assert_called_once()
        # Only #4754 (within lookback) edited, NOT #3100 from Nov 2
        edited_args = mock_edit.call_args_list[0][0]
        assert edited_args[3] == 4754
        assert "[انتهت فترة التخفيضات / انتهى العرض]" in edited_args[4]
        assert "اليـــوم الأخيـــر" not in edited_args[4]

        dz_after = state_tracker.load_persistent_state()
        assert dz_after["channel_published_deals"]["aniscoupons:36400"]["status"] == "PROMO_ENDED"
        assert dz_after["channel_published_deals"]["lodydeals:46000"]["status"] == "ACTIVE"

        # Second run is idempotent (no duplicate concluded post or edits)
        res_dz_2 = await process_ended_promo_lifecycle(
            channel_kind="algeria", now=now_after, bot_token="TOK", channel_id="@DzAliexpress0"
        )
        assert res_dz_2["concluded_posted"] is False
        assert res_dz_2["edited"] == 0

        res_fr = await process_ended_promo_lifecycle(
            channel_kind="france", now=now_after, bot_token="TOK", channel_id="@francedealsdz"
        )
        assert res_fr["concluded_posted"] is True
        assert res_fr["edited"] == 1
        mock_fr_concl.assert_called_once()
        fr_after = promo_notifiers_fr.load_france_state()
        assert fr_after["published_deals_history"]["1005012:france"]["status"] == "PROMO_ENDED"


def test_tajmi3at_4759_clickable_links_and_broken_brand_logo_recovery():
    from app.ai.generator import format_multi_deal_tajmi3at_1to1

    raw = (
        "اليـــوم الأخيـــر للتخفيضـــات 🚨🚨\n"
        "😍 تــجميعة لأفضــل عــــروض الهواتف\n"
        "✅ هـــــــواتف علامــة ❤️ ❤️ ❤️ 🔤\n"
        "✅ Realme P4 Power\n"
        "https://t.me/aniscoupons/36300\n"
        "289\n💲\n"
        "✅ هـــــــواتف علامــة 📱 📱 📱 📱\n"
        "✅ OnePlus ACE 6\n"
        "https://s.click.aliexpress.com/e/_cCOMP\n"
        "423\n💲\n"
        "قناتنا: t.me/aniscoupons"
    )
    cap = format_multi_deal_tajmi3at_1to1(
        raw,
        {
            "https://t.me/aniscoupons/36300": "https://t.me/DzAliexpress0/4593",
            "https://s.click.aliexpress.com/e/_cCOMP": "https://s.click.aliexpress.com/e/_cOUR6",
        },
    )
    assert "❤️ ❤️ ❤️ 🔤" not in cap
    assert "📱 📱 📱 📱" not in cap
    assert "هواتف Realme" in cap
    assert "هواتف OnePlus" in cap
    assert '<a href="https://t.me/DzAliexpress0/4593">Realme P4 Power</a> — <b>289$</b>' in cap
    assert '<a href="https://s.click.aliexpress.com/e/_cOUR6">OnePlus ACE 6</a> — <b>423$</b>' in cap
    assert "aniscoupons" not in cap.lower()
    assert "@DzAliexpress0" in cap


def test_unmapped_index_label_dropped_and_ended_preserves_html_and_long_text():
    from app.ai.generator import format_multi_deal_tajmi3at_1to1
    from app.publisher.promo_end_updater import _extract_safe_telegram_html
    from bs4 import BeautifulSoup

    # 1. Orphaned "من هناااا" lines without a mapped URL must be stripped cleanly
    index_raw = (
        "📣 فهرس العروض\n"
        "📍 تجميعة عروض الهواتف المدرعة من هناااا\n"
        "https://t.me/zedstoreonline/41402\n"
        "📍 تجميعة عروض هواتف HONOR من هنااااا\n"
        "https://t.me/zedstoreonline/41408\n"
    )
    out = format_multi_deal_tajmi3at_1to1(
        index_raw,
        {"https://t.me/zedstoreonline/41408": "https://t.me/DzAliexpress0/4788"},
    )
    assert "الهواتف المدرعة من هنا" not in out
    assert "https://t.me/DzAliexpress0/4788" in out

    # 2. _extract_safe_telegram_html + build_promo_ended_caption preserve clickable links & long text-only posts
    sample_html = (
        '<div class="tgme_widget_message_text">'
        '<b>اليـــوم الأخيـــر للتخفيضـــات 🚨🚨</b><br/><br/>'
        '📱 <b>هواتف HONOR</b><br/>'
        '✅ <a href="https://t.me/DzAliexpress0/4615">Honor X80 pro max</a> — <b>273$</b><br/>'
        + ("✅ Test Item " * 80)
        + '</div>'
    )
    t_div = BeautifulSoup(sample_html, "html.parser").find("div")
    safe_body = _extract_safe_telegram_html(t_div)
    assert '<a href="https://t.me/DzAliexpress0/4615">Honor X80 pro max</a>' in safe_body

    ended_full = build_promo_ended_caption(
        safe_body, title="Phone Roundup", price=None, is_french=False, max_len=3900, preserve_html=True
    )
    assert "[انتهت فترة التخفيضات / انتهى العرض]" in ended_full
    assert "اليـــوم الأخيـــر" not in ended_full
    assert '<a href="https://t.me/DzAliexpress0/4615">Honor X80 pro max</a>' in ended_full
    assert len(ended_full) > 1024  # text-only roundup not crushed to 980 chars!


def test_dec_7_gift_season_not_swallowed_by_brand_day_or_choice_placeholder(tmp_path, monkeypatch):
    """Regression (2026-12-07): Choice Day (Dec 1-8) and Brand Day (Dec 9-13) recurring
    placeholders must NOT swallow Dec 7-14 Gift Season or trigger false final-day on Dec 7."""
    from app.aliexpress import promos as promos_mod

    dyn_file = tmp_path / "dynamic_events.json"
    monkeypatch.setattr(promos_mod, "DYNAMIC_EVENTS_FILE", dyn_file)
    dec1_old = PromoEvent(
        name="Black Friday & Cyber Monday Décembre 2026",
        name_ar="Black Friday",
        start_date=datetime(2026, 12, 1, 8, 0, tzinfo=timezone.utc),
        end_date=datetime(2026, 12, 4, 7, 59, 59, tzinfo=timezone.utc),
        banner_tag="BF",
        is_major=True,
        coupon_tiers=[],
        source="discovered",
    )
    gift_season = PromoEvent(
        name="Gift Season Décembre 2026",
        name_ar="تخفيضات Gift Season 🎁",
        start_date=datetime(2026, 12, 7, 8, 0, tzinfo=timezone.utc),
        end_date=datetime(2026, 12, 14, 7, 59, 59, tzinfo=timezone.utc),
        banner_tag="Gift Season",
        is_major=True,
        coupon_tiers=[{"tier": "2/18$", "code": "OTUCS02"}],
        source="discovered",
    )
    promos_mod.save_dynamic_events([dec1_old, gift_season])

    tracker = PromoTracker()
    now_dec7 = datetime(2026, 12, 7, 17, 0, tzinfo=timezone.utc)
    active = tracker.get_active_promo(now=now_dec7)
    assert active is not None
    assert "Gift Season" in active.name
    assert active.end_date.day == 14
    assert tracker.get_ending_promo(now=now_dec7) is None
    assert tracker.is_promo_final_day(now=now_dec7) is None


@pytest.mark.asyncio
async def test_promo_notifiers_day1_guard_blocks_short_promo_end_alert():
    """Both DZ and FR ending alerts must stay silent in the first 24h of any >36h promo."""
    from unittest.mock import AsyncMock, PropertyMock, patch
    from app.aliexpress.promos import PromoTracker
    from app.publisher.promo_notifiers import check_and_auto_post_promo_notifiers
    from app.publisher.promo_notifiers_fr import check_and_auto_post_france_promo_notifiers

    now = datetime(2026, 12, 10, 22, 0, tzinfo=timezone.utc)
    two_day_sale = PromoEvent(
        name="Flash Mega 48h",
        name_ar="تخفيضات 48 ساعة",
        name_fr="Vente Flash 48h",
        start_date=datetime(2026, 12, 10, 8, 0, tzinfo=timezone.utc),
        end_date=datetime(2026, 12, 12, 7, 59, 59, tzinfo=timezone.utc),
        banner_tag="Flash",
        is_major=True,
        coupon_tiers=[{"tier": "3/25$", "code": "FLASH03"}],
        coupon_tiers_fr=[{"tier": "-3€ dès 25€", "code": "FRFL03"}],
        source="discovered",
    )

    with patch.object(PromoTracker, "calendar", new_callable=PropertyMock, return_value=[two_day_sale]), \
         patch("app.publisher.promo_notifiers.is_promo_notifier_already_sent", return_value=False), \
         patch("app.publisher.promo_notifiers.record_promo_notifier_sent"), \
         patch("app.publisher.promo_notifiers.send_promo_alert_to_channel", new=AsyncMock(return_value=(True, None, 1))) as mock_dz, \
         patch("app.publisher.promo_notifiers.ensure_active_promo_coupons_pinned", new=AsyncMock(return_value=None)), \
         patch("app.publisher.promo_notifiers_fr.is_france_notifier_already_sent", return_value=False), \
         patch("app.publisher.promo_notifiers_fr.record_france_notifier_sent"), \
         patch("app.publisher.promo_notifiers_fr.send_france_promo_alert", new=AsyncMock(return_value=(True, None, 2))) as mock_fr, \
         patch("app.publisher.promo_notifiers_fr.ensure_france_active_promo_coupons_pinned", new=AsyncMock(return_value=None)), \
         patch("app.publisher.promo_notifiers_fr.unpin_france_expired_bulletins", new=AsyncMock(return_value=[])):
        res_dz = await check_and_auto_post_promo_notifiers(now=now, bot_token="T", channel_id="@DZ")
        res_fr = await check_and_auto_post_france_promo_notifiers(now=now)

    assert not any(r.get("type") == "promo_ending_alert" for r in res_dz)
    assert not any(r.get("type") == "france_promo_ending_alert" for r in res_fr)
    mock_dz.assert_not_called()
    mock_fr.assert_not_called()


def test_promo_calendar_post_same_day_morning_says_today_not_tomorrow():
    """On the morning a promo expires (days_left == 0), calendar must say اليوم صباحاً not غداً صباحاً."""
    from unittest.mock import PropertyMock, patch
    from app.aliexpress.promos import PromoTracker
    from app.publisher.promo_calendar import build_promo_calendar_post

    gift_season = PromoEvent(
        name="Gift Season Décembre 2026",
        name_ar="تخفيضات Gift Season 🎁",
        start_date=datetime(2026, 12, 7, 8, 0, tzinfo=timezone.utc),
        end_date=datetime(2026, 12, 14, 7, 59, 59, tzinfo=timezone.utc),
        banner_tag="Gift Season",
        is_major=True,
        coupon_tiers=[],
        source="discovered",
    )

    # Dec 14 07:15 UTC = 08:15 DZ (44 mins before 08:59 DZ expiry)
    now_same_morning = datetime(2026, 12, 14, 7, 15, tzinfo=timezone.utc)
    with patch.object(PromoTracker, "calendar", new_callable=PropertyMock, return_value=[gift_season]):
        cap, _ = build_promo_calendar_post(now=now_same_morning)

    assert "تنتهي اليوم صباحاً" in cap
    assert "تنتهي غداً صباحاً" not in cap


def test_generator_and_regrouper_no_hardcoded_11_11_or_nov1():
    """Warmup parser, coupon claim template, and regrouper roundups must adapt dynamically to active promo."""
    from unittest.mock import patch
    from app.ai.generator import DealCaptionGenerator, format_coupon_claim_caption
    from app.publisher.regrouper import build_master_daily_roundup_text

    gift_season = PromoEvent(
        name="Gift Season Décembre 2026",
        name_ar="تخفيضات Gift Season 🎁",
        start_date=datetime(2026, 12, 7, 8, 0, tzinfo=timezone.utc),
        end_date=datetime(2026, 12, 14, 7, 59, 59, tzinfo=timezone.utc),
        banner_tag="Gift Season",
        is_major=True,
        coupon_tiers=[],
        source="discovered",
    )
    with patch("app.aliexpress.promos.promo_tracker.get_active_promo", return_value=gift_season):
        claim_cap = format_coupon_claim_caption("عودة الكوبونات", {"https://a": "https://s.click.aliexpress.com/e/_abc"})
        roundup_cap, _ = build_master_daily_roundup_text(
            [{"title": "Redmi Buds", "price": 15.0, "link": "https://s.click.aliexpress.com/e/_xyz"}],
            "@DzAliexpress0",
        )
        gen = DealCaptionGenerator()
        warmup_cap = gen._format_deterministic(
            title="Test Mouse",
            usd_price=12.0,
            eur_price=11.0,
            affiliate_url="https://s.click.aliexpress.com/e/_xyz",
            raw_text="أضف للسلة البيع يوم 15 جانفي",
        )

    assert "11.11" not in claim_cap
    assert "Gift Season" in claim_cap
    assert "11.11" not in roundup_cap
    assert "Gift Season" in roundup_cap
    assert "1 نوفمبر" not in warmup_cap
    assert "15 جانفي" in warmup_cap


def test_validate_deal_freshness_rejects_expired_dynamic_event_code(tmp_path, monkeypatch):
    """Expired codes from dynamic_events.json must be caught on stale reposts."""
    from app.aliexpress import promos as promos_mod
    from app.aliexpress.promos import PromoTracker

    dyn_file = tmp_path / "dynamic_events.json"
    monkeypatch.setattr(promos_mod, "DYNAMIC_EVENTS_FILE", dyn_file)

    ended_bf = PromoEvent(
        name="Black Friday Novembre 2026",
        name_ar="تخفيضات الجمعة البيضاء 🖤",
        start_date=datetime(2026, 11, 20, 8, 0, tzinfo=timezone.utc),
        end_date=datetime(2026, 12, 4, 7, 59, 59, tzinfo=timezone.utc),
        banner_tag="Black Friday",
        is_major=True,
        coupon_tiers=[{"tier": "10/69$", "code": "OTSBF10"}],
        source="discovered",
    )
    promos_mod.save_dynamic_events([ended_bf])

    tracker = PromoTracker()
    now_dec7 = datetime(2026, 12, 7, 17, 0, tzinfo=timezone.utc)
    old_msg = datetime(2026, 12, 6, 10, 0, tzinfo=timezone.utc)
    ok, reason = tracker.validate_deal_freshness(
        "خصم قوي بكوبون OTSBF10 متاح الآن",
        msg_datetime=old_msg,
        max_hours=72,
        now=now_dec7,
    )
    assert ok is False
    assert "OTSBF10" in (reason or "")

