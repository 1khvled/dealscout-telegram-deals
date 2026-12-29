"""
Fully Automated Editorial Monthly Sales Calendar Renderer (Pure Pillow + Arabic Reshaper).

Generates a crisp 1280x720 Warm Alabaster Paper & Ink calendar graphic for ANY month
and ANY list of AliExpress sales events — zero browser/Playwright dependency, works
everywhere (GitHub Actions, Vercel, Windows, Linux).

Supports:
  1. `render_monthly_calendar_image(month_ar, events, ...)` — direct dynamic rendering
  2. `render_calendar_from_promo_events(events, now)` — from `promo_tracker` PromoEvent list
  3. `render_monthly_calendar_from_text(raw_text)` — auto-parses scraped Arabic calendar posts
"""
from __future__ import annotations

import hashlib
import re
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import List, Optional, Sequence, Tuple, Dict, Any

from PIL import Image, ImageDraw, ImageFont

try:
    import arabic_reshaper
    from bidi.algorithm import get_display
    HAS_ARABIC_SHAPER = True
except Exception:
    HAS_ARABIC_SHAPER = False

from app.config.settings import settings

DZ_TZ = timezone(timedelta(hours=1))

AR_MONTH_MAP: Dict[str, Tuple[str, str]] = {
    "جانفي": ("جانفي", "JANUARY"),
    "يناير": ("جانفي", "JANUARY"),
    "فيفري": ("فيفري", "FEBRUARY"),
    "فبراير": ("فيفري", "FEBRUARY"),
    "مارس": ("مارس", "MARCH"),
    "أفريل": ("أفريل", "APRIL"),
    "افريل": ("أفريل", "APRIL"),
    "أبريل": ("أفريل", "APRIL"),
    "ابريل": ("أفريل", "APRIL"),
    "ماي": ("ماي", "MAY"),
    "مايو": ("ماي", "MAY"),
    "جوان": ("جوان", "JUNE"),
    "يونيو": ("جوان", "JUNE"),
    "جويلية": ("جويلية", "JULY"),
    "يوليو": ("جويلية", "JULY"),
    "أوت": ("أوت", "AUGUST"),
    "اوت": ("أوت", "AUGUST"),
    "أغسطس": ("أوت", "AUGUST"),
    "سبتمبر": ("سبتمبر", "SEPTEMBER"),
    "أكتوبر": ("أكتوبر", "OCTOBER"),
    "اكتوبر": ("أكتوبر", "OCTOBER"),
    "نوفمبر": ("نوفمبر", "NOVEMBER"),
    "ديسمبر": ("ديسمبر", "DECEMBER"),
}

MONTH_NUM_TO_AR_EN: Dict[int, Tuple[str, str]] = {
    1: ("جانفي", "JANUARY"),
    2: ("فيفري", "FEBRUARY"),
    3: ("مارس", "MARCH"),
    4: ("أفريل", "APRIL"),
    5: ("ماي", "MAY"),
    6: ("جوان", "JUNE"),
    7: ("جويلية", "JULY"),
    8: ("أوت", "AUGUST"),
    9: ("سبتمبر", "SEPTEMBER"),
    10: ("أكتوبر", "OCTOBER"),
    11: ("نوفمبر", "NOVEMBER"),
    12: ("ديسمبر", "DECEMBER"),
}

ACCENT_CYCLE = [
    ((196, 60, 36), (251, 234, 229), (150, 44, 26)),   # Terracotta
    ((15, 106, 120), (226, 242, 244), (10, 78, 88)),   # Deep Teal
    ((184, 107, 0), (253, 242, 222), (138, 80, 0)),    # Amber Gold
    ((51, 65, 85), (234, 238, 243), (30, 41, 59)),     # Slate Ink
]


def _ar(text: str) -> str:
    """Shapes and reorders Arabic/mixed RTL text for crisp Pillow rendering."""
    s = re.sub(r"[\U00010000-\U0010FFFF\u2600-\u27BF\uFE0F]", "", str(text or "")).strip()
    if not s:
        return ""
    if HAS_ARABIC_SHAPER and any("\u0600" <= ch <= "\u06FF" for ch in s):
        try:
            return get_display(arabic_reshaper.reshape(s))
        except Exception:
            return s
    return s


def _load_font(bold: bool, size: int, mono: bool = False) -> ImageFont.FreeTypeFont:
    base_dir = Path(settings.BASE_DIR)
    candidates: List[str] = []
    if mono:
        candidates = [
            "consolab.ttf", "DejaVuSansMono-Bold.ttf", "LiberationMono-Bold.ttf",
            "arialbd.ttf", "DejaVuSans-Bold.ttf",
        ]
    elif bold:
        candidates = [
            str(base_dir / "assets" / "fonts" / "Cairo-Bold.ttf"),
            "arialbd.ttf", "tahomabd.ttf", "segoeuib.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/noto/NotoSansArabic-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
            "DejaVuSans-Bold.ttf",
        ]
    else:
        candidates = [
            str(base_dir / "assets" / "fonts" / "Cairo-Regular.ttf"),
            "arial.ttf", "tahoma.ttf", "segoeui.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/noto/NotoSansArabic-Regular.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
            "DejaVuSans.ttf",
        ]
    for path in candidates:
        try:
            return ImageFont.truetype(path, size)
        except Exception:
            continue
    return ImageFont.load_default()


def _infer_tag_en(title: str) -> str:
    low = title.lower()
    if "choice" in low:
        return "CHOICE DAY"
    if "brand" in low:
        return "BRAND DAY"
    if "11.11" in low or "11/11" in low or "العزاب" in low:
        return "11.11 SALE"
    if "black friday" in low or "بلاك" in low or "الجمعة" in low:
        return "BLACK FRIDAY"
    if "الشتاء" in low or "winter" in low:
        return "WINTER SALE"
    if "الصيف" in low or "summer" in low:
        return "SUMMER SALE"
    if "نهاية الموسم" in low or "season" in low:
        return "SEASON END"
    if "الربيع" in low or "spring" in low:
        return "SPRING SALE"
    if "رمضان" in low or "ramadan" in low:
        return "RAMADAN"
    if "عيد" in low or "eid" in low:
        return "EID SALE"
    if "العودة" in low or "school" in low:
        return "BACK TO SCHOOL"
    if "anniversary" in low or "الذكرى" in low:
        return "ANNIVERSARY"
    return "ALIEXPRESS SALE"


def parse_calendar_events_from_text(raw_text: str) -> Tuple[Optional[str], Optional[str], List[Dict[str, str]]]:
    """
    Detects whether `raw_text` is a monthly AliExpress sales calendar post and extracts:
      (month_ar, month_en, [{"date_range": "01-07", "month_ar": "جانفي", "title": "...", "tag": "..."}, ...])
    Returns (None, None, []) if fewer than 2 dated schedule rows are found.
    """
    if not raw_text:
        return None, None, []

    low = raw_text.lower()
    if not any(kw in low for kw in ("جدول تخفيضات", "رزنامة تخفيضات", "رزنامة العروض", "مواعيد تخفيضات", "تخفيضات شهر")):
        return None, None, []

    # Detect primary month mentioned in header/body
    detected_ar, detected_en = None, None
    for ar_key, (norm_ar, norm_en) in AR_MONTH_MAP.items():
        if ar_key in raw_text:
            detected_ar, detected_en = norm_ar, norm_en
            break

    events: List[Dict[str, str]] = []
    # Match lines like: "- من 1 إلى 7 جانفي: تخفيضات Choice Day"
    pat = re.compile(
        r"من\s*(\d{1,2})\s*(?:إلى|الى|-|–)\s*(\d{1,2})\s*([^\s:،,\-\n]+)?\s*[:\-–—]?\s*(.+)",
        re.IGNORECASE,
    )
    for line in raw_text.splitlines():
        m = pat.search(line.strip())
        if not m:
            continue
        d1 = int(m.group(1))
        d2 = int(m.group(2))
        mo_word = (m.group(3) or "").strip()
        title = m.group(4).strip(" :-–—•*✅🔥📢")
        row_mo_ar = detected_ar or ""
        if mo_word and mo_word in AR_MONTH_MAP:
            row_mo_ar, row_mo_en = AR_MONTH_MAP[mo_word]
            if not detected_ar:
                detected_ar, detected_en = row_mo_ar, row_mo_en
        elif mo_word and not title:
            title = mo_word
        if not title:
            continue
        events.append({
            "date_range": f"{d1:02d}-{d2:02d}",
            "month_ar": row_mo_ar or detected_ar or "",
            "title": title,
            "tag": _infer_tag_en(title),
        })

    if len(events) < 2:
        return None, None, []

    if not detected_ar:
        now_dz = datetime.now(DZ_TZ)
        detected_ar, detected_en = MONTH_NUM_TO_AR_EN.get(now_dz.month, ("جانفي", "JANUARY"))

    return detected_ar, detected_en, events[:6]


def render_monthly_calendar_image(
    month_ar: str,
    month_en: str,
    events: Sequence[Dict[str, str]],
    year: Optional[int] = None,
    out_path: Optional[Path] = None,
) -> Path:
    """
    Renders a crisp 1280x720 Warm Editorial Paper & Ink monthly calendar banner
    using pure Pillow + Arabic shaping (zero browser dependency).
    """
    w, h = 1280, 720
    img = Image.new("RGB", (w, h), (246, 242, 233))  # #F6F2E9 warm alabaster paper
    draw = ImageDraw.Draw(img)

    # Subtle dot-paper texture
    for dy in range(26, h - 18, 24):
        for dx in range(26, w - 18, 24):
            draw.point((dx, dy), fill=(224, 217, 205))

    # 3-band editorial top rule (Terracotta, Ink, Teal)
    draw.rectangle((0, 0, int(w * 0.44), 9), fill=(196, 60, 36))
    draw.rectangle((int(w * 0.44), 0, int(w * 0.76), 9), fill=(28, 24, 20))
    draw.rectangle((int(w * 0.76), 0, w, 9), fill=(15, 106, 120))

    # Outer editorial border frame
    draw.rounded_rectangle((22, 22, w - 22, h - 22), radius=22, outline=(221, 212, 198), width=2)

    # Fonts
    f_tag = _load_font(True, 15)
    f_sub_mono = _load_font(True, 15, mono=True)
    f_h1 = _load_font(True, 50)
    f_body = _load_font(False, 22)
    f_perk = _load_font(True, 18)
    f_cta = _load_font(True, 20)
    f_card_title = _load_font(True, 21)
    f_card_sub = _load_font(True, 13, mono=True)
    f_date_num = _load_font(True, 19, mono=True)
    f_date_mo = _load_font(True, 14)
    f_ev_title = _load_font(True, 21)
    f_ev_tag = _load_font(True, 13, mono=True)
    f_foot = _load_font(True, 14, mono=True)

    # ── RIGHT COLUMN: Editorial Arabic Copy ──────────────────────────
    right_x = w - 62

    # Real circular DealScout logo
    logo_size = 64
    logo_x = right_x - logo_size
    logo_y = 66
    logo_path = Path(settings.BASE_DIR) / "assets" / "logo_circular.png"
    if logo_path.exists():
        try:
            logo_im = Image.open(logo_path).convert("RGBA").resize((logo_size, logo_size), Image.LANCZOS)
            mask = Image.new("L", (logo_size, logo_size), 0)
            ImageDraw.Draw(mask).ellipse((0, 0, logo_size, logo_size), fill=255)
            draw.ellipse((logo_x - 2, logo_y - 2, logo_x + logo_size + 2, logo_y + logo_size + 2), fill=(28, 24, 20))
            img.paste(logo_im, (logo_x, logo_y), mask)
        except Exception:
            pass

    # Eyebrow pill + handle to the left of logo
    eyebrow_txt = _ar("رزنامة التخفيضات الرسمية")
    eb_box = f_tag.getbbox(eyebrow_txt)
    eb_w = (eb_box[2] - eb_box[0]) + 28
    eb_right = logo_x - 16
    draw.rounded_rectangle((eb_right - eb_w, 68, eb_right, 98), radius=15, fill=(251, 234, 229), outline=(235, 194, 183), width=1)
    draw.text((eb_right - eb_w // 2, 83), eyebrow_txt, fill=(150, 44, 26), font=f_tag, anchor="mm")
    draw.text((eb_right, 114), "@DzAliexpress0  •  dealscoutdz.vercel.app", fill=(107, 95, 82), font=f_sub_mono, anchor="rm")

    # Headline
    draw.text((right_x, 186), _ar("جدول تخفيضات"), fill=(20, 17, 15), font=f_h1, anchor="rm")

    # Month terracotta pill + "شهر"
    shahr_txt = _ar("شهر")
    sh_box = f_h1.getbbox(shahr_txt)
    sh_w = sh_box[2] - sh_box[0]
    draw.text((right_x, 258), shahr_txt, fill=(20, 17, 15), font=f_h1, anchor="rm")

    mo_txt = _ar(month_ar)
    mo_box = f_h1.getbbox(mo_txt)
    mo_w = (mo_box[2] - mo_box[0]) + 44
    pill_right = right_x - sh_w - 18
    pill_left = pill_right - mo_w
    pill_top, pill_bot = 224, 294
    draw.rounded_rectangle((pill_left + 4, pill_top + 4, pill_right + 4, pill_bot + 4), radius=14, fill=(28, 24, 20))
    draw.rounded_rectangle((pill_left, pill_top, pill_right, pill_bot), radius=14, fill=(196, 60, 36))
    draw.text(((pill_left + pill_right) // 2, (pill_top + pill_bot) // 2), mo_txt, fill=(255, 253, 248), font=f_h1, anchor="mm")

    sub_brand = f"AliExpress {year}" if year else "AliExpress DZ"
    draw.text((right_x, 338), sub_brand, fill=(20, 17, 15), font=f_h1, anchor="rm")

    # Subcopy (2 balanced lines)
    draw.text((right_x, 408), _ar("احفظ التواريخ وحضّر سلّتك والعملات قبل كل موجة تخفيض"), fill=(74, 64, 54), font=f_body, anchor="rm")
    draw.text((right_x, 442), _ar("الكوبونات الشغّالة وأحسن العروض تنشر مباشرة في القناة."), fill=(74, 64, 54), font=f_body, anchor="rm")

    # Perks list
    ev_count = len(events)
    perks = [
        _ar(f"{ev_count} موجات تخفيض كبرى خلال شهر {month_ar}"),
        _ar("ضاعف الخصم بالعملات عبر بوت Alilo07BOT"),
        _ar("كوبونات مجرّبة وتنبيهات قبل انطلاق كل حدث"),
    ]
    for idx, p_txt in enumerate(perks):
        py = 496 + idx * 34
        # Small teal check dot
        draw.ellipse((right_x - 16, py - 8, right_x, py + 8), fill=(215, 236, 239))
        draw.ellipse((right_x - 11, py - 3, right_x - 5, py + 3), fill=(15, 106, 120))
        draw.text((right_x - 26, py), p_txt, fill=(46, 39, 32), font=f_perk, anchor="rm")

    # CTA row
    cta_w = 210
    cta_left = right_x - cta_w
    cta_top, cta_bot = 608, 660
    draw.rounded_rectangle((cta_left, cta_top + 4, right_x, cta_bot + 4), radius=14, fill=(196, 60, 36))
    draw.rounded_rectangle((cta_left, cta_top, right_x, cta_bot), radius=14, fill=(28, 24, 20))
    draw.text(((cta_left + right_x) // 2, (cta_top + cta_bot) // 2), _ar("تابع العروض يومياً"), fill=(255, 253, 248), font=f_cta, anchor="mm")

    h_pill_right = cta_left - 14
    h_pill_left = h_pill_right - 186
    draw.rounded_rectangle((h_pill_left, cta_top, h_pill_right, cta_bot), radius=14, fill=(255, 253, 248), outline=(217, 207, 192), width=2)
    draw.text(((h_pill_left + h_pill_right) // 2, (cta_top + cta_bot) // 2), "@DzAliexpress0", fill=(20, 17, 15), font=f_sub_mono, anchor="mm")

    # ── LEFT COLUMN: Tactile Calendar Schedule Card ──────────────────
    card_x1, card_y1 = 56, 76
    card_x2, card_y2 = 632, 654
    # Hard editorial offset shadow
    draw.rounded_rectangle((card_x1 + 10, card_y1 + 10, card_x2 + 10, card_y2 + 10), radius=24, fill=(221, 211, 195))
    # Card shell
    draw.rounded_rectangle((card_x1, card_y1, card_x2, card_y2), radius=24, fill=(245, 240, 230), outline=(28, 24, 20), width=2)

    # Dark header inside card
    head_h = 84
    draw.rounded_rectangle((card_x1, card_y1, card_x2, card_y1 + head_h), radius=24, fill=(28, 24, 20))
    draw.rectangle((card_x1, card_y1 + head_h - 22, card_x2, card_y1 + head_h), fill=(28, 24, 20))

    draw.text((card_x1 + 24, card_y1 + 30), f"AliExpress {month_en.title()} Calendar", fill=(255, 253, 248), font=f_card_title, anchor="lm")
    draw.text((card_x1 + 24, card_y1 + 58), f"OFFICIAL PROMO SCHEDULE  •  {ev_count} SALES", fill=(207, 196, 180), font=f_card_sub, anchor="lm")

    # Month badge in card header
    mo_badge = month_en.upper()
    mb_box = f_ev_tag.getbbox(mo_badge)
    mb_w = (mb_box[2] - mb_box[0]) + 28
    draw.rounded_rectangle((card_x2 - mb_w - 20, card_y1 + 26, card_x2 - 20, card_y1 + 58), radius=16, fill=(196, 60, 36))
    draw.text((card_x2 - 20 - mb_w // 2, card_y1 + 42), mo_badge, fill=(255, 253, 248), font=f_ev_tag, anchor="mm")

    # Event rows dynamically spaced to fit cleanly
    footer_h = 52
    body_top = card_y1 + head_h + 18
    body_bot = card_y2 - footer_h - 14
    avail_h = body_bot - body_top
    shown = list(events[:5])
    n = max(1, len(shown))
    gap = 14 if n <= 4 else 10
    row_h = min(104, (avail_h - gap * (n - 1)) // n)
    total_rows_h = n * row_h + (n - 1) * gap
    start_y = body_top + max(0, (avail_h - total_rows_h) // 2)

    for idx, ev in enumerate(shown):
        accent, tag_bg, tag_fg = ACCENT_CYCLE[idx % len(ACCENT_CYCLE)]
        ry1 = start_y + idx * (row_h + gap)
        ry2 = ry1 + row_h
        rx1, rx2 = card_x1 + 18, card_x2 - 18

        draw.rounded_rectangle((rx1, ry1, rx2, ry2), radius=16, fill=(255, 253, 248), outline=(221, 211, 194), width=2)
        # Right accent stripe
        draw.rounded_rectangle((rx2 - 10, ry1 + 12, rx2 - 3, ry2 - 12), radius=4, fill=accent)

        # Date box on right side (RTL reading order)
        db_w = 92
        db_x2 = rx2 - 20
        db_x1 = db_x2 - db_w
        db_y1, db_y2 = ry1 + 12, ry2 - 12
        draw.rounded_rectangle((db_x1, db_y1, db_x2, db_y2), radius=12, fill=(246, 242, 233), outline=(221, 211, 194), width=1)
        draw.text(((db_x1 + db_x2) // 2, (db_y1 + db_y2) // 2 - 10), ev.get("date_range", ""), fill=(20, 17, 15), font=f_date_num, anchor="mm")
        draw.text(((db_x1 + db_x2) // 2, (db_y1 + db_y2) // 2 + 14), _ar(ev.get("month_ar") or month_ar), fill=(107, 95, 82), font=f_date_mo, anchor="mm")

        # Tag pill on left side
        tag_str = ev.get("tag") or _infer_tag_en(ev.get("title", ""))
        t_box = f_ev_tag.getbbox(tag_str)
        t_w = (t_box[2] - t_box[0]) + 22
        tx1 = rx1 + 14
        ty_mid = (ry1 + ry2) // 2
        draw.rounded_rectangle((tx1, ty_mid - 15, tx1 + t_w, ty_mid + 15), radius=9, fill=tag_bg)
        draw.text((tx1 + t_w // 2, ty_mid), tag_str, fill=tag_fg, font=f_ev_tag, anchor="mm")

        # Event Arabic title cleanly aligned between tag and date box
        title_raw = ev.get("title", "").strip()
        if len(title_raw) > 30:
            title_raw = title_raw[:29].rstrip() + "…"
        draw.text((db_x1 - 16, ty_mid), _ar(title_raw), fill=(20, 17, 15), font=f_ev_title, anchor="rm")

    # Card Footer
    foot_y1 = card_y2 - footer_h
    draw.rounded_rectangle((card_x1, foot_y1, card_x2, card_y2), radius=24, fill=(255, 253, 248))
    draw.rectangle((card_x1, foot_y1, card_x2, foot_y1 + 22), fill=(255, 253, 248))
    draw.line([(card_x1 + 2, foot_y1), (card_x2 - 2, foot_y1)], fill=(228, 220, 208), width=2)
    draw.text((card_x1 + 22, foot_y1 + footer_h // 2), "Bot: @Alilo07BOT", fill=(15, 106, 120), font=f_foot, anchor="lm")
    draw.text((card_x2 - 22, foot_y1 + footer_h // 2), "dealscoutdz.vercel.app", fill=(107, 95, 82), font=f_foot, anchor="rm")

    # Re-stroke card border cleanly on top
    draw.rounded_rectangle((card_x1, card_y1, card_x2, card_y2), radius=24, outline=(28, 24, 20), width=2)

    if out_path is None:
        out_dir = Path(settings.BASE_DIR) / "storage" / "generated"
        out_dir.mkdir(parents=True, exist_ok=True)
        sig = hashlib.sha256(f"{month_en}:{events}".encode("utf-8")).hexdigest()[:8]
        out_path = out_dir / f"calendar_{month_en.lower()}_{sig}.jpg"
    else:
        out_path.parent.mkdir(parents=True, exist_ok=True)

    img.save(out_path, "JPEG", quality=94)
    return out_path


def render_monthly_calendar_from_text(raw_text: str) -> Optional[Path]:
    """Auto-parses a scraped Arabic monthly calendar post and renders its editorial banner."""
    month_ar, month_en, events = parse_calendar_events_from_text(raw_text)
    if not month_ar or not events:
        return None
    return render_monthly_calendar_image(month_ar=month_ar, month_en=month_en or "SALES", events=events)


def render_calendar_from_promo_events(events: Sequence[Any], now: Optional[datetime] = None) -> Optional[Path]:
    """Renders a monthly calendar banner directly from `promo_tracker` PromoEvent objects."""
    if not events:
        return None
    now_dz = (now or datetime.now(timezone.utc)).astimezone(DZ_TZ)
    first_dt = events[0].start_date.astimezone(DZ_TZ)
    month_ar, month_en = MONTH_NUM_TO_AR_EN.get(first_dt.month, ("جانفي", "JANUARY"))
    rows: List[Dict[str, str]] = []
    for p in events[:5]:
        s = p.start_date.astimezone(DZ_TZ)
        e = p.end_date.astimezone(DZ_TZ)
        ev_mo_ar, _ = MONTH_NUM_TO_AR_EN.get(s.month, (month_ar, month_en))
        title = (getattr(p, "name_ar", None) or getattr(p, "name", "") or "تخفيضات AliExpress").strip()
        rows.append({
            "date_range": f"{s.day:02d}-{e.day:02d}",
            "month_ar": ev_mo_ar,
            "title": title,
            "tag": _infer_tag_en(f"{getattr(p, 'name', '')} {title}"),
        })
    return render_monthly_calendar_image(
        month_ar=month_ar,
        month_en=month_en,
        events=rows,
        year=first_dt.year,
    )
