import pytest
from app.aliexpress.parser import is_france_deal, detect_deal_type
from app.ai.generator import caption_generator
from app.ai.validator import caption_validator

def test_is_france_deal_detection():
    # 1. French shipping or France keywords
    assert is_france_deal("عرض حصري توصيل لفرنسا فقط") is True
    assert is_france_deal("Super promo livraison France") is True
    assert is_france_deal("كود فرنسا FR05 متوفر الآن") is True
    assert is_france_deal("عرض عادي", country_info="فرنسا 🇫🇷") is True
    assert is_france_deal("promo", url="https://aliexpress.com/item/123.html?shiptocountry=fr") is True

    # 2. Algerian deals must NOT be flagged as France
    assert is_france_deal("تخفيض كندا 🇨🇦 ماوس قيمنق هبال") is False
    assert is_france_deal("صيدة اليوم في الجزائر 🇩🇿 كيبورد ميكانيكي") is False
    assert is_france_deal("عرض كوريا 🇰🇷 سماعات أصلية") is False

def test_detect_deal_type_bundle_vs_coin():
    # Bundle deals
    assert detect_deal_type("عروض الحزم Choice Bundle 3 قطع بـ 5$") == "bundle"
    assert detect_deal_type("3 قطع بسعر باطل", url="https://aliexpress.com/item/123.html?sourceType=562") == "bundle"
    assert detect_deal_type("رابط الباندل متفوتوش") == "bundle"
    assert detect_deal_type("3items for 4.99$") == "bundle"

    # Smartphone / expensive items should use clean item page, NOT broken coin index
    assert detect_deal_type("هاتف realme P3 5G 8/256 بسعر خيالي مع عملات وكوبون") == "item"
    assert detect_deal_type("Redmi Note 13 Pro 5G تخفيض قوي بالعملات") == "item"

    # Genuine small coin deals
    assert detect_deal_type("ماوس قيمنق تخفيض قوي بالعملات (Coins)") == "coin"
    assert detect_deal_type("ماوس قيمنق", url="https://aliexpress.com/item/123.html?sourceType=620") == "coin"

    # Smartphones, tablets, CPUs must NEVER be bundle deals even with sourceType=620 or bundle keywords
    assert detect_deal_type("OPPO A6 Pro 8/256GB", url="https://aliexpress.com/item/100500123.html?sourceType=620") == "item"
    assert detect_deal_type("POCO M7 (6/128)", url="https://aliexpress.com/item/100500123.html?sourceType=620") == "item"
    assert detect_deal_type("AMD Ryzen 5 7600X USED R5 7600X", url="https://aliexpress.com/item/100500123.html?sourceType=620") == "item"
    assert detect_deal_type("معالج Intel Core i5 12400F", url="https://aliexpress.com/item/100500123.html?sourceType=562") == "item"

def test_extract_prices_hardened_competitor_formats():
    from app.aliexpress.parser import extract_prices

    cases = [
        ("💰 السعر : 1.9💲", 1.9),
        ("السعر : \u200e0.60$\u200e", 0.60),
        ("\u200e0.60$", 0.60),
        ("0.60$", 0.60),
        ("0.60💲", 0.60),
        ("$0.60", 0.60),
        ("15.8💲", 15.8),
        ("السعر بعد العملات : 0.60$", 0.60),
        ("السعر الأصلي: 5.50$\nالسعر بعد العملات: 0.60$", 0.60),
        ("كان بسعر 2.50$ والآن 0.60$", 0.60),
        ("القطعة بـ 0.60$", 0.60),
        ("الحبة بـ 0.60$", 0.60),
        ("غير بـ 0.60$", 0.60),
        ("طاح لـ 0.60$", 0.60),
        ("وصل لـ 0.60$", 0.60),
        ("https://s.click.aliexpress.com/e/_oFxxxx 0.60", 0.60),
        ("0.60", 0.60),
        ("السعر : 150 دج", 0.60),
        ("Prix : 289.0€", 314.13),
        ("تخفيض 1$ على 6 منتجات\nالقطعة بعد الكوبون : 4.19$\nكوبون 2/15$ : OTPRD02", 4.19),
        ("💵 االسعر : 11.7💲🔥\n🎟️ كوبون : OTPRD02", 11.7),
        ("سعر 3 قطع: 28.85$", 28.85),
        ("سعر الحبة : 3.5$", 3.5),
        ("السعر في خانة العملات: 0.60$", 0.60),
        ("السعر بالنقاط: 0.60$", 0.60),
        ("0.05$", 0.05),
        ("🔥 تخفيض قوي على ماوس الألعاب\nالسعر : 0.60$\nكود : SAVE1", 0.60),
        ("السعر مع النقاط والعملات: 0.60$", 0.60),
        ("السعر 0.60$ فقط والشحن مجاني", 0.60),
        ("سعر الحبة بعد التخفيض : 0.60$", 0.60),
        ("سعر القطعة بعد العملات : 0.60$", 0.60),
        ("الحبة بـ 0.60$ مع الكود", 0.60),
        ("طاح لـ 0.60$ بالنقاط", 0.60),
        ("وصل لـ 0.60$", 0.60),
        ("هبط لـ 0.60$", 0.60),
        ("السعر السابق : 15.00$\nالسعر الحالي : 0.60$", 0.60),
        ("السعر القديم : 12$\nالسعر الجديد : 0.60$", 0.60),
        ("السعر الأصلي : 10.5$\nالسعر في خانة العملات : 0.60$", 0.60),
        ("كانت بـ 25$ وصارت بـ 0.60$", 0.60),
        ("عوض 20$ الآن 0.60$", 0.60),
        ("بدل 18$ بسعر 0.60$", 0.60),
        ("https://s.click.aliexpress.com/e/_oENzM7m\n0.60$", 0.60),
        ("https://s.click.aliexpress.com/e/_oENzM7m\n1.9💲", 1.9),
        ("https://s.click.aliexpress.com/e/_oENzM7m\n0.60", 0.60),
        ("350 DA", 1.40),
        ("السعر : 120 د.ج", 0.48),
        ("سعر 4 قطع : 10.00$", 10.00),
        ("سعر قطعتين : 5.00$", 5.00),
        ("\u200e\u202a0.60$\u202c\u200f", 0.60),
        ("السعر\u200e:\u200e 0.60\u200e$", 0.60),
        ("٠.٦٠$", 0.60),
        ("٠٫٦٠$", 0.60),
    ]

    for raw, expected_usd in cases:
        usd, eur = extract_prices(raw)
        assert usd == expected_usd, f"Failed on raw={raw!r}: got {usd}, expected {expected_usd}"


def test_extract_prices_couponsglobal_and_bundle_format():
    from app.aliexpress.parser import extract_prices

    # 1. Baseus 30W from couponsglobal (must extract $4.19, NOT $1.00 from promo tier line)
    baseus_text = """تغيير البلد للجزائر 🇩🇿 عرض لشراء 4 قطع Bundle 
🔹القطعة بعد الكوبون  : 4.19$🔥
🔹تخفيض لـ  Baseus 30W Car Charger Dual Port USB Type-C Fast
🔹المنتج : https://s.click.aliexpress.com/e/_c3QnV1YZ
🔹الصفحة :  https://s.click.aliexpress.com/e/_c45i83Qn
تخفيض 1$ على 6 منتجات
كوبون 2/15$ : OTPRD02"""
    usd, eur = extract_prices(baseus_text)
    assert usd == 4.19
    assert usd != 1.00

    # 2. Lenovo XT62 from couponsglobal
    xt62_text = """تغيير البلد للجزائر 🇩🇿 عرض لشراء 3 قطع Bundle 
🔹القطعة بعد الكوبون  : 5.22$🔥
🔹تخفيض لـ  Lenovo XT62 Earphones Bluetooth
🔹المنتج : https://s.click.aliexpress.com/e/_c41NZlRr
🔹الصفحة :  https://s.click.aliexpress.com/e/_c45i83Qn
تخفيض 1$ على 6 منتجات
كوبون 2/15$ : OTPRD02"""
    usd_xt, _ = extract_prices(xt62_text)
    assert usd_xt == 5.22
    assert usd_xt != 1.00

    # 3. Samsung 45W from couponsglobal
    samsung_text = """تغيير البلد للجزائر 🇩🇿 عرض لشراء 3 قطع Bundle 
🔹القطعة بعد الكوبون  : 4.82$🔥
🔹تخفيض لـ  Samsung 45W PD Charger Super Fast Charging
تخفيض 1$ على 6 منتجات
كوبون 2/15$ : OTPRD02"""
    usd_sam, _ = extract_prices(samsung_text)
    assert usd_sam == 4.82
    assert usd_sam != 1.00

@pytest.mark.asyncio
async def test_clean_algerian_post_formatting():
    caption = await caption_generator.generate(
        title="Attack Shark X3 Pro 8K",
        usd_price=35.50,
        eur_price=32.20,
        affiliate_url="https://s.click.aliexpress.com/e/_Dk12345",
        coupon_code="SHARK3",
        seller_coupon="5$",
        has_points_discount=True,
        country_info="كندا",
        deal_type="coin"
    )

    # Must match Lody format
    assert "Attack Shark X3 Pro 8K" in caption
    assert "35.50$" in caption
    assert "<code>SHARK3</code>" in caption
    assert "<code>5$</code>" in caption
    assert "Alilo07BOT" in caption

    # Must NOT have old clutter
    assert "تنبيه : لي يراسلك ويقلك انا ادمن القناة" not in caption
    assert "بوت مطور لشراء بأفضل سعر وتتبع الطرود" not in caption

@pytest.mark.asyncio
async def test_bundle_deal_disclaimer_3_items():
    caption = await caption_generator.generate(
        title="Baseus 65W GaN Charger 3-pack bundle",
        usd_price=12.50,
        eur_price=11.50,
        affiliate_url="https://s.click.aliexpress.com/e/_bundle123",
        deal_type="bundle"
    )

    assert "Baseus 65W GaN Charger" in caption
    assert "12.50$" in caption
    assert "Alilo07BOT" in caption

def test_country_instruction_ukraine_and_australia():
    from app.aliexpress.parser import extract_country_instruction
    assert extract_country_instruction("أختر بلد الحساب أوكرانيا 🇺🇦") == "أوكرانيا 🇺🇦"
    assert extract_country_instruction("أضع البلد استراليا 🇦🇺") == "أستراليا 🇦🇺"

def test_france_coupon_and_country_extraction():
    from app.aliexpress.parser import extract_coupon, extract_country_instruction, extract_prices
    sample_text = """
    HONOR 600 EUROPEAN VERSION
    Code -45€ : FRPRD45
    Prix : 289.0€
    Lien : https://s.click.aliexpress.com/e/_oENzM7m
    """
    coupon = extract_coupon(sample_text)
    assert coupon == "FRPRD45"

    country = extract_country_instruction(sample_text)
    assert country == "فرنسا 🇫🇷"

    usd, eur = extract_prices(sample_text)
    assert eur == 289.0

@pytest.mark.asyncio
async def test_france_caption_generator_formatting():
    from app.ai.generator_fr import france_caption_generator
    caption = await france_caption_generator.generate(
        title="POCO F8 Pro 5G Snapdragon 8 Elite",
        eur_price=419.0,
        usd_price=455.43,
        affiliate_url="https://s.click.aliexpress.com/e/_oD34123",
        coupon_code="FRPRD60",
        deal_type="coin",
        has_points_discount=True
    )

    assert "<blockquote>" in caption
    assert "POCO F8 Pro 5G Snapdragon 8 Elite" in caption
    assert "419.00€" in caption
    assert "$455.43" in caption
    assert "🏷️ <b>Code promo :</b> <code>FRPRD60</code>" in caption
    assert "🤐" not in caption
    assert "________________________________" not in caption
    assert "📢 @francedealsdz" in caption
    assert "Alilo07BOT" in caption


@pytest.mark.asyncio
async def test_france_restock_and_price_drop_caption():
    from app.ai.generator_fr import france_caption_generator

    # 1. Restock caption
    cap_restock = await france_caption_generator.generate(
        title="POCO X6 Pro 5G",
        eur_price=219.0,
        usd_price=238.0,
        affiliate_url="https://s.click.aliexpress.com/e/_test123",
        is_restock=True,
        raw_text="De retour en stock ! Stock limité !"
    )
    assert "Alerte Restock" in cap_restock
    assert "De retour en stock" in cap_restock

    # 2. Price drop caption with retail comparison
    cap_price_drop = await france_caption_generator.generate(
        title="Anker Soundcore Space One",
        eur_price=64.0,
        usd_price=69.5,
        affiliate_url="https://s.click.aliexpress.com/e/_test456",
        seller_coupon="5$",
        raw_text="Baisse de prix importante ! Prix constaté ailleurs : 99€ en magasin"
    )
    assert "Baisse de Prix" in cap_price_drop
    assert "Nouveau prix réduit" in cap_price_drop
    assert "Prix constaté :" in cap_price_drop
    assert "<code>5€</code>" in cap_price_drop


def test_france_deduplication_cooldown_and_exceptions():
    import time
    from scripts.post_france_deals import is_recent_france_duplicate

    mock_state = {
        "published_deals_history": [
            {
                "product_id": "1005001111111",
                "title": "Xiaomi Pad 6 Global",
                "price_eur": 240.0,
                "timestamp": time.time() - 3600  # 1 hour ago
            }
        ]
    }

    # Same price within 24h -> duplicate
    is_dup, reason, is_drop = is_recent_france_duplicate(
        product_id="1005001111111",
        current_price_eur=240.0,
        title="Xiaomi Pad 6 Global",
        raw_text="Xiaomi Pad 6 promo",
        state=mock_state
    )
    assert is_dup is True
    assert "cooldown" in reason

    # Price dropped by 15€ (>4% and >3€) -> allowed through!
    is_dup2, reason2, is_drop2 = is_recent_france_duplicate(
        product_id="1005001111111",
        current_price_eur=225.0,
        title="Xiaomi Pad 6 Global",
        raw_text="Xiaomi Pad 6 promo",
        state=mock_state
    )
    assert is_dup2 is False
    assert is_drop2 is True
    assert "Price drop" in reason2

    # Restock deal -> allowed through!
    is_dup3, reason3, is_drop3 = is_recent_france_duplicate(
        product_id="1005001111111",
        current_price_eur=240.0,
        title="Xiaomi Pad 6 Global",
        raw_text="Alerte Restock ! De retour en stock !",
        state=mock_state
    )
    assert is_dup3 is False
    assert "Restock exception" in reason3


def test_france_tajmi3at_regrouper():
    from app.publisher.regrouper_fr import classify_deal_category, format_france_bulletin

    # Category classification
    assert classify_deal_category("POCO X6 Pro 5G 12/512GB") == "smartphones"
    assert classify_deal_category("GameSir G7 SE Manette Gaming Hall Effect") == "gaming"
    assert classify_deal_category("Anker Soundcore Space Q45 Casque Bluetooth") == "audio"
    assert classify_deal_category("Baseus GaN 65W Chargeur Rapide USB-C") == "tech"

    # Bulletin formatting
    items = [
        {"title": "POCO X6 Pro 5G", "price_eur": 219.0, "channel_msg_id": 101},
        {"title": "Redmi Note 13 Pro+", "price_eur": 289.0, "channel_msg_id": 102},
        {"title": "OnePlus 12R", "price_eur": 450.0, "channel_msg_id": 103}
    ]
    bulletin = format_france_bulletin("smartphones", items)
    assert "Sélection des Meilleurs Smartphones du Jour" in bulletin
    assert "t.me/francedealsdz/101" in bulletin
    assert "t.me/francedealsdz/102" in bulletin
    assert "t.me/francedealsdz/103" in bulletin
    assert "219.00€" in bulletin
    assert "@francedealsdz" in bulletin


@pytest.mark.asyncio
async def test_audio_vs_watch_and_no_corny_hooks():
    from app.ai.generator import caption_generator
    # Haylou S30 is an over-ear ANC headset - must NEVER be classified as watch
    caption = await caption_generator.generate(
        title="Haylou S30 ANC Wireless Bluetooth Headphone Over-Ear Headset 43dB",
        usd_price=24.50,
        affiliate_url="https://s.click.aliexpress.com/e/_testHaylou",
        deal_type="coin"
    )
    assert "ساعة" not in caption
    assert "سوار" not in caption
    assert "صيدة" not in caption


@pytest.mark.asyncio
async def test_bundle_country_rules():
    from app.ai.generator import caption_generator
    caption_ca = await caption_generator.generate(
        title="Baseus 65W GaN Charger 3-pack bundle",
        usd_price=12.50,
        affiliate_url="https://s.click.aliexpress.com/e/_bundle1",
        deal_type="bundle",
        country_info="Canada"
    )
    assert "Canada" in caption_ca or "كندا" in caption_ca


def test_couponsglobal_monitored_channel():
    from app.aliexpress.parser import is_allowed_category
    from scripts.post_recent_deals import CHANNELS
    assert "lodydeals" in CHANNELS and "ECKSDEAL" in CHANNELS
    # Allowed category check accepts monitored channels
    allowed, _ = is_allowed_category("Random Deal", "Some text", channel_username="lodydeals")
    assert allowed is True

def test_1to1_formatters_lody_and_esk():
    from app.ai.generator import format_lodydeals_caption_1to1, format_ecksdeal_caption_1to1
    from app.aliexpress.urls import check_competitor_contamination

    aff_url = "https://s.click.aliexpress.com/e/_OUR_MONETIZED_DEAL"

    sample_lody = """تخفيض لـ Magcubic HY300 Max 400ANSI
السعر : 76.74$ (68.73€)
🔥
رابط
s.click.aliexpress.com/e/_c4Ovuddh
مباشر
s.click.aliexpress.com/e/_c3xlJ0SP
كوبون 11$/65$:
OTD1111
متوسط سعره هنا 25000دج
🇩🇿
لا تنسى استخدام البوت للشراء بأقل الأسعار :
t.me/LodyCouponsBot"""

    cap_lody = format_lodydeals_caption_1to1(sample_lody, aff_url, "OTD1111")
    assert aff_url in cap_lody
    assert "t.me/Alilo07BOT" in cap_lody
    assert "<code>OTD1111</code>" in cap_lody
    is_contam_lody, reason_lody = check_competitor_contamination(cap_lody, aff_url)
    assert not is_contam_lody, f"Lody formatter contaminated: {reason_lody}"

    sample_esk = """❗️
لاتنسى تحويل دولة التطبيق الى كندا
🇨🇦
خفيض لـــ  : سماعات الاذن 7Hz x Crinacle Zero:2 IEM
السعــــر
💲 : 
$ 12.60
تحتاج الى العملات
🎟
كوبون 03/15$ :  
OTD1103
الرابـــــط 
🔗: 
https://s.click.aliexpress.com/e/_c4a7QVq3
رابط آخر : 
https://s.click.aliexpress.com/e/_c3GFYYd1
رابط آخر :
https://s.click.aliexpress.com/e/_c4a4xFZV
البوت لتخفيض الاسعار 
🤖 : 
https://t.me/ECKSdealsbot
قناة التيليغرام للمزيد من العروض :  
https://t.me/ECKSDEAL"""

    cap_esk = format_ecksdeal_caption_1to1(sample_esk, aff_url, "OTD1103")
    assert aff_url in cap_esk
    assert "https://t.me/Alilo07BOT" in cap_esk
    assert "https://t.me/DzAliexpress0" in cap_esk
    assert "<code>OTD1103</code>" in cap_esk
    assert "_c3GFYYd1" not in cap_esk
    assert "_c4a4xFZV" not in cap_esk
    is_contam_esk, reason_esk = check_competitor_contamination(cap_esk, aff_url)
    assert not is_contam_esk, f"ESK formatter contaminated: {reason_esk}"

def test_france_channel_never_accepts_arabic_deals():
    from scripts.post_france_deals import is_strictly_france_compatible_deal, FRANCE_SOURCE_CHANNELS

    # 1. Source channels list must ONLY contain verified French channels
    assert "megaphonna" not in FRANCE_SOURCE_CHANNELS
    assert "lodydeals" not in FRANCE_SOURCE_CHANNELS
    assert "aniscoupons" not in FRANCE_SOURCE_CHANNELS
    assert "CouponsGlobal" not in FRANCE_SOURCE_CHANNELS
    assert "AliFRDrop" in FRANCE_SOURCE_CHANNELS
    assert "FranceCP" in FRANCE_SOURCE_CHANNELS
    assert "PromoZoneFR" in FRANCE_SOURCE_CHANNELS

    # 2. Algerian deals or channels must be rejected
    ok1, reason1 = is_strictly_france_compatible_deal("POCO X6 Pro 240$ تخفيض عملات شحن للجزائر 58 ولاية", channel_username="lodydeals")
    assert ok1 is False
    assert "Algerian" in reason1

    ok2, reason2 = is_strictly_france_compatible_deal("هاتف رخيص الدفع بريدي موب دينار جزائري", channel_username="AliFRDrop")
    assert ok2 is False
    assert "Algerian" in reason2

    # 3. Genuine French deals must be accepted
    ok3, _ = is_strictly_france_compatible_deal("POCO X8 PRO MAX 12/512GB Prix : 317€ via PayPal Code : FRLD45", channel_username="AliFRDrop")
    assert ok3 is True

    ok4, _ = is_strictly_france_compatible_deal("HONOR 600 EUROPEAN بسعر 289€ Code -45€ : FRPRD45", channel_username="FranceCP")
    assert ok4 is True

    # 4. Arabic channels dropping an explicit French deal ("عروض ففرنسا") are accepted!
    ok5, reason5 = is_strictly_france_compatible_deal("عروض ففرنسا 🇫🇷🔥 هاتف POCO X6 Pro بسعر 219€ كود FRPRD45", channel_username="megaphonna")
    assert ok5 is True
    assert "Explicit French drop" in reason5

    # 6. Arabic channels dropping 'الشحن نحو فرنسا مع تغيير العملة اورو' + SUNFR codes are accepted!
    anis_text = (
        "Realme GT 7T GLOBAL 12/256GB\n"
        "كوبون  30€ : SUNFR30\n"
        "السعر : 283€\n"
        "الشحن نحو فرنسا مع تغيير العملة اورو 💶\n"
        "رابط العملات : https://s.click.aliexpress.com/e/_c32cOKVT"
    )
    ok7, reason7 = is_strictly_france_compatible_deal(anis_text, channel_username="aniscoupons")
    assert ok7 is True
    assert "Explicit French drop" in reason7





def test_alifrdrop_1to1_copy_format():
    from app.ai.generator_fr import format_alifrdrop_caption_1to1

    raw_sample = (
        "لافاااااار خاوتي 🚨\n"
        "🔥 Realme GT 7T 5G\n"
        "💸Prix : 236€ \n"
        "🦉Code  : FRD1140\n"
        "\n"
        "🔗Lien : https://s.click.aliexpress.com/e/_c3xxiWcF\n"
        "____\n"
        "\n"
        "🤖 Utilisez le bot avant d'acheter : @LodyCouponsBot"
    )

    caption = format_alifrdrop_caption_1to1(raw_sample, "https://s.click.aliexpress.com/e/_ourAffiliate")

    # 1. Competitor elements replaced
    assert "@LodyCouponsBot" not in caption
    assert "Alilo07BOT" in caption
    assert "https://s.click.aliexpress.com/e/_ourAffiliate" in caption
    assert "_c3xxiWcF" not in caption

    # 2. Arabic hook converted to French
    assert "لافاااااار" not in caption
    assert "OFFRE FLASH 🚨" in caption

    # 3. Tap to copy code
    assert "<code>FRD1140</code>" in caption
    assert "Realme GT 7T 5G" in caption
    assert "236€" in caption


def test_multi_deal_compilation_detection_and_formatting():
    from app.aliexpress.parser import is_multi_deal_compilation
    from app.ai.generator import format_multi_deal_tajmi3at_1to1, format_lodydeals_caption_1to1

    ssd_compilation = (
        "أفضل العروض في التخزين SSD\n"
        "📌\n"
        "👇\n"
        "◀️\n"
        "تخفيض لـ CUSU SSD SATA3\n"
        "نسخة الـ 512GB بـ : $43.7\n"
        "🔥\n"
        "نسخة 256GB بـ : $24.3\n"
        "🔥\n"
        "رابط https://s.click.aliexpress.com/e/_c3eUBDQ3\n"
        "احجز قسيمة البائع $1.05\n"
        "كوبون 4/25$ : OTD1104\n"
        "◀️\n"
        "تخفيض لـ WALRAM 2.5 SSD 480GB\n"
        "السعر : $41.56 ($36.97)\n"
        "🔥\n"
        "رابط https://s.click.aliexpress.com/e/_c3walram1\n"
        "كوبون 4/25$ : OTD1104\n"
        "◀️\n"
        "تخفيض لـ WALRAM SSD 512GB\n"
        "السعر : $44.80 ($39.93)\n"
        "رابط https://s.click.aliexpress.com/e/_c3walram2"
    )

    single_deal = (
        "تخفيض لـ WALRAM SSD 512GB\n"
        "السعر : 44.80$ 🔥\n"
        "رابط https://s.click.aliexpress.com/e/_c3walram2\n"
        "كوبون 4/25$ : OTD1104"
    )

    # 1. Detection works correctly
    assert is_multi_deal_compilation(ssd_compilation) is True
    assert is_multi_deal_compilation(single_deal) is False

    # 2. Multi-deal formatting preserves all items and monetizes all links
    link_mapping = {
        "https://s.click.aliexpress.com/e/_c3eUBDQ3": "https://s.click.aliexpress.com/e/_ourCusu",
        "https://s.click.aliexpress.com/e/_c3walram1": "https://s.click.aliexpress.com/e/_ourWalram1",
        "https://s.click.aliexpress.com/e/_c3walram2": "https://s.click.aliexpress.com/e/_ourWalram2",
    }
    cap_multi = format_multi_deal_tajmi3at_1to1(ssd_compilation, link_mapping)

    # All three links exist and are monetized
    assert "https://s.click.aliexpress.com/e/_ourCusu" in cap_multi
    assert "https://s.click.aliexpress.com/e/_ourWalram1" in cap_multi
    assert "https://s.click.aliexpress.com/e/_ourWalram2" in cap_multi

    # Coupon is wrapped in code tags
    assert "<code>OTD1104</code>" in cap_multi

    # Brand name WALRAM is NEVER wrapped in code tags (prevents green text bug)
    assert "<code>WALRAM</code>" not in cap_multi
    assert "تخفيض لـ WALRAM 2.5 SSD 480GB" in cap_multi

    # Bot attribution present
    assert "Alilo07BOT" in cap_multi
    assert "@DzAliexpress0" in cap_multi

    # 3. Single deal formatter also NEVER wraps WALRAM or REALME in code tags
    cap_single = format_lodydeals_caption_1to1(single_deal, "https://s.click.aliexpress.com/e/_ourWalram2", "OTD1104")
    assert "<code>WALRAM</code>" not in cap_single
    assert "<code>OTD1104</code>" in cap_single
    assert "WALRAM SSD 512GB" in cap_single


def test_variant_priced_product_post_is_not_multi_deal_compilation():
    """Regression (ECKSDEAL #6059): one SSD with 128/240/256GB variants is a single deal.

    Any emoji carrying a variation selector used to count as a bullet, so the post
    looked like a multi-product roundup and was skipped as Tajmi3at.
    """
    from app.aliexpress.parser import is_multi_deal_compilation

    variant_post = (
        "❗️\n"
        "حول دولة التطبيق الى كندا\n"
        "🇨🇦\n"
        "🏃‍♂️\n"
        "🏃‍♂️\n"
        "لافااار لكن تحتاج بزاف عملات 500\n"
        "تخفيض لـــ  : تخزين Kootion X12 Sata SSD\n"
        "السعــــر\n"
        "💲\n"
        ":\n"
        "✅\n"
        "128 GB\n"
        "7.40 $\n"
        "🎟\n"
        "كوبون 03/15$ :\n"
        "OTD1103\n"
        "+ قسيمة المتجر 3$\n"
        "✅\n"
        "240 GB\n"
        "14.98 $\n"
        "🎟\n"
        "كوبون 04/25$ :\n"
        "OTD1104\n"
        "+قسيمة المتجر 3$\n"
        "✅\n"
        "256 GB\n"
        "17.53 $\n"
        "🎟\n"
        "كوبون 04/25$ :\n"
        "OTD1104\n"
        "الرابـــــط\n"
        "🔗\n"
        ":\n"
        "https://s.click.aliexpress.com/e/_c3CbKaZ5\n"
        "رابط آخر :\n"
        "https://s.click.aliexpress.com/e/_c4tycVcF\n"
        "البوت لتخفيض الاسعار\n"
        "🤖\n"
        ":\n"
        "https://t.me/ECKSdealsbot\n"
        "قناة التيليغرام للمزيد من العروض :\n"
        "https://t.me/ECKSDEAL\n"
    )

    assert is_multi_deal_compilation(variant_post) is False


def test_competitor_to_lody_format_scrubs_all_bots():
    from app.ai.generator import format_competitor_to_lody_1to1

    # 1. ZedStore post test
    zed_raw = """😮 الاكثر طلبااااا 😮
غير البلد من الاعدادات أستراليا 🇦🇺
⭐️ CUSU SSD 512GB
💵 السعر 43.9$ 🔥
🌷 احجــز قسيمــة البــائع 1.06$
🙏 كوبون 4/25$ : OTD1104
🔗 رابـــــط المنتـــج  https://s.click.aliexpress.com/e/_c4rjiDhH
😊 بوت مطور لشراء بأفضل سعر وتتبع الطرود  : t.me/ZedStoreSve_bot
لي يراسلك ويقلك انا zed store ابلوكيه مباشرة ( نصاب ) ⚠️"""

    cap_zed = format_competitor_to_lody_1to1(zed_raw, "https://s.click.aliexpress.com/e/_aff123", "OTD1104")
    assert "CUSU SSD 512GB" in cap_zed
    assert "احجز قسيمة البائع: 1.06$" in cap_zed
    assert "السعر : 43.9$ 🔥" in cap_zed
    assert "<code>OTD1104</code>" in cap_zed
    assert "ضع البلد استراليا من الإعدادات 🇦🇺" in cap_zed
    assert "ZedStoreSve_bot" not in cap_zed
    assert "zed store" not in cap_zed.lower()
    assert "نصاب" not in cap_zed
    assert "Alilo07BOT" in cap_zed
    assert "DzAliexpress0" in cap_zed

    # 2. AnisCoupons post test
    anis_raw = """خلي البلـــد أستراليا 🇦🇺 🇦🇺
لافاااااااااااااااااااااااااار
✅ HAYLOU Watch Faro
💰 السعر  : 12.11$ 💲 🥲 🥲
🎟️ كوبـــون 4/25$ : OTD1104
🎫 قسيمة البائع 4$ : ANISHAY10
📍 رابط العملات : ⬇️ ⬇️
🔗 https://s.click.aliexpress.com/e/_c31JFyyX
🔸 🔸 البوت : https://t.me/CoinsDiscountBot"""

    cap_anis = format_competitor_to_lody_1to1(anis_raw, "https://s.click.aliexpress.com/e/_aff456", "OTD1104")
    assert "HAYLOU Watch Faro" in cap_anis
    assert "احجز قسيمة البائع: 4$" in cap_anis
    assert "السعر : 12.11$ 🔥" in cap_anis
    assert "<code>OTD1104</code>" in cap_anis
    assert "CoinsDiscountBot" not in cap_anis
    assert "Alilo07BOT" in cap_anis


def test_lody_format_no_duplicate_urls_and_merged_emojis():
    from app.ai.generator import format_lodydeals_caption_1to1

    raw = """سعرو فالبلاد حوالي 15000دج
🚨

تخفيض لـ MAONO PD100X USB/XL
السعر : 37.05$ (33.08€)
🔥

رابط https://s.click.aliexpress.com/e/_orig1
https://s.click.aliexpress.com/e/_orig2
إحجز قسيمة البائع 1$
كوبون $4/25 : OTD1104

لا تنسى استخدام البوت للشراء بأقل الأسعار :
t.me/lodycouponsbot"""

    aff = "https://s.click.aliexpress.com/e/_c3EFS0yf"
    res = format_lodydeals_caption_1to1(raw, aff, "OTD1104")

    # 1. Exactly one affiliate link
    assert res.count(aff) == 1

    # 2. Emojis merged onto text lines
    assert "سعره في السوق المحلي حوالي 15000 دج 🚨" in res
    assert "السعر : 37.05$ ‎(33.08€) 🔥" in res

    # 3. Model name restored
    assert "MAONO PD100X USB/XLR" in res

    # 4. Coupon tier normalized
    assert "كوبون 4/25$ : <code>OTD1104</code>" in res

    # 5. Competitor bot replaced
    assert "t.me/Alilo07BOT" in res
    assert "lodycouponsbot" not in res


def test_maono_formatting_no_duplicate_links_no_floating_emojis():
    from app.ai.generator import format_competitor_to_lody_1to1

    raw_sample = """سعرو فالبلاد حوالي 15000دج
🚨
تخفيض لـ MAONO PD100X USB/XL
السعر : $37.05 (€33.08)
🔥
رابط https://s.click.aliexpress.com/e/_c3EFS0yf
https://s.click.aliexpress.com/e/_c3EFS0yf
إحجز قسيمة البائع 1$
كوبون 4/25$ : OTD1104"""

    cap = format_competitor_to_lody_1to1(
        raw_text=raw_sample,
        affiliate_url="https://s.click.aliexpress.com/e/_c3EFS0yf",
        coupon_code="OTD1104",
        extracted_title="MAONO PD100X USB/XLR"
    )

    # 1. No floating emoji lines
    lines = [l.strip() for l in cap.splitlines() if l.strip()]
    for l in lines:
        assert l not in ["🚨", "🔥", "💥", "◀️", "👇"]

    # 2. Hook rephrased
    assert "سعره في السوق المحلي حوالي 15000 دج 🚨" in cap

    # 3. Model name clean
    assert "MAONO PD100X USB/XLR" in cap

    # 4. BiDi price isolation
    assert "37.05$" in cap
    assert "\u200e(33.08€)" in cap or "‎(33.08€)" in cap

    # 5. Exactly ONE link line
    url_occurrences = cap.count("https://s.click.aliexpress.com/e/_c3EFS0yf")
    assert url_occurrences == 1, f"Expected 1 URL occurrence, found {url_occurrences}"

    # 6. Clean coupon and voucher
    assert "🎫 احجز قسيمة البائع: 1$" in cap
    assert "🎟️ كوبون 4/25$ : <code>OTD1104</code>" in cap


def test_iqoo_turbo_formatting_inverted_coupon_dollar():
    from app.ai.generator import format_competitor_to_lody_1to1

    raw_sample = """تخفيض لـ IQOO Z11 Turbo
السعر : $381.27
رابط https://s.click.aliexpress.com/e/_c2wfrln1
احجز قسيمة البائع: 2$
كوبون $70/419 : OTD1170 🎟️
ضع البلد استراليا من الإعدادات 🇦🇺
خصم العملات"""

    cap = format_competitor_to_lody_1to1(
        raw_text=raw_sample,
        affiliate_url="https://s.click.aliexpress.com/e/_c2wfrln1",
        coupon_code="OTD1170"
    )

    # 1. Inverted coupon tier fixed
    assert "$70/419" not in cap
    assert "70/419$" in cap
    assert "<code>OTD1170</code>" in cap

    # 2. Store voucher normalized
    assert "🎫 احجز قسيمة البائع: 2$" in cap

    # 3. Exactly ONE link
    assert cap.count("https://s.click.aliexpress.com/e/_c2wfrln1") == 1

    # 4. Clean standard attribution
    assert "Alilo07BOT" in cap
    assert "@DzAliexpress0" in cap


def test_maono_zedstore_competitor_bot_ad_scrubbed_and_title_sanitized():
    from app.ai.generator import format_competitor_to_lody_1to1

    raw_sample = """
🔥  شــــــــــــد لافاااااااار هاذي عندك بري تاعو هنا فوق 12000دج   🔥 
غير البلد استراليا 🇦🇺
ميكروفون MAONO DGM20W لاسلكي للألعاب – تقليل الضوضاء مع إضاءة RGB، مثالي للبث المباشر والتسجيل والألعاب
السعر : 37.1$ 🔥
رابط https://s.click.aliexpress.com/e/_c32nt3Lp
احجز قسيمة البائع : 15$
كوبون 11/65$ : OTD1111
😊 بوت مطور لشراء بأفضل سعر وتتبع الطرود : t.me/ZedStoreSve_bot
"""

    cap = format_competitor_to_lody_1to1(
        raw_text=raw_sample,
        affiliate_url="https://s.click.aliexpress.com/e/_c32nt3Lp",
        coupon_code="OTD1111",
        extracted_title="ميكروفون MAONO DGM20W لاسلكي للألعاب – تقليل الضوضاء مع إضاءة RGB، مثالي للبث المباشر والتسجيل والأل"
    )

    # 1. Zero competitor bot text or handle
    assert "ZedStore" not in cap
    assert "بوت مطور لشراء بأفضل سعر" not in cap
    assert "تتبع الطرود" not in cap

    # 2. No dangling emoji colons
    assert "🔥 :" not in cap
    assert ": 🔥" not in cap

    # 3. Clean sanitized title (no truncated words mid-sentence)
    assert "والأل" not in cap
    assert "ميكروفون MAONO DGM20W لاسلكي للألعاب" in cap

    # 4. Clean coupon and store coupon
    assert "🎫 احجز قسيمة البائع: 15$" in cap
    assert "🎟️ كوبون 11/65$ : <code>OTD1111</code>" in cap

    # 5. Exactly 1 URL line
    assert cap.count("https://s.click.aliexpress.com/e/_c32nt3Lp") == 1


def test_bundle_deals_formatting_and_headers():
    from app.ai.generator import format_competitor_to_lody_1to1, format_lodydeals_caption_1to1

    raw_sample = """
<blockquote> عروض 3 قطع Bundle ⤵️</blockquote>
تخفيض لـ Baseus 20W PD Charger
السعر : $4.89 (€4.36) 🔥
رابط s.click.aliexpress.com/e/_c3XISSmT
ضع البلد الجزائر 🇩🇿
لا تنسى استخدام البوت للشراء بأقل الأسعار :
t.me/LodyCouponsBot
"""
    cap = format_lodydeals_caption_1to1(
        raw_text=raw_sample,
        affiliate_url="https://s.click.aliexpress.com/e/_c3KffHkL",
        extracted_title="Baseus 20W PD Charger",
        deal_type="bundle"
    )

    # 1. Blockquote header present
    assert "<blockquote> عروض 3 قطع Bundle ⤵️</blockquote>" in cap

    # 2. Algeria country tag present
    assert "🇩🇿 ضع البلد الجزائر" in cap

    # 3. No competitor mentions
    assert "LodyCouponsBot" not in cap
    assert "Alilo07BOT" in cap
    assert "DzAliexpress0" in cap

    # 4. No coin lines injected for bundle deals
    assert "خصم النقاط 🪙" not in cap


def test_tajmi3at_1to1_maps_internal_post_links_and_dedupes(tmp_path, monkeypatch):
    from app.ai.generator import format_multi_deal_tajmi3at_1to1
    from app.publisher import state_tracker

    raw_tajmi3a = """تجميعة عروض هواتف iPhone مستعملة 🔥

ـ الـ iPhone 12 بـ 171$ هنا ⤵️
ـ t.me/lodydeals/46831

ـ الـ iPhone 13 بـ 188$ هنا ⤵️
ـ t.me/lodydeals/46832

لا تنسى استخدام البوت للشراء بأقل الأسعار :
t.me/LodyCouponsBot"""

    mapping = {
        "t.me/lodydeals/46831": "https://t.me/DzAliexpress0/3640",
        "t.me/lodydeals/46832": "https://t.me/DzAliexpress0/3641",
    }
    cap = format_multi_deal_tajmi3at_1to1(raw_tajmi3a, mapping)
    assert "https://t.me/DzAliexpress0/3640" in cap
    assert "https://t.me/DzAliexpress0/3641" in cap
    assert "lodydeals" not in cap.lower()
    assert "lodycouponsbot" not in cap.lower()
    assert "Alilo07BOT" in cap

    # Dedup check in isolated temp state
    monkeypatch.setattr(state_tracker, "STATE_FILE_PATH", str(tmp_path / "state.json"))
    dup1, _ = state_tracker.is_recent_tajmi3at_duplicate(
        "تجميعة عروض هواتف iPhone مستعملة", list(mapping.values())
    )
    assert dup1 is False

    state_tracker.record_tajmi3at_published(
        "تجميعة عروض هواتف iPhone مستعملة", list(mapping.values())
    )
    dup2, reason2 = state_tracker.is_recent_tajmi3at_duplicate(
        "تجميعة عروض هواتف iPhone مستعملة", list(mapping.values())
    )
    assert dup2 is True
    assert "Duplicate Tajmi3at" in reason2


def test_competitor_1to1_preserves_variant_capacity_store_code_and_country():
    from app.ai.generator import format_competitor_to_lody_1to1
    from app.ai.validator import caption_validator

    raw = """الحححححق لافار من جديد 🎊
خلي البلـــد السعودية 🇸🇦
✅ Kootion SSD SATA
💰 سعر نسخة 256 جيغا : 15.5$ 💎
🎫 قسيمة البائع 2$ STORE22
🎟️ كوبـــون 4/24$ : OTSBF04
📎 رابط العملات : ⬇️
https://s.click.aliexpress.com/e/_c3cLaI2d
🔸 قناتنا : https://t.me/aniscoupons
🔸 البوت : https://t.me/CoinsDiscountBot"""

    aff = "https://s.click.aliexpress.com/e/_cOurAff"
    cap = format_competitor_to_lody_1to1(
        raw_text=raw,
        affiliate_url=aff,
        coupon_code="OTSBF04",
        extracted_title="Kootion SSD SATA",
        deal_type="coin",
        usd_price=15.5,
        eur_price=14.26,
    )
    assert "نسخة 256 جيغا" in cap
    assert "STORE22" in cap
    assert "السعودية" in cap
    vr = caption_validator.validate(
        caption=cap,
        expected_title="Kootion SSD SATA",
        expected_usd_price=15.5,
        expected_eur_price=14.26,
        expected_affiliate_url=aff,
        expected_coupon="OTSBF04",
        expected_points=True,
        is_coupon_list=False,
    )
    assert vr.approved is True, vr.errors


def test_extract_telegram_html_preserves_tg_post_links_and_tatweel_tajmi3a():
    from bs4 import BeautifulSoup
    from app.aliexpress.parser import extract_telegram_html_text, is_multi_deal_compilation

    html = (
        '<div class="tgme_widget_message_text">'
        '<b>تــجميعة عــروض SSD SATA</b><br/><br/>'
        '✅ <a href="https://t.me/aniscoupons/35611">SomnAmbulist 120GB</a> 29💲<br/>'
        '✅ <a href="https://t.me/aniscoupons/35628">KOOTION SSD 128GB</a> 7.5💲'
        '</div>'
    )
    div = BeautifulSoup(html, "html.parser").find("div")
    text = extract_telegram_html_text(div)
    assert "https://t.me/aniscoupons/35611" in text
    assert "https://t.me/aniscoupons/35628" in text
    assert is_multi_deal_compilation(text) is True


def test_two_variant_ssd_post_is_not_classified_as_tajmi3a():
    """Regression (@DzAliexpress0/3775): a 2-capacity SSD deal (128GB + 256GB)
    with footer '🔸' bullets must NOT be misclassified as a Tajmi3a roundup."""
    from app.aliexpress.parser import is_multi_deal_compilation

    two_ssds = """لي مشراش ليوم يبات يلوم SSD راه باطل 📢
خلي البلـــد أستراليا 🇦🇺

✅ KOOTION SATA SSD 128GB 💰
السعر : 7.5$ 🔥
كوبـــون 3/15$ : OTSBF03
https://s.click.aliexpress.com/e/_c4qKKAyv

✅ KOOTION SATA SSD 256GB 💰
السعر : 16.7$ 🔥
كوبـــون 4/24$ : OTSBF04
https://s.click.aliexpress.com/e/_c45HeOwd
🔸 قناتنا : https://t.me/aniscoupons
🔸 البوت : https://t.me/CoinsDiscountBot"""

    assert is_multi_deal_compilation(two_ssds) is False


def test_lody_ryzen_with_bare_http_links_is_not_tajmi3a_and_no_competitor_url_leak():
    """Regression (@DzAliexpress0/3821 & #3822): Lody HTML links where a_text omits 'http://'
    must not duplicate URLs, '$19/115' / '1$' must not inflate price count into Tajmi3a,
    and scheme-less competitor shortlinks must never leak next to our monetized links."""
    from bs4 import BeautifulSoup
    from app.aliexpress.parser import extract_telegram_html_text, is_multi_deal_compilation
    from app.ai.generator import format_multi_deal_tajmi3at_1to1

    html = (
        '<div class="tgme_widget_message_text">'
        'تخفيض AMD Ryzen 5 9600X<br/>'
        'السعر : 150.36$ (137.10€) 🔥<br/>'
        'رابط <a href="http://s.click.aliexpress.com/e/_c2vQMpvn">s.click.aliexpress.com/e/_c2vQMpvn</a><br/>'
        'مباشر <a href="http://s.click.aliexpress.com/e/_c41swT1X">s.click.aliexpress.com/e/_c41swT1X</a><br/>'
        'احجز قسيمة البائع 1$<br/>'
        'كوبون $19/115 : OTSBF19'
        '</div>'
    )
    txt = extract_telegram_html_text(BeautifulSoup(html, "html.parser").find("div"))
    assert txt.count("_c2vQMpvn") == 1
    assert txt.count("_c41swT1X") == 1
    assert is_multi_deal_compilation(txt) is False

    # Even if bare URLs hit format_multi_deal_tajmi3at_1to1, competitor codes never leak
    raw_leaked = "رابط s.click.aliexpress.com/e/_c3vRnYrJ\nhttp://s.click.aliexpress.com/e/_c3vRnYrJ"
    cap = format_multi_deal_tajmi3at_1to1(
        raw_leaked,
        {"https://s.click.aliexpress.com/e/_c3vRnYrJ": "https://s.click.aliexpress.com/e/_cOUR7600"},
    )
    assert "_c3vRnYrJ" not in cap
    assert cap.count("https://s.click.aliexpress.com/e/_cOUR7600") == 1


def test_lody_46950_kashida_url_and_megaphone_and_duplicate_links_cleaned():
    from bs4 import BeautifulSoup
    from app.aliexpress.parser import extract_telegram_html_text
    from app.ai.generator import format_multi_deal_tajmi3at_1to1

    html = (
        '<div class="tgme_widget_message_text">'
        '📣 عرض لـ Kootion X15 M.2 SSD 256G<br/>'
        'بسعر: 27.52$<br/>'
        '<a href="https://s.click.aliexpress.com/e/_cCOMP1">https://s.click.aliexpress.com/e/_cCOMP1</a><br/>'
        '📣 عرض لـ KOOTION SSD 256GB<br/>'
        'بسعر: 15.56$<br/>'
        '<a href="http://%D9%80t.me/lodydeals/46871">ـt.me/lodydeals/46871</a><br/>'
        '📣 عرض لـ KOOTION SSD 128GB<br/>'
        'بسعر: 7.5$<br/>'
        '<a href="http://%D9%80t.me/lodydeals/46871">ـt.me/lodydeals/46871</a>'
        '</div>'
    )
    soup = BeautifulSoup(html, "html.parser")
    extracted_text = extract_telegram_html_text(soup.find("div"))
    assert "%D9%80" not in extracted_text
    assert "\u0640t.me" not in extracted_text
    assert extracted_text.count("t.me/lodydeals/46871") == 2

    cap = format_multi_deal_tajmi3at_1to1(
        extracted_text,
        {
            "https://s.click.aliexpress.com/e/_cCOMP1": "https://s.click.aliexpress.com/e/_c3ejpGaV",
            "http://t.me/lodydeals/46871": "https://s.click.aliexpress.com/e/_c4Sr5BVR",
            "t.me/lodydeals/46871": "https://s.click.aliexpress.com/e/_c4Sr5BVR",
        },
    )
    assert "\u0640https://" not in cap
    assert "%D9%80" not in cap
    assert "t.me/lodydeals" not in cap
    assert "https://s.click.aliexpress.com/e/_c3ejpGaV" in cap
    assert "https://s.click.aliexpress.com/e/_c4Sr5BVR" in cap


def test_lody_sanitize_title_and_hook_dot_cleanup():
    from app.ai.generator import format_competitor_to_lody_1to1

    cap = format_competitor_to_lody_1to1(
        raw_text=". لي مشراش ليوم يبات يلوم SSD راه باطل 🔥\nKOOTION SSD 256GB\n15.56$",
        affiliate_url="https://s.click.aliexpress.com/e/_c3j6fkxB",
        extracted_title="ال KOOTION SSD 256GB ب 15.56",
        usd_price=15.56,
    )
    assert "ال KOOTION" not in cap
    assert "KOOTION SSD 256GB" in cap
    assert "ب 15.56" not in cap
    assert not any(line.strip().startswith(".") for line in cap.splitlines())


def test_zed_40759_priced_two_ssd_variants_not_treated_as_coupon_bulletin():
    import asyncio
    from unittest.mock import AsyncMock, MagicMock
    from app.aliexpress.product import ProductExtractor

    mock_resolver = MagicMock()
    mock_probe = MagicMock()
    mock_probe.product_id = "1005009999999999"
    mock_resolver.resolve = AsyncMock(return_value=mock_probe)

    extractor = ProductExtractor()
    extractor.resolver = mock_resolver
    text = (
        "✅ KOOTION SATA SSD 128GB 7.5 💵\n"
        "كوبون OTSBF03 ($3/15)\n"
        "https://s.click.aliexpress.com/e/_cONE\n\n"
        "✅ KOOTION SATA SSD 256GB 15.5 💵\n"
        "كوبون OTSBF04 ($4/24)\n"
        "https://s.click.aliexpress.com/e/_cTWO"
    )
    res = asyncio.run(
        extractor._is_coupon_bulletin(
            text,
            ali_urls=[
                "https://s.click.aliexpress.com/e/_cONE",
                "https://s.click.aliexpress.com/e/_cTWO",
            ],
            coupon_items=[{"code": "OTSBF03"}, {"code": "OTSBF04"}],
            multi_codes_count=2,
            usd_price=7.5,
            eur_price=None,
        )
    )
    assert res is False


def test_lody_46953_smartphone_roundup_lightning_kashida_and_header():
    from app.ai.generator import format_multi_deal_tajmi3at_1to1
    from scripts.post_recent_deals import is_multi_deal_compilation

    raw = (
        "أفضل عروض الهواتف بكوبون 66$ \n"
        "🚨\n"
        "⚡\n"
        " الـ iQOO Z11 Turbo بـ 356$ \n"
        "⤵️\n\n"
        "ـ https://t.me/lodydeals/46936 \n"
        "⚡\n"
        "الـ OnePlus Ace 6T بـ 363$ \n"
        "⤵️\n\n"
        "ـ https://t.me/lodydeals/46937 \n"
        "البوت : t.me/LodyCouponsBot\n"
        "قناتنا : t.me/lodydeals"
    )
    assert is_multi_deal_compilation(raw) is True
    cap = format_multi_deal_tajmi3at_1to1(
        raw,
        {
            "https://t.me/lodydeals/46936": "https://t.me/DzAliexpress0/3874",
            "https://t.me/lodydeals/46937": "https://t.me/DzAliexpress0/3875",
        },
    )
    assert "\nـ " not in cap and not cap.startswith("ـ ")
    assert "3874 ⚡" not in cap
    assert "⚡ iQOO Z11 Turbo بـ 356$ ⤵️" in cap
    assert "⚡ OnePlus Ace 6T بـ 363$ ⤵️" in cap
    assert "الـ iQOO" not in cap and "الـ OnePlus" not in cap
    assert "lodydeals" not in cap.lower()
    assert "lodycouponsbot" not in cap.lower()
    assert "@Alilo07BOT" in cap or "t.me/Alilo07BOT" in cap
    assert "@DzAliexpress0" in cap


def test_select_tajmi3at_banner_path_prefers_phones_banner_for_phone_roundups():
    from scripts.post_recent_deals import select_tajmi3at_banner_path

    p1 = select_tajmi3at_banner_path("أفضل عروض الهواتف بكوبون 66$\n⚡ iQOO Z11 Turbo\n⚡ OnePlus Ace 6T")
    assert p1.name == "tajmi3at_phones_banner.jpg"
    assert p1.exists()

    p2 = select_tajmi3at_banner_path("عروض التخزين SSD\nKOOTION SSD 256GB\nSOMNAMBULIST SSD 120GB")
    assert p2.name == "tajmi3at_ssd_banner.jpg"
    assert p2.exists()

    p3 = select_tajmi3at_banner_path("أفضل عروض شاحن و كابل Xiaomi و Samsung")
    assert p3.name == "tajmi3at_banner.png"

    p4 = select_tajmi3at_banner_path("أفضل عروض الآيفون\n⚡ iPhone 15\n⚡ iPhone 16")
    assert p4.name == "tajmi3at_iphones_banner.jpg"
    assert p4.exists()

    p5 = select_tajmi3at_banner_path("أفضل عروض الهواتف\n⚡ iPhone 16\n⚡ OnePlus 13")
    assert p5.name == "tajmi3at_phones_banner.jpg"


def test_universal_europe_sources_country_and_coupon_parsing():
    from app.aliexpress.parser import (
        detect_europe_region,
        extract_clean_title,
        extract_country_instruction,
        extract_multi_coupons,
        extract_paypal_eur_price,
        extract_prices,
        extract_seller_coupon,
        is_allowed_category,
        is_france_deal,
    )
    from scripts.post_france_deals import FRANCE_SOURCE_CHANNELS, is_strictly_france_compatible_deal

    for src in ("expressfr24", "firascopon", "italiadz", "FranceCP", "PromoZoneFR", "AliFRDrop"):
        assert src in FRANCE_SOURCE_CHANNELS

    # Kukirin must NEVER false-match "uk" in country instruction
    italiadz_58 = (
        "✅👨‍⚖️ عرض خرافي........\n\n"
        "✅ Scooter électrique Kukirin M4 Max pour adultes, batterie 48V 18.2Ah.\n"
        "🎟️ Coupon :40€ ITFB40 / ITFB20\n"
        "💰 Prix PayPal : 323.66€\n"
        "🔗 Lien direct : https://s.click.aliexpress.com/e/_c3qb4e6l"
    )
    assert extract_country_instruction(italiadz_58) == "إيطاليا 🇮🇹"
    assert detect_europe_region(italiadz_58, channel_username="italiadz", coupon_code="ITFB40") == "italy"
    assert "Scooter électrique Kukirin M4 Max" in (extract_clean_title(italiadz_58) or "")
    assert is_allowed_category("Scooter électrique Kukirin M4 Max", italiadz_58, channel_username="italiadz")[0] is True
    ok_it, _ = is_strictly_france_compatible_deal(italiadz_58, channel_username="italiadz")
    assert ok_it is True

    # Spanish firascopon post: avoid bogus "CUP" coupon from "Cupón" and extract clean title
    firas_795 = (
        "✅Excelente oferta!!🔥\n\n"
        "✔️Official XIAOMI 15T smartphone 5G with 6.83'' display, 5500mAh battery 12/256GB\n"
        "🌟Descuentos por pieza\n"
        "🎫 Cupón : ESCD45\n"
        "💶 Precio : 326€\n"
        "🔗Enlace directo : https://s.click.aliexpress.com/e/_c4mloonP\n"
        "🤖Utiliza el bot antes de comprar: @AliScoutEUbot"
    )
    coupons = extract_multi_coupons(firas_795)["coupons"]
    assert coupons == ["ESCD45"]
    assert extract_prices(firas_795)[1] == 326.0
    assert "XIAOMI 15T" in (extract_clean_title(firas_795) or "")
    assert detect_europe_region(firas_795, channel_username="firascopon", coupon_code="ESCD45") == "spain"
    assert is_france_deal(firas_795) is True

    # French expressfr24 dual price + Coupon boutique
    exp_6153 = (
        "✅ Aspirateur balai 2-en-1 Tineco Floor One S9 Master\n"
        "🎟️ Coupon :FRBF40\n"
        "🎟️ Coupon boutique  40 €\n"
        "💰 Prix : 249 €\n"
        "💸Paypal  229€\n"
        "🔗 Lien direct : https://s.click.aliexpress.com/e/_c3YlugjR"
    )
    assert extract_seller_coupon(exp_6153) == "40 €"
    pp_val, pp_only = extract_paypal_eur_price(exp_6153)
    assert pp_val == 229.0 and pp_only is False
    assert detect_europe_region(exp_6153, channel_username="expressfr24", coupon_code="FRBF40") == "france"

    # Guardrail: Algerian USD country-switch post mentioning Spain must NOT hijack @DzAliexpress0 deals
    dz_spain_trick = "غير البلد لإسبانيا 🇪🇸\n✅ ماوس قيمنق هبال\n💰 السعر : 12.50$"
    assert is_france_deal(dz_spain_trick) is False


@pytest.mark.asyncio
async def test_universal_france_and_europe_captions_and_direct_probe():
    from app.ai.generator_fr import france_caption_generator, format_alifrdrop_caption_1to1
    from app.aliexpress.urls import check_competitor_contamination
    from scripts.post_france_deals import find_channel_max_id, probe_direct_channel_posts

    # 1. Spain deal caption + region label
    cap_es = await france_caption_generator.generate(
        title="XIAOMI 15T 5G 12/256GB",
        eur_price=326.0,
        usd_price=354.35,
        affiliate_url="https://s.click.aliexpress.com/e/_cOUR",
        coupon_code="ESCD45",
        channel_username="firascopon",
        raw_text="🎫 Cupón : ESCD45\n💶 Precio : 326€\n🤖 @AliScoutEUbot",
    )
    assert "Espagne 🇪🇸" in cap_es
    assert "<code>ESCD45</code>" in cap_es
    assert "@francedealsdz" in cap_es
    assert "AliScoutEUbot" not in cap_es
    assert not check_competitor_contamination(cap_es, "https://s.click.aliexpress.com/e/_cOUR")[0]

    # 2. Italy PayPal-only deal caption
    cap_it = await france_caption_generator.generate(
        title="iScooter i10Pro 48V 15Ah",
        eur_price=227.0,
        usd_price=246.74,
        affiliate_url="https://s.click.aliexpress.com/e/_cOUR2",
        coupon_code="ITBF40",
        channel_username="italiadz",
        raw_text="🎟️ Coupon:ITBF40\n💰 Prix PayPal : 227€",
    )
    assert "Italie 🇮🇹" in cap_it
    assert "Prix (via PayPal)" in cap_it
    assert "<code>ITBF40</code>" in cap_it

    # 3. France dual normal + PayPal price + Coupon boutique
    cap_fr = await france_caption_generator.generate(
        title="Tineco Floor One S9 Master",
        eur_price=249.0,
        usd_price=270.65,
        affiliate_url="https://s.click.aliexpress.com/e/_cOUR3",
        coupon_code="FRBF40",
        seller_coupon="40 €",
        channel_username="expressfr24",
        raw_text="💰 Prix : 249 €\n💸Paypal 229€",
    )
    assert "France métropolitaine 🇫🇷" in cap_fr
    assert "249.00€" in cap_fr
    assert "Prix avec PayPal :</b> <b>229.00€</b>" in cap_fr
    assert "<code>40€</code>" in cap_fr

    # 4. 1:1 formatter scrubs new EU competitor handles/bots
    clean_1to1 = format_alifrdrop_caption_1to1(
        "🔥 Deal\nCode : FRBF40\nLien : https://s.click.aliexpress.com/e/_x\n🤖 @AliScoutEUbot @firascopon",
        "https://s.click.aliexpress.com/e/_our1",
    )
    assert not check_competitor_contamination(clean_1to1, "https://s.click.aliexpress.com/e/_our1")[0]

    # 5. Universal direct prober survives deleted-ID gaps (like firascopon/800) & enforces embed timestamp freshness
    from datetime import datetime, timezone, timedelta

    now_iso = (datetime.now(timezone.utc) - timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%S+00:00")
    old_iso = (datetime.now(timezone.utc) - timedelta(hours=48)).strftime("%Y-%m-%dT%H:%M:%S+00:00")

    class FakeResp:
        def __init__(self, status_code, text):
            self.status_code = status_code
            self.text = text

    class FakeClient:
        async def get(self, url):
            if "?embed=1" in url:
                dt = now_iso if "/120?" in url else old_iso
                return FakeResp(200, f'<html><time datetime="{dt}"></time></html>')
            m_id = url.rsplit("/", 1)[-1]
            if m_id.isdigit():
                pid = int(m_id)
                # Posts 1..120 exist except deleted #100 (binary-search boundary) and #119
                if 1 <= pid <= 120 and pid not in (100, 119):
                    return FakeResp(
                        200,
                        f'<div data-telegram-post="firascopon/{pid}"></div>'
                        f'<meta property="og:description" content="✔️Deal {pid} 🇪🇸 200€ https://s.click.aliexpress.com/e/_a">',
                    )
            return FakeResp(200, "<html></html>")

    fc = FakeClient()
    mx = await find_channel_max_id(fc, "firascopon")
    assert mx == 120
    items, got_max, stale = await probe_direct_channel_posts(fc, "firascopon", 117, set(), max_age_hours=14.0)
    assert got_max == 120
    assert [it["msg_id"] for it in items] == [120]
    assert "firascopon:118" in stale


@pytest.mark.asyncio
async def test_first_run_prober_catches_all_today_deals_fifo_and_region_dedup():
    import time
    from datetime import datetime, timezone, timedelta
    from scripts.post_france_deals import (
        is_recent_france_duplicate,
        probe_direct_channel_posts,
        record_france_deal_published,
    )

    # 1. Per-region dedup: same PID posted in France must NOT suppress Spain or Italy,
    # while repeat Spain within 24h IS suppressed.
    state = {"published_deals_history": {}}
    record_france_deal_published(
        state=state,
        product_id="1005013288906281",
        title="REALME 16 PRO",
        price_eur=238.0,
        channel_msg_id=380,
        region="france",
    )
    dup_fr, _, _ = is_recent_france_duplicate("1005013288906281", 238.0, state=state, region="france")
    dup_es, _, _ = is_recent_france_duplicate("1005013288906281", 193.0, state=state, region="spain")
    dup_it, _, _ = is_recent_france_duplicate("1005013288906281", 210.0, state=state, region="italy")
    assert dup_fr is True
    assert dup_es is False
    assert dup_it is False

    record_france_deal_published(
        state=state,
        product_id="1005013288906281",
        title="Realme 16 Pro",
        price_eur=193.0,
        channel_msg_id=385,
        region="spain",
    )
    dup_es_again, _, _ = is_recent_france_duplicate("1005013288906281", 193.0, state=state, region="spain")
    assert dup_es_again is True

    # 1.5 PayPal price label ("Prix réduit via PayPal") must NOT trigger false "Baisse de Prix" alert
    from app.aliexpress.parser import detect_price_drop_deal, detect_deal_type
    assert detect_price_drop_deal("✔️ Prix réduit via PayPal : 271€") is False
    assert detect_price_drop_deal("Baisse de prix importante !") is True

    # 1.6 Tablets ("Pad") and European explicit direct-link deals must use "item" (direct), NEVER "coin" (coin-index)
    assert detect_deal_type(
        "✔️HONOR Pad 10, Versión EU, Pantalla de 12.1 Pulgadas 120Hz 2.5K\n🪙 Réductions par article\n➡️ Lien direct : https://s.click.aliexpress.com/e/_c3Vf7Gaz",
        "https://www.aliexpress.com/item/1005010735394749.html?sourceType=620&channel=coin",
    ) == "item"
    assert detect_deal_type(
        "✔️Cafetera HiBREW 20 Bar Inox\n🪙 Réductions par article\n➡️ Lien direct : https://s.click.aliexpress.com/e/_c4Os9sS5",
        "https://www.aliexpress.com/item/1005009530726381.html?sourceType=620&channel=coin",
    ) == "item"
    assert detect_deal_type(
        "Large Gaming Mouse Pad RGB 800x300",
        "https://www.aliexpress.com/item/100500123456.html",
    ) == "coin"

    # 2. Initial first-run probe (last_seen_id=None) captures ALL fresh posts (> 6 posts back) in ascending FIFO order
    now_dt = datetime.now(timezone.utc)
    fresh_iso = (now_dt - timedelta(hours=3)).strftime("%Y-%m-%dT%H:%M:%S+00:00")
    old_iso = (now_dt - timedelta(hours=40)).strftime("%Y-%m-%dT%H:%M:%S+00:00")

    class FakeResp:
        def __init__(self, text):
            self.status_code = 200
            self.text = text

    class FakeBacklogClient:
        async def get(self, url):
            if "?embed=1" in url:
                pid = int(url.split("/")[-1].split("?")[0])
                dt = fresh_iso if pid >= 110 else old_iso
                return FakeResp(f'<html><time datetime="{dt}"></time></html>')
            m_id = url.rsplit("/", 1)[-1]
            if m_id.isdigit():
                pid = int(m_id)
                if 1 <= pid <= 120:
                    return FakeResp(
                        f'<div data-telegram-post="firascopon/{pid}"></div>'
                        f'<meta property="og:description" content="✔️Deal {pid} 🇪🇸 200€ https://s.click.aliexpress.com/e/_a">'
                    )
            return FakeResp("<html></html>")

    items, got_max, stale = await probe_direct_channel_posts(
        FakeBacklogClient(), "firascopon", None, set(), max_age_hours=24.0
    )
    assert got_max == 120
    assert [it["msg_id"] for it in items] == list(range(110, 121))
    assert all(f"firascopon:{old}" in stale for old in (107, 108, 109))


@pytest.mark.asyncio
async def test_source_faithful_deal_routing_coin_vs_direct():
    from app.aliexpress.affiliate import DirectAffiliateProvider
    from app.aliexpress.parser import detect_source_deal_type_from_url

    prov = DirectAffiliateProvider(tracking_id="dzkhvled16")
    assert detect_source_deal_type_from_url("https://m.aliexpress.com/p/coin-index/index.html?productIds=1005010392221837") == "coin"
    assert detect_source_deal_type_from_url("https://www.aliexpress.com/item/1005010735394749.html?sourceType=620&channel=coin") == "coin_item"
    assert detect_source_deal_type_from_url("https://www.aliexpress.com/item/1005012650111489.html?srcSns=sns_Copy") == "item"
    assert detect_source_deal_type_from_url("https://www.aliexpress.com/ssr/300000512/BundleDeals2?productIds=100500123") == "bundle"
    assert detect_source_deal_type_from_url("https://www.aliexpress.com/item/100500123.html?sourceType=561&channel=superdeal") == "super"

    u_coin_item = await prov.generate_link("https://www.aliexpress.com/item/1005010735394749.html", "1005010735394749", deal_type="coin_item")
    assert "aliexpress.com/item/1005010735394749.html?sourceType=620&channel=coin" in u_coin_item
    u_direct = await prov.generate_link("https://www.aliexpress.com/item/1005012650111489.html", "1005012650111489", deal_type="item")
    assert "aliexpress.com/item/1005012650111489.html?aff_fcid=" in u_direct
    u_coin_hub = await prov.generate_link("https://www.aliexpress.com/item/1005010392221837.html", "1005010392221837", deal_type="coin")
    assert "coin-index" in u_coin_hub


def test_extract_prices_ignores_seller_coupon_typos_and_multipack_counts():
    from app.aliexpress.parser import extract_prices, extract_seller_coupon

    # ZedStore #41535: "احجز قسبمة البائع 5 دولار" typo must NEVER hijack product price 7.3 💵
    zed_41535 = (
        "🔥 الححححححق إحجز قسيمة البائع 5 دولار 🔥\n"
        "غير البلد من الاعدادات أستراليا 🇦🇺\n"
        "⭐️ KOOTION SATA SSD 128GB   7.3\n"
        "💵\n"
        "https://s.click.aliexpress.com/e/_c4cCjEcV\n"
        "احجز قسبمة البائع 5 دولار 🙏\n"
        "كوبون 2/15$ : OTCS02\n"
        "⭐️ KOOTION SATA SSD 256GB   15.5\n"
        "💵\n"
        "كوبون 4/30$ : OTCS04"
    )
    usd, eur = extract_prices(zed_41535)
    assert usd == 7.3
    assert eur == 6.72
    assert extract_seller_coupon(zed_41535) == "5$"

    # BND #51515 / #51541: "السعر 2 حبات : 24$" must NEVER extract "2" as price
    bnd_2pack = "✅ السعر 2 حبات : 24$ 🔥\nhttps://s.click.aliexpress.com/e/_c3TUMgiZ"
    assert extract_prices(bnd_2pack)[0] == 24.0
    bnd_2pack_tatweel = "الـــسعر 2 حبات : 27.3$\nhttps://s.click.aliexpress.com/e/_c2I6oCtf"
    assert extract_prices(bnd_2pack_tatweel)[0] == 27.3

    # Pure seller voucher line without any product price must return (None, None)
    assert extract_prices("احجز قسبمة البائع 5 دولار فقط") == (None, None)




