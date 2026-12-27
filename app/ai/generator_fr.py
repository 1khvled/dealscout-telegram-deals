import re
import hashlib
import html
from typing import Optional, List, Dict
from app.config.settings import settings
from app.utils.logger import logger


MASKED_ADMITAD_LABEL_FR = "Cliquez ici pour acheter sur AliExpress 🛒"


def format_fr_link_block(affiliate_url: str, backup_affiliate_url: Optional[str] = None) -> str:
    import html as _html
    from app.aliexpress.admitad import is_admitad_link

    if affiliate_url and is_admitad_link(affiliate_url):
        safe_href = _html.escape(affiliate_url, quote=True)
        out = f'<a href="{safe_href}">{MASKED_ADMITAD_LABEL_FR}</a>'
        if backup_affiliate_url and backup_affiliate_url.strip() and backup_affiliate_url.strip() != affiliate_url.strip():
            out += f"\n🔗 Lien alternatif : {backup_affiliate_url.strip()}"
        return out
    return affiliate_url


class FranceDealCaptionGenerator:
    """
    Generates authentic, high-converting French deal and coupon captions
    for AliExpress France & Europe (France, Spain, Italy) shoppers and the @francedealsdz channel.
    """

    def _select_smart_hook(
        self,
        title: str,
        eur_price: float,
        has_points_discount: bool,
        has_coupon: bool,
        is_price_drop: bool = False,
        is_restock: bool = False,
        region: str = "france",
    ) -> str:
        h = int(hashlib.md5(title.encode()).hexdigest(), 16)
        t_lower = title.lower()

        # 1. Restock priority hook
        if is_restock:
            restock_hooks = [
                "🚨 <b>Alerte Restock : De retour en stock en quantité limitée ! 🔥📦</b>",
                "⚡ <b>Retour en stock immédiat.. Faites vite ! 🔥</b>",
                "🔥 <b>Alerte Stock : L'offre vient de réapparaître ! ⚡</b>"
            ]
            return restock_hooks[h % len(restock_hooks)]

        # 2. Price drop arbitrage
        if is_price_drop:
            price_drop_hooks = [
                "💥 <b>Grosse baisse de prix supplémentaire ! 🔥📉</b>",
                "⚡ <b>Le prix vient de chuter.. Foncez avant épuisement ! 🔥</b>",
                "🔥 <b>Réduction supplémentaire exclusive 🔥</b>"
            ]
            return price_drop_hooks[h % len(price_drop_hooks)]

        # 3. Categories
        is_gaming = any(k in t_lower for k in [
            "mouse", "keyboard", "headset", "controller", "gamepad", "gaming", "gamer",
            "attack shark", "ajazz", "aula", "vgn", "rgb", "joystick", "switch", "keycap"
        ])

        is_audio = any(k in t_lower for k in [
            "earphone", "earbuds", "headphone", "tws", "speaker", "soundbar",
            "soundcore", "qcy", "baseus bowie", "lenovo lp", "anc", "bluetooth speaker"
        ])

        is_tech = any(k in t_lower for k in [
            "ssd", "nvme", "m.2", "ram", "ddr4", "ddr5", "phone", "smartphone", "tablet", "pad",
            "xiaomi", "redmi", "poco", "honor", "realme", "charger", "gan", "powerbank"
        ])

        if is_gaming:
            return (
                "🎮 <b>Matériel Gaming à prix cassé 🔥⚡</b>" if (h % 2 == 0)
                else "🕹️ <b>Super deal Gaming à ne pas rater ! 🔥</b>"
            )

        if is_audio:
            return (
                "🎧 <b>Son de qualité & prix imbattable 🔥⚡</b>" if (h % 2 == 0)
                else "🔊 <b>Excellente réduction sur l'audio ⚡</b>"
            )

        if is_tech:
            return (
                "📱 <b>Bon plan Tech & Électronique au meilleur prix 🔥</b>" if (h % 2 == 0)
                else "⚡ <b>Offre exceptionnelle sur la Tech 🔥</b>"
            )

        region_lead = {
            "spain": "⚡ <b>Super Bon Plan AliExpress Espagne & Europe ! 🇪🇸🔥</b>",
            "italy": "⚡ <b>Super Bon Plan AliExpress Italie & Europe ! 🇮🇹🔥</b>",
            "europe": "⚡ <b>Super Bon Plan AliExpress France & Europe ! 🇫🇷🇪🇸🇮🇹</b>",
        }.get(region, "⚡ <b>Super Bon Plan AliExpress France & Europe ! 🇫🇷🔥</b>")

        candidates = [
            region_lead,
            "🔥 <b>Excellente affaire à saisir rapidement !</b>",
            "💥 <b>Grosse promotion disponible dès maintenant 🔥</b>",
            "🎯 <b>Offre spéciale à prix réduit ⚡</b>"
        ]
        return candidates[h % len(candidates)]

    def format_coupon_list(
        self,
        coupon_items: List[Dict[str, str]],
        affiliate_url: str,
        promo_name: Optional[str] = None
    ) -> str:
        """
        Builds French & Europe coupon bulletin format for multi-coupon lists.
        Dynamically detects active promo and enforces strict <= 1024 char limit for Telegram captions.
        """
        if not promo_name or promo_name == "Party Ready Sale":
            try:
                from app.aliexpress.promos import promo_tracker
                active_promo = promo_tracker.get_active_promo()
                if active_promo:
                    promo_name = active_promo.name_fr or active_promo.name
                else:
                    promo_name = "AliExpress"
            except Exception:
                promo_name = "AliExpress"

        lines = [
            f"✨📢 <b>Nouveaux Codes Promo pour {promo_name} !</b> 📢✨",
            "",
            "✅ <b>Liste officielle des codes promo :</b>",
            ""
        ]

        for item in coupon_items:
            tier = item.get("tier", "").strip()
            code = item.get("code", "").strip()
            tier_display = tier.replace("$", "€")
            if tier_display and code:
                lines.append(f"🎟️ <b>Code {tier_display} :</b> <code>{code}</code>")
            elif code:
                lines.append(f"🎟️ <b>Code promo :</b> <code>{code}</code>")

        lines.extend([
            "",
            "⭕️ <b>Tutoriel : Verrouiller tous les codes sur votre compte :</b>",
            "⚠️ <b>Commencez par les gros codes</b> puis appliquez les suivants pour les lier à votre compte avant rupture de stock !",
            "🔹 <b>Appliquez tous les codes sur ce produit ⤵️</b>",
            f"{affiliate_url}",
            "",
            "🪙 <i>Bot réduction pièces (Coins) : @Alilo07BOT</i>",
            "📢 <i>Canal France & Europe : @francedealsdz</i>"
        ])

        caption = "\n".join(lines)
        if len(caption) > 1020:
            caption = caption[:1015].rstrip() + "..."
        return caption

    def format_event_campaign(
        self,
        raw_text: str,
        affiliate_url: str,
        region: str = "europe",
    ) -> str:
        """
        Formats AliExpress official event / warm-up announcements in French for France & Europe.
        """
        from app.aliexpress.urls import strip_competitor_elements
        clean_lines = []
        for line in raw_text.splitlines():
            line_str = strip_competitor_elements(line.strip())
            if not line_str or "http://" in line_str or "https://" in line_str or "t.me/" in line_str:
                continue
            clean_lines.append(line_str)

        main_content = "\n".join(clean_lines).strip()
        if not main_content:
            main_content = "✨ <b>Promotions exclusives et codes de réduction AliExpress France & Europe !</b>"

        delivery_note = {
            "france": "🚚 <i>Livraison directe en France métropolitaine 🇫🇷</i>",
            "spain": "🚚 <i>Offre AliExpress Espagne & Europe 🇪🇸</i>",
            "italy": "🚚 <i>Offre AliExpress Italie & Europe 🇮🇹</i>",
        }.get(region, "🚚 <i>Livraison France & Europe 🇫🇷🇪🇸🇮🇹</i>")

        lines = [
            f"🎉 <b>{main_content}</b>",
            "",
            "🔗 <b>Lien d'accès et activation des offres ⬇️</b>",
            f"{affiliate_url}",
            "",
            delivery_note,
            "📢 <i>Canal France & Europe : @francedealsdz</i>"
        ]
        return "\n".join(lines)

    def _format_deterministic(
        self,
        title: str,
        eur_price: float,
        usd_price: float,
        affiliate_url: str,
        coupon_code: Optional[str] = None,
        seller_coupon: Optional[str] = None,
        has_points_discount: bool = False,
        is_price_drop: bool = False,
        is_restock: bool = False,
        deal_type: str = "coin",
        country_info: Optional[str] = None,
        raw_text: Optional[str] = None,
        region: Optional[str] = None,
        channel_username: str = "",
        backup_affiliate_url: Optional[str] = None,
    ) -> str:
        from app.aliexpress.parser import detect_europe_region, extract_paypal_eur_price

        resolved_region = region or detect_europe_region(
            raw_text or "",
            channel_username=channel_username,
            coupon_code=coupon_code or "",
            country_info=country_info,
        )

        region_flag = {
            "france": "🇫🇷",
            "spain": "🇪🇸",
            "italy": "🇮🇹",
            "europe": "🇪🇺",
        }.get(resolved_region, "🇫🇷")

        region_delivery_label = {
            "france": "France métropolitaine 🇫🇷",
            "spain": "Espagne 🇪🇸 (Europe)",
            "italy": "Italie 🇮🇹 (Europe)",
            "europe": "France & Europe 🇫🇷🇪🇸🇮🇹",
        }.get(resolved_region, "France & Europe 🇫🇷🇪🇸🇮🇹")

        # Optional concise status badge (only when relevant — no fake hype)
        status_tags: List[str] = []
        if is_restock:
            status_tags.append("🔄 Alerte Restock — De retour en stock")
        elif is_price_drop:
            status_tags.append("📉 Baisse de Prix — Nouveau prix réduit")
        if deal_type == "bundle":
            status_tags.append("📦 Choice Bundle (3 articles)")
        try:
            from app.aliexpress.promos import promo_tracker
            ending_promo = promo_tracker.is_promo_final_day(raw_text=raw_text)
            if ending_promo and promo_tracker.should_show_final_day_banner(
                ending_promo,
                raw_text=raw_text,
                coupon_code=coupon_code,
                usd_price=usd_price or eur_price,
            ):
                status_tags.append("⏳ Dernier jour des promos")
        except Exception:
            pass

        safe_title = html.escape(title)
        lines: List[str] = [f"{region_flag} <b>{safe_title}</b>"]
        if status_tags:
            lines.append(f"<i>{' · '.join(status_tags)}</i>")
        lines.append("")

        # Single unified structured specs/price card in ONE blockquote
        card_lines: List[str] = []
        paypal_eur, is_paypal_only = extract_paypal_eur_price(raw_text or "") if raw_text else (None, False)
        if eur_price and eur_price > 0:
            usd_str = f" (${usd_price:.2f})" if usd_price and usd_price > 0 else ""
            if is_paypal_only:
                card_lines.append(f"💰 <b>Prix (via PayPal) :</b> <b>{eur_price:.2f}€</b>{usd_str}")
            else:
                card_lines.append(f"💰 <b>Prix :</b> <b>{eur_price:.2f}€</b>{usd_str}")
                if paypal_eur and paypal_eur < eur_price:
                    card_lines.append(f"💳 <b>Prix avec PayPal :</b> <b>{paypal_eur:.2f}€</b>")
        elif usd_price and usd_price > 0:
            approx_eur = usd_price * (settings.EUR_USD_RATE or 0.92)
            card_lines.append(f"💰 <b>Prix :</b> <b>{approx_eur:.2f}€</b> (${usd_price:.2f})")
        else:
            card_lines.append("💰 <b>Prix :</b> <b>Voir le prix réduit sur AliExpress</b>")

        if raw_text:
            p_fr_quote = re.search(
                r'(?:prix\s*(?:constaté\s*(?:ailleurs)?|normal|habituel|conseillé|en\s*france|magasin|ailleurs)|au\s*lieu\s*de|vendu\s*à|vendu|valeur)\s*[:：\-]?\s*([0-9\s\.,]+[€$]|(?:plus\s*de\s*)?[0-9\s\.,]+[€$])',
                raw_text, re.IGNORECASE
            )
            if p_fr_quote:
                card_lines.append(f"🏷️ <b>Prix constaté :</b> {html.escape(p_fr_quote.group(0).strip())}")

        if seller_coupon and str(seller_coupon).strip() not in {"0", "0$", "$0", "0€", "None", ""}:
            s_clean = re.sub(r'[\$USDusd€EUR\s]', '', str(seller_coupon).strip())
            if s_clean:
                card_lines.append(f"🎁 <b>Coupon vendeur :</b> <code>{html.escape(s_clean)}€</code>")

        if coupon_code:
            card_lines.append(f"🏷️ <b>Code promo :</b> <code>{html.escape(coupon_code)}</code>")

        if deal_type == "bundle":
            card_lines.append("📦 <b>Bundle :</b> Ajoutez 3 articles au panier (livraison offerte)")
        elif has_points_discount:
            card_lines.append("🪙 <b>Pièces (Coins) :</b> Réduction appliquée via le lien")

        card_lines.append(f"🚚 <b>Livraison :</b> {region_delivery_label}")

        lines.append("<blockquote>" + "\n".join(card_lines) + "</blockquote>")
        lines.append("")
        lines.append(f"🛒 {format_fr_link_block(affiliate_url, backup_affiliate_url)}")
        lines.append("")
        lines.append("🪙 Bot Coins : @Alilo07BOT  ·  📢 @francedealsdz")

        return "\n".join(lines)

    async def generate(
        self,
        title: str,
        eur_price: Optional[float],
        usd_price: Optional[float],
        affiliate_url: str,
        coupon_code: Optional[str] = None,
        seller_coupon: Optional[str] = None,
        has_points_discount: bool = False,
        coupon_list: Optional[List[Dict[str, str]]] = None,
        is_price_drop: bool = False,
        is_restock: bool = False,
        deal_type: str = "coin",
        country_info: Optional[str] = None,
        raw_text: Optional[str] = None,
        region: Optional[str] = None,
        channel_username: str = "",
        backup_affiliate_url: Optional[str] = None,
    ) -> str:
        if not is_restock and raw_text:
            from app.aliexpress.parser import detect_restock_deal
            is_restock = detect_restock_deal(raw_text)

        if not is_price_drop and raw_text:
            from app.aliexpress.parser import detect_price_drop_deal
            is_price_drop = detect_price_drop_deal(raw_text)

        if coupon_list and len(coupon_list) >= 2:
            return self.format_coupon_list(coupon_list, affiliate_url)

        if (not eur_price or eur_price <= 0) and (not usd_price or usd_price <= 0) and raw_text and any(k in raw_text.lower() for k in ["code", "promo", "coupon", "reduction", "party ready", "choice day"]):
            from app.aliexpress.parser import detect_europe_region
            resolved_reg = region or detect_europe_region(
                raw_text or "",
                channel_username=channel_username,
                coupon_code=coupon_code or "",
                country_info=country_info,
            )
            return self.format_event_campaign(raw_text, affiliate_url, region=resolved_reg)

        clean_title = re.sub(r'\s+', ' ', title).strip() if title else "Produit sélectionné sur AliExpress"
        eur_val = eur_price or (round(usd_price * (settings.EUR_USD_RATE or 0.92), 2) if usd_price else 0.0)
        usd_val = usd_price or 0.0

        return self._format_deterministic(
            title=clean_title,
            eur_price=eur_val,
            usd_price=usd_val,
            affiliate_url=affiliate_url,
            coupon_code=coupon_code,
            seller_coupon=seller_coupon,
            has_points_discount=has_points_discount,
            is_price_drop=is_price_drop,
            is_restock=is_restock,
            deal_type=deal_type,
            country_info=country_info,
            raw_text=raw_text,
            region=region,
            channel_username=channel_username,
            backup_affiliate_url=backup_affiliate_url,
        )


france_caption_generator = FranceDealCaptionGenerator()


def format_alifrdrop_caption_1to1(
    raw_text: str,
    affiliate_url: str,
    coupon_code: Optional[str] = None,
    backup_affiliate_url: Optional[str] = None,
) -> str:
    """
    Copies AliFRDrop deal format 1:1, replacing competitor link and bot with ours,
    wrapping promo codes in <code> tags for tap-to-copy, and replacing any Arabic slang with French hook.
    """
    from app.aliexpress.urls import strip_competitor_elements
    clean_lines = []
    lines = raw_text.splitlines()

    for line in lines:
        l = strip_competitor_elements(line.strip())
        if not l:
            clean_lines.append("")
            continue

        # Replace Arabic hook like 'لافاااااار خاوتي' with 'OFFRE FLASH 🚨'
        if any("\u0600" <= ch <= "\u06FF" for ch in l):
            clean_lines.append("OFFRE FLASH 🚨")
            continue

        # Replace competitor affiliate link
        if re.search(r"https?://(?:s\.click\.aliexpress\.com|[\w\.]*aliexpress\.com)", l):
            clean_lines.append(f"🔗Lien : {format_fr_link_block(affiliate_url, backup_affiliate_url)}")
            continue

        # Replace competitor bot with @Alilo07BOT
        if any(b in l.lower() for b in ["@lodycouponsbot", "lodycouponsbot", "@lodydeals", "@aniscoupons", "@zedstore", "@aliscouteubot", "aliscouteubot"]):
            clean_lines.append("🤖 Utilisez le bot avant d'acheter : @Alilo07BOT")
            continue

        # Wrap promo codes in <code>...</code> if line is Code
        if re.search(r"(?:code|code\s+promo|coupon|cup[oó]n|codice)\s*:", l, re.I):
            prefix_match = re.match(r"^([^:]+:\s*)(.*)$", l)
            if prefix_match:
                prefix, codes_str = prefix_match.group(1), prefix_match.group(2)
                parts = [p.strip() for p in re.split(r"([/\s]+)", codes_str) if p]
                formatted_parts = []
                for p in parts:
                    if re.match(r"^[A-Za-z0-9_-]{4,}$", p):
                        formatted_parts.append(f"<code>{p}</code>")
                    else:
                        formatted_parts.append(p)
                clean_lines.append(f"{prefix}{''.join(formatted_parts)}")
                continue

        # Skip hashtags
        if l.startswith("#"):
            continue

        clean_lines.append(l)

    caption = "\n".join(clean_lines).strip()

    # Ensure link is present if not added
    import html as _html
    escaped_aff = _html.escape(affiliate_url, quote=True) if affiliate_url else ""
    if affiliate_url not in caption and (not escaped_aff or escaped_aff not in caption):
        caption += f"\n\n🔗Lien : {format_fr_link_block(affiliate_url, backup_affiliate_url)}"

    # Ensure bot CTA is present
    if "@Alilo07BOT" not in caption:
        caption += "\n____\n\n🤖 Utilisez le bot avant d'acheter : @Alilo07BOT"

    return caption
