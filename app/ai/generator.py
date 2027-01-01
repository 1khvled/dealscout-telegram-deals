import html
import re
import hashlib
from typing import Optional, List, Dict
from app.config.settings import settings
from app.utils.logger import logger

FINAL_DAY_BANNER_AR = "<b>اليـــوم الأخيـــر للتخفيضـــات 🚨🚨</b>"


def _get_final_day_banner_ar(
    raw_text: Optional[str] = None,
    coupon_code: Optional[str] = None,
    usd_price: Optional[float] = None,
) -> Optional[str]:
    """Return final-day urgency banner only when an active promo is ending AND this deal depends on it."""
    try:
        from app.aliexpress.promos import promo_tracker
        ending_promo = promo_tracker.is_promo_final_day(raw_text=raw_text)
        if ending_promo and promo_tracker.should_show_final_day_banner(
            ending_promo,
            raw_text=raw_text,
            coupon_code=coupon_code,
            usd_price=usd_price,
        ):
            return FINAL_DAY_BANNER_AR
    except Exception:
        pass
    return None


MASKED_ADMITAD_LABEL = "اضغط هنا للشراء من AliExpress 🛒"


def format_inline_affiliate_link(affiliate_url: str, backup_affiliate_url: Optional[str] = None) -> str:
    """
    Formats an affiliate URL inline (without leading `رابط `):
    - For Admitad URLs: hides the raw rzekl.com URL behind clickable Arabic text,
      and appends `رابط بديل <portals_url>` on the next line when available.
    - For non-Admitad URLs: returns the URL as-is.
    """
    import html as _html
    from app.aliexpress.admitad import is_admitad_link

    if affiliate_url and is_admitad_link(affiliate_url):
        safe_href = _html.escape(affiliate_url, quote=True)
        out = f'<a href="{safe_href}">{MASKED_ADMITAD_LABEL}</a>'
        if backup_affiliate_url and backup_affiliate_url.strip() and backup_affiliate_url.strip() != affiliate_url.strip():
            out += f"\nرابط بديل {backup_affiliate_url.strip()}"
        return out
    return affiliate_url


def format_deal_link_line(affiliate_url: str, backup_affiliate_url: Optional[str] = None) -> str:
    """
    Formats the deal link line(s):
    - For Admitad URLs: hides the raw rzekl.com URL behind clean clickable Arabic text,
      and appends the Portals s.click backup URL right underneath when available.
    - For non-Admitad URLs (Portals / Direct): keeps the clean `رابط <url>` format.
    """
    return f"رابط {format_inline_affiliate_link(affiliate_url, backup_affiliate_url)}"


class DealCaptionGenerator:
    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None):
        self.api_key = api_key or settings.OPENAI_API_KEY
        self.model = model or settings.AI_MODEL

    def _select_smart_hook(
        self,
        title: str,
        usd_price: float,
        has_points_discount: bool,
        has_coupon: bool,
        promo_tag: Optional[str] = None,
        is_price_drop: bool = False,
        is_restock: bool = False,
        raw_text: Optional[str] = None
    ) -> str:
        """
        Generates authentic Algerian Telegram deal channel hooks tailored strictly to the product type.
        Uses natural Algerian expressions matching top deal hunters (ZedStore, Lody, BND) with zero AI cringe.
        """
        h = int(hashlib.md5(title.encode()).hexdigest(), 16)

        # 1. Restock / Return Repost Hook
        if is_restock:
            restock_hooks = [
                "🚨 <b>لي كانو يستناو فيه.. العرض رجع توفر وبنفس السعر الشاب! 🏃‍♂️⚡</b>",
                "⚡ <b>راه رجع توفر بحبات قلال.. اجري قبل ما يخلص الستوك! 🚨🔥</b>",
                "🔥 <b>رجوع التوفر بسعر لافار ممتاز متفوتوهش 🏃‍♂️⚡</b>",
                "⚡ <b>العرض رجع توفر من جديد بكمية محدودة سارعوا! 🚨🔥</b>"
            ]
            return restock_hooks[h % len(restock_hooks)]

        # 2. Price-Drop Arbitrage Hook
        if is_price_drop:
            price_drop_hooks = [
                "📉 <b>السعر زاد طاح كثر من قبل.. همزة حقيقية استغلوها درك! 📉🔥</b>",
                "⚡ <b>هبوط إضافي في السعر.. راهي لافار كثر من المرة لي فاتت! 📉⚡</b>",
                "📉 <b>نزول قوي في السعر.. لافار ممتازة استغلوها قبل ما يرجع السعر! 🔥</b>"
            ]
            return price_drop_hooks[h % len(price_drop_hooks)]

        # 3. Subcategory hooks using category firewall
        from app.ai.category_firewall import (
            is_audio_product,
            is_wearable_product,
            is_tablet_product,
            is_gaming_or_pc_product,
            is_genuine_smartphone,
            is_accessory_product
        )

        # 3.1 Accessories, cables, chargers, stands (Zero 'مواصفات قوية')
        if is_accessory_product(title):
            if usd_price and usd_price < 3.0:
                cheap_hooks = [
                    "⚡ <b>سعر باطل أقل من سومة قهوة.. لافار ممتازة استغلوها 🔥☕</b>",
                    "🔥 <b>سلعة مليحة وبسعر رمزي خاوة متتراطاش 🔥👌</b>",
                    "⚡ <b>لافار ممتازة وسعر باطل نهار اليوم 🔥📦</b>"
                ]
                return cheap_hooks[h % len(cheap_hooks)]
            accessory_hooks = [
                "⚡ <b>سلعة براتيك ومفيدة وسعر باطل نهار اليوم 🔥📦</b>",
                "🔥 <b>همزة مليحة بزاف وسعر رمزي استغلوها 🔥⚡</b>",
                "🌟 <b>تخفيض قوي بسعر باطل متتراطاش 🔥</b>",
                "⚡ <b>عرض اليوم بسعر باطل لافار حقيقية 🔥</b>"
            ]
            return accessory_hooks[h % len(accessory_hooks)]

        # 3.2 Audio, Earphones, IEMs
        if is_audio_product(title):
            audio_hooks = [
                "🎧 <b>عشاق الصوت النقي والبيز.. لافار شابة بزاف 🔥🎧</b>",
                "⚡ <b>سماعات بجودة صوت ممتازة وعزل شباب وسعر باطل 🔥⚡</b>",
                "🔥 <b>تخفيض قوي في عالم السماعات.. صوت نقي بسعر لافار 🎧👌</b>"
            ]
            return audio_hooks[h % len(audio_hooks)]

        # 3.3 Smartwatches
        if is_wearable_product(title):
            watch_hooks = [
                "⌚ <b>عشاق الساعات الذكية.. صفقة شابة ومواصفات ممتازة 🔥⌚</b>",
                "⚡ <b>ساعة ذكية بشاشة نقية وبطارية تشد مليح وبسعر لافار 🔥⚡</b>",
                "🔥 <b>تخفيض قوي في الساعات الذكية بأقوى سعر متاح ⌚👌</b>"
            ]
            return watch_hooks[h % len(watch_hooks)]

        # 3.4 Tablets
        if is_tablet_product(title):
            tablet_hooks = [
                "📱 <b>تابلت عملية للقراية والخدمة بسعر لافار ممتاز 🔥⚡</b>",
                "⚡ <b>تخفيض قوي في أجهزة التابلت بأقوى سعر متاح 🔥📱</b>"
            ]
            return tablet_hooks[h % len(tablet_hooks)]

        # 3.5 Gaming gear & PC Components
        if is_gaming_or_pc_product(title):
            gaming_hooks = [
                "🎮 <b>القيمرز وين راكم.. صفقة قوية في هاد العتاد متتفوتش 🔥⚡</b>",
                "⚡ <b>عتاد قيمنق محترم وسعر لافار أقل من السوق بزااف 🔥🎮</b>",
                "🔥 <b>تخفيض قوي للقيمرز.. أداء ممتاز وسعر باطل 🎮👌</b>"
            ]
            return gaming_hooks[h % len(gaming_hooks)]

        # 3.6 Genuine Smartphones
        if is_genuine_smartphone(title):
            phone_hooks = [
                "📱 <b>صفقة قوية في الهواتف.. مواصفات محترمة وسعر لافار 🔥📱</b>",
                "🔥 <b>هاتف بمواصفات قوية وسعر طايح بزاف مقارنة بسوق البلاد 📱🇩🇿</b>",
                "⚡ <b>عرض لافار ممتاز لعشاق الهواتف متتراطاش 🔥📱</b>"
            ]
            return phone_hooks[h % len(phone_hooks)]

        # 3.7 High-Coin Discount Deals
        if has_points_discount:
            coin_hooks = [
                "🪙 <b>الكوينز دايرين حالة في هاد العرض.. هبوط قوي في السعر 🪙🔥</b>",
                "🪙 <b>تخفيض عملات خارق عبر الرابط.. سعر باطل استغلوه 🪙⚡</b>",
                "🪙 <b>سعر هبال بتخفيض العملات.. لافار حقيقية متتراطاش 🪙👌</b>"
            ]
            return coin_hooks[h % len(coin_hooks)]

        # 4. Realistic Fallback for Miscellaneous Deals
        candidates = [
            "🔥 <b>سلعة شابة وبسعر لافار استغلوها نهار اليوم 🔥⚡</b>",
            "⚡ <b>تخفيض قوي وسعر باطل متتراطاش 🔥</b>",
            "🌟 <b>همزة ممتازة بأفضل سعر متاح حالياً 🔥👌</b>",
            "⚡ <b>عرض اليوم بسعر باطل لافار حقيقية 🔥</b>",
            "🔥 <b>سعر ممتاز لافار نهار اليوم متفوتوهاش 🔥⚡</b>"
        ]
        return candidates[h % len(candidates)]

    def format_coupon_list(
        self,
        coupon_items: List[Dict[str, str]],
        affiliate_url: str,
        promo_name: Optional[str] = None,
        is_restricted_event: bool = False
    ) -> str:
        """
        Builds authentic Algerian coupon bulletin format matching ZedStore & Lody.
        Intelligently differentiates between:
        - Special Restricted Promo Events (Brand Day / eligible landing page only).
        - General Site-Wide Promo Events (Choice Day / 11.11 site-wide booking tutorial).
        """
        is_live = False
        start_day_str = "أول أيام التخفيضات"
        months_ar = {1: "جانفي", 2: "فيفري", 3: "مارس", 4: "أفريل", 5: "ماي", 6: "جوان", 7: "جويلية", 8: "أوت", 9: "سبتمبر", 10: "أكتوبر", 11: "نوفمبر", 12: "ديسمبر"}
        try:
            from app.aliexpress.promos import promo_tracker
            active_promo = promo_tracker.get_active_promo()
            if active_promo:
                is_live = True
                start_day_str = f"{active_promo.start_date.day} {months_ar.get(active_promo.start_date.month, '')}".strip()
                if not promo_name or promo_name == "Party Ready Sale":
                    promo_name = active_promo.name_ar or active_promo.name
            else:
                next_p = promo_tracker.get_next_promo()
                if next_p and next_p[0]:
                    target_promo = next_p[0]
                    if not promo_name or promo_name == "Party Ready Sale":
                        promo_name = target_promo.name_ar or target_promo.name
                    month_name = months_ar.get(target_promo.start_date.month, "")
                    start_day_str = f"{target_promo.start_date.day} {month_name}".strip()
                else:
                    if not promo_name or promo_name == "Party Ready Sale":
                        promo_name = "تخفيضات AliExpress"
        except Exception:
            if not promo_name or promo_name == "Party Ready Sale":
                promo_name = "تخفيضات AliExpress"

        if not is_restricted_event and promo_name and "brand" in promo_name.lower():
            is_restricted_event = True

        if is_restricted_event:
            lines = [
                f"🚨 <b>كوبونات حدث {promo_name}! 🛍️</b>",
                "⏰ <b>تنبيه:</b> الكوبونات شغالة والكميات محدودة.. استغلوا التخفيضات قبل نفادها! 🏃💨",
                "",
                "✅ <b>قـائمة الكوبونـات المعتمدة:</b>",
                ""
            ]
        elif is_live:
            lines = [
                f"📣 <b>كوبونات خاصة بتخفيضات {promo_name}! 🚨🔥</b>",
                "⏰ <b>تنبيه:</b> التخفيضات نشطة الآن والكميات محدودة.. استغلوا الكوبونات قبل نفادها! 🏃💨",
                "",
                "✅ <b>قـائمة الكوبونـات المعتمدة:</b>",
                ""
            ]
        else:
            lines = [
                f"📣 <b>تسريب وحجز كوبونات {promo_name} القادمة! 🚨🔥</b>",
                f"⏰ <b>تنبيه هام:</b> الكوبونات تبدأ العمل وتتفعّل رسمياً يوم <b>{start_day_str} على الساعة 08:00 صباحاً</b> بتوقيت الجزائر 🇩🇿",
                "",
                "✅ <b>قـائمة الكوبونـات المعتمدة:</b>",
                ""
            ]

        for item in coupon_items:
            tier = item.get("tier", "").strip()
            code = item.get("code", "").strip()
            if tier and code:
                tier_clean = tier.replace("$", "").strip()
                lines.append(f"🎟️ <b>كوبون {tier_clean}$ :</b> ⏺ <code>{code}</code>")
            elif code:
                lines.append(f"🎟️ <b>كوبون :</b> ⏺ <code>{code}</code>")

        if is_restricted_event:
            lines.extend([
                "",
                "⚠️ <b>الكوبونات تعمل في بعض المنتجات فقط الموجودة في هذه الصفحة :</b>",
                f"{affiliate_url}",
                "",
                "🪙 <b>بوت مضاعفة تخفيض العملات:</b> @Alilo07BOT",
                "🌐 <b>موقع الصفقات والكوبونات:</b> https://dealscoutdz.vercel.app/",
                "━━━━━━━━━━━━━━━━━",
                "📢 <b>قناة الصفقات الرسمية:</b> @DzAliexpress0"
            ])
        elif is_live:
            lines.extend([
                "",
                "⭕️ <b>طريقة التطبيق:</b> انسخ الكوبون وطبقه مباشرة في صفحة الدفع للاستفادة من التخفيض ✅",
                "🔹 <b>رابط الشراء وتطبيق الكوبونات ⤵️</b>",
                f"{affiliate_url}",
                "",
                "😊 <b>بوت مطور للشراء بأفضل سعر وتخفيض العملات:</b>",
                "👉 t.me/Alilo07BOT",
                "🌐 <b>موقع الصفقات والكوبونات:</b> https://dealscoutdz.vercel.app/",
                "📢 <b>قناة الصفقات الرسمية:</b> @DzAliexpress0"
            ])
        else:
            top_tiers = [
                f"${c.get('tier', '').split('/')[0].replace('$', '').strip()}"
                for c in reversed(coupon_items[-2:])
                if c.get("tier")
            ]
            big_hint = f" ({' ثم '.join(top_tiers)}...)" if top_tiers else ""
            lines.extend([
                "",
                "⭕️ <b>طريقة حجز الكوبونات وتثبيتها في حسابك (طبقوها على 08:00 صباحاً 🔥👌🏽):</b>",
                f"⚠️ <b>ابدأ دائماً بالكوبونات الكبيرة{big_hint}</b> ثم البقية واحداً تلو الآخر باه يبقاو في حسابك طيلة التخفيضات وما يهربلكش الستوك ✅",
                "",
                "🔹 <b>طبقوا الآن كامل الكوبونات على هذا المنتج باه تبقالكم في الحساب ⤵️</b>",
                f"{affiliate_url}",
                "",
                "😊 <b>بوت مطور للشراء بأفضل سعر وتخفيض العملات:</b>",
                "👉 t.me/Alilo07BOT",
                "🌐 <b>موقع الصفقات والكوبونات:</b> https://dealscoutdz.vercel.app/",
                "📢 <b>قناة الصفقات الرسمية:</b> @DzAliexpress0"
            ])

        caption = "\n".join(lines)
        if len(caption) > 1020:
            caption = caption[:1015].rstrip() + "..."
        return caption

    def format_event_campaign(
        self,
        raw_text: str,
        affiliate_url: str
    ) -> str:
        """
        Formats AliExpress official event / warm-up announcements in authentic Algerian style.
        Enforces strict <= 1024 char limit for Telegram photo captions.
        """
        clean_lines = []
        for line in raw_text.splitlines():
            line_str = line.strip()
            if not line_str or "http://" in line_str or "https://" in line_str or "t.me/" in line_str or "COINBOT" in line_str:
                continue
            clean_lines.append(line_str)

        main_content = "\n".join(clean_lines).strip()
        if not main_content:
            main_content = "✨ <b>تخفيضات وكوبونات حصرية بمناسبة انطلاق العروض الجديدة على AliExpress!</b>"
        elif len(main_content) > 550:
            main_content = main_content[:545].rstrip() + "..."

        lines = [
            f"🎉 <b>{main_content}</b>",
            "",
            "🔗 <b>رابط الدخول وتحصيل الكوبونات ⬇️</b>",
            f"{affiliate_url}",
            "",
            "😊 <b>بوت مطور للشراء بأفضل سعر وتخفيض العملات :</b>",
            "👉 t.me/Alilo07BOT",
            "🌐 <b>موقع الصفقات والكوبونات:</b> https://dealscoutdz.vercel.app/",
            "📢 <b>قناة الصفقات الرسمية:</b> @DzAliexpress0"
        ]
        caption = "\n".join(lines)
        if len(caption) > 1020:
            caption = caption[:1015].rstrip() + "..."
        return caption

    def adapt_source_caption(
        self,
        raw_text: str,
        affiliate_url: str,
        bot_username: str = "Alilo07BOT"
    ) -> str:
        """
        Adapts source channel writing (matching @lodydeals) directly, keeping the exact
        language, structure, and tone while safely replacing the affiliate link and competitor bot.
        """
        lines = raw_text.splitlines()
        cleaned_lines = []
        link_replaced = False
        bot_replaced = False

        channel_patterns = [
            r'@lodydeals', r'@zedstoreonline', r'@aniscoupons', r'@megaphonna',
            r'@bnddeals', r'@ecksdeal', r'@pcgamingpart', r'@couponsglobal',
            r't\.me/lodydeals', r't\.me/zedstoreonline', r't\.me/aniscoupons',
            r't\.me/megaphonna', r't\.me/bnddeals'
        ]

        import re
        for line in lines:
            stripped = line.strip()

            # Skip lines that are solely competitor channel advertisements
            if any(re.search(pat, stripped, re.IGNORECASE) for pat in channel_patterns) and not ("s.click" in stripped or "aliexpress" in stripped):
                continue

            # Replace AliExpress product/affiliate link
            if ("s.click.aliexpress.com" in stripped or "aliexpress.com" in stripped) and not link_replaced:
                new_line = re.sub(r'https?://[^\s]+|s\.click\.aliexpress\.com/[^\s]+', affiliate_url, stripped)
                cleaned_lines.append(new_line)
                link_replaced = True
                continue
            elif ("s.click.aliexpress.com" in stripped or "aliexpress.com" in stripped) and link_replaced:
                continue

            # Replace competitor coin bot CTA
            if any(w in stripped.lower() for w in ["bot", "lodycouponsbot", "megasoldebot", "zedcoinsbot"]):
                new_line = re.sub(r'(?:https?://)?t\.me/[A-Za-z0-9_]+bot|@[A-Za-z0-9_]+bot', f"t.me/{bot_username}", stripped, flags=re.IGNORECASE)
                cleaned_lines.append(new_line)
                bot_replaced = True
                continue

            cleaned_lines.append(line)

        # Remove trailing empty lines
        while cleaned_lines and not cleaned_lines[-1].strip():
            cleaned_lines.pop()

        # Make coupon codes copyable with <code> tags (tap-to-copy in Telegram)
        final_lines = []
        for line in cleaned_lines:
            stripped = line.strip()
            if any(w in stripped for w in ["كوبون", "قسيمة", "كود", "قسيمـة", "قسيمــة", "code", "Code"]):
                if "<code>" not in stripped and "`" not in stripped:
                    m = re.search(r'([A-Za-z0-9_-]{4,20})\s*([🔥⚡🎉🚨\.\s]*)$', stripped)
                    if m:
                        code = m.group(1)
                        trailing = m.group(2)
                        if any(c.isalpha() for c in code) or len(code) >= 6:
                            prefix = stripped[:m.start(1)]
                            final_lines.append(f"{prefix}<code>{code}</code>{trailing}")
                            continue
            final_lines.append(line)
        cleaned_lines = final_lines

        result = "\n".join(cleaned_lines).strip()

        # If link wasn't found in text, append it
        if not link_replaced:
            result += f"\nالرابط: {affiliate_url}"

        # If bot CTA wasn't present, append standard Lody CTA
        if not bot_replaced:
            result += f"\n\nلا تنسى استخدام البوت للشراء بأقل الأسعار :\nt.me/{bot_username}"

        return result

    def _format_deterministic(
        self,
        title: str,
        usd_price: float,
        eur_price: float,
        affiliate_url: str,
        coupon_code: str = None,
        seller_coupon: str = None,
        has_points_discount: bool = False,
        country_info: str = None,
        promo_tag: str = None,
        is_price_drop: bool = False,
        is_restock: bool = False,
        coin_url: str = None,
        deal_type: str = "item",
        raw_text: str = None,
        backup_affiliate_url: Optional[str] = None,
    ) -> str:
        clean_title = title.strip() if title else ""
        clean_title = re.sub(r'^(?:✅|🔥|⚡|📦|🛒|⭐️|📌|Ⓜ|📎|🌷|💵|📱|✔️)\s*', '', clean_title).strip()

        # If title is generic or incomplete, try finding the actual model line in raw_text
        if raw_text and (len(clean_title) < 15 or any(w in clean_title for w in ["الوحش", "نسخة", "هاتف", "جديد", "سعر", "باطل", "لافار"])):
            clean_raw_lines = [re.sub(r'ـ', '', l).strip() for l in raw_text.splitlines() if l.strip()]
            for l in clean_raw_lines:
                l_clean = re.sub(r'^(?:✅|🔥|⚡|📦|🛒|⭐️|📌|Ⓜ|📎|🌷|💵|📱|✔️)\s*', '', l).strip()
                if any(b in l.upper() for b in ['REALME', 'REDMI', 'POCO', 'XIAOMI', 'HONOR', 'VIVO', 'ONEPLUS', 'SAMSUNG', 'IQOO', 'INFINIX', 'TECNO', 'ANKER', 'BASEUS', 'UGREEN', 'LENOVO']):
                    clean_title = l_clean
                    break

        # Taskhinat (Warm-up / Add to cart) header detection matching Lody
        taskhinat_header = None
        if raw_text:
            clean_raw = re.sub(r'ـ', '', raw_text)
            warmup_keywords = [
                "أضف للسلة", "اضف للسلة", "أضف إلى السلة", "اضف إلى السلة", "أضف الى السلة", "اضف الى السلة",
                "دير في السلة", "أضف في السلة", "اضف في السلة", "إحفظ المنشور", "احفظ المنشور",
                "البيع يوم", "البيع يبدأ", "العرض يعمل يوم", "نهار التخفيضات", "تسخينات"
            ]
            if any(k in clean_raw for k in warmup_keywords):
                months_pat = (
                    "جانفي|فيفري|مارس|أفريل|ماي|جوان|جويلية|أوت|سبتمبر|أكتوبر|نوفمبر|ديسمبر"
                    "|يناير|فبراير|أبريل|مايو|يونيو|يوليو|أغسطس"
                )
                month_num_map = {
                    "جانفي": 1, "يناير": 1, "فيفري": 2, "فبراير": 2, "مارس": 3,
                    "أفريل": 4, "أبريل": 4, "ماي": 5, "مايو": 5, "جوان": 6, "يونيو": 6,
                    "جويلية": 7, "يوليو": 7, "أوت": 8, "أغسطس": 8, "سبتمبر": 9,
                    "أكتوبر": 10, "نوفمبر": 11, "ديسمبر": 12,
                }
                months_ar = {
                    1: "جانفي", 2: "فيفري", 3: "مارس", 4: "أفريل", 5: "ماي", 6: "جوان",
                    7: "جويلية", 8: "أوت", 9: "سبتمبر", 10: "أكتوبر", 11: "نوفمبر", 12: "ديسمبر",
                }
                date_str = None
                show_header = True
                m_date = re.search(rf'(\d{{1,2}})\s*({months_pat})', clean_raw)
                if m_date:
                    d_num = int(m_date.group(1))
                    m_word = m_date.group(2)
                    m_num = month_num_map.get(m_word)
                    date_str = f"{d_num} {m_word}"
                    if m_num:
                        from datetime import datetime, timezone, timedelta
                        now_dz = datetime.now(timezone(timedelta(hours=1)))
                        try:
                            target_yr = now_dz.year + (1 if (m_num == 1 and now_dz.month == 12) else 0)
                            target_d = datetime(target_yr, m_num, d_num).date()
                            if target_d <= now_dz.date():
                                show_header = False
                        except ValueError:
                            pass
                elif "غداً" in clean_raw or "غدا" in clean_raw:
                    date_str = "غداً"
                else:
                    try:
                        from app.aliexpress.promos import promo_tracker
                        if promo_tracker.get_active_promo():
                            show_header = False
                        else:
                            nxt = promo_tracker.get_next_promo()
                            if nxt and nxt[0]:
                                date_str = f"{nxt[0].start_date.day} {months_ar.get(nxt[0].start_date.month, '')}".strip()
                    except Exception:
                        pass
                if show_header and date_str:
                    taskhinat_header = f"<blockquote>🛒 أضف للسلة البيع {date_str}</blockquote>"

        lines = []

        if taskhinat_header:
            lines.append(taskhinat_header)
            lines.append("")

        final_day_banner = _get_final_day_banner_ar(
            raw_text,
            coupon_code=coupon_code,
            usd_price=usd_price,
        )
        if final_day_banner:
            lines.append(final_day_banner)
            lines.append("")

        is_bundle = (deal_type == "bundle") or bool(
            re.search(r'(?i)\bbundle\b|3\s*قطع|قطع\s*3|عروض\s*3|عرض\s*3|3\s*items|3\s*حبات|3بـ|3\s*بـ|باندل|بندل', raw_text or "")
        )

        # 1. Clean Lody-style hook
        hook = ""
        if raw_text:
            clean_raw_lines = [re.sub(r'ـ', '', l).strip() for l in raw_text.splitlines() if l.strip()]
            for l in clean_raw_lines:
                if any(w in l for w in ["ممتاز", "مواصفات", "باطل", "لافار", "بطارية", "شاشة", "معالج", "متوافق", "FPS", "PUBG"]):
                    if not any(comp in l.lower() for comp in ["zed", "anis", "mega", "bnd", "ecks", "نصاب"]):
                        if not any(w in l for w in ["أضف", "اضف", "السلة", "البيع"]):
                            hook = l
                            break
        if not hook and not taskhinat_header:
            if is_bundle:
                hook = "<blockquote> عروض 3 قطع Bundle ⤵️</blockquote>"
            elif is_restock:
                hook = "⚡ عودة العرض توفر من جديد بكمية محدودة (حبات قلال) 🔥"
            elif is_price_drop:
                hook = "📉 انخفاض ممتاز في السعر 🔥"
            elif usd_price and usd_price < 5.0:
                hook = "سعر ممتاز 🔥"
            elif promo_tag:
                hook = f"تخفيضات {promo_tag} 🔥"

        if hook:
            lines.append(hook)
            lines.append("")

        # 2. Product Title (Lody format: تخفيض لـ ...)
        lines.append(f"تخفيض لـ {clean_title}")

        # 3. Price line (Lody format: السعر : X$ (Y€) 🔥)
        if usd_price and usd_price > 0:
            if eur_price and eur_price > 0:
                lines.append(f"السعر : {usd_price:.2f}$ ({eur_price:.2f}€) 🔥")
            else:
                lines.append(f"السعر : {usd_price:.2f}$ 🔥")

        # 4. Link line (Lody format: masked Admitad + optional Portals backup, or plain رابط ...)
        lines.append(format_deal_link_line(affiliate_url, backup_affiliate_url))

        # Points discount (Lody format: خصم النقاط 🪙)
        if has_points_discount or deal_type == "coin" or (raw_text and any(w in raw_text for w in ["نقاط", "العملات", "عملات", "coins", "coin"])):
            lines.append("خصم النقاط 🪙")

        # 5. Extract and format coupons & vouchers (Strictly copyable <code> tags)
        found_coupon = coupon_code
        found_seller = seller_coupon
        if raw_text:
            clean_raw = re.sub(r'ـ', '', raw_text)
            m_seller = re.search(r'(?:قسيمة البائع|كوبون المتجر|من المتجر)[^\n:]*[:\s]+([A-Za-z0-9_\$]+)', clean_raw)
            if m_seller and not found_seller:
                found_seller = m_seller.group(0).strip()
            m_code = re.search(r'(?:كوبون|كود)[^\n:]*[:\s]+([A-Za-z0-9_-]{4,15})', clean_raw)
            if m_code and not found_coupon:
                found_coupon = m_code.group(1).strip()

        if found_seller and str(found_seller).strip() not in {"0", "0$", "$0", "None", ""}:
            s_val = str(found_seller).strip()
            m_code_s = re.search(r'([A-Za-z0-9_\$]{1,20})\s*$', s_val)
            if m_code_s:
                code = m_code_s.group(1)
                prefix = s_val[:m_code_s.start(1)].strip()
                if not prefix or not any(k in prefix for k in ["قسيمة", "كوبون"]):
                    lines.append(f"كوبون المتجر : <code>{code}</code>")
                else:
                    lines.append(f"{prefix} : <code>{code}</code>" if not prefix.endswith(":") else f"{prefix} <code>{code}</code>")
            elif "قسيمة" in s_val:
                lines.append(s_val)
            else:
                lines.append(f"كوبون المتجر : <code>{s_val}</code>")

        if found_coupon and found_coupon != found_seller:
            clean_code = str(found_coupon).strip()
            lines.append(f"كوبون : <code>{clean_code}</code>")

        # 6. Country setting (Lody format: ضع البلد ... من الإعدادات ...)
        if not country_info and raw_text:
            clean_raw = re.sub(r'ـ', '', raw_text)
            m_country = re.search(r'(?:ضع البلد|خلي البلد|بلد الحساب|أختر بلد)[^\n]+', clean_raw)
            if m_country:
                lines.append(m_country.group(0).strip())
            elif is_bundle:
                lines.append("🇩🇿 ضع البلد الجزائر")
        elif country_info:
            c_str = str(country_info).lower()
            flag = "🇦🇺" if any(k in c_str for k in ["aust", "استراليا", "أستراليا"]) else ("🇨🇦" if any(k in c_str for k in ["can", "كندا"]) else ("🇫🇷" if any(k in c_str for k in ["fr", "فرنسا"]) else "🌍"))
            lines.append(f"ضع البلد {country_info} من الإعدادات {flag}")

        # 7. Authentic Lody Footer
        lines.append("")
        lines.append("لا تنسى استخدام البوت للشراء بأقل الأسعار :")
        lines.append("t.me/Alilo07BOT")

        return "\n".join(lines)

    async def generate(
        self,
        title: str = "",
        usd_price: Optional[float] = None,
        eur_price: Optional[float] = None,
        affiliate_url: str = "",
        coupon_code: Optional[str] = None,
        seller_coupon: Optional[str] = None,
        has_points_discount: bool = False,
        country_info: Optional[str] = None,
        coupon_list: Optional[List[Dict[str, str]]] = None,
        promo_tag: Optional[str] = None,
        is_price_drop: bool = False,
        is_restock: bool = False,
        coin_url: Optional[str] = None,
        raw_text: Optional[str] = None,
        deal_type: str = "item",
        backup_affiliate_url: Optional[str] = None,
    ) -> str:
        """
        Generates authentic Algerian Telegram channel caption.
        """
        if not is_restock and raw_text:
            from app.aliexpress.parser import detect_restock_deal
            is_restock = detect_restock_deal(raw_text)

        if not is_price_drop and raw_text:
            from app.aliexpress.parser import detect_price_drop_deal
            is_price_drop = detect_price_drop_deal(raw_text)

        if coupon_list and len(coupon_list) >= 2:
            is_restricted = False
            if raw_text:
                from app.aliexpress.parser import detect_coupon_event_type
                ev_info = detect_coupon_event_type(raw_text, promo_name=promo_tag)
                is_restricted = ev_info.get("is_restricted", False)
            elif promo_tag and "brand" in promo_tag.lower():
                is_restricted = True
            return self.format_coupon_list(coupon_list, affiliate_url, promo_name=promo_tag, is_restricted_event=is_restricted)

        if (not usd_price or usd_price <= 0) and raw_text and any(k in raw_text for k in ["كوبونات", "تحصيل", "رابط المناسبة", "تخفيضات", "عشوائية", "party ready", "choice day"]):
            return self.format_event_campaign(raw_text, affiliate_url)

        usd_val = usd_price or 0.0
        eur_val = eur_price or round(usd_val * (settings.EUR_USD_RATE or 0.92), 2)
        clean_title = title.strip() if title else "منتج مميز من AliExpress"

        return self._format_deterministic(
            title=clean_title,
            usd_price=usd_val,
            eur_price=eur_val,
            affiliate_url=affiliate_url,
            coupon_code=coupon_code,
            seller_coupon=seller_coupon,
            has_points_discount=has_points_discount,
            country_info=country_info,
            promo_tag=promo_tag,
            is_price_drop=is_price_drop,
            is_restock=is_restock,
            coin_url=coin_url,
            deal_type=deal_type,
            raw_text=raw_text,
            backup_affiliate_url=backup_affiliate_url,
        )

caption_generator = DealCaptionGenerator()


ALIEXPRESS_URL_RE = re.compile(
    r"(?:https?://)?(?:[a-zA-Z0-9_\-]+\.)*aliexpress\.com/\S+",
    re.IGNORECASE
)


def is_symbol_only(line: str) -> bool:
    """Returns True if the line contains NO Arabic letters, Latin letters, or digits."""
    return not bool(re.search(r'[\u0600-\u06FFa-zA-Z0-9]', line))


def normalize_deal_price_line(line: str) -> str:
    """
    Normalizes price lines with USD and optional EUR:
    - Handles 'السعر : 37.05$ (33.08€)'
    - Handles 'السعر : (36.97€) $41.56'
    - Handles 'السعر: $41.56 (36.97€)'
    - Handles 'السعر : 41.56$ (€36.97)'
    - Injects \u200e before euro parentheses so Telegram BiDi RTL never flips the parentheses!
    """
    m_usd = re.search(r'\$[ \t]*(\d+(?:\.\d+)?)|(\d+(?:\.\d+)?)[ \t]*\$', line)
    usd = (m_usd.group(1) or m_usd.group(2)) if m_usd else ""
    m_eur = re.search(r'(\d+(?:\.\d+)?)[ \t]*€|€[ \t]*(\d+(?:\.\d+)?)', line)
    eur = (m_eur.group(1) or m_eur.group(2)) if m_eur else ""

    if usd and eur:
        return f"السعر : {usd}$ \u200e({eur}€) 🔥"
    elif usd:
        return f"السعر : {usd}$ 🔥"
    return line


def modify_deal_hooks_and_phrasing(caption: str) -> str:
    """
    Subtly modifies competitor hooks and phrasing so posts are not obvious identical clones:
    - Adapts local Algerian market comparisons.
    - Rephrases stock and urgency hooks into engaging Algerian shopping dialect.
    - Turns personal review lines into clean bullet points.
    - Refreshes deal title prefixes.
    """
    caption = re.sub(r'سعرو\s*فالبلاد\s*حوالي\s*(\d+)\s*دج', r'سعره في السوق المحلي حوالي \1 دج', caption)
    caption = re.sub(r'سعرو\s*فالسوق\s*حوالي\s*(\d+)\s*دج', r'في محلاتنا راه يدير حوالي \1 دج', caption)
    caption = re.sub(r'الحح+ق\s*المفقود\s*راه\s*هنا', r'فرصة ذهبية قبل نفاد الكمية', caption)
    caption = re.sub(r'راه\s*يـ+ليكيـ+دي', r'تصفية ستوك وتخفيض جنوني', caption)
    caption = re.sub(r'اجـ+ري', r'سارع قبل نهاية العرض والكمية', caption)
    caption = re.sub(r'أقوى\s*هبوط\s*في\s*السعر', r'هبوط تاريخي وممتاز في السعر', caption)
    caption = re.sub(r'الكاسك\s*راه\s*عندي\s*منذ\s*[^\n]+', r'▫️ منتج مجرب ومضمون 100% ✨', caption)
    caption = re.sub(r'جودة\s*صوت\s*ممتازة', r'▫️ نقاوة صوت وجودة عالية 🎵', caption)
    caption = re.sub(r'عزل\s*الضوضاء\s*بشكل\s*احترافي', r'▫️ عزل ضوضاء احترافي فعال ⚡', caption)
    caption = re.sub(r'^تخفيض\s*لـ\s*', r'تخفيض ممتاز لـ ', caption, flags=re.MULTILINE)
    return caption


def merge_floating_emoji_lines(lines: List[str]) -> List[str]:
    """
    Merges any standalone symbol/emoji lines so they never sit alone on empty lines.
    - Bullets (◀️, ▶️, ▫️, ▪️, 🔹, etc.) prepend to the NEXT text line.
    - Emotion/trailing emojis (🔥, 🚨, 💥, etc.) append to the PREVIOUS text line.
    """
    merged = []
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        if not line:
            if merged and merged[-1] != "":
                merged.append("")
            i += 1
            continue

        if is_symbol_only(line):
            if any(b in line for b in ["◀️", "▶️", "▫️", "▪️", "🔹", "🔸", "🔴", "📌", "✅", "🏷️", "📦", "📣", "⚡"]):
                j = i + 1
                while j < len(lines) and not lines[j].strip():
                    j += 1
                if j < len(lines) and lines[j].strip():
                    lines[j] = f"{line} {lines[j].strip()}"
                    i = j
                    continue
                else:
                    i += 1
                    continue
            else:
                k = len(merged) - 1
                while k >= 0 and merged[k] == "":
                    k -= 1
                if k >= 0:
                    if line not in merged[k]:
                        merged[k] = f"{merged[k]} {line}"
                    i += 1
                    continue
                else:
                    j = i + 1
                    while j < len(lines) and not lines[j].strip():
                        j += 1
                    if j < len(lines) and lines[j].strip():
                        lines[j] = f"{lines[j].strip()} {line}"
                        i = j
                        continue

        merged.append(line)
        i += 1
    return merged


def format_lodydeals_caption_1to1(
    raw_text: str,
    affiliate_url: str,
    coupon_code: Optional[str] = None,
    link_mapping: Optional[Dict[str, str]] = None,
    extracted_title: Optional[str] = None,
    deal_type: Optional[str] = None,
    usd_price: Optional[float] = None,
    eur_price: Optional[float] = None,
    backup_affiliate_url: Optional[str] = None,
) -> str:
    """
    Standardizes @lodydeals deals using our unified, high-converting format:
    - Retains Algerian deal layout and hooks, subtly rephrased so it is not an exact copy.
    - Prevents duplicate link lines and BiDi RTL parentheses inversion.
    - Wraps coupon codes in <code> tags and formats store vouchers.
    """
    return format_competitor_to_lody_1to1(
        raw_text=raw_text,
        affiliate_url=affiliate_url,
        coupon_code=coupon_code,
        extracted_title=extracted_title,
        deal_type=deal_type,
        usd_price=usd_price,
        eur_price=eur_price,
        backup_affiliate_url=backup_affiliate_url,
    )


def format_multi_deal_tajmi3at_1to1(
    raw_text: str,
    link_mapping: Dict[str, str],
    backup_link_mapping: Optional[Dict[str, str]] = None,
) -> str:
    """
    Polished Multi-Deal / Tajmi3at Formatter:
    - Merges isolated/floating bullet & emotion emojis onto proper text lines.
    - Fixes BiDi / RTL parentheses and price order inversion.
    - Modifies roundup headers slightly with engaging emojis so it is not an exact copy.
    - Replaces ALL competitor AliExpress URLs with our monetized links from link_mapping.
    - Strips competitor channels & replaces competitor bots with @Alilo07BOT.
    - Wraps coupon codes in <code> tags and formats coupon tiers cleanly.
    - Appends official bot and channel attribution.
    """
    raw_lines = [l.strip() for l in raw_text.splitlines()]
    clean_lines = []

    # Build scheme-insensitive lookup so http://, https://, and bare s.click.aliexpress.com/...
    # ALL map cleanly and a competitor URL can NEVER leak alongside our monetized URL.
    norm_link_map = {}
    norm_backup_map = {}
    mapped_values_bare = set()
    for k, v in (link_mapping or {}).items():
        clean_k = k.rstrip('.,;)"\'')
        bare_k = re.sub(r'^https?://', '', clean_k, flags=re.IGNORECASE).rstrip('/').lower()
        norm_link_map[clean_k.lower()] = v
        norm_link_map[bare_k] = v
        if backup_link_mapping and k in backup_link_mapping and backup_link_mapping[k]:
            norm_backup_map[clean_k.lower()] = backup_link_mapping[k]
            norm_backup_map[bare_k] = backup_link_mapping[k]
        if v:
            mapped_values_bare.add(re.sub(r'^https?://', '', v.rstrip('.,;)"\''), flags=re.IGNORECASE).rstrip('/').lower())

    # 1. Filter competitor mentions and substitute monetized URLs
    last_mapped_url = None
    for line in raw_lines:
        if not line:
            last_mapped_url = None
            clean_lines.append("")
            continue

        # Strip malformed URL-encoded/Arabic tatweel glued onto URLs (e.g. 'http://%D9%80t.me/...' or 'ـt.me/...')
        line = re.sub(r'(?:https?://)?(?:%D9%80|\u0640)+((?:https?://)?(?:t\.me|s\.click))', r'\1', line, flags=re.IGNORECASE)

        # Substitute mapped internal Telegram post links (e.g. t.me/lodydeals/46831 -> https://t.me/DzAliexpress0/3640)
        # BEFORE stripping bare competitor channel promo lines. Always mask Admitad URLs cleanly!
        for orig_u, mapped_u in link_mapping.items():
            if "t.me/" in orig_u.lower() and orig_u in line:
                from app.aliexpress.admitad import is_admitad_link
                if mapped_u and is_admitad_link(mapped_u):
                    safe_href = html.escape(mapped_u, quote=True)
                    clean_label = re.sub(r'[✅🔥📢⬇️]+', '', line.replace(orig_u, '')).strip()
                    if clean_label and len(clean_label) <= 45:
                        line = f'✅ <a href="{safe_href}">{html.escape(clean_label)}</a>'
                    else:
                        line = line.replace(orig_u, format_inline_affiliate_link(mapped_u, norm_backup_map.get(orig_u.lower())))
                else:
                    line = line.replace(orig_u, mapped_u)

        # Clean any leftover tatweel elongation (preserving 'لـ' and 'بـ') and scheme-glued kashida
        if re.fullmatch(r'[\u0640\s]+', line):
            continue
        line = re.sub(r'(^|\s)\u0640+[ \t]*(https?://)', r'\1\2', line)
        line = re.sub(r'(?<![لب])\u0640+', '', line)
        line = re.sub(r'(^|[\s⚡◀️📣✅▫️])\u200f?الـ?\s+(?=[A-Za-z])', r'\1', line)

        # Skip direct competitor channel links & scam disclaimers; drop preceding dangling "من هنا" label
        if any(b in line.lower() for b in ["t.me/lodydeals", "t.me/ecksdeal", "t.me/zedstoreonline", "t.me/aniscoupons", "t.me/bnddeals"]):
            while clean_lines and not clean_lines[-1]:
                clean_lines.pop()
            if clean_lines and re.search(r'(?:من\s*هنا+|هنا\s*⤵️|هنا)\s*$', re.sub(r'\u0640+', '', clean_lines[-1])):
                clean_lines.pop()
            continue
        if any(w in line.lower() for w in ["ابلوكيه", "نصاب", "zed store", "zedstore"]):
            continue
        if "لا تنسى استخدام البوت" in line or "استخدام البوت للشراء" in line:
            continue

        # Rewrite competitor channel mentions
        line = re.sub(r'@(?:lodydeals|ECKSDEAL|zedstoreonline|aniscoupons|bnddeals)', '@DzAliexpress0', line, flags=re.IGNORECASE)

        # Replace competitor bot mentions
        competitor_bot_keywords = [
            "lodycouponsbot", "ecksdealsbot", "zedstoresve_bot", "zedstorebot", "coinsdiscountbot",
            "anisbot", "bndbot", "pcgamingbot", "couponsbot", "ecksbot", "lodybot", "zedbot",
            "dzgamingcoinbot", "bnd_hot_deals_coins_bot"
        ]
        if any(b in line.lower() for b in competitor_bot_keywords):
            clean_lines.append("https://t.me/Alilo07BOT")
            continue

        # Replace AliExpress URLs with verified monetized links (single scheme-insensitive pass)
        urls = ALIEXPRESS_URL_RE.findall(line)
        if urls:
            skip_dup_line = False
            for u in urls:
                clean_u = u.rstrip('.,;)"\'')
                bare_u = re.sub(r'^https?://', '', clean_u, flags=re.IGNORECASE).rstrip('/').lower()
                new_u = norm_link_map.get(clean_u.lower()) or norm_link_map.get(bare_u)
                if new_u:
                    if bare_u == last_mapped_url and line.strip() == clean_u:
                        skip_dup_line = True
                        break
                    last_mapped_url = bare_u
                    backup_u = norm_backup_map.get(clean_u.lower()) or norm_backup_map.get(bare_u)
                    formatted_u = format_inline_affiliate_link(new_u, backup_u)
                    line = line.replace(u, formatted_u)
                elif bare_u in mapped_values_bare:
                    # Already our own mapped affiliate URL (e.g. substituted from t.me/ post link)
                    if bare_u == last_mapped_url and line.strip() == clean_u:
                        skip_dup_line = True
                        break
                    last_mapped_url = bare_u
                elif "s.click.aliexpress.com" in bare_u and norm_link_map:
                    # Never emit an unmapped competitor shortlink verbatim
                    line = line.replace(u, "").strip()
            if skip_dup_line or not line:
                continue

        clean_lines.append(line)

    # 2. Merge floating/isolated emojis so they never sit alone on empty lines
    merged_lines = merge_floating_emoji_lines(clean_lines)

    # 2b. Rejoin orphaned currency symbols ('273\n💲' -> '273$') and repair emoji-corrupted
    # brand section headers (e.g. custom <tg-emoji> brand logos falling back to ❤️❤️❤️🔤 / 📱📱📱)
    _KNOWN_TAJMI3A_BRANDS = (
        "HONOR", "Realme", "OnePlus", "OPPO", "VIVO", "iQOO", "Xiaomi",
        "Redmi", "POCO", "Samsung", "Apple", "iPhone", "Nothing", "Infinix", "Tecno",
    )
    normalized_lines: List[str] = []
    idx = 0
    while idx < len(merged_lines):
        cur = merged_lines[idx].strip()
        # Collapse '273' + '💲' / '$' on next line
        if (
            re.fullmatch(r'\d+(?:[.,]\d+)?', cur)
            and idx + 1 < len(merged_lines)
            and merged_lines[idx + 1].strip() in ("💲", "$", "€")
        ):
            sym = "$" if merged_lines[idx + 1].strip() == "💲" else merged_lines[idx + 1].strip()
            normalized_lines.append(f"{cur}{sym}")
            idx += 2
            continue
        normalized_lines.append(merged_lines[idx])
        idx += 1

    # Collapse <ItemTitle>\n<URL> [Price] (when title has no price and URL isn't a standalone 'رابط ...' line)
    collapsed_lines: List[str] = []
    i = 0
    while i < len(normalized_lines):
        cur = normalized_lines[i].strip()
        # Fix broken brand section headers like '✅ هواتف علامة ❤️ ❤️ ❤️ 🔤' or '✅ هواتف علامة 📱 📱 📱 📱'
        if "علامة" in cur and (not re.search(r'[A-Za-z]{2,}', cur)):
            inferred_brand = None
            for look in range(i + 1, min(i + 5, len(normalized_lines))):
                cand_low = normalized_lines[look].lower()
                for b in _KNOWN_TAJMI3A_BRANDS:
                    if re.search(rf'\b{re.escape(b.lower())}\b', cand_low):
                        inferred_brand = b
                        break
                if inferred_brand:
                    break
            if inferred_brand:
                if collapsed_lines and collapsed_lines[-1] != "":
                    collapsed_lines.append("")
                collapsed_lines.append(f"📱 <b>هواتف {inferred_brand}</b>")
                i += 1
                continue
        if re.match(r'^(?:✅|📱)?\s*هواتف\s+علامة\s+([A-Za-z0-9+]+)\b', cur):
            m_br = re.match(r'^(?:✅|📱)?\s*هواتف\s+علامة\s+([A-Za-z0-9+]+)\b', cur)
            if collapsed_lines and collapsed_lines[-1] != "":
                collapsed_lines.append("")
            collapsed_lines.append(f"📱 <b>هواتف {m_br.group(1)}</b>")
            i += 1
            continue

        # Check clickable-title pattern:
        # Line i:   '✅ Honor X80 pro max' (has product title, no URL, no price, not 'تخفيض لـ' / 'رابط')
        # Line i+1: 'https://t.me/DzAliexpress0/4615' or 'https://s.click.aliexpress.com/...' [optional price]
        # Line i+2 (optional): '273$' or '273💲' or '273'
        next_line = normalized_lines[i + 1].strip() if i + 1 < len(normalized_lines) else ""
        is_title_cand = (
            bool(cur)
            and re.search(r'[A-Za-z0-9\u0600-\u06FF]{3,}', cur)
            and "http" not in cur.lower()
            and "t.me/" not in cur.lower()
            and not re.search(r'[$💲€]|تخفيض\s*ل|عرض\s*ل|السعر|⤵️|رابط|بوت|إضغط|اضغط|تجميعة', cur)
        )
        m_next_url = re.match(
            r'^(https://(?:t\.me/DzAliexpress0/\d+|s\.click\.aliexpress\.com/\S+))(?:\s+(.*))?$',
            next_line,
            re.IGNORECASE,
        )
        if is_title_cand and m_next_url:
            item_url = m_next_url.group(1).strip()
            trailing = (m_next_url.group(2) or "").strip()
            step = 2
            price_tok = ""
            if trailing:
                m_p = re.search(r'(\d+(?:[.,]\d+)?)\s*[$💲€]?', trailing)
                if m_p:
                    price_tok = f"{m_p.group(1)}$" if "€" not in trailing else f"{m_p.group(1)}€"
            elif i + 2 < len(normalized_lines):
                p_cand = normalized_lines[i + 2].strip()
                m_p2 = re.fullmatch(r'(\d+(?:[.,]\d+)?)\s*([$💲€])?', p_cand)
                if m_p2:
                    sym2 = "€" if m_p2.group(2) == "€" else "$"
                    price_tok = f"{m_p2.group(1)}{sym2}"
                    step = 3
            m_bullet = re.match(r'^([✅◀️🔹🔸▪️▫️⚡]+)\s*(.+)$', cur)
            bullet = m_bullet.group(1) if m_bullet else "✅"
            raw_item_title = (m_bullet.group(2) if m_bullet else cur).strip()
            safe_item_title = html.escape(raw_item_title)
            price_suffix = f" — <b>{price_tok}</b>" if price_tok else ""
            collapsed_lines.append(f'{bullet} <a href="{item_url}">{safe_item_title}</a>{price_suffix}')
            i += step
            continue

        collapsed_lines.append(normalized_lines[i])
        i += 1

    # Also format standalone final-day urgency line nicely
    final_collapsed: List[str] = []
    for ln in collapsed_lines:
        if "اليوم الأخير للتخفيضات" in re.sub(r'\u0640+', '', ln) and not ln.strip().startswith("<b>"):
            final_collapsed.append("<b>اليـــوم الأخيـــر للتخفيضـــات 🚨🚨</b>")
        else:
            final_collapsed.append(ln)

    caption = "\n".join(final_collapsed)

    # 3. Clean up version prices (e.g. 'بـ : $43.7' -> 'بسعر: 43.7$ 🔥')
    caption = re.sub(r'بـ[ \t]*:[ \t]*\$[ \t]*(\d+(?:\.\d+)?)', r'بسعر: \1$ 🔥', caption)
    caption = re.sub(r'بـ[ \t]*:[ \t]*(\d+(?:\.\d+)?)[ \t]*\$', r'بسعر: \1$ 🔥', caption)

    # 4. Fix BiDi inverted price parentheses: 'السعر : (36.97€) $41.56' -> 'السعر : 41.56$ \u200e(36.97€) 🔥'
    caption = re.sub(r'السعر[ \t]*:[^\n]+', lambda m: normalize_deal_price_line(m.group(0)), caption)

    # 5. Fix coupon format and wrap in code tags (collapse tatweel in 'كوبون' only, keep 'لـ' intact)
    caption = re.sub(r'كوب\u0640+ون', 'كوبون', caption)
    caption = re.sub(r'\$(\d+/\d+)', r'\1$', caption)
    caption = re.sub(
        r'(?:🎟️|🎫|📎)?[ \t]*كوبون[ \t]*(\d+/\d+\$?)[ \t]*:[ \t]*([A-Za-z0-9_-]+)[ \t]*(?:📎|🎟️|🎫)?',
        r'🎟️ كوبون \1 : <code>\2</code>',
        caption,
    )
    code_matches = re.findall(r"\b([A-Z0-9]{4,12})\b", caption)
    for c in code_matches:
        if any(c.startswith(prefix) for prefix in ["OTD", "OTS", "AE", "AL", "DZ", "FR", "SUN", "ESD", "IFP", "BEST"]) and any(ch.isdigit() for ch in c):
            caption = re.sub(rf"(?<!<code>)\b{c}\b(?!</code>)", f"<code>{c}</code>", caption)

    # 6. Fix store coupon format & clean up stray '🔸 🔸 t.me/Alilo07BOT' / leading dots
    caption = re.sub(r'(?<!🎫[ \t])(?:احجز|اجمع|إحجز|حصّل|حصل)\s*(?:قسيمة\s*(?:البائع|المتجر))\s*:?\s*\$?\s*(\d+(?:\.\d+)?)\s*\$?', r'🎫 احجز قسيمة البائع: \1$', caption)
    caption = re.sub(r'^(?:[🔸🔹•\.\-\s]*)(?:https?://)?t\.me/Alilo07BOT.*$', '🤖 بوت تخفيض النقاط: https://t.me/Alilo07BOT', caption, flags=re.MULTILINE | re.IGNORECASE)
    caption = re.sub(r'^[\.\s]+(?=[\u0600-\u06FF])', '', caption, flags=re.MULTILINE)
    # Tighten blank lines inside a single item block (between title, price, and its link)
    caption = re.sub(r'\n{2,}(?=(?:السعر|قسيمة|🎫|🎟️|رابط|https?://))', '\n', caption)

    # 7. Modify generic roundup header slightly with engaging styling
    caption = re.sub(r'^(?:أفضل|افضل)\s+(?:العروض\s+في\s+|عروض\s+)التخزين\s+SSD.*', r'🔥 <b>أقوى عروض وحدات التخزين SSD</b> 💥\n', caption, flags=re.MULTILINE)
    caption = re.sub(
        r'^(?:أفضل|افضل)\s+(?:العروض\s+في\s+|عروض\s+)(.*?)[ \t]*[🔥🚨💥✨⚡]*$',
        r'🔥 <b>أقوى عروض \1</b> 💥\n',
        caption,
        flags=re.MULTILINE,
    )

    # 8. Separate product blocks with a blank line before ◀️ / 📣 / ⚡ / non-compact ✅ lines and before bot footer
    caption = re.sub(r'([^\n])\n((?:◀️|📣|⚡|(?:✅(?![^\n]*<a\s+href=)))[^\n]+)', r'\1\n\n\2', caption)
    caption = re.sub(r'([^\n])\n(🤖\s*بوت تخفيض النقاط:)', r'\1\n\n\2', caption)

    # 9. Ensure official footer attribution (post links like t.me/DzAliexpress0/1234 don't satisfy the channel footer)
    has_channel_footer = bool(
        "@DzAliexpress0" in caption
        or re.search(r't\.me/DzAliexpress0(?:$|\s)', caption, re.IGNORECASE)
    )
    if "Alilo07BOT" not in caption:
        caption += "\n\n🤖 بوت تخفيض النقاط: @Alilo07BOT\nhttps://t.me/Alilo07BOT"
    if not has_channel_footer:
        caption += "\n\nقناة التيليغرام للمزيد من العروض : @DzAliexpress0\nhttps://t.me/DzAliexpress0"

    # Deduplicate repeated emojis on the same line (e.g. 🔥 🔥 -> 🔥)
    for em in ["🔥", "🚨", "💥", "✨", "⚡"]:
        caption = re.sub(rf"(?:{em}[ \t]*)+{em}", em, caption)

    caption = re.sub(r'\n{3,}', '\n\n', caption)
    return caption.strip()


def format_coupon_claim_caption(raw_text: str, link_mapping: Dict[str, str]) -> str:
    """
    Standardizes Coupon Center / Restock announcements into our high-converting channel post:
    - Native blockquote header indicating coupon return & replenishment
    - Algeria country setup instruction
    - Direct monetized links using our official affiliate tags
    - Clear pro-tip to collect all coupons before stock runs out
    - Bot & Channel footer attribution with zero competitor links
    """
    monetized_urls = []
    for raw_u, aff_u in link_mapping.items():
        if aff_u and aff_u not in monetized_urls:
            monetized_urls.append(aff_u)

    if not monetized_urls:
        monetized_urls = ["https://s.click.aliexpress.com/e/_c3OOlDBD"]

    promo_label = "تخفيضات AliExpress"
    try:
        from app.aliexpress.promos import promo_tracker
        active_p = promo_tracker.get_active_promo()
        if active_p:
            promo_label = active_p.name_ar or active_p.name
    except Exception:
        pass

    lines = [
        "<blockquote>🔥 <b>تجدد الكوبونات وتوفرها رسمياً الآن! سارعوا بالحجز ⤵️</b></blockquote>",
        "",
        f"تتوفر الكوبونات الآن لحسابات الجزائر بكميات محدودة جداً ضمن فعاليات {promo_label}! ⏰",
        "",
        "🇩🇿 <b>ضع البلد الجزائر</b> من إعدادات التطبيق قبل الدخول للرابط.",
        "",
        "🎟️ <b>رابط صفحة حجز وجمع الكوبونات المباشر:</b>",
        f"👉 {monetized_urls[0]}"
    ]

    if len(monetized_urls) > 1:
        lines.extend([
            "",
            "🔥 <b>رابط آخر لأقوى الصفقات والتخفيضات:</b>",
            f"👉 {monetized_urls[1]}"
        ])

    lines.extend([
        "",
        "💡 ادخلوا للرابط وقوموا بتحصيل (Collect) لجميع الكوبونات فوراً لتثبيتها في حساباتكم قبل نفاد الكمية! ⚡",
        "",
        "لا تنسى استخدام البوت للشراء بأقل الأسعار ومضاعفة خصم العملات :",
        "https://t.me/Alilo07BOT",
        "",
        "قناة التليغرام للمزيد من العروض : @DzAliexpress0",
        "https://t.me/DzAliexpress0"
    ])

    return "\n".join(lines).strip()


def format_competitor_to_lody_1to1(raw_text: str, affiliate_url: str, coupon_code: Optional[str] = None, extracted_title: Optional[str] = None, deal_type: Optional[str] = None, usd_price: Optional[float] = None, eur_price: Optional[float] = None, backup_affiliate_url: Optional[str] = None) -> str:
    """
    Transforms incoming posts from ANY monitored channel (Lodydeals, ECKSDEAL, ZedStore, AnisCoupons, BNDDeals)
    into our clean, standardized, high-converting deal format:
      [Optional Modified Hook / Specs]

      تخفيض ممتاز لـ [Title]
      السعر : [Price]$ ‎([EUR]€) 🔥
      رابط [Affiliate URL]
      🎫 احجز قسيمة البائع: [Store Coupon]$
      🎟️ كوبون [Tier]$ : <code>[Code]</code>
      ضع البلد [Country] من الإعدادات [Flag]
      خصم النقاط 🪙

      لا تنسى استخدام البوت للشراء بأقل الأسعار :
      https://t.me/Alilo07BOT

      قناة التيليغرام للمزيد من العروض : @DzAliexpress0
      https://t.me/DzAliexpress0
    """
    clean_raw = re.sub(r'@[A-Za-z0-9_]+', '', raw_text)
    clean_raw = re.sub(r'https?://t\.me/(?!Alilo07BOT|DzAliexpress0)[A-Za-z0-9_]+', '', clean_raw)
    clean_raw = re.sub(r't\.me/(?!Alilo07BOT|DzAliexpress0)[A-Za-z0-9_]+', '', clean_raw)
    clean_raw = re.sub(r'ـ', '', clean_raw)

    # Check if deal is a Bundle deal (Choice 3/4 items)
    is_bundle = (deal_type == "bundle") or bool(
        re.search(r'(?i)\bbundle\b|3\s*قطع|قطع\s*3|عروض\s*3|عرض\s*3|3\s*سلع|3\s*items|3\s*حبات|3بـ|3\s*بـ|باندل|بندل|حزم\s*التوفير|حزمة\s*التوفير|300000512|sourcetype=562', raw_text or "")
        or re.search(r'300000512|sourcetype=562|bundledeals', affiliate_url or "", re.I)
    )

    bundle_header = ""
    if is_bundle:
        if re.search(r'4\s*قطع|ضع\s*4|4\s*items', raw_text or ""):
            bundle_header = "<blockquote> عروض 4 قطع Bundle ⤵️</blockquote>"
        else:
            bundle_header = "<blockquote> عروض 3 قطع Bundle ⤵️</blockquote>"

    # 0. Hook Extraction & Phrasing Modification
    hook = bundle_header or ""
    for l in clean_raw.splitlines():
        l_str = l.strip()
        if not l_str:
            continue
        if any(w in l_str.lower() for w in [
            "تخفيض", "عرض", "السعر", "prix", "price", "http", "t.me", "كوبون", "كود", "قسيمة",
            "البلد", "النقاط", "عملات", "بوت", "bot", "تتبع", "مطور", "قناة", "اشترك", "متابعين",
            "تليجرام", "تيليجرام", "لي يراسلك", "ابلوكيه", "نصاب", "شراء بأفضل", "تتبع الطرود",
            "telegram", "channel", "groupe", "group", "admin", "contact"
        ]):
            continue
        if any(w in l_str for w in ["فالبلاد", "السوق", "محلي", "بطارية", "شاشة", "معالج", "كاميرا", "صوت", "عزل", "نزول", "هبوط", "تصفية", "باطل", "لافار", "فرصة", "أقوى", "اقوى"]):
            mod = modify_deal_hooks_and_phrasing(l_str)
            cleaned_hook = re.sub(r'^[🚨🔥⚡✨💥\:\-\|\t\s\.]+|[🚨🔥⚡✨💥\:\-\|\t\s]+$', '', mod).strip()
            cleaned_hook = re.sub(r'[\:\-\|\t]+', ' ', cleaned_hook).strip()
            if len(cleaned_hook) >= 4:
                if "دج" in cleaned_hook:
                    hook = f"{cleaned_hook} 🚨"
                else:
                    hook = f"{cleaned_hook} 🔥"
                break

    # 1. Title Extraction & Sanitization
    def _sanitize_title(t: str) -> str:
        if not t:
            return "AliExpress Deal"
        t = re.sub(r'^[🚨🔥⚡⭐⭐️✅💎🎫🎟️📎🔗🔸▪️🔹❗️😮😍🙏🌷\-\s:\.]+', '', t).strip()
        t = re.sub(r'^(?:ال|الـ)\s+(?=[A-Za-z])', '', t).strip()
        t = re.sub(r'\s+بـ?\s*\d+(?:[\.,]\d+)?\s*$', '', t).strip()
        t = re.sub(r'[\$€💵].*$', '', t).strip()
        for sep in [' – ', ' — ', ' | ', ' - ', ' –', ' —', ' |']:
            if sep in t:
                part = t.split(sep)[0].strip()
                if len(part) >= 10:
                    t = part
                    break
        if len(t) > 55:
            words = t.split()
            res = []
            cur = 0
            for w in words:
                if cur + len(w) + 1 > 55:
                    break
                res.append(w)
                cur += len(w) + 1
            t = " ".join(res)
        t = re.sub(r'[\s\-–—|،,\.]+(?:وال?|أو|مع|في|لـ?|بـ?)?$', '', t).strip(' -–—|،,.')
        if "USB/XL" in t and "USB/XLR" not in t:
            t = t.replace("USB/XL", "USB/XLR")
        return t or "AliExpress Deal"

    title = extracted_title or ""
    if not title:
        try:
            from app.aliexpress.parser import extract_clean_title
            title = extract_clean_title(clean_raw) or ""
        except Exception:
            title = ""
    if not title:
        for l in clean_raw.splitlines():
            l_str = l.strip()
            if any(w in l_str for w in ["تخفيض ل", "عرض ل", "تخفيض لـ", "تخفيض ممتاز لـ", "تخفيض قوي لـ"]):
                title = re.sub(r'.*(?:تخفيض|خفيض|عرض)\s*(?:ممتاز|قوي|خاص)?\s*لـ*[\s:]*', '', l_str).strip()
                break
    if not title:
        for l in clean_raw.splitlines():
            l_str = l.strip()
            if re.search(r'[A-Za-z0-9]', l_str) and not any(kw in l_str.lower() for kw in ["https", "t.me", "السعر", "كوبون", "كود", "قسيمة", "الرابط", "البوت", "قناة", "اعدادات", "إعدادات", "بلد"]):
                cleaned = re.sub(r'^[🚨🔥⚡⭐⭐️✅💎🎫🎟️📎🔗🔸▪️🔹❗️😮😍🙏🌷\-\s:]+', '', l_str).strip()
                cleaned = re.sub(r'(?:💰|💵|السعر|prix|price|[\$€]).*$', '', cleaned).strip()
                if len(cleaned) >= 3:
                    title = cleaned
                    break

    title = _sanitize_title(title)

    # 2. Price Extraction (USD & EUR with BiDi isolation)
    # Prefer the price verified by ProductExtractor. Re-scraping the raw text here
    # used to pick the 3-piece bundle total ("3 قطع 16.5$") instead of the
    # per-piece price ("4.1") that the caption validator expects.
    m_usd = re.search(r'(?:السعر|السعــــر|السعـر|Prix|💰|💵)\s*💲?\s*:?\s*\$?\s*(\d+(?:\.\d+)?)\s*\$?', clean_raw, re.I)
    if not m_usd:
        m_usd = re.search(r'(\d+(?:\.\d+)?)\s*\$', clean_raw)
    price_str = f"{usd_price:g}" if usd_price is not None else (m_usd.group(1) if m_usd else "")

    m_eur = re.search(r'(\d+(?:\.\d+)?)[ 	]*€|€[ 	]*(\d+(?:\.\d+)?)', clean_raw)
    eur_str = f"{eur_price:.2f}" if eur_price is not None else ((m_eur.group(1) or m_eur.group(2)) if m_eur else "")

    # Bundle posts quote both a 3-piece total and a per-piece price — keep both.
    bundle_total = ""
    if is_bundle:
        m_total = re.search(r'(?:ثلاث|3)\s*قطع[^\n\d]{0,24}(\d+(?:\.\d+)?)\s*\$', clean_raw)
        if m_total:
            bundle_total = m_total.group(1)

    # Preserve variant/capacity label from the price line (e.g. "سعر نسخة 256 جيغا : 15.5$")
    # when it is not already present in the extracted title.
    variant_match = re.search(
        r'(?:سعر|السعر)\s+(نسخة\s+[^\n:$]{2,35}?)\s*:',
        clean_raw,
        re.I,
    )
    variant_label = variant_match.group(1).strip() if variant_match else ""
    if variant_label:
        cap_digits = re.search(r'(\d+)\s*(?:جيغا|جيجا|gb|tb)', variant_label, re.I)
        already_in_title = bool(cap_digits and re.search(rf'\b{cap_digits.group(1)}\s*(?:gb|tb|جيغا|جيجا)\b', title, re.I))
        if not already_in_title and variant_label.lower() not in title.lower():
            title = f"{title} ({variant_label})"

    price_line = ""
    if price_str:
        suffix = ""
        if bundle_total:
            try:
                if abs(float(bundle_total) - float(price_str)) > 0.01:
                    suffix = f" (3 قطع بـ {bundle_total}$)"
            except ValueError:
                pass
        if eur_str:
            price_line = f"السعر : {price_str}${suffix} ‎({eur_str}€) 🔥"
        else:
            price_line = f"السعر : {price_str}${suffix} 🔥"

    # 3. Store Coupon (قسيمة البائع) — preserve optional voucher code (e.g. "قسيمة البائع 45$ LJK947C")
    store_coupon = ""
    m_store = re.search(
        r'(?:قسيمة\s*البائع|قسيمــة\s*البــائع|قسيمة\s*المتجر|قسيمة\s*بائع|قسيمة\s*متجر)'
        r'[^\n\d]*(\$?\d+(?:\.\d+)?\$?)(?:[ \t]+([A-Z0-9]{4,14}))?',
        clean_raw,
    )
    if m_store:
        sc_val = re.sub(r'[\$ ]', '', m_store.group(1).strip())
        sc_code = (m_store.group(2) or "").strip()
        from app.aliexpress.parser import is_competitor_branded_code
        if sc_code and not is_competitor_branded_code(sc_code):
            store_coupon = f"🎫 احجز قسيمة البائع: {sc_val}$ <code>{sc_code}</code>"
        else:
            store_coupon = f"🎫 احجز قسيمة البائع: {sc_val}$"

    # 4. Promo Coupon
    code = coupon_code or ""
    if not code:
        m_code = re.search(r'(?:كوبون|كود)[^\n:]*[:\s]+([A-Za-z0-9_-]{4,15})', clean_raw)
        if m_code:
            cand = m_code.group(1).strip()
            if any(cand.startswith(p) for p in ["OTD", "AE", "AL", "DZ", "FR", "SUN", "ESD", "IFP", "BEST"]):
                code = cand

    tier_m = re.search(r'(?:كوبون|كود|قسيمة)\s*(\$?\d+\s*/\s*\$?\d+\$?|\d+\$\s*/\s*\d+\$?)', clean_raw)
    tier_str = ""
    if tier_m:
        raw_tier = re.sub(r'[\$ ]', '', tier_m.group(1).strip())
        tier_str = f" {raw_tier}$"

    # 5. Country Setting
    country = ""
    if any(k in clean_raw for k in ["كندا", "canada"]):
        country = "ضع البلد كندا من الإعدادات 🇨🇦"
    elif any(k in clean_raw for k in ["استراليا", "أستراليا", "australia"]):
        country = "ضع البلد استراليا من الإعدادات 🇦🇺"
    elif any(k in clean_raw for k in ["السعودية", "saudi"]):
        country = "ضع البلد السعودية من الإعدادات 🇸🇦"
    elif any(k in clean_raw for k in ["فرنسا", "france"]):
        country = "ضع البلد فرنسا من الإعدادات 🇫🇷"
    elif any(k in clean_raw for k in ["كوريا", "korea"]):
        country = "ضع البلد كوريا من الإعدادات 🇰🇷"
    elif any(k in clean_raw for k in ["أمريكا", "امريكا", "usa"]):
        country = "ضع البلد أمريكا من الإعدادات 🇺🇸"
    elif any(k in clean_raw for k in ["البرازيل", "brazil"]):
        country = "ضع البلد البرازيل من الإعدادات 🇧🇷"
    elif any(k in clean_raw for k in ["الجزائر", "algeria"]) or "ضع البلد الجزائر" in clean_raw or is_bundle:
        country = "🇩🇿 ضع البلد الجزائر"

    # 6. Coins (Bundle deals do not use coin discount unless explicitly stated)
    has_coins = bool(re.search(r'(?:العملات|عملات|نقاط|coins)', clean_raw, re.I)) if not is_bundle else False

    final_day_banner = _get_final_day_banner_ar(
        clean_raw,
        coupon_code=code or coupon_code,
        usd_price=usd_price,
    )

    lines = []
    if final_day_banner and "الأخير" not in hook and "آخر يوم" not in hook:
        lines.append(final_day_banner)
        lines.append("")
    if hook:
        lines.append(hook)
        lines.append("")
    lines.append(f"تخفيض ممتاز لـ {title}")
    if price_line:
        lines.append(price_line)
    lines.append(format_deal_link_line(affiliate_url, backup_affiliate_url))
    if store_coupon:
        lines.append(store_coupon)
    if code:
        lines.append(f"🎟️ كوبون{tier_str} : <code>{code}</code>")
    if country:
        lines.append(country)
    if has_coins:
        lines.append("خصم النقاط 🪙")

    lines.append("")
    lines.append("لا تنسى استخدام البوت للشراء بأقل الأسعار :")
    lines.append("https://t.me/Alilo07BOT")
    lines.append("")
    lines.append("قناة التيليغرام للمزيد من العروض : @DzAliexpress0")
    lines.append("https://t.me/DzAliexpress0")

    return "\n".join(lines).strip()

def format_ecksdeal_caption_1to1(
    raw_text: str,
    affiliate_url: str,
    coupon_code: Optional[str] = None,
    extracted_title: Optional[str] = None,
    deal_type: Optional[str] = None,
    usd_price: Optional[float] = None,
    eur_price: Optional[float] = None,
    backup_affiliate_url: Optional[str] = None,
) -> str:
    return format_competitor_to_lody_1to1(
        raw_text=raw_text,
        affiliate_url=affiliate_url,
        coupon_code=coupon_code,
        extracted_title=extracted_title,
        deal_type=deal_type,
        usd_price=usd_price,
        eur_price=eur_price,
        backup_affiliate_url=backup_affiliate_url,
    )
