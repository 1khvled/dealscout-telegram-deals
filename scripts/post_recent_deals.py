import asyncio
import os
import re
import sys
import json
import mimetypes
from pathlib import Path
from typing import Optional, Dict, Any, List

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

# Ensure utf-8 output on Windows console
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
    except Exception:
        pass

from app.utils.network import enforce_ipv4
enforce_ipv4()

from datetime import datetime, timezone, timedelta
import httpx
from bs4 import BeautifulSoup
from sqlalchemy import select, desc

from app.config.settings import settings
from app.db.session import init_db, db_context
from app.db.models import Channel, SourceMessage, Deal, GeneratedPost, TelegramPost
from app.aliexpress.product import product_extractor
from app.aliexpress.parser import is_spam_or_non_deal, is_allowed_category, detect_deal_type, is_france_deal, extract_telegram_html_text, find_message_text_div, is_multi_deal_compilation, is_coupon_bulletin_post
from app.aliexpress.promos import promo_tracker
from app.aliexpress.affiliate import affiliate_service
from app.ai.generator import caption_generator, format_lodydeals_caption_1to1, format_ecksdeal_caption_1to1, format_competitor_to_lody_1to1, format_multi_deal_tajmi3at_1to1
from app.media.downloader import media_downloader
from app.media.renderer import media_renderer
from app.publisher.publisher import telegram_publisher
from app.intelligence.gate import evaluate_deal_gate, record_published_outcome
from app.utils.logger import logger
# Primary Algerian deal channels monitored with strict 1:1 format & zero duplicate cross-posting
CHANNELS = [
    "lodydeals",
    "ECKSDEAL",
    "zedstoreonline",
    "aniscoupons",
    "BNDDEALS"
]

def get_bot_token() -> str:
    return (
        getattr(settings, "TELEGRAM_BOT_TOKEN", None)
        or getattr(settings, "ADMIN_BOT_TOKEN", None)
        or os.getenv("TELEGRAM_BOT_TOKEN", "")
        or os.getenv("ADMIN_BOT_TOKEN", "")
        or ""
    )

def select_tajmi3at_banner_path(raw_text: str, base_dir: Optional[Path] = None) -> Path:
    """
    Selects category-specific editorial Tajmi3a banners (SSD/PC, gaming, audio,
    iPhones, or phones), falling back to tajmi3at_banner.png for mixed deals.
    """
    root = Path(base_dir) if base_dir is not None else Path(settings.BASE_DIR)
    ssd_banner = root / "assets" / "tajmi3at_ssd_banner.jpg"
    gaming_banner = root / "assets" / "tajmi3at_gaming_banner.jpg"
    audio_banner = root / "assets" / "tajmi3at_audio_banner.jpg"
    iphones_banner = root / "assets" / "tajmi3at_iphones_banner.jpg"
    phones_banner = root / "assets" / "tajmi3at_phones_banner.jpg"
    default_banner = root / "assets" / "tajmi3at_banner.png"

    norm = re.sub(r"[\u0640]", "", raw_text or "")
    has_ssd = bool(re.search(r"(?:\bSSD\b|\bNVMe\b|\bM\.2\b|\bRAM\b|\bDDR[45]\b|RYZEN|معالج|كارت\s*مير|لوحة\s*أم|وحدات\s*التخزين|عروض\s*التخزين|قرص\s*صلب)", norm, re.IGNORECASE))
    has_phone_header = bool(re.search(r"(?:هواتف|الهواتف|جوالات|تلفونات|smartphones?|phones?)", norm, re.IGNORECASE))
    has_gaming_header = bool(re.search(r"(?:يد\s*تحكم|كنترولر|gamepad|controller|ماوس|كيبورد|keyboard|mouse|قيمنق|gaming|Hall\s*Effect)", norm, re.IGNORECASE))
    has_audio_header = bool(re.search(r"(?:سماعة|سماعات|earbuds|headset|headphone|ساعة|ساعات|smart\s*watch|buds|audio|صوتيات)", norm, re.IGNORECASE))
    has_accessory_header = bool(re.search(r"(?:كابل|شاحن|سماعات?|ساعات?|أغطية|كفرات|إكسسوارات)", norm, re.IGNORECASE))

    if has_ssd and not has_phone_header and ssd_banner.exists():
        return ssd_banner
    if has_gaming_header and not has_phone_header and gaming_banner.exists():
        return gaming_banner
    if has_audio_header and not has_phone_header and audio_banner.exists():
        return audio_banner

    android_hits = len(set(re.findall(
        r"\b(?:iQOO|OnePlus|Realme|HONOR|Xiaomi|Redmi|POCO|Samsung|OPPO|Vivo|Motorola|Nothing)\b",
        norm,
        re.IGNORECASE,
    )))
    has_iphone_header = bool(re.search(r"(?:عروض|تجميعة|أقوى|أفضل)[^\n]*(?:آيفون|ايفون|\biPhone\b)", norm, re.IGNORECASE))
    iphone_mentions = len(re.findall(r"(?:آيفون|ايفون|\biPhone\b)", norm, re.IGNORECASE))
    if (has_iphone_header or iphone_mentions >= 2) and android_hits == 0 and not has_accessory_header and iphones_banner.exists():
        return iphones_banner

    brand_hits = android_hits + (1 if iphone_mentions > 0 else 0)
    if (has_phone_header or (brand_hits >= 2 and not has_accessory_header and not has_ssd)) and phones_banner.exists():
        return phones_banner

    return default_banner


async def publish_incoming_multi_deal_post(raw_text: str, source_channel: str, source_msg_id: int) -> bool:
    """
    Publishes incoming multi-deal roundup / Tajmi3at posts from monitored channels:
    - Uses our branded assets/tajmi3at_banner.png exclusively (NEVER competitor mascot/logos).
    - Monetizes ALL AliExpress links 1:1 using our affiliate tag.
    - Preserves multi-item roundup layout, prices, emojis, notes.
    - Replaces competitor channel/bot mentions.
    - Auto-publishes to Telegram channel @DzAliexpress0 and Facebook.
    """
    try:
        from app.aliexpress.urls import extract_all_urls, is_aliexpress_url, is_potential_shortener
        from app.aliexpress.affiliate import affiliate_service
        from api.coin_bot import ensure_affiliate
        from app.ai.generator import format_multi_deal_tajmi3at_1to1
        from app.publisher.state_tracker import (
            record_post_published,
            get_published_channel_msg_id,
            is_recent_tajmi3at_duplicate,
            record_tajmi3at_published,
        )

        urls = extract_all_urls(raw_text)
        ali_urls = [u for u in urls if is_aliexpress_url(u) or is_potential_shortener(u)]

        # Also resolve internal Telegram post links (e.g. t.me/lodydeals/46831)
        # Strip any malformed '%D9%80' / tatweel glued onto t.me URLs first.
        clean_for_refs = re.sub(r'(?:https?://)?(?:%D9%80|\u0640)+((?:https?://)?t\.me/)', r'\1', raw_text, flags=re.IGNORECASE)
        tg_refs = re.findall(r'((?:https?://)?t\.me/([A-Za-z0-9_]+)/(\d+))', clean_for_refs, re.IGNORECASE)
        monitored_set = {c.lower() for c in CHANNELS}

        link_mapping = {}
        backup_link_mapping = {}
        for u in ali_urls:
            clean_u = u.rstrip('.,;)"\'')
            if clean_u not in link_mapping:
                try:
                    monetized, backup_u = await affiliate_service.create_affiliate_links_pair(clean_u, deal_type="auto")
                    link_mapping[clean_u] = ensure_affiliate(monetized)
                    if backup_u:
                        backup_link_mapping[clean_u] = ensure_affiliate(backup_u)
                except Exception as aff_err:
                    logger.warning(f"Failed monetizing link {clean_u}: {aff_err}")
                    link_mapping[clean_u] = clean_u

        target_chat_handle = (getattr(settings, "TARGET_CHANNEL_ID", None) or "@DzAliexpress0").lstrip("@")
        async with httpx.AsyncClient(timeout=15.0) as ref_client:
            for full_ref, ref_ch, ref_id_str in tg_refs:
                if ref_ch.lower() not in monitored_set:
                    continue
                our_mid = get_published_channel_msg_id(ref_ch, int(ref_id_str))
                if our_mid:
                    link_mapping[full_ref] = f"https://t.me/{target_chat_handle}/{our_mid}"
                    continue
                # Fallback: fetch the referenced post and monetize its first AliExpress URL
                try:
                    r_ref = await ref_client.get(f"https://t.me/{ref_ch}/{ref_id_str}?embed=1")
                    m_ref = re.search(r'<div class="tgme_widget_message_text[^"]*"[^>]*>(.*?)</div>', r_ref.text, re.S)
                    if m_ref:
                        ref_text = re.sub(r"<[^>]+>", " ", re.sub(r"<br\s*/?>", "\n", m_ref.group(1)))
                        ref_ali = [
                            u.rstrip('.,;)"\'') for u in extract_all_urls(ref_text)
                            if is_aliexpress_url(u) or is_potential_shortener(u)
                        ]
                        if ref_ali:
                            monetized, backup_u = await affiliate_service.create_affiliate_links_pair(ref_ali[0], deal_type="auto")
                            link_mapping[full_ref] = ensure_affiliate(monetized)
                            if backup_u:
                                backup_link_mapping[full_ref] = ensure_affiliate(backup_u)
                except Exception as ref_err:
                    logger.warning(f"Failed resolving tajmi3a ref {full_ref}: {ref_err}")

        monitored_refs = [ref for ref in tg_refs if ref[1].lower() in monitored_set]
        total_refs = len(set(ali_urls)) + len({r[0] for r in monitored_refs})
        if not link_mapping:
            return False
        # Never publish a partial "فهرس العروض" / index post whose cross-links failed to resolve
        if monitored_refs and (len(link_mapping) < 2 or (total_refs >= 3 and (len(link_mapping) / total_refs) < 0.7)):
            print(f"  [INDEX LINKS INCOMPLETE] Skipping {source_channel} #{source_msg_id}: resolved {len(link_mapping)}/{total_refs} links")
            return False

        first_line = raw_text.splitlines()[0].strip() if raw_text.splitlines() else "تجميعة عروض"
        is_dup, dup_reason = is_recent_tajmi3at_duplicate(first_line, list(link_mapping.values()), cooldown_hours=24.0)
        if is_dup:
            print(f"  [TAJMI3AT DUPLICATE BLOCKED] {source_channel} #{source_msg_id}: {dup_reason}")
            return False

        # Format caption preserving items, structure, and monetizing all links (masked Admitad + Portals backup)
        caption = format_multi_deal_tajmi3at_1to1(raw_text, link_mapping, backup_link_mapping=backup_link_mapping)

        # Dynamic editorial Tajmi3at template populated with REAL product photos from the post;
        # falls back cleanly to pre-rendered category banner if <2 product photos are available.
        banner_path = select_tajmi3at_banner_path(raw_text, base_dir=settings.BASE_DIR)
        try:
            from app.media.tajmi3at_renderer import render_dynamic_tajmi3at_banner
            from app.aliexpress.urls import extract_product_id_from_url

            dynamic_items = []
            seen_dyn_pids = set()
            for u_cand in list(link_mapping.keys())[:8]:
                if len(dynamic_items) >= 4:
                    break
                pid = extract_product_id_from_url(u_cand)
                if not pid:
                    try:
                        pid_res = await product_extractor.extract_from_message(u_cand)
                        if pid_res and pid_res.product_id:
                            pid = pid_res.product_id
                            if pid not in seen_dyn_pids and pid_res.image_url and not any(d in pid_res.image_url for d in ("telesco.pe", "telegram")):
                                seen_dyn_pids.add(pid)
                                dynamic_items.append({
                                    "image": pid_res.image_url,
                                    "label": (pid_res.title or "")[:22],
                                    "badge": f"${pid_res.current_price:.0f}" if pid_res.current_price else "",
                                })
                                continue
                    except Exception:
                        pass
                if pid and pid not in seen_dyn_pids:
                    clean_img = await product_extractor._fetch_clean_aliexpress_image(pid)
                    if clean_img:
                        seen_dyn_pids.add(pid)
                        dynamic_items.append({"image": clean_img, "label": "", "badge": ""})

            if len(dynamic_items) >= 2:
                dyn_path = render_dynamic_tajmi3at_banner(
                    dynamic_items,
                    raw_text=raw_text,
                    output_path=Path(settings.GENERATED_DIR) / f"tajmi3at_{source_channel}_{source_msg_id}.jpg",
                )
                if dyn_path and dyn_path.exists():
                    banner_path = dyn_path
        except Exception as dyn_err:
            logger.debug(f"Dynamic tajmi3at banner skipped (using static fallback): {dyn_err}")
        banner_mime = "image/jpeg" if banner_path.suffix.lower() in (".jpg", ".jpeg") else "image/png"

        bot_token = get_bot_token()
        target_chat = getattr(settings, "TARGET_CHANNEL_ID", None) or os.getenv("TARGET_CHANNEL_ID", "@DzAliexpress0")
        if not bot_token:
            return False

        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = None
            if banner_path.exists():
                with open(banner_path, "rb") as f_img:
                    resp = await client.post(
                        f"https://api.telegram.org/bot{bot_token}/sendPhoto",
                        data={"chat_id": target_chat, "caption": caption, "parse_mode": "HTML"},
                        files={"photo": (banner_path.name, f_img, banner_mime)}
                    )
            if not resp or resp.status_code != 200 or not resp.json().get("ok"):
                resp = await client.post(
                    f"https://api.telegram.org/bot{bot_token}/sendMessage",
                    json={
                        "chat_id": target_chat,
                        "text": caption,
                        "parse_mode": "HTML",
                        "disable_web_page_preview": True
                    }
                )

            if resp.status_code == 200 and resp.json().get("ok"):
                new_msg_id = resp.json().get("result", {}).get("message_id")
                first_line = raw_text.splitlines()[0].strip() if raw_text.splitlines() else "تجميعة عروض"
                record_post_published(
                    channel_username=source_channel,
                    message_id=source_msg_id,
                    product_id=f"TAJMI3AT_{source_channel}_{source_msg_id}",
                    title=first_line[:60],
                    channel_msg_id=new_msg_id
                )
                record_tajmi3at_published(first_line, list(link_mapping.values()))
                print(f"  [TAJMI3AT PUBLISHED] Successfully published multi-deal roundup {source_channel} #{source_msg_id} -> DzAliexpress0 #{new_msg_id}!")

                # Facebook auto-post if enabled
                try:
                    from app.publisher.facebook_publisher import facebook_publisher
                    if getattr(settings, "FACEBOOK_AUTO_POST_ENABLED", True) and banner_path.exists():
                        first_aff = list(link_mapping.values())[0] if link_mapping else None
                        await facebook_publisher.publish_deal(
                            title=first_line[:60],
                            usd_price=None,
                            affiliate_url=first_aff,
                            coupon_code=None,
                            image_path=banner_path,
                            caption=caption
                        )
                except Exception as fb_err:
                    logger.warning(f"Facebook tajmi3at auto-post skipped: {fb_err}")

                return True
            else:
                print(f"  [!] Failed to publish tajmi3at: {resp.text if resp else 'No response'}")
                return False
    except Exception as e:
        print(f"  [!] Exception publishing multi-deal post: {e}")
        return False


async def publish_incoming_coupon_claim_post(raw_text: str, source_channel: str, source_msg_id: int) -> bool:
    """
    Publishes incoming coupon reservation / restock announcement posts from monitored channels:
    - Monetizes ALL AliExpress links 1:1 using our official affiliate tag.
    - Formats caption preserving country instructions and claim links.
    - Uses official assets/11_11_warm_up_kickoff.png banner.
    - Replaces competitor channel/bot mentions.
    - Deduplicates via record_coupon_restock_alert_published (once per morning).
    - Auto-publishes to Telegram channel @DzAliexpress0.
    - Disabled by default: set COUPON_CLAIM_POSTS_ENABLED=true to opt in.
    """
    if not bool(getattr(settings, "COUPON_CLAIM_POSTS_ENABLED", False)):
        logger.info(
            f"Coupon-claim post skipped ({source_channel} #{source_msg_id}): "
            "COUPON_CLAIM_POSTS_ENABLED is false"
        )
        return False

    try:
        from app.aliexpress.urls import extract_all_urls, is_aliexpress_url, is_potential_shortener
        from app.aliexpress.affiliate import affiliate_service
        from api.coin_bot import ensure_affiliate
        from app.ai.generator import format_coupon_claim_caption
        from app.publisher.state_tracker import (
            is_coupon_restock_alert_eligible,
            record_coupon_restock_alert_published,
            record_post_published
        )

        now_dz = datetime.now(timezone(timedelta(hours=1)))
        today_str = now_dz.strftime("%Y-%m-%d")

        if not is_coupon_restock_alert_eligible(today_str):
            logger.info(f"Skipping incoming coupon claim {source_channel} #{source_msg_id}: restock alert already posted today")
            return False

        urls = extract_all_urls(raw_text)
        ali_urls = [u for u in urls if is_aliexpress_url(u) or is_potential_shortener(u)]
        if not ali_urls:
            return False

        # Monetize all unique AliExpress URLs 1:1
        link_mapping = {}
        backup_link_mapping = {}
        for u in ali_urls:
            clean_u = u.rstrip('.,;)"\'')
            if clean_u not in link_mapping:
                try:
                    monetized, backup_u = await affiliate_service.create_affiliate_links_pair(clean_u, deal_type="item")
                    link_mapping[clean_u] = ensure_affiliate(monetized)
                    if backup_u:
                        backup_link_mapping[clean_u] = ensure_affiliate(backup_u)
                except Exception as aff_err:
                    logger.warning(f"Failed monetizing link {clean_u}: {aff_err}")
                    link_mapping[clean_u] = clean_u

        caption = format_coupon_claim_caption(raw_text, link_mapping)

        banner_path = settings.BASE_DIR / "assets" / "11_11_warm_up_kickoff.png"
        bot_token = get_bot_token()
        target_chat = getattr(settings, "TARGET_CHANNEL_ID", None) or os.getenv("TARGET_CHANNEL_ID", "@DzAliexpress0")
        if not bot_token:
            return False

        first_aff = list(link_mapping.values())[0] if link_mapping else "https://s.click.aliexpress.com/e/_c3OOlDBD"
        reply_markup = {
            "inline_keyboard": [
                [
                    {"text": "🎟️ حجز الكوبونات المباشر", "url": first_aff}
                ],
                [
                    {"text": "🪙 البوت لتخفيض الأسعار", "url": "https://t.me/Alilo07BOT"},
                    {"text": "📢 قناة الصفقات الرسمية", "url": "https://t.me/DzAliexpress0"}
                ]
            ]
        }

        async with httpx.AsyncClient(timeout=25.0) as client:
            resp = None
            if banner_path.exists():
                with open(banner_path, "rb") as f_img:
                    resp = await client.post(
                        f"https://api.telegram.org/bot{bot_token}/sendPhoto",
                        data={
                            "chat_id": target_chat,
                            "caption": caption,
                            "parse_mode": "HTML",
                            "reply_markup": json.dumps(reply_markup)
                        },
                        files={"photo": ("11_11_warm_up_kickoff.png", f_img, "image/png")}
                    )
            if not resp or resp.status_code != 200 or not resp.json().get("ok"):
                resp = await client.post(
                    f"https://api.telegram.org/bot{bot_token}/sendMessage",
                    json={
                        "chat_id": target_chat,
                        "text": caption,
                        "parse_mode": "HTML",
                        "reply_markup": reply_markup,
                        "disable_web_page_preview": True
                    }
                )

            if resp.status_code == 200 and resp.json().get("ok"):
                new_msg_id = resp.json().get("result", {}).get("message_id")
                record_coupon_restock_alert_published(today_str)
                record_post_published(
                    channel_username=source_channel,
                    message_id=source_msg_id,
                    product_id=f"COUPON_CLAIM_{source_channel}_{source_msg_id}",
                    title="حجز وتجدد كوبونات 11.11",
                    channel_msg_id=new_msg_id
                )
                print(f"  [COUPON CLAIM PUBLISHED] Auto-posted coupon restock alert from {source_channel} #{source_msg_id} -> DzAliexpress0 #{new_msg_id}!")
                return True
            else:
                print(f"  [!] Failed to publish coupon claim: {resp.text if resp else 'No response'}")
                return False
    except Exception as e:
        print(f"  [!] Exception publishing coupon claim: {e}")
        return False


async def publish_coupon_bulletin(raw_text: str, source_channel: str, source_msg_id: int) -> bool:
    """
    THE single dynamic coupon mechanism for every monitored channel:
    detect the situation -> read the fresh coupons from the post -> monetize its
    links -> render our layout -> publish -> record. No calendar gate, no static
    coupon lists, no separate per-event code paths.
    """
    try:
        from app.aliexpress.urls import extract_all_urls, is_aliexpress_url, is_potential_shortener
        from app.aliexpress.affiliate import affiliate_service
        from api.coin_bot import ensure_affiliate
        from app.ai.coupon_bulletins import (
            detect_bulletin_kind, coupons_from_text, single_coupon_from_text,
            build_bulletin_caption, event_from_text, compact_photo_caption,
        )
        from app.publisher.state_tracker import (
            is_coupon_bulletin_already_published, record_coupon_bulletin_published, record_post_published,
        )
        from app.media.renderer import media_renderer

        kind = detect_bulletin_kind(raw_text)
        if kind is None:
            return False
        if kind in ("single", "announcement"):
            single = single_coupon_from_text(raw_text)
            if not single:
                return False
            coupons = [single]
        else:
            coupons = coupons_from_text(raw_text)

        is_dup, reason = is_coupon_bulletin_already_published(
            coupon_list=[{"tier": t, "code": c} for t, c in coupons],
            promo_name=event_from_text(raw_text) or "coupon bulletin",
            channel_id=settings.TARGET_CHANNEL_ID,
        )
        if is_dup:
            print(f"  [COUPON BULLETIN DUPLICATE BLOCKED] {reason}. Skipping {source_channel} #{source_msg_id}")
            return False

        our_links = []
        for u in extract_all_urls(raw_text):
            if not (is_aliexpress_url(u) or is_potential_shortener(u)):
                continue
            clean_u = u.rstrip('.,;)"\'')
            if clean_u in our_links:
                continue
            try:
                monetized = await affiliate_service.create_affiliate_link(clean_u, deal_type="item")
                our_links.append(ensure_affiliate(monetized))
            except Exception as aff_err:
                logger.warning(f"Failed monetizing coupon bulletin link {clean_u}: {aff_err}")
        if not our_links:
            if kind == "announcement":
                our_links = ["https://s.click.aliexpress.com/e/_c3OOlDBD"]
            else:
                return False

        caption = build_bulletin_caption(raw_text, our_links)
        if not caption:
            return False

        bot_token = get_bot_token()
        target_chat = getattr(settings, "TARGET_CHANNEL_ID", None) or os.getenv("TARGET_CHANNEL_ID", "@DzAliexpress0")
        if not bot_token:
            return False

        # Use the generated high-definition coupon card (never a static poster).
        card_path = None
        event = event_from_text(raw_text) or ""
        # PIL fonts have no Arabic shaping — keep the image title Latin-only.
        if event and not any('\u0600' <= ch <= '\u06ff' for ch in event):
            promo_title = event
        elif "الجمعة" in event or "black friday" in event.lower():
            promo_title = "Black Friday"
        elif "سايبر" in event or "cyber" in event.lower():
            promo_title = "Cyber Monday"
        elif "Business" if kind == "business" else "":
            promo_title = "Business"
        else:
            promo_title = "New Coupon" if kind == "single" else "Coupon Wall"
        try:
            card_path = media_renderer.render_coupon_bulletin_card(
                [{"tier": t or "PROMO", "code": c} for t, c in coupons],
                promo_title=promo_title,
                channel_handle="@DzAliexpress0",
                is_french=False,
            )
        except Exception as render_err:
            logger.warning(f"Coupon bulletin card render failed, sending text only: {render_err}")

        # Push fresh coupon bulletins to the feed like big channels,
        # but never spam when multiple source channels post them back-to-back.
        from app.publisher.state_tracker import (
            get_pinned_coupon_bulletin_id,
            record_pinned_coupon_bulletin,
            load_persistent_state,
        )
        promo_pin_key = (re.sub(r"[^a-z0-9]+", "_", promo_title.lower()).strip("_") or "promo") + "_" + datetime.now(timezone.utc).strftime("%Y%m")
        existing_pin_id = get_pinned_coupon_bulletin_id(promo_pin_key)

        # Global anti-spam cooldown: max 1 pushed coupon bulletin every 6h
        _st_cb = load_persistent_state()
        _last_cb_ts = float(((_st_cb.get("pinned_coupon_bulletins") or {}).get(promo_pin_key) or {}).get("updated_at") or 0.0)
        if _last_cb_ts > 0 and (time.time() - _last_cb_ts) < (6 * 3600):
            print(f"  [COUPON BULLETIN COOLDOWN] Posted {(time.time() - _last_cb_ts)/3600:.1f}h ago (<6h). Skipping spam from {source_channel} #{source_msg_id}")
            return False

        parse_kw = {"parse_mode": "HTML"} if ("<code>" in caption or "<b>" in caption) else {}
        resp = None
        new_msg_id = None
        async with httpx.AsyncClient(timeout=25.0) as client:
            if card_path and os.path.exists(str(card_path)):
                photo_caption = compact_photo_caption(caption)
                photo_data = {"chat_id": target_chat, "caption": photo_caption}
                if "<code>" in photo_caption or "<b>" in photo_caption:
                    photo_data["parse_mode"] = "HTML"
                with open(card_path, "rb") as f_img:
                    resp = await client.post(
                        f"https://api.telegram.org/bot{bot_token}/sendPhoto",
                        data=photo_data,
                        files={"photo": (
                            os.path.basename(str(card_path)), f_img,
                            mimetypes.guess_type(str(card_path))[0] or "image/png",
                        )},
                    )
                needs_followup = (kind == "business" or any(c not in photo_caption for _, c in coupons))
                if resp.status_code == 200 and resp.json().get("ok") and photo_caption != caption and needs_followup:
                    await client.post(
                        f"https://api.telegram.org/bot{bot_token}/sendMessage",
                        json={
                            "chat_id": target_chat,
                            "text": caption,
                            "reply_to_message_id": resp.json().get("result", {}).get("message_id"),
                            "disable_web_page_preview": True,
                            **parse_kw,
                        },
                    )
            else:
                resp = await client.post(
                    f"https://api.telegram.org/bot{bot_token}/sendMessage",
                    json={"chat_id": target_chat, "text": caption, "disable_web_page_preview": True, **parse_kw},
                )
            if resp and resp.status_code == 200 and resp.json().get("ok"):
                new_msg_id = resp.json().get("result", {}).get("message_id")
                if new_msg_id:
                    # Unpin previous coupon bulletin for this sale so the pinned bar stays clean
                    if existing_pin_id and existing_pin_id != new_msg_id:
                        try:
                            await client.post(
                                f"https://api.telegram.org/bot{bot_token}/unpinChatMessage",
                                json={"chat_id": target_chat, "message_id": existing_pin_id},
                            )
                        except Exception:
                            pass
                    record_pinned_coupon_bulletin(promo_pin_key, new_msg_id)
                    try:
                        await client.post(
                            f"https://api.telegram.org/bot{bot_token}/pinChatMessage",
                            json={"chat_id": target_chat, "message_id": new_msg_id, "disable_notification": True},
                        )
                    except Exception:
                        pass
        if resp and resp.status_code == 200 and resp.json().get("ok"):
            first_line = raw_text.splitlines()[0].strip() if raw_text.splitlines() else "كوبونات"
            record_post_published(
                channel_username=source_channel,
                message_id=source_msg_id,
                product_id=f"COUPONBULLETIN_{source_channel}_{source_msg_id}",
                title=first_line[:60],
                channel_msg_id=new_msg_id,
            )
            record_coupon_bulletin_published(
                promo_name=event_from_text(raw_text) or "coupon bulletin",
                coupon_list=[{"tier": t, "code": c} for t, c in coupons],
                channel_msg_id=new_msg_id,
                channel_id=target_chat,
            )
            print(f"  [COUPON BULLETIN PUBLISHED] {source_channel} #{source_msg_id} -> DzAliexpress0 #{new_msg_id}!")
            return True
        print(f"  [!] Failed to publish coupon bulletin: {resp.text if resp else 'No response'}")
        return False
    except Exception as e:
        print(f"  [!] Exception publishing coupon bulletin: {e}")
        return False


async def publish_adhoc_news_post(raw_text: str, source_channel: str, source_msg_id: int) -> bool:
    """Publish unexpected AliExpress news, coins tips, or shipping notices with 24h dedup."""
    try:
        from app.ai.adhoc_posts import classify_adhoc_post, format_adhoc_post
        from app.publisher.state_tracker import (
            is_recent_adhoc_duplicate, record_adhoc_published, record_post_published,
        )
        from app.aliexpress.urls import extract_all_urls, is_aliexpress_url, is_potential_shortener
        from app.aliexpress.resolver import url_resolver
        from api.coin_bot import ensure_affiliate

        adhoc_kind = classify_adhoc_post(raw_text)
        if not adhoc_kind:
            return False
        meaningful_lines = [
            re.sub(r'(?<!ل)\u0640+', '', l).strip()
            for l in raw_text.splitlines()
            if re.search(r'[A-Za-z0-9\u0600-\u06FF]{2,}', l)
        ]
        first_line = meaningful_lines[0] if meaningful_lines else next((l.strip() for l in raw_text.splitlines() if l.strip()), "")
        body_norm = "\n".join(meaningful_lines[:6])
        is_adhoc_dup, adhoc_dup_reason = is_recent_adhoc_duplicate(first_line, cooldown_hours=24.0, body=body_norm)
        if is_adhoc_dup:
            print(f"  [ADHOC DUPLICATE BLOCKED] {source_channel} #{source_msg_id}: {adhoc_dup_reason}")
            return False

        adhoc_map = {}
        for u in extract_all_urls(raw_text):
            if is_aliexpress_url(u) or is_potential_shortener(u):
                cu = u.rstrip('.,;)"\'')
                if cu not in adhoc_map:
                    try:
                        # Skip store-detail / social promo posts disguised as adhoc tips
                        resolved = await url_resolver.resolve(cu)
                        resolved_dest = (getattr(resolved, "final_url", None) or "").lower()
                        if "/store/" in resolved_dest or "businesstype=storedetail" in resolved_dest:
                            print(f"  [ADHOC STORE SKIPPED] {source_channel} #{source_msg_id}: resolved to store page")
                            return False
                        adhoc_map[cu] = ensure_affiliate(await affiliate_service.create_affiliate_link(cu))
                    except Exception:
                        adhoc_map[cu] = cu

        has_coupon_news = bool(
            adhoc_kind == "promo_news"
            and re.search(r'(?:كوبون|كود|coupon|قسيمة|تخفيضات|black friday|11\.11|choice day)', raw_text, re.IGNORECASE)
        )
        ah_fallback_url = "https://s.click.aliexpress.com/e/_c3OOlDBD" if (has_coupon_news and not adhoc_map) else None

        from app.ai.gemini_reformatter import reformat_adhoc_with_gemini
        gem_adhoc = await reformat_adhoc_with_gemini(
            raw_text=raw_text,
            detected_kind=adhoc_kind,
            link_mapping=adhoc_map,
            fallback_url=ah_fallback_url,
        )
        if gem_adhoc.action == "reject":
            print(f"  [GEMINI ADHOC REJECTED] {source_channel} #{source_msg_id}: {gem_adhoc.reason}")
            return False
        if gem_adhoc.action == "publish" and gem_adhoc.formatted_text:
            adhoc_kind = gem_adhoc.kind or adhoc_kind
            adhoc_text = gem_adhoc.formatted_text
        else:
            adhoc_text = format_adhoc_post(
                raw_text,
                adhoc_kind,
                link_mapping=adhoc_map,
                fallback_url=ah_fallback_url,
            )
        token_ah = get_bot_token()
        if not token_ah:
            return False
        target_chat_ah = getattr(settings, "TARGET_CHANNEL_ID", None) or os.getenv("TARGET_CHANNEL_ID", "@DzAliexpress0")
        # Auto-render dynamic editorial calendar photo when the post is a monthly sales schedule
        cal_photo_path = None
        try:
            from app.media.calendar_renderer import render_monthly_calendar_from_text
            cal_photo_path = render_monthly_calendar_from_text(raw_text) or render_monthly_calendar_from_text(adhoc_text)
        except Exception as _cal_e:
            logger.warning(f"Adhoc monthly calendar render failed: {_cal_e}")

        async with httpx.AsyncClient(timeout=20.0) as ah_client:
            r_ah = None
            if cal_photo_path and cal_photo_path.exists() and len(adhoc_text) <= 1024:
                with open(cal_photo_path, "rb") as f_cal:
                    r_ah = await ah_client.post(
                        f"https://api.telegram.org/bot{token_ah}/sendPhoto",
                        data={"chat_id": target_chat_ah, "caption": adhoc_text, "parse_mode": "HTML"},
                        files={"photo": (cal_photo_path.name, f_cal, "image/jpeg")},
                    )
            if not r_ah or r_ah.status_code != 200 or not r_ah.json().get("ok"):
                r_ah = await ah_client.post(
                    f"https://api.telegram.org/bot{token_ah}/sendMessage",
                    json={"chat_id": target_chat_ah, "text": adhoc_text, "parse_mode": "HTML", "disable_web_page_preview": True},
                )
        if r_ah.status_code == 200 and r_ah.json().get("ok"):
            ah_mid = r_ah.json().get("result", {}).get("message_id")
            record_adhoc_published(first_line, body=body_norm)
            record_post_published(source_channel, source_msg_id, f"ADHOC_{source_channel}_{source_msg_id}", first_line[:60], channel_msg_id=ah_mid)
            print(f"  [ADHOC {adhoc_kind.upper()} PUBLISHED] {source_channel} #{source_msg_id} -> DzAliexpress0 #{ah_mid}!")
            return True
    except Exception as ah_err:
        logger.warning(f"Adhoc post check failed for {source_channel} #{source_msg_id}: {ah_err}")
    return False


async def collect_and_post_last_10_deals(force: bool = False, force_tajmi3at: bool = False) -> int:
    await init_db()

    print("=" * 70)
    print("ALIEXPRESS DEALS PUBLISHER (CLEAN BRANDS & VERIFIED AFFILIATE)")
    print(f"Target Channel: {settings.TARGET_CHANNEL_ID}")
    print(f"Affiliate Tracking ID: {settings.ALIEXPRESS_AFFILIATE_TRACKING_ID}")
    print(f"Active Channels: {', '.join(CHANNELS)}")
    print("=" * 70)

    # Automated One-Time Post Repair: Fix posts #1420..#1442 to ensure zero competitor link contamination
    try:
        from app.ai.generator import format_lodydeals_caption_1to1, ALIEXPRESS_URL_RE
        bot_token_repair = get_bot_token()
        channel_id_repair = getattr(settings, "TARGET_CHANNEL_ID", None) or os.getenv("TARGET_CHANNEL_ID", "@DzAliexpress0")
        if bot_token_repair and channel_id_repair:
            async with httpx.AsyncClient(timeout=15.0) as rep_client:
                for before_id in [1430, 1445]:
                    preview_url = f"https://t.me/s/{channel_id_repair.lstrip('@')}?before={before_id}"
                    r = await rep_client.get(preview_url)
                    if r.status_code == 200:
                        soup = BeautifulSoup(r.text, "html.parser")
                        for m in soup.find_all("div", class_="tgme_widget_message"):
                            dp = m.get("data-post", "")
                            if not dp or "/" not in dp:
                                continue
                            mid = int(dp.split("/")[-1])
                            if 1420 <= mid <= 1442:
                                t_div = m.find("div", class_="tgme_widget_message_text")
                                if not t_div:
                                    continue
                                raw_txt = t_div.get_text(separator="\n")
                                urls_in_text = ALIEXPRESS_URL_RE.findall(raw_txt)
                                btn = m.find("a", class_="url_button")
                                our_link = btn.get("href") if btn else None
                                if not our_link and urls_in_text:
                                    our_link = urls_in_text[-1]
                                if our_link and (len(urls_in_text) > 1 or any(u != our_link for u in urls_in_text)):
                                    clean_caption = format_lodydeals_caption_1to1(raw_txt, our_link)
                                    edit_resp = await rep_client.post(
                                        f"https://api.telegram.org/bot{bot_token_repair}/editMessageCaption",
                                        json={
                                            "chat_id": channel_id_repair,
                                            "message_id": mid,
                                            "caption": clean_caption,
                                            "parse_mode": "HTML"
                                        }
                                    )
                                    if edit_resp.status_code == 200 and edit_resp.json().get("ok"):
                                        print(f"  [REPAIRED POST #{mid}] Caption cleaned successfully (only our link: {our_link})")
                                    else:
                                        print(f"  [!] Failed to edit #{mid}: {edit_resp.text}")
    except Exception as rep_err:
        print(f"[!] Post repair error: {rep_err}")

    # Automated Check: Promo Calendar & Next Promo Transitions
    try:
        from app.publisher.promo_calendar import check_and_auto_post_promo_transitions
        p_success, p_msg = await check_and_auto_post_promo_transitions()
        if p_success:
            print(f"[PROMO CALENDAR AUTO-POST] {p_msg}")
    except Exception as e:
        print(f"[!] Promo calendar check error: {e}")

    # Automated Check: 14-day Region Disclaimer Pinning
    try:
        from app.publisher.region_disclaimer import check_and_auto_post_disclaimer
        d_success, d_msg = await check_and_auto_post_disclaimer()
        if d_success:
            print(f"[REGION DISCLAIMER AUTO-POST] {d_msg}")
    except Exception as e:
        print(f"[!] Region disclaimer check error: {e}")

    # Automated Check: Promo Era Alerts (1-day before end & 1-day before start)
    try:
        from app.publisher.promo_notifiers import check_and_auto_post_promo_notifiers
        alerts = await check_and_auto_post_promo_notifiers()
        for alert in alerts:
            print(f"[PROMO ALERT AUTO-POST] {alert.get('type')}: {alert.get('promo')} (Msg ID: {alert.get('message_id')})")
    except Exception as e:
        print(f"[!] Promo alert check error: {e}")

    # Automated Check: Rotating Coin & PC Educational Reminders (48-72h randomized interval)
    try:
        from app.publisher.bot_ad import post_bot_advertisement
        c_success, c_msg = await post_bot_advertisement(force=False)
        if c_success:
            print(f"[COIN REMINDER AUTO-POST] {c_msg}")
    except Exception as e:
        print(f"[!] Coin reminder check error: {e}")

    # Automated Check: Day-to-Day Card & Crypto Affiliate Marketing (Bybit Free Card, RedotPay Visa, Binance P2P)
    try:
        from app.publisher.card_affiliates import post_card_affiliate_algeria
        force_cards = "--cards" in sys.argv or "--force-cards" in sys.argv
        card_success, card_msg = await post_card_affiliate_algeria(force=force_cards)
        if card_success:
            print(f"[CARD AFFILIATE AUTO-POST] {card_msg}")
    except Exception as e:
        print(f"[!] Card affiliate check error: {e}")

    # Automated Check: Periodic DiaStore (@DiaSTORE1BOT) Digital Subscriptions Promo (weekly)
    try:
        from app.publisher.diastore_promos import post_diastore_promo_algeria
        force_diastore = "--diastore" in sys.argv or "--force-diastore" in sys.argv
        dia_success, dia_msg = await post_diastore_promo_algeria(force=force_diastore)
        if dia_success:
            print(f"[DIASTORE AUTO-POST] {dia_msg}")
    except Exception as e:
        print(f"[!] DiaStore promo check error: {e}")

    # Automated Check: Monthly 9:00 AM Coupon-Claiming Guide (every 30 days / 720h)
    try:
        from app.publisher.coupon_guide_promo import post_coupon_guide_promo
        force_cg = "--coupon-guide" in sys.argv or "--force-coupon-guide" in sys.argv
        cg_success, cg_msg = await post_coupon_guide_promo(force=force_cg)
        if cg_success:
            print(f"[COUPON GUIDE AUTO-POST] {cg_msg}")
    except Exception as e:
        print(f"[!] Coupon guide promo check error: {e}")

    # Automated Check: Strategic Cross-Promotion for France Channel (@francedealsdz in @DzAliexpress0)
    try:
        from app.publisher.france_cross_promo import check_and_post_france_cross_promo
        force_fr_ad = "--france-ad" in sys.argv or "--force-france-ad" in sys.argv
        fr_ad_success, fr_ad_msg = await check_and_post_france_cross_promo(force=force_fr_ad)
        if fr_ad_success:
            print(f"[FRANCE CROSS-PROMO AUTO-POST] {fr_ad_msg}")
    except Exception as e:
        print(f"[!] France cross-promo check error: {e}")

    # Automated Check: Religious & Spiritual Reminders (Jumu'ah & Fajr Salah)
    try:
        from app.publisher.religious_reminders import check_and_auto_post_religious_reminders
        rel_results = await check_and_auto_post_religious_reminders(force=False)
        for r in rel_results:
            if r.get("success"):
                print(f"[RELIGIOUS REMINDER AUTO-POST] Posted {r.get('type')} reminder to channel (Msg ID: {r.get('message_id')})")
    except Exception as e:
        print(f"[!] Religious reminder check error: {e}")

    # Automated Check: Expired Deals / Dead Links Auto-Updater (Checks last 24h posts in @DzAliexpress0)
    try:
        from app.publisher.state_tracker import check_and_update_expired_deals
        expired_count = await check_and_update_expired_deals()
        if expired_count > 0:
            print(f"[EXPIRED DEALS UPDATER] Edited {expired_count} dead/out-of-stock post(s) in channel with 'انتهى العرض'.")
    except Exception as e:
        print(f"[!] Expired deals updater check error: {e}")

    # Automated Check: Ended Promo Concluded Notice & Batch Modification of Old Promo Posts
    try:
        from app.publisher.promo_end_updater import process_ended_promo_lifecycle
        promo_end_res = await process_ended_promo_lifecycle(channel_kind="algeria", bot_token=get_bot_token())
        if promo_end_res.get("edited") or promo_end_res.get("concluded_posted"):
            print(f"[PROMO END LIFECYCLE] {promo_end_res}")
    except Exception as e:
        print(f"[!] Promo end lifecycle check error: {e}")

    # Automated Check: Pre-11.11 & Black Friday Currency & Warm-up Advisory (Strictly Oct 10 - Nov 10, 3-4 days randomized)
    try:
        from app.publisher.pre_11_11_advisory import check_and_auto_post_pre_11_11_advisory
        force_pre11 = "--pre11" in sys.argv or "--force-pre11" in sys.argv
        pre11_success, pre11_msg, pre11_mid = await check_and_auto_post_pre_11_11_advisory(bot_token=get_bot_token(), force=force_pre11)
        if pre11_success:
            print(f"[PRE-11.11 ADVISORY AUTO-POST] {pre11_msg} (Msg ID: {pre11_mid})")
    except Exception as e:
        print(f"[!] Pre-11.11 advisory check error: {e}")

    # Daily Tajmi3at / Compilations (Active ONLY when explicitly requested with --tajmi3at)
    if force_tajmi3at:
        try:
            from app.publisher.regrouper import check_and_publish_regrouped_bulletins
            bulletins = await check_and_publish_regrouped_bulletins(bot_token=get_bot_token(), force=True)
            if bulletins:
                print(f"[TAJMI3AT POST] Published {len(bulletins)} event roundup bulletin(s): {[b['category'] for b in bulletins]}")
        except Exception as e:
            print(f"[!] Daily tajmi3at error: {e}")

    # Dynamic Interval & Day/Night Schedule Check (40 min daytime sweep, night paused)
    from app.publisher.state_tracker import is_deal_posting_due, record_sweep_completed, record_deal_posted_time, is_algerian_peak_hour
    is_due, schedule_msg, active_interval = is_deal_posting_due(channel="algeria")
    print(f"\n[SCHEDULE EVALUATION] {schedule_msg}")
    if not is_due and not force:
        print(f"--> Skipping deal collection this run. ({schedule_msg})")
        return 0

    # Anti-Flood Pacer & Traffic Evaluation (Peak hours & Major Warm-up / Festival boost)
    active_p = promo_tracker.get_active_promo()
    is_warmup_or_event = bool(active_p and ("warm-up" in active_p.name.lower() or "11.11" in active_p.name or "festival" in active_p.name.lower()))
    is_peak = is_algerian_peak_hour()
    if is_warmup_or_event:
        max_deals_per_channel = 60
        MAX_DEALS_PER_RUN = 100
    else:
        max_deals_per_channel = 15 if is_peak else 10
        MAX_DEALS_PER_RUN = 30 if is_peak else 20
    print(f"[PACER TRAFFIC STATUS] Promo/Warmup Boost: {'ON (Up to 8 deals/ch, 25 max)' if is_warmup_or_event else ('Peak Boost ON' if is_peak else 'Paced')} | Max run limit: {MAX_DEALS_PER_RUN}")

    published_deals = []
    deals_published_this_run = 0
    seen_products = set()
    seen_titles = []

    from app.publisher.state_tracker import sync_deleted_channel_posts
    needs_repost_keys = set()  # Strictly disabled: never re-post deals deleted by admin/user
    if needs_repost_keys:
        print(f"[DELETED POSTS SYNC] Found {len(needs_repost_keys)} post(s) deleted from channel, ready to repost: {needs_repost_keys}")

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9,ar;q=0.8"
    }
    from app.publisher.state_tracker import (
        get_monitored_channel_last_id,
        record_monitored_channel_last_id,
        is_post_already_published,
        is_post_handled,
        record_post_published,
        record_post_handled,
        compute_post_text_hash,
        did_handled_post_text_change,
        record_competitor_sighting,
        is_hot_deal_repost_eligible,
        record_hot_deal_repost,
        is_recent_cross_channel_duplicate,
        refresh_channel_cache,
        is_same_deal_title
    )
    await refresh_channel_cache(force=True)

    async with httpx.AsyncClient(headers=headers, timeout=20.0, follow_redirects=True) as client:
        DEFAULT_START_IDS = {
            "lodydeals": 45969,
            "ecksdeal": 6008,
            "zedstoreonline": 39580,
            "aniscoupons": 34100,
            "bnddeals": 51170,
        }

        for ch in CHANNELS:
            if len(published_deals) >= MAX_DEALS_PER_RUN:
                break

            clean_ch = ch.lower()
            last_seen_id = get_monitored_channel_last_id(ch)
            start_target_id = DEFAULT_START_IDS.get(clean_ch, 0)
            if last_seen_id is None or last_seen_id < start_target_id:
                min_id_needed = start_target_id
            else:
                min_id_needed = max(start_target_id, last_seen_id)

            print(f"\n---> Scanning channel @{ch} (target start #{start_target_id}, last seen #{last_seen_id})...")
            try:
                block_items = []
                seen_pids = set()
                cur_url = f"https://t.me/s/{ch}"
                max_pages = 6

                for page in range(max_pages):
                    resp = None
                    last_err = None
                    for attempt in range(3):
                        try:
                            resp = await client.get(cur_url)
                            if resp.status_code == 200:
                                break
                        except Exception as get_err:
                            last_err = get_err
                            await asyncio.sleep(1.0)

                    if not resp or resp.status_code != 200:
                        err_detail = f" (err: {last_err})" if last_err else ""
                        print(f"  [!] HTTP {resp.status_code if resp else 'TIMEOUT'}{err_detail} for @{ch} (page {page+1})")
                        break

                    soup = BeautifulSoup(resp.text, "html.parser")
                    page_blocks = soup.find_all("div", class_="tgme_widget_message")
                    if not page_blocks:
                        break

                    page_items = []
                    for b in page_blocks:
                        dp = b.get("data-post", "")
                        if "/" in dp and dp.split("/")[-1].isdigit():
                            pid = int(dp.split("/")[-1])
                            if pid not in seen_pids:
                                seen_pids.add(pid)
                                page_items.append((pid, b))

                    block_items.extend(page_items)
                    min_id_on_page = min(p[0] for p in page_items) if page_items else 0

                    if min_id_needed and min_id_on_page <= min_id_needed:
                        break
                    if min_id_on_page == 0:
                        break

                    cur_url = f"https://t.me/s/{ch}?before={min_id_on_page}"

                print(f"  Found {len(block_items)} total message blocks across pages in @{ch}")
                if not block_items:
                    print(f"  [@{ch}] Web preview returned 0 blocks (redirected or throttled). Probing direct posts with ?embed=1...")
                    probe_start = (last_seen_id or start_target_id) + 1
                    consecutive_misses = 0
                    cur_pid = probe_start
                    while consecutive_misses < 3 and cur_pid <= probe_start + 25:
                        try:
                            probe_resp = await client.get(f"https://t.me/{ch}/{cur_pid}?embed=1")
                            if probe_resp.status_code == 200 and f'data-post="{clean_ch}/{cur_pid}"' in probe_resp.text.lower():
                                consecutive_misses = 0
                                soup_probe = BeautifulSoup(probe_resp.text, "html.parser")
                                widget = soup_probe.find("div", class_="tgme_widget_message")
                                if widget:
                                    block_items.append((cur_pid, widget))
                            else:
                                consecutive_misses += 1
                        except Exception:
                            consecutive_misses += 1
                        cur_pid += 1

                if not block_items:
                    print(f"  No valid post IDs found in @{ch}")
                    continue

                current_max_id = max(b_id for b_id, _ in block_items)

                # Process posts starting from 8:00 AM kickoff, filtering out already published/handled.
                # Also automatically re-evaluate skipped posts if the source channel later edited them.
                new_blocks = []
                for b_id, b in block_items:
                    if b_id < start_target_id or is_post_already_published(ch, b_id):
                        continue
                    if not is_post_handled(ch, b_id) or f"{clean_ch}:{b_id}" in needs_repost_keys:
                        new_blocks.append((b_id, b))
                    else:
                        td_chk = find_message_text_div(b)
                        raw_chk = extract_telegram_html_text(td_chk) if td_chk else ""
                        if did_handled_post_text_change(ch, b_id, raw_chk):
                            print(f"  [EDITED POST RECHECK] @{ch} #{b_id} text changed since last skip — re-evaluating.")
                            new_blocks.append((b_id, b))

                # Pre-filter for message freshness (< 18h) and auto-mark ancient stale posts as handled
                fresh_blocks = []
                for b_id, b in new_blocks:
                    time_el = b.find("time")
                    msg_dt = None
                    if time_el and time_el.get("datetime"):
                        try:
                            msg_dt = datetime.fromisoformat(time_el["datetime"].replace("Z", "+00:00"))
                        except Exception:
                            pass
                    text_div = find_message_text_div(b)
                    raw_text = extract_telegram_html_text(text_div) if text_div else ""
                    is_fresh, _ = promo_tracker.validate_deal_freshness(raw_text, msg_dt, max_hours=18)
                    if not is_fresh:
                        record_post_handled(ch, b_id)
                        continue
                    fresh_blocks.append((b_id, b))

                if fresh_blocks:
                    # Sort chronologically from 8:00 AM forward
                    fresh_blocks.sort(key=lambda x: x[0])
                    print(f"  [@{ch}] Found {len(fresh_blocks)} fresh candidate post(s) to process from 8:00 AM (range #{fresh_blocks[0][0]}..#{fresh_blocks[-1][0]}).")
                else:
                    print(f"  [NO NEW POSTS] @{ch} has no new or fresh messages (last seen: #{last_seen_id}, current: #{current_max_id}).")
                    if last_seen_id is not None and current_max_id > last_seen_id:
                        record_monitored_channel_last_id(ch, current_max_id)
                    continue

                # Anti-Flood Pacing: pace active fresh deals
                active_blocks = fresh_blocks
                if len(active_blocks) > max_deals_per_channel:
                    print(f"  [ANTI-FLOOD PACER] Channel @{ch} has {len(active_blocks)} fresh deals. Pacing: publishing top {max_deals_per_channel}, holding remainder for next cycle.")
                    to_process_blocks = active_blocks[:max_deals_per_channel]
                else:
                    to_process_blocks = active_blocks

                max_processed_id = last_seen_id or 0

                for msg_id, block in to_process_blocks:
                    if len(published_deals) >= MAX_DEALS_PER_RUN:
                        break

                    text_div = find_message_text_div(block)
                    time_el_early = block.find("time")
                    msg_dt_early = None
                    if time_el_early and time_el_early.get("datetime"):
                        try:
                            msg_dt_early = datetime.fromisoformat(time_el_early["datetime"].replace("Z", "+00:00"))
                        except Exception:
                            pass
                    if not text_div:
                        is_very_fresh_draft = (
                            msg_dt_early is not None
                            and (datetime.now(timezone.utc) - msg_dt_early).total_seconds() < 300
                        )
                        if is_very_fresh_draft:
                            print(f"  [DRAFT GRACE] @{ch} #{msg_id} has no caption yet (<5m old) — deferring to next cycle.")
                            continue
                        max_processed_id = max(max_processed_id, msg_id)
                        record_post_handled(ch, msg_id, text_hash=compute_post_text_hash(""))
                        continue

                    # Extract source post photo if present (competitor's coupon banner)
                    source_photo_url = None
                    photo_wrap = block.find("a", class_="tgme_widget_message_photo_wrap")
                    if photo_wrap and photo_wrap.get("style"):
                        m_url = re.search(r"url\(['\"]?(https?://[^'\"]+)['\"]?\)", photo_wrap["style"])
                        if m_url:
                            source_photo_url = m_url.group(1)

                    raw_text = extract_telegram_html_text(text_div)

                    # Autonomous Event Knower: Sniff any official promo festivals, sale announcements, or coupon batches
                    try:
                        sniffed_ev = promo_tracker.sniff_and_register_event(raw_text, media_url=source_photo_url)
                        if sniffed_ev:
                            print(f"  [EVENT KNOWER] Discovered & registered event: {sniffed_ev.name} ({sniffed_ev.start_date.strftime('%d/%m')} - {sniffed_ev.end_date.strftime('%d/%m')}) with {len(sniffed_ev.coupon_tiers)} DZ codes, {len(sniffed_ev.coupon_tiers_fr or [])} FR codes")
                    except Exception as ev_err:
                        logger.debug(f"Event sniffing skipped: {ev_err}")

                    # 1. Parse message timestamp and enforce maximum 2h freshness
                    time_el = block.find("time")
                    msg_dt = None
                    if time_el and time_el.get("datetime"):
                        try:
                            msg_dt = datetime.fromisoformat(time_el["datetime"].replace("Z", "+00:00"))
                        except Exception:
                            pass

                    # 2. Promo calendar freshness & expired campaign check
                    is_fresh, freshness_reason = promo_tracker.validate_deal_freshness(raw_text, msg_dt)
                    if not is_fresh:
                        print(f"  [EXPIRED / STALE SKIPPED] {freshness_reason}")
                        max_processed_id = max(max_processed_id, msg_id)
                        record_post_handled(ch, msg_id)
                        continue

                    # 3. Smart spam filtering
                    raw_text_hash = compute_post_text_hash(raw_text)
                    is_spam, spam_reason = is_spam_or_non_deal(raw_text)
                    if is_spam:
                        is_short_draft = (
                            "too short or empty" in (spam_reason or "").lower()
                            and msg_dt is not None
                            and (datetime.now(timezone.utc) - msg_dt).total_seconds() < 300
                        )
                        if is_short_draft:
                            print(f"  [DRAFT GRACE] @{ch} #{msg_id} text too short (<5m old) — deferring to next cycle.")
                            continue
                        print(f"  [SPAM/NON-DEAL SKIPPED] @{ch} #{msg_id}: {spam_reason}")
                        max_processed_id = max(max_processed_id, msg_id)
                        record_post_handled(ch, msg_id, text_hash=raw_text_hash)
                        continue

                    # 3.5. One dynamic coupon mechanism for all monitored channels:
                    # detect the situation, use the post's own coupons, publish our version.
                    from app.ai.coupon_bulletins import detect_bulletin_kind
                    if detect_bulletin_kind(raw_text) is not None:
                        if await publish_coupon_bulletin(raw_text, ch, msg_id):
                            deals_published_this_run += 1
                            published_deals.append(f"COUPONBULLETIN_{ch}_{msg_id}")
                        max_processed_id = max(max_processed_id, msg_id)
                        record_monitored_channel_last_id(ch, msg_id)
                        record_post_handled(ch, msg_id)
                        continue

                    # Check: Multi-Deal Roundup / Tajmi3at Compilation (e.g. SSD compilation, phones roundup)
                    # Publish incoming competitor Tajmi3at 1:1 (deduped against recent roundups).
                    if is_multi_deal_compilation(raw_text):
                        published_multi = await publish_incoming_multi_deal_post(
                            raw_text=raw_text,
                            source_channel=ch,
                            source_msg_id=msg_id
                        )
                        if published_multi:
                            deals_published_this_run += 1
                            published_deals.append(f"TAJMI3AT_{ch}_{msg_id}")
                        max_processed_id = max(max_processed_id, msg_id)
                        record_monitored_channel_last_id(ch, msg_id)
                        record_post_handled(ch, msg_id)
                        continue

                    # Check: Coupon Claim / Reservation Post (e.g. 09:00 AM restock links, claim center)
                    # Opt-in only: a coupon wall is not a deal. When disabled we mark the
                    # post handled and skip it entirely (never fall through to extraction).
                    from app.aliexpress.parser import is_coupon_claim_post
                    if is_coupon_claim_post(raw_text):
                        if not bool(getattr(settings, "COUPON_CLAIM_POSTS_ENABLED", False)):
                            logger.info(
                                f"Skipping coupon-claim post {ch} #{msg_id} "
                                "(COUPON_CLAIM_POSTS_ENABLED is false)"
                            )
                            max_processed_id = max(max_processed_id, msg_id)
                            record_monitored_channel_last_id(ch, msg_id)
                            record_post_handled(ch, msg_id)
                            continue
                        published_claim = await publish_incoming_coupon_claim_post(
                            raw_text=raw_text,
                            source_channel=ch,
                            source_msg_id=msg_id
                        )
                        if published_claim:
                            deals_published_this_run += 1
                            published_deals.append(f"COUPON_CLAIM_{ch}_{msg_id}")
                            max_processed_id = max(max_processed_id, msg_id)
                            record_monitored_channel_last_id(ch, msg_id)
                            record_post_handled(ch, msg_id)
                            continue

                    # 4. Extract deal or coupon list (pass source_photo_url as fallback image)
                    extracted = await product_extractor.extract_from_message(raw_text, media_path=source_photo_url)
                    if not extracted or not extracted.is_valid:
                        # Automated check: Competitor channel service announcements (China holidays, customs, courier notices)
                        from app.aliexpress.parser import detect_channel_announcement
                        from app.publisher.state_tracker import is_channel_announcement_eligible, record_channel_announcement_published
                        is_ann, ann_text, ann_tag = detect_channel_announcement(raw_text)
                        if is_ann and ann_tag:
                            now_dz = datetime.now(timezone(timedelta(hours=1)))
                            today_str = now_dz.strftime("%Y-%m-%d")
                            if is_channel_announcement_eligible(ann_tag, today_str):
                                token = getattr(settings, "TELEGRAM_BOT_TOKEN", None) or getattr(settings, "ADMIN_BOT_TOKEN", None) or os.getenv("TELEGRAM_BOT_TOKEN") or os.getenv("ADMIN_BOT_TOKEN")
                                if token:
                                    try:
                                        target_chat = getattr(settings, "TARGET_CHANNEL_ID", None) or getattr(settings, "TELEGRAM_CHANNEL", None) or os.getenv("TARGET_CHANNEL_ID", "@DzAliexpress0")
                                        async with httpx.AsyncClient(timeout=10.0) as ann_client:
                                            resp_ann = await ann_client.post(
                                                f"https://api.telegram.org/bot{token}/sendMessage",
                                                json={
                                                    "chat_id": target_chat,
                                                    "text": ann_text,
                                                    "parse_mode": "HTML",
                                                    "disable_web_page_preview": True
                                                }
                                            )
                                            if resp_ann.status_code == 200 and resp_ann.json().get("ok"):
                                                record_channel_announcement_published(ann_tag, today_str)
                                                print(f"  [ANNOUNCEMENT PUBLISHED] Auto-posted '{ann_tag}' announcement to {settings.TARGET_CHANNEL_ID}")
                                    except Exception as e:
                                        print(f"  [!] Failed to publish announcement: {e}")

                        # General Ad-Hoc / Surprise AliExpress news, coins tips, or shipping notices
                        if not (is_ann and ann_tag):
                            from app.ai.adhoc_posts import classify_adhoc_post
                            if classify_adhoc_post(raw_text) is not None:
                                if await publish_adhoc_news_post(raw_text, ch, msg_id):
                                    deals_published_this_run += 1
                                    published_deals.append(f"ADHOC_{ch}_{msg_id}")
                                max_processed_id = max(max_processed_id, msg_id)
                                record_monitored_channel_last_id(ch, msg_id)
                                record_post_handled(ch, msg_id)
                                continue

                        has_ali_link = bool(re.search(r'(?:aliexpress\.(?:com|ru)|s\.click\.aliexpress\.com)', raw_text, re.IGNORECASE))
                        if has_ali_link and not (is_ann and ann_tag):
                            print(f"  [TRANSIENT EXTRACTION FAILURE] Post #{msg_id} has AliExpress link but extraction was incomplete. Leaving for retry.")
                            continue
                        max_processed_id = max(max_processed_id, msg_id)
                        record_post_handled(ch, msg_id, text_hash=raw_text_hash)
                        continue

                    # 4.5. Detect rare France drops on Arabic channels (e.g. they type "عروض ففرنسا", "خاص بفرنسا", etc.)
                    # Auto-route them to the French channel @francedealsdz while skipping them for @DzAliexpress0!
                    if is_france_deal(raw_text, url=f"{extracted.original_url} {extracted.canonical_url}", country_info=extracted.country_info):
                        print(f"  [EXPLICIT FRANCE DROP DETECTED] Post #{msg_id} from @{ch} is an explicit France deal ('عروض ففرنسا'). Routing to @francedealsdz...")
                        try:
                            from scripts.post_france_deals import publish_extracted_deal_to_france
                            routed = await publish_extracted_deal_to_france(
                                extracted=extracted,
                                raw_text=raw_text,
                                source_photo_url=source_photo_url,
                                channel_username=ch,
                                msg_id=msg_id
                            )
                            if routed:
                                print(f"  [FRANCE ROUTER SUCCESS] Posted French drop {extracted.product_id} to @francedealsdz!")
                        except Exception as e:
                            print(f"  [!] Failed to auto-route France drop: {e}")
                        max_processed_id = max(max_processed_id, msg_id)
                        record_monitored_channel_last_id(ch, msg_id)
                        record_post_handled(ch, msg_id)
                        continue



                    # 5. Category whitelist. Coupon bulletins are already handled by the
                    # single dynamic mechanism at 3.5 — no calendar-gated second path.
                    allowed, reject_reason = is_allowed_category(
                        extracted.title or '',
                        raw_text,
                        channel_username=ch
                    )
                    if not allowed:
                        print(f"  [CATEGORY FILTERED] {reject_reason}")
                        max_processed_id = max(max_processed_id, msg_id)
                        record_post_handled(ch, msg_id)
                        continue

                    # 5.5. Coupon walls are not single product deals (handled exclusively by 3.5).
                    # Without this guard a 2-variant deal misread as COUPONS_* turns into a fake $15 post.
                    if (
                        extracted.is_coupon_list
                        or is_coupon_bulletin_post(extracted.title or "", raw_text)
                        or str(extracted.product_id or "").startswith("COUPONS_")
                    ):
                        print(f"  [NOT A PRODUCT] Coupon wall misread as a deal: #{msg_id} from {ch} -> '{extracted.title}'")
                        max_processed_id = max(max_processed_id, msg_id)
                        record_monitored_channel_last_id(ch, msg_id)
                        record_post_handled(ch, msg_id)
                        continue

                    # 6. Validate by Post ID & check Cross-Channel duplicates vs Repeat Posts / Restocks:
                    # Enforce full 24h cooldown to prevent duplicate reposts,
                    # while allowing genuine Restock / Return and Price-Drop exceptions!
                    from app.aliexpress.parser import detect_restock_deal
                    is_restock = detect_restock_deal(raw_text)

                    # Every competitor push of a product we already posted is a hot-deal signal.
                    if extracted.product_id:
                        record_competitor_sighting(extracted.product_id, ch, extracted.current_price)

                    is_dup, dup_reason, is_price_drop = is_recent_cross_channel_duplicate(
                        extracted.product_id, ch, current_price=extracted.current_price, title=extracted.title or "",
                        cooldown_hours=getattr(settings, "DUPLICATE_COOLDOWN_HOURS", 12.0), raw_text=raw_text
                    )
                    is_hot_repost = False
                    if is_dup:
                        print(f"  [CROSS-CHANNEL DUPLICATE BLOCKED] {dup_reason}")
                        max_processed_id = max(max_processed_id, msg_id)
                        record_monitored_channel_last_id(ch, msg_id)
                        record_post_handled(ch, msg_id)
                        continue

                    if is_restock:
                        print(f"  [🚨 RESTOCK EXCEPTION] Competitor announced return/restock! Reposting with restock urgency hook.")
                    elif is_price_drop:
                        print(f"  [📉 PRICE-DROP EXCEPTION] {dup_reason}! Reposting with updated price & hook.")

                    if extracted.product_id and extracted.product_id in seen_products:
                        print(f"  [DUPLICATE IN CURRENT RUN] Product ID '{extracted.product_id}' was already published in this run!")
                        max_processed_id = max(max_processed_id, msg_id)
                        record_monitored_channel_last_id(ch, msg_id)
                        record_post_handled(ch, msg_id)
                        continue

                    if extracted.title and any(is_same_deal_title(extracted.title, st) for st in seen_titles):
                        print(f"  [SIMILAR TITLE IN CURRENT RUN] Deal title '{extracted.title[:40]}' matches deal already posted in this run!")
                        max_processed_id = max(max_processed_id, msg_id)
                        record_monitored_channel_last_id(ch, msg_id)
                        record_post_handled(ch, msg_id)
                        continue

                    # 6.5. Deterministic intelligence gate (no LLM, no network).
                    # Shadow mode logs only; enforce mode can suppress low-value deals.
                    intel_result = evaluate_deal_gate(
                        extracted=extracted,
                        channel=ch,
                        raw_text=raw_text,
                        message_dt=msg_dt,
                        is_restock=is_restock,
                        is_price_drop=is_price_drop,
                    )
                    if not intel_result.allowed:
                        print(f"  [INTEL SKIP] {intel_result.log_line()}")
                        max_processed_id = max(max_processed_id, msg_id)
                        record_monitored_channel_last_id(ch, msg_id)
                        record_post_handled(ch, msg_id)
                        continue

                    # 6.55. Historical Price Check across all tracked deals (e.g. Lody, Anis, ZedStore, etc.)
                    hist_insight = None
                    if not extracted.is_coupon_list and extracted.current_price and extracted.current_price > 0:
                        try:
                            from app.publisher.price_history import check_historical_price
                            hist_insight = check_historical_price(
                                product_id=extracted.product_id,
                                title=extracted.title or "",
                                current_price=extracted.current_price,
                            )
                            if hist_insight.is_all_time_low:
                                print(f"  [HISTORICAL LOW] {hist_insight.badge_ar} (seen {hist_insight.seen_count}x, via {hist_insight.matched_by})")
                                is_price_drop = True
                        except Exception as hist_err:
                            logger.debug(f"Historical price check skipped: {hist_err}")

                    # 6.6. Dynamic event-aware pacing & quality gate (no hard daily cap).
                    from app.publisher.state_tracker import evaluate_dynamic_pacing
                    pace_ok, dyn_score, pace_reason = evaluate_dynamic_pacing(
                        title=extracted.title or "",
                        price=extracted.current_price,
                        has_coupon=bool(extracted.coupon_code),
                        has_coins=bool(extracted.has_points_discount),
                        is_price_drop=is_price_drop,
                        is_restock=is_restock,
                        source_channel=ch,
                    )
                    if not pace_ok:
                        print(f"  [DYNAMIC PACING SKIP] {pace_reason} | {extracted.title[:40]}")
                        max_processed_id = max(max_processed_id, msg_id)
                        record_monitored_channel_last_id(ch, msg_id)
                        record_post_handled(ch, msg_id)
                        continue

                    if extracted.product_id:
                        seen_products.add(extracted.product_id)
                    if extracted.title:
                        seen_titles.append(extracted.title)

                    # 7. Official Studio Photo ONLY (Never leak competitor channel watermarks)
                    img_url = extracted.image_url
                    is_telegram_img = bool(img_url and any(d in str(img_url) for d in ["telesco.pe", "telegram", "cdn-telegram"]))
                    if (not img_url or is_telegram_img) and extracted.product_id:
                        clean_img = await product_extractor._fetch_clean_aliexpress_image(extracted.product_id)
                        if clean_img:
                            img_url = clean_img
                    if not img_url and source_photo_url and extracted.is_coupon_list:
                        img_url = source_photo_url
                    if not extracted.is_coupon_list:
                        if not img_url or any(d in str(img_url) for d in ["telesco.pe", "telegram", "cdn-telegram"]):
                            print(f"  [NO CLEAN PHOTO] Image fetch incomplete for {extracted.product_id}. Leaving for retry.")
                            continue

                    # 8. Build affiliate URL matching the true source destination mode
                    # (never force coin-index on direct /item/, coupon-only, or high-value deals)
                    from app.aliexpress.parser import detect_source_deal_type_from_url
                    resolved_src_url = getattr(extracted, "final_url", None) or extracted.original_url or extracted.canonical_url
                    if extracted.is_coupon_list:
                        deal_type = "item"
                    else:
                        deal_type = detect_source_deal_type_from_url(resolved_src_url, raw_text)

                    backup_aff_link = None
                    if extracted.is_coupon_list and getattr(extracted, "is_restricted_event", False) and ("_c38iyTZR" in extracted.original_url or "brand" in raw_text.lower()):
                        aff_link = "https://s.click.aliexpress.com/e/_c3F40Fvf"
                    else:
                        aff_link, backup_aff_link = await affiliate_service.create_affiliate_links_pair(
                            product_url=extracted.canonical_url,
                            product_id=extracted.product_id if not extracted.is_coupon_list else None,
                            deal_type=deal_type
                        )
                    from api.coin_bot import ensure_affiliate
                    aff_link = ensure_affiliate(aff_link, pid=extracted.product_id if not extracted.is_coupon_list else None)
                    if backup_aff_link:
                        backup_aff_link = ensure_affiliate(backup_aff_link, pid=extracted.product_id if not extracted.is_coupon_list else None)

                    # Only mark coin discount flag when the deal is genuinely a coin deal
                    if deal_type in ("coin", "coin_item") and not extracted.is_coupon_list:
                        extracted.has_points_discount = True

                    # 10. Clean noisy titles / filter unpriced slop via Gemini, then generate 1:1 mirror caption
                    effective_title = extracted.title
                    if not extracted.is_coupon_list:
                        try:
                            from app.ai.gemini_reformatter import reformat_deal_with_gemini
                            gem_deal = await reformat_deal_with_gemini(
                                raw_text=raw_text,
                                extracted_title=extracted.title or "",
                                language="ar",
                                region="algeria",
                            )
                            if gem_deal.is_slop and not extracted.current_price:
                                print(f"  [GEMINI DEAL SLOP REJECTED] #{msg_id} from {ch}: {gem_deal.reason}")
                                max_processed_id = max(max_processed_id, msg_id)
                                record_monitored_channel_last_id(ch, msg_id)
                                record_post_handled(ch, msg_id)
                                continue
                            if gem_deal.clean_title:
                                effective_title = gem_deal.clean_title
                        except Exception as gem_err:
                            logger.debug(f"Gemini deal polish skipped for {ch} #{msg_id}: {gem_err}")

                    if ch.lower() == "lodydeals":
                        caption = format_lodydeals_caption_1to1(
                            raw_text=raw_text,
                            affiliate_url=aff_link,
                            coupon_code=extracted.coupon_code,
                            extracted_title=effective_title,
                            deal_type=deal_type,
                            usd_price=extracted.current_price,
                            eur_price=extracted.current_price_eur,
                            backup_affiliate_url=backup_aff_link,
                        )
                    elif ch.lower() in ["ecksdeal", "zedstoreonline", "aniscoupons", "bnddeals"]:
                        caption = format_competitor_to_lody_1to1(
                            raw_text=raw_text,
                            affiliate_url=aff_link,
                            coupon_code=extracted.coupon_code,
                            extracted_title=effective_title,
                            deal_type=deal_type,
                            usd_price=extracted.current_price,
                            eur_price=extracted.current_price_eur,
                            backup_affiliate_url=backup_aff_link,
                        )
                    else:
                        caption = await caption_generator.generate(
                            title=effective_title or "AliExpress Deal",
                            usd_price=extracted.current_price,
                            eur_price=extracted.current_price_eur,
                            affiliate_url=aff_link,
                            coupon_code=extracted.coupon_code,
                            seller_coupon=extracted.seller_coupon,
                            has_points_discount=extracted.has_points_discount,
                            country_info=extracted.country_info,
                            coupon_list=extracted.coupon_list if extracted.is_coupon_list else None,
                            promo_tag=None,
                            is_price_drop=is_price_drop,
                            is_restock=is_restock,
                            coin_url=None,
                            raw_text=raw_text,
                            deal_type=deal_type,
                            backup_affiliate_url=backup_aff_link,
                        )

                    if hist_insight and hist_insight.is_all_time_low and hist_insight.badge_ar:
                        caption = hist_insight.badge_ar + "\n\n" + caption
                    elif is_hot_repost:
                        caption = "🚨 <b>الحق قبل ما يخلص — العرض مطلوب بزاف</b>\n\n" + caption

                    from app.ai.validator import caption_validator
                    validation = caption_validator.validate(
                        caption=caption,
                        expected_title=extracted.title or "",
                        expected_usd_price=extracted.current_price,
                        expected_eur_price=extracted.current_price_eur,
                        expected_affiliate_url=aff_link,
                        expected_coupon=extracted.coupon_code,
                        expected_points=extracted.has_points_discount,
                        is_coupon_list=extracted.is_coupon_list
                    )
                    if not validation.approved:
                        print(f"  [VALIDATION REJECTED] Deal #{msg_id} failed quality/security check: {validation.errors}")
                        max_processed_id = max(max_processed_id, msg_id)
                        record_monitored_channel_last_id(ch, msg_id)
                        record_post_handled(ch, msg_id)
                        continue

                    # 10. Prepare Image with subtle circular DealScout logo watermark
                    local_img_file = None
                    if extracted.is_coupon_list:
                        if extracted.coupon_list:
                            active_p = promo_tracker.get_active_promo()
                            promo_title = active_p.name if active_p else "Brand Day"
                            local_img_file = media_renderer.render_coupon_bulletin_card(
                                extracted.coupon_list,
                                promo_title=promo_title,
                                channel_handle="@DzAliexpress0",
                                is_french=False
                            )

                        # 1. Check for user-provided custom event artwork
                        if active_p and "11.11" in active_p.name:
                            bonanza_art = os.path.join(settings.BASE_DIR, "assets", "11.11 Global Shopping Coupon Bonanza.png")
                            if os.path.exists(bonanza_art):
                                local_img_file = bonanza_art

                        # Fallback to official AliExpress Choice Day banner image
                        official_banner = os.path.join(settings.BASE_DIR, "storage", "assets", "choice_day_banner.png")
                        if not local_img_file and os.path.exists(official_banner):
                            local_img_file = official_banner
                    elif img_url:
                        if isinstance(img_url, (str, Path)) and os.path.exists(str(img_url)):
                            local_img_file = Path(img_url)
                        else:
                            downloaded = await media_downloader.download_image(img_url, extracted.product_id)
                            if downloaded:
                                local_img_file = media_renderer.prepare_post_image(
                                    downloaded,
                                    extracted.product_id,
                                    extracted.title,
                                    usd_price=extracted.current_price
                                )

                    if not local_img_file and img_url and not any(d in str(img_url) for d in ["telesco.pe", "t.me", "telegram.org"]):
                        local_img_file = img_url

                    if not local_img_file or (isinstance(local_img_file, (str, Path)) and not str(local_img_file).startswith("http") and not Path(local_img_file).exists()):
                        print(f"  [IMAGE MISSING] Could not prepare image for product #{extracted.product_id}. Leaving for retry.")
                        continue

                    # 11. Save record
                    async with db_context() as s:
                        ch_record = (await s.execute(
                            select(Channel).where(Channel.username == ch)
                        )).scalar_one_or_none()
                        ch_id = ch_record.id if ch_record else 1

                        data_post = block.get("data-post", "")
                        msg_id = int(data_post.split("/")[-1]) if "/" in data_post and data_post.split("/")[-1].isdigit() else 888000 + len(published_deals)

                        src = (await s.execute(
                            select(SourceMessage).where(
                                SourceMessage.channel_id == ch_id,
                                SourceMessage.telegram_message_id == msg_id
                            )
                        )).scalar_one_or_none()

                        if not src:
                            src = SourceMessage(
                                channel_id=ch_id,
                                telegram_message_id=msg_id,
                                message_url=f"https://t.me/{ch}/{msg_id}",
                                raw_text=raw_text
                            )
                            s.add(src)
                            await s.flush()

                        deal = (await s.execute(
                            select(Deal).where(Deal.source_message_id == src.id)
                        )).scalar_one_or_none()

                        if not deal:
                            deal = Deal(
                                source_message_id=src.id,
                                product_id=extracted.product_id,
                                original_url=extracted.original_url,
                                normalized_url=extracted.canonical_url,
                                affiliate_url=aff_link,
                                title=extracted.title,
                                currency="USD",
                                current_price=extracted.current_price,
                                current_price_eur=extracted.current_price_eur,
                                coupon_code=extracted.coupon_code,
                                has_points_discount=extracted.has_points_discount,
                                image_url=img_url,
                                local_image_path=str(local_img_file) if local_img_file else None,
                                quality_score=95 if extracted.is_coupon_list else 90,
                                status="PENDING"
                            )
                            s.add(deal)
                            await s.flush()
                        else:
                            deal.affiliate_url = aff_link
                            deal.current_price = extracted.current_price
                            deal.current_price_eur = extracted.current_price_eur
                            deal.coupon_code = extracted.coupon_code
                            deal.local_image_path = str(local_img_file) if local_img_file else None
                            deal.status = "PENDING"
                            await s.flush()

                        gen_post = (await s.execute(
                            select(GeneratedPost).where(GeneratedPost.deal_id == deal.id)
                        )).scalar_one_or_none()

                        if not gen_post:
                            gen_post = GeneratedPost(
                                deal_id=deal.id,
                                title=deal.title,
                                caption=caption,
                                image_path=str(local_img_file) if local_img_file else None,
                                ai_model="clean_deals_v3",
                                ai_validation_status="APPROVED",
                                status="VALIDATED"
                            )
                            s.add(gen_post)
                        else:
                            gen_post.caption = caption
                            gen_post.image_path = str(local_img_file) if local_img_file else None

                        await s.commit()

                        # 9. Send Photo + Caption to Channel
                        success, err = await telegram_publisher.publish_deal(
                            session=s,
                            deal=deal,
                            caption=caption,
                            image_path=local_img_file,
                            force=True
                        )

                        if success:
                            post_msg_id = getattr(deal, "telegram_message_id", None)
                            if not post_msg_id:
                                try:
                                    post_msg_id = (await s.execute(
                                        select(TelegramPost.telegram_message_id)
                                        .where(TelegramPost.deal_id == deal.id)
                                        .order_by(desc(TelegramPost.id))
                                        .limit(1)
                                    )).scalars().first()
                                except Exception:
                                    post_msg_id = None

                            target_ch = getattr(settings, "TARGET_CHANNEL_ID", None) or getattr(settings, "TELEGRAM_CHANNEL", None) or os.getenv("TARGET_CHANNEL_ID", "@DzAliexpress0")
                            record_post_published(
                                ch, msg_id, deal.product_id, deal.title,
                                channel_msg_id=post_msg_id,
                                price=deal.current_price
                            )
                            if is_hot_repost and deal.product_id:
                                record_hot_deal_repost(deal.product_id)
                            if extracted.is_coupon_list:
                                from app.publisher.state_tracker import record_coupon_bulletin_published
                                active_p = promo_tracker.get_active_promo()
                                record_coupon_bulletin_published(
                                    promo_name=active_p.name if active_p else "Promo",
                                    coupon_list=extracted.coupon_list,
                                    channel_msg_id=post_msg_id,
                                    channel_id=target_ch
                                )
                            record_deal_posted_time()

                            # Check and notify watchlist subscribers for price drops
                            try:
                                from app.publisher.watchlist import notify_watchlist_users
                                if deal.current_price:
                                    alerted = await notify_watchlist_users(
                                        product_id=deal.product_id,
                                        new_price=deal.current_price,
                                        title=deal.title,
                                        affiliate_url=aff_link
                                    )
                                    if alerted > 0:
                                        print(f"  [WATCHLIST] Sent price drop alert to {alerted} user(s) for {deal.product_id}!")
                            except Exception as wl_err:
                                logger.warning(f"Watchlist notification failed: {wl_err}")

                            published_deals.append({
                                "id": deal.id,
                                "channel": ch,
                                "title": deal.title,
                                "price": f"${deal.current_price}" if deal.current_price else "Coupons",
                                "link": aff_link
                            })
                            # Attach the real outcome to the intelligence model.
                            record_published_outcome(intel_result)
                            try:
                                print(f"\n  [PUBLISHED #{len(published_deals)} from @{ch}]")
                                print("  " + "-" * 50)
                                for line in caption.splitlines():
                                    print("   ", line)
                                print("  " + "-" * 50)
                            except Exception:
                                pass

                            await asyncio.sleep(2.0)
                            max_processed_id = max(max_processed_id, msg_id)
                        else:
                            print(f"  [!] Failed to publish: {err}")
                            try:
                                from app.publisher.admin_alerts import notify_admin_error
                                await notify_admin_error("فشل نشر الصفقة (Deal Publish Failed)", f"Product {deal.product_id} ({deal.title[:50]}): {err}", channel="algeria")
                            except Exception:
                                pass

                # Advance high-water mark up to highest post actually processed/filtered (preserves paced deals!)
                if max_processed_id and max_processed_id > (last_seen_id or 0):
                    record_monitored_channel_last_id(ch, max_processed_id)
                elif not to_process_blocks and current_max_id > (last_seen_id or 0):
                    record_monitored_channel_last_id(ch, current_max_id)

            except Exception as e:
                import traceback
                print(f"  [ERROR] @{ch}: {e}")
                traceback.print_exc()
                try:
                    from app.publisher.admin_alerts import notify_admin_error
                    await notify_admin_error("فشل مسح القناة (Channel Sweep Failed)", f"@{ch}: {e}", channel="algeria", exc=e)
                except Exception:
                    pass

    # Record sweep execution and deal posting timestamps
    record_sweep_completed(channel="algeria")
    if published_deals:
        record_deal_posted_time(channel="algeria")

    print("\n" + "=" * 70)
    print(f"SUCCESS: Published {len(published_deals)} deals to {settings.TARGET_CHANNEL_ID}!")
    print("=" * 70)

    return len(published_deals)

async def run_deals_loop(duration: int, interval: int, force: bool = False, force_tajmi3at: bool = False) -> int:
    import time
    start = time.time()
    cycle = 0
    total_published = 0
    logger.info(f"Starting Deals Publisher 24/7 continuous cloud loop: duration={duration}s, interval={interval}s")
    while time.time() - start < duration:
        cycle += 1
        logger.info(f"--- Autonomous Sweep #{cycle} (Elapsed: {int(time.time() - start)}s / {duration}s) ---")
        try:
            pub_alg = await collect_and_post_last_10_deals(force=force if cycle == 1 else False, force_tajmi3at=force_tajmi3at)
            total_published += pub_alg
        except Exception as e:
            logger.error(f"Error in Algeria sweep #{cycle}: {e}")

        try:
            from scripts.post_france_deals import collect_and_post_france_deals
            pub_fr = await collect_and_post_france_deals(force=force if cycle == 1 else False, force_tajmi3at=force_tajmi3at)
            total_published += pub_fr
        except Exception as e:
            logger.error(f"Error in France sweep #{cycle}: {e}")

        remaining = duration - (time.time() - start)
        if remaining <= 0:
            break
        sleep_sec = min(interval, remaining)
        logger.info(f"Sleeping {int(sleep_sec)}s before next sweep...")
        await asyncio.sleep(sleep_sec)
    logger.info(f"Continuous publisher loop completed. Total deals published: {total_published}")
    return total_published

if __name__ == "__main__":
    force_run = "--force" in sys.argv or "-f" in sys.argv
    force_tajmi3at = "--tajmi3at" in sys.argv or "--force-tajmi3at" in sys.argv

    duration = None
    if "--duration" in sys.argv:
        try:
            idx = sys.argv.index("--duration")
            duration = int(sys.argv[idx + 1])
        except (IndexError, ValueError):
            duration = None

    interval = 60
    if "--interval" in sys.argv:
        try:
            idx = sys.argv.index("--interval")
            interval = int(sys.argv[idx + 1])
        except (IndexError, ValueError):
            interval = 60

    try:
        if duration:
            res = asyncio.run(run_deals_loop(duration=duration, interval=interval, force=force_run, force_tajmi3at=force_tajmi3at))
        else:
            res = asyncio.run(collect_and_post_last_10_deals(force=force_run, force_tajmi3at=force_tajmi3at))
        sys.exit(0)
    except Exception as e:
        logger.critical(f"FATAL ERROR in Algeria deals publisher: {e}", exc_info=True)
        try:
            from app.publisher.admin_alerts import notify_admin_error
            asyncio.run(notify_admin_error(
                "تعطل ناشر الجزائر (Algeria Publisher FATAL)",
                str(e)[:600],
                channel="algeria",
                exc=e,
            ))
        except Exception:
            pass
        sys.exit(1)
