"""
Fast, zero-Playwright dynamic Tajmi3at banner compositor.
Drops REAL product photos + labels/prices directly into the pre-rendered
editorial templates in `assets/templates/tajmi3at_{category}.png`.

Works everywhere (local Windows, Linux servers, GitHub Actions CI) in <0.1s
using only Pillow + httpx.
"""
import io
import json
import re
from pathlib import Path
from typing import Iterable, Optional, Sequence, Tuple, Union

import httpx
from PIL import Image, ImageDraw, ImageFont, ImageOps

from app.config.settings import settings
from app.utils.logger import logger

TEMPLATES_DIR = Path(settings.BASE_DIR) / "assets" / "templates"
SLOTS_META_PATH = TEMPLATES_DIR / "slots.json"
DEFAULT_OUT_DIR = Path(settings.BASE_DIR) / "storage" / "generated"

CATEGORY_FALLBACKS = {
    "phones": "tajmi3at_phones_banner.jpg",
    "pc": "tajmi3at_ssd_banner.jpg",
    "gaming": "tajmi3at_gaming_banner.jpg",
    "audio": "tajmi3at_audio_banner.jpg",
    "general": "tajmi3at_phones_banner.jpg",
}


def detect_tajmi3at_category(raw_text: str) -> str:
    """Classifies a roundup post into one of the editorial template themes."""
    norm = re.sub(r"[\u0640]", "", raw_text or "")
    if re.search(
        r"(?:\bSSD\b|\bNVMe\b|\bM\.2\b|\bRAM\b|\bDDR[45]\b|RYZEN|معالج|كارت\s*مير|لوحة\s*أم|وحدات\s*التخزين|تجميعة\s*PC|قطع\s*الحاسوب)",
        norm,
        re.IGNORECASE,
    ):
        if not re.search(r"(?:هواتف|الهواتف|جوالات|smartphones?)", norm, re.IGNORECASE):
            return "pc"
    if re.search(
        r"(?:يد\s*تحكم|كنترولر|gamepad|controller|ماوس|كيبورد|keyboard|mouse|قيمنق|gaming|Hall\s*Effect)",
        norm,
        re.IGNORECASE,
    ):
        return "gaming"
    if re.search(
        r"(?:سماعة|سماعات|earbuds|headset|headphone|ساعة|ساعات|smart\s*watch|buds|audio|صوتيات)",
        norm,
        re.IGNORECASE,
    ):
        return "audio"
    if re.search(
        r"(?:هواتف|الهواتف|جوالات|تلفونات|smartphones?|phones?|\b(?:iQOO|OnePlus|Realme|HONOR|Xiaomi|Redmi|POCO|Samsung|iPhone)\b)",
        norm,
        re.IGNORECASE,
    ):
        return "phones"
    return "general"


def _load_font(size: int, bold: bool = True) -> ImageFont.ImageFont:
    candidates = (
        [
            "C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf",
            "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        ]
    )
    for fp in candidates:
        if Path(fp).exists():
            try:
                return ImageFont.truetype(fp, size=size)
            except Exception:
                pass
    return ImageFont.load_default()


def _hex_to_rgb(h: str) -> Tuple[int, int, int]:
    h = h.lstrip("#")
    return tuple(int(h[i : i + 2], 16) for i in (0, 2, 4))


def _load_image_item(src: Union[str, Path, bytes]) -> Optional[Image.Image]:
    try:
        if isinstance(src, bytes):
            im = Image.open(io.BytesIO(src))
        elif isinstance(src, Path) or (isinstance(src, str) and not src.startswith("http")):
            p = Path(src)
            if not p.exists():
                return None
            im = Image.open(p)
        else:
            with httpx.Client(timeout=10.0, follow_redirects=True) as client:
                r = client.get(str(src))
                if r.status_code != 200 or len(r.content) < 2000:
                    return None
                im = Image.open(io.BytesIO(r.content))
        # Preserve transparency over white studio canvas
        if im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info):
            rgba = im.convert("RGBA")
            bg = Image.new("RGBA", rgba.size, (255, 255, 255, 255))
            bg.alpha_composite(rgba)
            return bg.convert("RGB")
        return im.convert("RGB")
    except Exception as e:
        logger.debug(f"Could not load product image for tajmi3at template: {e}")
        return None


def _fit_photo_in_slot(photo: Image.Image, width: int, height: int, pad: int = 8) -> Image.Image:
    inner_w = max(1, width - pad * 2)
    inner_h = max(1, height - pad * 2)
    fitted = ImageOps.contain(photo, (inner_w, inner_h), method=Image.Resampling.LANCZOS)
    canvas = Image.new("RGB", (width, height), (255, 255, 255))
    ox = (width - fitted.width) // 2
    oy = (height - fitted.height) // 2
    canvas.paste(fitted, (ox, oy))
    return canvas


def _clean_short_label(label: str, max_len: int = 20) -> str:
    # Keep ASCII / Latin model names crisp for Pillow (no broken bidi Arabic)
    ascii_only = re.sub(r"[^\x20-\x7E]+", " ", label or "")
    ascii_only = re.sub(r"\s+", " ", ascii_only).strip()
    if len(ascii_only) > max_len:
        ascii_only = ascii_only[: max_len - 1].rstrip() + "…"
    return ascii_only


def render_dynamic_tajmi3at_banner(
    items: Sequence[dict],
    category: Optional[str] = None,
    raw_text: str = "",
    output_path: Optional[Path] = None,
) -> Optional[Path]:
    """
    Composites 2–4 real product items into the editorial Tajmi3at template.

    Each item dict accepts:
      - image: URL, local Path/str, or raw bytes
      - label: optional short product name (e.g. "Realme 15 5G")
      - badge: optional short price/tag pill (e.g. "$185" or "5G")

    Returns the saved JPG Path, or None if fewer than 2 valid images were loaded.
    """
    if not items or not SLOTS_META_PATH.exists():
        return None

    cat = category or detect_tajmi3at_category(raw_text)
    tpl_path = TEMPLATES_DIR / f"tajmi3at_{cat}.png"
    if not tpl_path.exists():
        tpl_path = TEMPLATES_DIR / "tajmi3at_general.png"
    if not tpl_path.exists():
        return None

    loaded = []
    for entry in items:
        src = entry.get("image")
        if not src:
            continue
        im = _load_image_item(src)
        if im is not None:
            loaded.append((im, entry.get("label", ""), entry.get("badge", "")))
        if len(loaded) >= 4:
            break

    if len(loaded) < 2:
        return None

    # If 2 or 3 photos arrived, cycle cleanly through them so no slot looks blank
    base_loaded = list(loaded)
    idx_rep = 0
    while len(loaded) < 4:
        loaded.append(base_loaded[idx_rep % len(base_loaded)])
        idx_rep += 1

    meta = json.loads(SLOTS_META_PATH.read_text(encoding="utf-8"))
    slots = meta.get("slots", [])
    accent_info = meta.get("accents", {}).get(cat, {"bg": "#FBEAE5", "fg": "#962C1A"})
    pill_bg = _hex_to_rgb(accent_info["bg"])
    pill_fg = _hex_to_rgb(accent_info["fg"])

    canvas = Image.open(tpl_path).convert("RGB")
    draw = ImageDraw.Draw(canvas)
    font_name = _load_font(13, bold=True)
    font_badge = _load_font(11, bold=True)

    for idx, slot in enumerate(slots[:4]):
        photo, raw_label, raw_badge = loaded[idx]
        ix, iy, iw, ih = slot["img"]
        mx, my, mw, mh = slot["meta"]

        # Drop real photo cleanly into its slot (leave 1px border untouched)
        fitted = _fit_photo_in_slot(photo, max(1, iw - 2), max(1, ih - 2), pad=6)
        canvas.paste(fitted, (ix + 1, iy + 1))

        # Optional label & badge pill (clean LTR Latin text)
        label = _clean_short_label(raw_label, max_len=19)
        badge = _clean_short_label(str(raw_badge or ""), max_len=9)

        if badge:
            bb = draw.textbbox((0, 0), badge, font=font_badge)
            bw = (bb[2] - bb[0]) + 14
            bh = 21
            bx1 = mx + mw - 11 - bw
            by1 = my + (mh - bh) // 2
            draw.rounded_rectangle([bx1, by1, bx1 + bw, by1 + bh], radius=10, fill=pill_bg)
            draw.text((bx1 + 7, by1 + 3), badge, fill=pill_fg, font=font_badge)
            max_label_x = bx1 - 6
        else:
            max_label_x = mx + mw - 10

        if label:
            lb = draw.textbbox((0, 0), label, font=font_name)
            lh = lb[3] - lb[1]
            lx = mx + 12
            ly = my + (mh - lh) // 2 - 2
            while label and (lx + (draw.textbbox((0, 0), label, font=font_name)[2])) > max_label_x:
                label = label[:-2].rstrip() + "…" if len(label) > 2 else ""
            if label:
                draw.text((lx, ly), label, fill=(20, 17, 15), font=font_name)

    if output_path is None:
        DEFAULT_OUT_DIR.mkdir(parents=True, exist_ok=True)
        output_path = DEFAULT_OUT_DIR / f"tajmi3at_dynamic_{cat}.jpg"
    else:
        output_path.parent.mkdir(parents=True, exist_ok=True)

    canvas.save(output_path, format="JPEG", quality=92, optimize=True)
    return output_path
