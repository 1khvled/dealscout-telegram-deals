"""Tests for the ad-hoc / surprise post classifier, formatter, and dedup."""

from app.ai.adhoc_posts import classify_adhoc_post, format_adhoc_post
from app.publisher import state_tracker


def test_classify_and_format_adhoc_tips_and_news():
    coins_tip = (
        "💡 حيلة مهمة لزيادة خصم العملات في AliExpress!\n"
        "بدّل بلد الحساب إلى كندا أو أستراليا قبل الدخول إلى رابط العملات.\n"
        "ستلاحظ ارتفاع نسبة الخصم مباشرة على أغلب المنتجات.\n"
        "🔸 قناتنا: https://t.me/aniscoupons\n"
        "🔸 البوت: https://t.me/CoinsDiscountBot"
    )
    assert classify_adhoc_post(coins_tip) == "coins_tip"
    out = format_adhoc_post(coins_tip, "coins_tip", fallback_url="https://s.click.aliexpress.com/e/_cOUR")
    assert "💡 <b>" in out
    assert "aniscoupons" not in out.lower()
    assert "coinsdiscountbot" not in out.lower()
    assert "https://s.click.aliexpress.com/e/_cOUR" in out
    assert "@DzAliexpress0" in out
    assert "Alilo07BOT" in out

    # Priced product deals must NEVER be classified as adhoc
    product = (
        "تخفيض ممتاز لـ Baseus 20W Charger\n"
        "السعر : 4.89$ 🔥\n"
        "رابط https://s.click.aliexpress.com/e/_c123"
    )
    assert classify_adhoc_post(product) is None

    # Channel chatter / giveaways must be ignored
    chatter = "مسابقة كبرى للمتابعين بمناسبة وصولنا 50 ألف مشترك مبروك للفائزين!"
    assert classify_adhoc_post(chatter) is None


def test_adhoc_dedup_prevents_cross_channel_reposts(tmp_path, monkeypatch):
    monkeypatch.setattr(state_tracker, "STATE_FILE_PATH", str(tmp_path / "state.json"))
    title = "حيلة مهمة لزيادة خصم العملات في AliExpress"
    assert state_tracker.is_recent_adhoc_duplicate(title)[0] is False
    state_tracker.record_adhoc_published(title)
    is_dup, reason = state_tracker.is_recent_adhoc_duplicate(title)
    assert is_dup is True
    assert "Duplicate adhoc" in reason


def test_zedstoreonline_40754_short_link_tease_is_rejected_by_classify_adhoc_post():
    from app.ai.adhoc_posts import classify_adhoc_post

    text = "الححححححححق قم بالحجز من هنا\nhttps://s.click.aliexpress.com/e/_c37eVVtf"
    assert classify_adhoc_post(text) is None


def test_zedstoreonline_41216_and_41217_store_slop_rejected():
    """Regressions (@DzAliexpress0/4560 & #4562): Samsung dead-pixel screen store ads,
    competitor tracking bot footers ('الطرود'), social reels, and truncated reply
    quotes ending in '…' must NEVER trigger classify_adhoc_post."""
    post_41216 = (
        "✔️\n"
        "متجـــر موثـــوق مختــــص في بيع شــاشات أصليــة فيها نقاط لهواتف samsung  بأسعــار ممتاازة .\n"
        "💥\n🛡\nتعليقات ايجابيــــة جدا من طــرف الجزائرييــن\n🛡\n⭐️\n"
        "تأكد مليح قبل الطلب في الشاشة لي تطلبها والعيوب لي فيها كلش موضح في الصور داخل العرض .\n"
        "🔗\nرابـــــط المتجــر\n:\nhttps://a.aliexpress.com/_EG5ykKe\n"
        "لمحة عن المتجر من هناا\n📱\nلمحة عن المتجر من هناا\n📱\nلمحة عن المتجر من هناا\n📱\n"
        "😊\nبوت مطور لشراء بأفضل سعر وتتبع الطرود  :\nt.me/ZedStoreSve_bot"
    )
    post_41217_truncated = (
        "✔️\n"
        "متجـــر موثـــوق مختــــص في بيع شــاشات أصليــة فيها نقاط لهواتف samsung  بأسعــار ممتاازة .\n"
        "🔗\nرابـــــط المتجــر …"
    )
    assert classify_adhoc_post(post_41216) is None
    assert classify_adhoc_post(post_41217_truncated) is None


def test_find_message_text_div_ignores_reply_preview_and_keeps_tg_emoji_inline():
    from bs4 import BeautifulSoup
    from app.aliexpress.parser import find_message_text_div, extract_telegram_html_text

    reply_only_html = (
        '<div class="tgme_widget_message">'
        '<a class="tgme_widget_message_reply">'
        '<div class="tgme_widget_message_text js-message_reply_text">متجر موثوق …</div>'
        '</a>'
        '</div>'
    )
    reply_block = BeautifulSoup(reply_only_html, "html.parser").find("div", class_="tgme_widget_message")
    assert find_message_text_div(reply_block) is None

    normal_html = (
        '<div class="tgme_widget_message">'
        '<div class="tgme_widget_message_text js-message_text">'
        '<tg-emoji emoji-id="1"><b>✔️</b></tg-emoji> تخفيض العملات في AliExpress متاح الآن'
        '</div>'
        '</div>'
    )
    normal_block = BeautifulSoup(normal_html, "html.parser").find("div", class_="tgme_widget_message")
    div = find_message_text_div(normal_block)
    assert div is not None
    txt = extract_telegram_html_text(div)
    assert txt.startswith("✔️ تخفيض العملات")
    assert "\n" not in txt


def test_adhoc_formatter_strips_dangling_bot_line_and_long_body_dedup(tmp_path, monkeypatch):
    monkeypatch.setattr(state_tracker, "STATE_FILE_PATH", str(tmp_path / "state.json"))
    raw = (
        "📢 عودة العملات في AliExpress على كل المنتجات!\n"
        "يمكنكم تغيير بلد الحساب إلى أستراليا للحصول على أعلى نسبة خصم.\n"
        "يمكنكم تغيير بلد الحساب إلى أستراليا للحصول على أعلى نسبة خصم.\n"
        "😊 بوت مطور للشراء بأفضل سعر :\n"
        "https://t.me/SomeCompetitorBot"
    )
    out = format_adhoc_post(raw, "coins_tip")
    assert "بوت مطور" not in out
    assert "SomeCompetitorBot" not in out
    assert out.count("للحصول على أعلى نسبة خصم") == 1

    # Dedup must also block near-duplicate long paragraphs regardless of emoji prefixes
    long_line = "🔥 تنبيه بخصوص العملات والتخفيضات الجديدة على AliExpress لجميع الحسابات الجزائرية مع الشحن المباشر " * 2
    assert state_tracker.is_recent_adhoc_duplicate("✔️", body=long_line)[0] is False
    state_tracker.record_adhoc_published("✔️", body=long_line)
    is_dup, _ = state_tracker.is_recent_adhoc_duplicate("💡", body=long_line.replace("🔥", "📢"))
    assert is_dup is True
