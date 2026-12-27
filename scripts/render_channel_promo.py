"""
Renders an editorial, pure code + SVG promotional banner advertising the
@DzAliexpress0 Telegram channel (plus @Alilo07BOT & dealscoutdz.vercel.app)
for cross-marketing on the DiaStore bot and channel, featuring real phone
product photos extracted from the latest phones Tajmi3at banner.

Warm alabaster paper & terracotta ink theme (#F6F2E9, #FFFDF8, #1C1814, #C43C24, #0F6A78).
Zero diffusion models. Real DealScout circular logo + real phone photos + inline SVG icons.

Output: assets/dzaliexpress-channel-promo.jpg (1280x720, 2x retina rasterized)
"""
import base64
import io
import json
from pathlib import Path
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT_DIR = Path(__file__).resolve().parent.parent
LOGO_PATH = ROOT_DIR / "assets" / "logo_circular.png"
PHONES_BANNER_PATH = ROOT_DIR / "assets" / "tajmi3at_phones_banner.jpg"
SLOTS_PATH = ROOT_DIR / "assets" / "templates" / "slots.json"
OUT_PATH = ROOT_DIR / "assets" / "dzaliexpress-channel-promo.jpg"

SVG_TELEGRAM = """<svg viewBox="0 0 24 24" width="18" height="18" xmlns="http://www.w3.org/2000/svg">
  <path fill="#FFFDF8" d="M21.9 4.3L18.6 19.8C18.35 20.9 17.7 21.17 16.77 20.65L11.75 16.95L9.33 19.28C9.06 19.55 8.83 19.78 8.31 19.78L8.67 14.66L17.99 6.24C18.39 5.88 17.9 5.68 17.37 6.04L5.85 13.29L0.89 11.74C-0.19 11.4 -0.21 10.66 1.12 10.14L20.5 2.67C21.4 2.34 22.19 2.89 21.9 4.3Z"/>
</svg>"""

SVG_ARROW_LEFT = """<svg viewBox="0 0 24 24" width="18" height="18" xmlns="http://www.w3.org/2000/svg">
  <path d="M19 12H5M11 6L5 12L11 18" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>
</svg>"""

SVG_CHECK = """<svg viewBox="0 0 20 20" width="16" height="16" xmlns="http://www.w3.org/2000/svg">
  <circle cx="10" cy="10" r="10" fill="#0F6A78" fill-opacity="0.14"/>
  <path d="M6 10.4L8.6 13L14.2 7.4" fill="none" stroke="#0F6A78" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>
</svg>"""

SVG_SPARK = """<svg viewBox="0 0 24 24" width="15" height="15" xmlns="http://www.w3.org/2000/svg">
  <path d="M12 2L14.2 8.8L21 11L14.2 13.2L12 20L9.8 13.2L3 11L9.8 8.8L12 2Z" fill="currentColor"/>
</svg>"""

PHONE_META = [
    ("Realme 15 5G", "5G"),
    ("OnePlus 13T", "FLAGSHIP"),
    ("Honor X9b", "12/256"),
    ("POCO X7 Pro", "DEAL"),
]


def extract_phone_data_uris() -> list[tuple[str, str, str]]:
    """Crop the 4 crisp studio phone photos from the 2x tajmi3at_phones_banner.jpg."""
    banner = Image.open(PHONES_BANNER_PATH).convert("RGB")
    slots_data = json.loads(SLOTS_PATH.read_text(encoding="utf-8"))
    base_w, base_h = slots_data["size"]
    sx = banner.width / base_w
    sy = banner.height / base_h

    items: list[tuple[str, str, str]] = []
    for idx, (label, badge) in enumerate(PHONE_META):
        x, y, w, h = slots_data["slots"][idx]["img"]
        # Trim inside the white slot area and clear the faint stamp shadow on slot 0
        pad_x = 18
        pad_top = 14
        pad_bottom = 14
        box = (
            int(round(x * sx)) + pad_x,
            int(round(y * sy)) + pad_top,
            int(round((x + w) * sx)) - pad_x,
            int(round((y + h) * sy)) - pad_bottom,
        )
        crop = banner.crop(box)
        if idx == 0:
            # Clear the subtle drop-shadow left by the tilted stamp in the top-left white margin
            px = crop.load()
            for yy in range(min(48, crop.height)):
                for xx in range(min(210, crop.width)):
                    r, g, b = px[xx, yy]
                    if r > 200 and g > 195 and b > 190:
                        px[xx, yy] = (255, 255, 255)
        buf = io.BytesIO()
        crop.save(buf, format="JPEG", quality=94)
        uri = "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode("ascii")
        items.append((uri, label, badge))
    return items


def build_html(logo_b64: str, phones: list[tuple[str, str, str]]) -> str:
    phone_cards_html = "\n".join(
        f"""          <div class="phone-card">
            <div class="phone-img"><img src="{uri}" alt="{label}" /></div>
            <div class="phone-meta">
              <span class="phone-name">{label}</span>
              <span class="phone-tag">{badge}</span>
            </div>
          </div>"""
        for uri, label, badge in phones
    )

    return f"""<!DOCTYPE html>
<html lang="ar" dir="ltr">
<head>
<meta charset="UTF-8" />
<style>
  @import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans+Arabic:wght@400;500;600;700&family=Inter:wght@500;600;700;800;900&family=Readex+Pro:wght@600;700&family=JetBrains+Mono:wght@500;600;700&display=swap');

  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: 1280px; height: 720px; overflow: hidden;
    background: #F6F2E9; color: #1C1814;
    font-family: 'IBM Plex Sans Arabic', 'Inter', sans-serif;
    position: relative;
  }}
  .paper-dots {{
    position: absolute; inset: 0;
    background-image: radial-gradient(rgba(28, 24, 20, 0.055) 1px, transparent 1px);
    background-size: 24px 24px;
  }}
  .top-rule {{
    position: absolute; top: 0; left: 0; right: 0; height: 7px;
    background: linear-gradient(90deg, #C43C24 0%, #C43C24 44%, #1C1814 44%, #1C1814 75%, #0F6A78 75%, #0F6A78 100%);
  }}
  .frame {{
    position: absolute; inset: 22px;
    border: 1.5px solid #DDD4C6; border-radius: 22px;
  }}
  .layout {{
    position: relative; z-index: 2;
    width: 1280px; height: 720px;
    padding: 46px 56px;
    display: flex; flex-direction: row-reverse;
    align-items: center; justify-content: space-between;
    gap: 44px;
  }}

  /* RIGHT COLUMN: Editorial Copy */
  .copy-col {{
    flex: 0.96; direction: rtl; text-align: right;
    display: flex; flex-direction: column; gap: 18px;
  }}
  .eyebrow-row {{ display: flex; align-items: center; gap: 14px; }}
  .dealscout-logo {{
    width: 58px; height: 58px; border-radius: 999px;
    border: 2px solid #1C1814; background: #14110F;
    overflow: hidden; flex-shrink: 0;
    box-shadow: 0 4px 12px rgba(28, 24, 20, 0.16);
  }}
  .dealscout-logo img {{ width: 100%; height: 100%; object-fit: cover; display: block; }}
  .eyebrow-meta {{ display: flex; flex-direction: column; gap: 3px; }}
  .eyebrow-tag {{
    display: inline-flex; align-items: center; gap: 6px; width: fit-content;
    font-size: 13px; font-weight: 700; padding: 3px 11px; border-radius: 999px;
    color: #962C1A; background: #FBEAE5; border: 1px solid #EBC2B7;
  }}
  .eyebrow-sub {{
    font-family: 'Inter', sans-serif; font-size: 13.5px; font-weight: 700;
    color: #6B5F52; direction: ltr; text-align: right;
  }}
  .headline {{
    font-family: 'Readex Pro', 'IBM Plex Sans Arabic', sans-serif;
    font-size: 46px; font-weight: 700; line-height: 1.26;
    letter-spacing: -0.015em; color: #14110F;
  }}
  .pill-word {{
    display: inline-flex; align-items: center;
    background: #C43C24; color: #FFFDF8;
    padding: 2px 18px 6px; border-radius: 13px;
    box-shadow: 4px 4px 0 #1C1814;
  }}
  .subcopy {{
    font-size: 19px; line-height: 1.62; color: #4A4036; font-weight: 500;
    max-width: 520px;
  }}
  .perks-row {{ display: flex; flex-direction: column; gap: 9px; }}
  .feat {{
    display: inline-flex; align-items: center; gap: 8px;
    font-size: 15.5px; font-weight: 600; color: #2E2720;
  }}
  .ltr-handle {{
    direction: ltr; unicode-bidi: isolate; display: inline-block;
    font-family: 'JetBrains Mono', monospace; font-size: 14px; font-weight: 700;
    color: #0F6A78;
  }}
  .cta-row {{ display: flex; align-items: center; gap: 12px; margin-top: 6px; }}
  .cta-btn {{
    display: inline-flex; align-items: center; gap: 10px;
    background: #0F6A78; color: #FFFDF8; padding: 13px 22px; border-radius: 14px;
    font-size: 17.5px; font-weight: 700; box-shadow: 0 4px 0 #0A4A54;
  }}
  .cta-handle {{
    font-family: 'JetBrains Mono', monospace; font-size: 15px; font-weight: 700;
    color: #14110F; background: #FFFDF8; border: 1.5px solid #D9CFC0;
    padding: 12px 16px; border-radius: 14px; direction: ltr;
  }}

  /* LEFT COLUMN: Channel Showcase with Real Phone Photos */
  .channel-col {{ width: 540px; flex-shrink: 0; position: relative; }}
  .stamp-badge {{
    position: absolute; top: -17px; right: -12px; z-index: 6;
    background: #C43C24; color: #FFFDF8; border: 2.5px solid #FFFDF8;
    border-radius: 999px; padding: 6px 15px;
    font-family: 'Readex Pro', 'IBM Plex Sans Arabic', sans-serif;
    font-size: 13px; font-weight: 700; transform: rotate(4deg);
    box-shadow: 0 8px 18px rgba(196, 60, 36, 0.28); direction: rtl;
  }}
  .channel-card {{
    background: #FFFDF8; border: 2px solid #1C1814; border-radius: 26px;
    overflow: hidden; box-shadow: 10px 10px 0 #DDD3C3;
  }}
  .ch-head {{
    background: #1C1814; color: #FFFDF8; padding: 14px 18px;
    display: flex; align-items: center; justify-content: space-between;
  }}
  .ch-brand {{ display: flex; align-items: center; gap: 11px; }}
  .ch-avatar {{
    width: 40px; height: 40px; border-radius: 999px; overflow: hidden;
    border: 1.5px solid rgba(255,253,248,0.35); flex-shrink: 0;
  }}
  .ch-avatar img {{ width: 100%; height: 100%; object-fit: cover; }}
  .ch-name {{ font-family: 'Readex Pro', sans-serif; font-size: 15px; font-weight: 700; }}
  .ch-sub {{ font-family: 'JetBrains Mono', monospace; font-size: 11.5px; color: #CFC4B4; }}
  .ch-pill {{
    font-family: 'JetBrains Mono', monospace; font-size: 11px; font-weight: 700;
    background: #C43C24; color: #FFFDF8; padding: 4px 10px; border-radius: 999px;
  }}

  .phone-grid {{
    padding: 14px; background: #F5F0E6;
    display: grid; grid-template-columns: 1fr 1fr; gap: 12px;
  }}
  .phone-card {{
    background: #FFFFFF; border: 1.5px solid #DDD3C2; border-radius: 16px;
    overflow: hidden; display: flex; flex-direction: column;
  }}
  .phone-img {{
    height: 172px; background: #FFFFFF; padding: 8px 10px;
    display: flex; align-items: center; justify-content: center;
  }}
  .phone-img img {{
    max-width: 100%; max-height: 100%; object-fit: contain; display: block;
  }}
  .phone-meta {{
    padding: 8px 11px; background: #FFFDF8; border-top: 1px solid #EAE2D6;
    display: flex; align-items: center; justify-content: space-between; gap: 6px;
  }}
  .phone-name {{
    font-family: 'Inter', sans-serif; font-size: 13px; font-weight: 800; color: #14110F;
    white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
  }}
  .phone-tag {{
    font-family: 'JetBrains Mono', monospace; font-size: 10.5px; font-weight: 700;
    color: #962C1A; background: #FBEAE5; padding: 2px 7px; border-radius: 6px; flex-shrink: 0;
  }}

  .ch-foot {{
    background: #FFFDF8; border-top: 1px solid #E4DCD0; padding: 11px 18px;
    display: flex; align-items: center; justify-content: space-between; direction: ltr;
    font-family: 'JetBrains Mono', monospace; font-size: 12px; font-weight: 700; color: #6B5F52;
  }}
  .ch-foot strong {{ color: #0F6A78; }}
</style>
</head>
<body>
  <div class="paper-dots"></div>
  <div class="top-rule"></div>
  <div class="frame"></div>

  <div class="layout">
    <div class="copy-col">
      <div class="eyebrow-row">
        <div class="dealscout-logo">
          <img src="data:image/png;base64,{logo_b64}" alt="DealScout DZ" />
        </div>
        <div class="eyebrow-meta">
          <div class="eyebrow-tag">{SVG_SPARK}<span>قناة العروض الأولى في الجزائر</span></div>
          <div class="eyebrow-sub">t.me/DzAliexpress0 • dealscoutdz.vercel.app</div>
        </div>
      </div>

      <h1 class="headline">
        اشري من AliExpress<br/>
        بـ <span class="pill-word">أرخص سعر</span> في الجزائر
      </h1>

      <p class="subcopy">
        يومياً ننشرولك أقوى صفقات الهواتف، قطع الـ PC والقيمنق — مع <strong>الكوبونات الشغّالة</strong> وتخفيض <strong>العملات حتى 70%</strong>.
      </p>

      <div class="perks-row">
        <div class="feat">{SVG_CHECK}<span>تحديث يومي بأقوى صفقات الهواتف والتقنية</span></div>
        <div class="feat">{SVG_CHECK}<span>تخفيض العملات المجاني عبر <span class="ltr-handle">@Alilo07BOT</span></span></div>
        <div class="feat">{SVG_CHECK}<span>كوبونات مجرّبة وروابط مباشرة — مجاناً 100%</span></div>
      </div>

      <div class="cta-row">
        <div class="cta-btn">
          {SVG_TELEGRAM}
          <span>انضم للقناة الآن</span>
          {SVG_ARROW_LEFT}
        </div>
        <div class="cta-handle">@DzAliexpress0</div>
      </div>
    </div>

    <div class="channel-col">
      <div class="stamp-badge">أقوى صفقات اليوم • DZ</div>
      <div class="channel-card">
        <div class="ch-head">
          <div class="ch-brand">
            <div class="ch-avatar"><img src="data:image/png;base64,{logo_b64}" alt="DealScout" /></div>
            <div>
              <div class="ch-name">AliExpress Deals DZ</div>
              <div class="ch-sub">@DzAliexpress0</div>
            </div>
          </div>
          <div class="ch-pill">LIVE</div>
        </div>

        <div class="phone-grid">
{phone_cards_html}
        </div>

        <div class="ch-foot">
          <span>Bot: <strong>@Alilo07BOT</strong></span>
          <span>dealscoutdz.vercel.app</span>
        </div>
      </div>
    </div>
  </div>
</body>
</html>
"""


def main():
    if not LOGO_PATH.exists():
        raise FileNotFoundError(f"Logo not found: {LOGO_PATH}")
    if not PHONES_BANNER_PATH.exists():
        raise FileNotFoundError(f"Phones banner not found: {PHONES_BANNER_PATH}")
    logo_b64 = base64.b64encode(LOGO_PATH.read_bytes()).decode("ascii")
    phones = extract_phone_data_uris()
    html = build_html(logo_b64, phones)
    with sync_playwright() as p:
        try:
            browser = p.chromium.launch(headless=True)
        except Exception:
            browser = p.chromium.launch(channel="chrome", headless=True)
        page = browser.new_page(viewport={"width": 1280, "height": 720}, device_scale_factor=2)
        page.set_content(html, wait_until="networkidle")
        page.evaluate("() => document.fonts.ready")
        page.wait_for_timeout(350)
        page.screenshot(path=str(OUT_PATH), type="jpeg", quality=94)
        browser.close()
    print(f"Rendered {OUT_PATH} ({OUT_PATH.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
