"""
Renders 4 distinct, editorial pure-code + SVG promotional banners advertising
@DzAliexpress0 (plus @Alilo07BOT & dealscoutdz.vercel.app) for rotating
cross-marketing on the DiaStore bot and channel (@diastore40).

Generates:
  1. assets/dzaliexpress-channel-promo.jpg  (Flagship Phones Showcase — upgraded)
  2. assets/dzaliexpress-promo-pc.jpg       (PC & Gaming Hardware Showcase)
  3. assets/dzaliexpress-promo-coins.jpg    (Coins Bot @Alilo07BOT -70% Flow)
  4. assets/dzaliexpress-promo-audio.jpg    (Audio, Smartwatches & Tech Showcase)

Warm alabaster paper & ink editorial palette (#F6F2E9, #FFFDF8, #1C1814).
Real DealScout logo + real studio product photos cropped cleanly from our 2x banners.
"""
import base64
import io
import json
from pathlib import Path
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT_DIR / "assets"
LOGO_PATH = ASSETS_DIR / "logo_circular.png"
SLOTS_PATH = ASSETS_DIR / "templates" / "slots.json"

SVG_TELEGRAM = """<svg viewBox="0 0 24 24" width="18" height="18" xmlns="http://www.w3.org/2000/svg">
  <path fill="#FFFDF8" d="M21.9 4.3L18.6 19.8C18.35 20.9 17.7 21.17 16.77 20.65L11.75 16.95L9.33 19.28C9.06 19.55 8.83 19.78 8.31 19.78L8.67 14.66L17.99 6.24C18.39 5.88 17.9 5.68 17.37 6.04L5.85 13.29L0.89 11.74C-0.19 11.4 -0.21 10.66 1.12 10.14L20.5 2.67C21.4 2.34 22.19 2.89 21.9 4.3Z"/>
</svg>"""

SVG_ARROW_LEFT = """<svg viewBox="0 0 24 24" width="18" height="18" xmlns="http://www.w3.org/2000/svg">
  <path d="M19 12H5M11 6L5 12L11 18" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>
</svg>"""

SVG_CHECK = """<svg viewBox="0 0 20 20" width="16" height="16" xmlns="http://www.w3.org/2000/svg">
  <circle cx="10" cy="10" r="10" fill="#0F6A78" fill-opacity="0.15"/>
  <path d="M6 10.4L8.6 13L14.2 7.4" fill="none" stroke="#0F6A78" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>
</svg>"""

SVG_SPARK = """<svg viewBox="0 0 24 24" width="14" height="14" xmlns="http://www.w3.org/2000/svg">
  <path d="M12 2L14.2 8.8L21 11L14.2 13.2L12 20L9.8 13.2L3 11L9.8 8.8L12 2Z" fill="currentColor"/>
</svg>"""

SVG_LINK = """<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="#0F6A78" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
  <path d="M10 13a5 5 0 007.54.54l3-3a5 5 0 00-7.07-7.07l-1.72 1.71"/>
  <path d="M14 11a5 5 0 00-7.54-.54l-3 3a5 5 0 007.07 7.07l1.71-1.71"/>
</svg>"""


def crop_slot_uri(banner_filename: str, slot_idx: int) -> str:
    """Crops a clean studio product image from one of our 2x editorial Tajmi3at banners."""
    banner = Image.open(ASSETS_DIR / banner_filename).convert("RGB")
    slots_data = json.loads(SLOTS_PATH.read_text(encoding="utf-8"))
    base_w, base_h = slots_data["size"]
    sx = banner.width / base_w
    sy = banner.height / base_h
    x, y, w, h = slots_data["slots"][slot_idx]["img"]
    box = (
        int(round(x * sx)) + 18,
        int(round(y * sy)) + 14,
        int(round((x + w) * sx)) - 18,
        int(round((y + h) * sy)) - 14,
    )
    crop = banner.crop(box)
    if slot_idx == 0:
        px = crop.load()
        for yy in range(min(52, crop.height)):
            for xx in range(min(220, crop.width)):
                r, g, b = px[xx, yy]
                if r > 195 and g > 190 and b > 185:
                    px[xx, yy] = (255, 255, 255)
    buf = io.BytesIO()
    crop.save(buf, format="JPEG", quality=94)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def build_product_grid_banner(
    logo_b64: str,
    accent: str,
    accent_bg: str,
    accent_border: str,
    accent_dark: str,
    eyebrow_tag: str,
    headline_top: str,
    headline_pill: str,
    headline_tail: str,
    subcopy: str,
    perks: list[str],
    stamp_text: str,
    cta_text: str,
    products: list[tuple[str, str, str]],  # (data_uri, name, badge)
) -> str:
    cards_html = "\n".join(
        f"""          <div class="prod-card">
            <div class="prod-img"><img src="{uri}" alt="{name}" /></div>
            <div class="prod-meta">
              <span class="prod-name">{name}</span>
              <span class="prod-tag" style="color:{accent_dark};background:{accent_bg};">{badge}</span>
            </div>
          </div>"""
        for uri, name, badge in products
    )
    perks_html = "\n".join(
        f'        <div class="feat">{SVG_CHECK}<span>{p}</span></div>' for p in perks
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
  .warm-wash {{
    position: absolute; top: -140px; right: -120px; width: 520px; height: 520px;
    border-radius: 999px;
    background: radial-gradient(circle, {accent_bg} 0%, transparent 70%);
    opacity: 0.7;
  }}
  .top-rule {{
    position: absolute; top: 0; left: 0; right: 0; height: 8px;
    background: linear-gradient(90deg, {accent} 0%, {accent} 44%, #1C1814 44%, #1C1814 76%, #0F6A78 76%, #0F6A78 100%);
  }}
  .frame {{
    position: absolute; inset: 22px;
    border: 1.5px solid #DDD4C6; border-radius: 22px;
  }}
  .layout {{
    position: relative; z-index: 2;
    width: 1280px; height: 720px;
    padding: 44px 54px;
    display: flex; flex-direction: row-reverse;
    align-items: center; justify-content: space-between;
    gap: 42px;
  }}

  .copy-col {{
    flex: 0.96; direction: rtl; text-align: right;
    display: flex; flex-direction: column; gap: 17px;
  }}
  .eyebrow-row {{ display: flex; align-items: center; gap: 14px; }}
  .dealscout-logo {{
    width: 58px; height: 58px; border-radius: 999px;
    border: 2px solid #1C1814; background: #14110F;
    overflow: hidden; flex-shrink: 0;
    box-shadow: 0 5px 14px rgba(28, 24, 20, 0.18);
  }}
  .dealscout-logo img {{ width: 100%; height: 100%; object-fit: cover; display: block; }}
  .eyebrow-meta {{ display: flex; flex-direction: column; gap: 3px; }}
  .eyebrow-tag {{
    display: inline-flex; align-items: center; gap: 6px; width: fit-content;
    font-size: 13px; font-weight: 700; padding: 3px 12px; border-radius: 999px;
    color: {accent_dark}; background: {accent_bg}; border: 1px solid {accent_border};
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
    background: {accent}; color: #FFFDF8;
    padding: 2px 18px 6px; border-radius: 13px;
    box-shadow: 4px 4px 0 #1C1814;
  }}
  .subcopy {{
    font-size: 19px; line-height: 1.62; color: #4A4036; font-weight: 500;
    max-width: 525px;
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
  .stat-strip {{
    display: flex; gap: 10px; margin-top: 2px;
  }}
  .stat-chip {{
    background: #FFFDF8; border: 1.5px solid #DDD3C2; border-radius: 11px;
    padding: 6px 12px; font-size: 13px; font-weight: 700; color: #1C1814;
  }}
  .stat-chip b {{ color: {accent}; }}
  .cta-row {{ display: flex; align-items: center; gap: 12px; margin-top: 4px; }}
  .cta-btn {{
    display: inline-flex; align-items: center; gap: 10px;
    background: #1C1814; color: #FFFDF8; padding: 13px 22px; border-radius: 14px;
    font-size: 17.5px; font-weight: 700; box-shadow: 0 4px 0 {accent};
  }}
  .cta-handle {{
    font-family: 'JetBrains Mono', monospace; font-size: 15px; font-weight: 700;
    color: #14110F; background: #FFFDF8; border: 1.5px solid #D9CFC0;
    padding: 12px 16px; border-radius: 14px; direction: ltr;
  }}

  .channel-col {{ width: 544px; flex-shrink: 0; position: relative; }}
  .stamp-badge {{
    position: absolute; top: -17px; right: -10px; z-index: 6;
    background: {accent}; color: #FFFDF8; border: 2.5px solid #FFFDF8;
    border-radius: 999px; padding: 6px 16px;
    font-family: 'Readex Pro', 'IBM Plex Sans Arabic', sans-serif;
    font-size: 13px; font-weight: 700; transform: rotate(3.5deg);
    box-shadow: 0 8px 18px rgba(28, 24, 20, 0.22); direction: rtl;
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
    background: {accent}; color: #FFFDF8; padding: 4px 10px; border-radius: 999px;
  }}

  .prod-grid {{
    padding: 14px; background: #F5F0E6;
    display: grid; grid-template-columns: 1fr 1fr; gap: 12px;
  }}
  .prod-card {{
    background: #FFFFFF; border: 1.5px solid #DDD3C2; border-radius: 16px;
    overflow: hidden; display: flex; flex-direction: column;
  }}
  .prod-img {{
    height: 174px; background: #FFFFFF; padding: 8px 10px;
    display: flex; align-items: center; justify-content: center;
  }}
  .prod-img img {{
    max-width: 100%; max-height: 100%; object-fit: contain; display: block;
  }}
  .prod-meta {{
    padding: 8px 11px; background: #FFFDF8; border-top: 1px solid #EAE2D6;
    display: flex; align-items: center; justify-content: space-between; gap: 6px;
  }}
  .prod-name {{
    font-family: 'Inter', sans-serif; font-size: 13px; font-weight: 800; color: #14110F;
    white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
  }}
  .prod-tag {{
    font-family: 'JetBrains Mono', monospace; font-size: 10.5px; font-weight: 700;
    padding: 2px 7px; border-radius: 6px; flex-shrink: 0;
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
  <div class="warm-wash"></div>
  <div class="top-rule"></div>
  <div class="frame"></div>

  <div class="layout">
    <div class="copy-col">
      <div class="eyebrow-row">
        <div class="dealscout-logo">
          <img src="data:image/png;base64,{logo_b64}" alt="DealScout DZ" />
        </div>
        <div class="eyebrow-meta">
          <div class="eyebrow-tag">{SVG_SPARK}<span>{eyebrow_tag}</span></div>
          <div class="eyebrow-sub">t.me/DzAliexpress0 • dealscoutdz.vercel.app</div>
        </div>
      </div>

      <h1 class="headline">
        {headline_top}<br/>
        <span class="pill-word">{headline_pill}</span> {headline_tail}
      </h1>

      <p class="subcopy">{subcopy}</p>

      <div class="perks-row">
{perks_html}
      </div>

      <div class="stat-strip">
        <div class="stat-chip">خصم عملات حتى <b>70%</b></div>
        <div class="stat-chip">كوبونات <b>مجرّبة يومياً</b></div>
        <div class="stat-chip">مجاني <b>100%</b></div>
      </div>

      <div class="cta-row">
        <div class="cta-btn">
          {SVG_TELEGRAM}
          <span>{cta_text}</span>
          {SVG_ARROW_LEFT}
        </div>
        <div class="cta-handle">@DzAliexpress0</div>
      </div>
    </div>

    <div class="channel-col">
      <div class="stamp-badge">{stamp_text}</div>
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

        <div class="prod-grid">
{cards_html}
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


def build_coins_bot_banner(logo_b64: str) -> str:
    """Banner 3: Dedicated Coins Discount Bot (@Alilo07BOT) + @DzAliexpress0 interactive chat mockup."""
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
  .warm-wash {{
    position: absolute; top: -120px; right: -100px; width: 520px; height: 520px;
    border-radius: 999px;
    background: radial-gradient(circle, #FBF1D9 0%, transparent 70%);
    opacity: 0.85;
  }}
  .top-rule {{
    position: absolute; top: 0; left: 0; right: 0; height: 8px;
    background: linear-gradient(90deg, #B86B00 0%, #B86B00 44%, #1C1814 44%, #1C1814 76%, #0F6A78 76%, #0F6A78 100%);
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
    gap: 48px;
  }}
  .copy-col {{
    flex: 1.02; direction: rtl; text-align: right;
    display: flex; flex-direction: column; gap: 18px;
  }}
  .eyebrow-row {{ display: flex; align-items: center; gap: 14px; }}
  .dealscout-logo {{
    width: 58px; height: 58px; border-radius: 999px;
    border: 2px solid #1C1814; background: #14110F;
    overflow: hidden; flex-shrink: 0;
    box-shadow: 0 5px 14px rgba(28, 24, 20, 0.18);
  }}
  .dealscout-logo img {{ width: 100%; height: 100%; object-fit: cover; display: block; }}
  .eyebrow-meta {{ display: flex; flex-direction: column; gap: 3px; }}
  .eyebrow-tag {{
    display: inline-flex; align-items: center; gap: 6px; width: fit-content;
    font-size: 13px; font-weight: 700; padding: 3px 12px; border-radius: 999px;
    color: #8A5000; background: #FDF2DE; border: 1px solid #EBD09B;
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
    background: #B86B00; color: #FFFDF8;
    padding: 2px 18px 6px; border-radius: 13px;
    box-shadow: 4px 4px 0 #1C1814;
  }}
  .subcopy {{
    font-size: 19px; line-height: 1.62; color: #4A4036; font-weight: 500;
    max-width: 530px;
  }}
  .steps-list {{ display: flex; flex-direction: column; gap: 10px; }}
  .step-item {{
    display: flex; align-items: center; gap: 11px;
    font-size: 16px; font-weight: 600; color: #2E2720;
  }}
  .step-num {{
    width: 28px; height: 28px; border-radius: 999px; flex-shrink: 0;
    background: #1C1814; color: #FFFDF8;
    font-family: 'JetBrains Mono', monospace; font-size: 13px; font-weight: 700;
    display: flex; align-items: center; justify-content: center;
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

  /* LEFT: Telegram Bot Flow Card */
  .bot-col {{ width: 492px; flex-shrink: 0; position: relative; }}
  .stamp-badge {{
    position: absolute; top: -17px; right: -10px; z-index: 6;
    background: #B86B00; color: #FFFDF8; border: 2.5px solid #FFFDF8;
    border-radius: 999px; padding: 6px 16px;
    font-family: 'Readex Pro', 'IBM Plex Sans Arabic', sans-serif;
    font-size: 13px; font-weight: 700; transform: rotate(3.5deg);
    box-shadow: 0 8px 18px rgba(184, 107, 0, 0.28); direction: ltr;
  }}
  .bot-card {{
    background: #FFFDF8; border: 2px solid #1C1814; border-radius: 26px;
    overflow: hidden; box-shadow: 10px 10px 0 #DDD3C3;
  }}
  .bot-head {{
    background: #1C1814; color: #FFFDF8; padding: 15px 19px;
    display: flex; align-items: center; justify-content: space-between;
  }}
  .bot-brand {{ display: flex; align-items: center; gap: 11px; }}
  .bot-avatar {{
    width: 40px; height: 40px; border-radius: 999px; overflow: hidden;
    border: 1.5px solid rgba(255,253,248,0.35); flex-shrink: 0;
  }}
  .bot-avatar img {{ width: 100%; height: 100%; object-fit: cover; }}
  .bot-name {{ font-family: 'Readex Pro', sans-serif; font-size: 15px; font-weight: 700; }}
  .bot-sub {{ font-family: 'JetBrains Mono', monospace; font-size: 11.5px; color: #CFC4B4; }}
  .bot-pill {{
    font-family: 'JetBrains Mono', monospace; font-size: 11px; font-weight: 700;
    background: #0F6A78; color: #FFFDF8; padding: 4px 10px; border-radius: 999px;
  }}
  .chat-body {{
    padding: 18px; background: #F5F0E6;
    display: flex; flex-direction: column; gap: 12px;
  }}
  .msg-user {{
    align-self: flex-end; background: #1C1814; color: #FFFDF8;
    border-radius: 16px 16px 4px 16px; padding: 11px 15px;
    font-family: 'JetBrains Mono', monospace; font-size: 12.5px; font-weight: 600;
    display: inline-flex; align-items: center; gap: 8px; direction: ltr;
  }}
  .msg-bot {{
    align-self: stretch; background: #FFFDF8; border: 1.5px solid #DDD3C2;
    border-radius: 16px 16px 16px 4px; padding: 15px; direction: rtl;
    display: flex; flex-direction: column; gap: 10px;
  }}
  .msg-bot-title {{
    font-size: 15px; font-weight: 700; color: #14110F;
    display: flex; align-items: center; justify-content: space-between;
  }}
  .disc-badge {{
    font-family: 'JetBrains Mono', monospace; font-size: 12px; font-weight: 700;
    background: #FDF2DE; color: #8A5000; border: 1px solid #EBD09B;
    padding: 3px 9px; border-radius: 8px; direction: ltr;
  }}
  .link-rows {{ display: flex; flex-direction: column; gap: 8px; }}
  .link-btn {{
    background: #F5F0E6; border: 1px solid #DDD3C2; border-radius: 11px;
    padding: 9px 13px; display: flex; align-items: center; justify-content: space-between;
    font-size: 13.5px; font-weight: 700; color: #1C1814;
  }}
  .link-btn.primary {{
    background: #0F6A78; color: #FFFDF8; border-color: #0F6A78;
  }}
  .link-tag {{
    font-family: 'JetBrains Mono', monospace; font-size: 11px; font-weight: 700; direction: ltr;
  }}
  .dzd-row {{
    background: #FBEAE5; border: 1px solid #EBC2B7; border-radius: 10px;
    padding: 8px 12px; font-size: 13px; font-weight: 700; color: #962C1A;
    display: flex; align-items: center; justify-content: space-between;
  }}
  .bot-foot {{
    background: #FFFDF8; border-top: 1px solid #E4DCD0; padding: 11px 18px;
    display: flex; align-items: center; justify-content: space-between; direction: ltr;
    font-family: 'JetBrains Mono', monospace; font-size: 12px; font-weight: 700; color: #6B5F52;
  }}
  .bot-foot strong {{ color: #C43C24; }}
</style>
</head>
<body>
  <div class="paper-dots"></div>
  <div class="warm-wash"></div>
  <div class="top-rule"></div>
  <div class="frame"></div>

  <div class="layout">
    <div class="copy-col">
      <div class="eyebrow-row">
        <div class="dealscout-logo">
          <img src="data:image/png;base64,{logo_b64}" alt="DealScout DZ" />
        </div>
        <div class="eyebrow-meta">
          <div class="eyebrow-tag">{SVG_SPARK}<span>بوت تخفيض العملات المجاني</span></div>
          <div class="eyebrow-sub">@Alilo07BOT • @DzAliexpress0</div>
        </div>
      </div>

      <h1 class="headline">
        ضاعف تخفيض العملات<br/>
        حتى <span class="pill-word">70% خصم</span> في ثانية
      </h1>

      <p class="subcopy">
        قبل ما تشري أي منتج من AliExpress، ابعث الرابط لبوت <span class="ltr-handle">@Alilo07BOT</span> ويخرجلك رابط العملات بأعلى نسبة تخفيض مع السعر المباشر بالدينار.
      </p>

      <div class="steps-list">
        <div class="step-item"><span class="step-num">1</span><span>انسخ رابط أي منتج من تطبيق AliExpress</span></div>
        <div class="step-item"><span class="step-num">2</span><span>ابعثه للبوت <span class="ltr-handle">@Alilo07BOT</span> في التيليجرام</span></div>
        <div class="step-item"><span class="step-num">3</span><span>افتح رابط العملات واشري بأرخص سعر ممكن</span></div>
      </div>

      <div class="cta-row">
        <div class="cta-btn">
          {SVG_TELEGRAM}
          <span>جرّب البوت الآن</span>
          {SVG_ARROW_LEFT}
        </div>
        <div class="cta-handle">@Alilo07BOT</div>
      </div>
    </div>

    <div class="bot-col">
      <div class="stamp-badge">COINS BOT • -70%</div>
      <div class="bot-card">
        <div class="bot-head">
          <div class="bot-brand">
            <div class="bot-avatar"><img src="data:image/png;base64,{logo_b64}" alt="Alilo07BOT" /></div>
            <div>
              <div class="bot-name">DealScout Coins Bot</div>
              <div class="bot-sub">@Alilo07BOT</div>
            </div>
          </div>
          <div class="bot-pill">FREE 24/7</div>
        </div>

        <div class="chat-body">
          <div class="msg-user">{SVG_LINK}<span>https://a.aliexpress.com/_c3x9K</span></div>

          <div class="msg-bot">
            <div class="msg-bot-title">
              <span>روابط التخفيض جاهزة في ثانية</span>
              <span class="disc-badge">UP TO -70%</span>
            </div>

            <div class="link-rows">
              <div class="link-btn primary">
                <span>رابط تخفيض العملات (أعلى نسبة)</span>
                <span class="link-tag">COINS</span>
              </div>
              <div class="link-btn">
                <span>رابط حزمة التوفير (Bundle Deals)</span>
                <span class="link-tag">BUNDLE</span>
              </div>
              <div class="link-btn">
                <span>رابط السوبر ديلز والرابط المباشر</span>
                <span class="link-tag">SUPER</span>
              </div>
            </div>

            <div class="dzd-row">
              <span>حساب السعر التقديري بالدينار الجزائري</span>
              <span style="font-family:'JetBrains Mono',monospace;direction:ltr;">LIVE DZD</span>
            </div>
          </div>
        </div>

        <div class="bot-foot">
          <span>Channel: <strong>@DzAliexpress0</strong></span>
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
    logo_b64 = base64.b64encode(LOGO_PATH.read_bytes()).decode("ascii")

    jobs = [
        # 1. Upgraded Phones Promo
        (
            "dzaliexpress-channel-promo.jpg",
            build_product_grid_banner(
                logo_b64=logo_b64,
                accent="#C43C24",
                accent_bg="#FBEAE5",
                accent_border="#EBC2B7",
                accent_dark="#962C1A",
                eyebrow_tag="قناة عروض AliExpress في الجزائر",
                headline_top="اشري من AliExpress",
                headline_pill="بأرخص سعر",
                headline_tail="في الجزائر",
                subcopy="كل يوم عروض مختارة للهواتف، قطع الـ PC والقيمنق — مع الكوبونات الشغّالة وروابط تخفيض العملات.",
                perks=[
                    "عروض يومية مختارة للجزائر مع الأسعار النهائية",
                    'تخفيض العملات المجاني عبر <span class="ltr-handle">@Alilo07BOT</span>',
                ],
                stamp_text="عروض الهواتف • DZ",
                cta_text="انضم للقناة الآن",
                products=[
                    (crop_slot_uri("tajmi3at_phones_banner.jpg", 0), "Realme 15 5G", "5G"),
                    (crop_slot_uri("tajmi3at_phones_banner.jpg", 1), "OnePlus 13T", "FLAGSHIP"),
                    (crop_slot_uri("tajmi3at_phones_banner.jpg", 2), "Honor X9b", "12/256"),
                    (crop_slot_uri("tajmi3at_phones_banner.jpg", 3), "POCO X7 Pro", "DEAL"),
                ],
            ),
        ),
        # 2. PC & Gaming Hardware Promo
        (
            "dzaliexpress-promo-pc.jpg",
            build_product_grid_banner(
                logo_b64=logo_b64,
                accent="#0F6A78",
                accent_bg="#E2F2F4",
                accent_border="#B2DAE0",
                accent_dark="#0A4E58",
                eyebrow_tag="تخفيضات قطع الـ PC والقيمنق",
                headline_top="جهّز سيتاب الـ PC",
                headline_pill="بنصف السعر",
                headline_tail="من AliExpress",
                subcopy="معالجات Ryzen، أقراص SSD، ماوسات خفيفة ويدّات تحكم Hall Effect — بروابط عملات وكوبونات شغّالة يومياً.",
                perks=[
                    "مقارنة يومية لقطع الـ PC وإكسسوارات القيمنق",
                    'أقصى خصم عملات عبر <span class="ltr-handle">@Alilo07BOT</span>',
                ],
                stamp_text="PC &amp; GAMING • DZ",
                cta_text="شوف عروض الـ PC",
                products=[
                    (crop_slot_uri("tajmi3at_ssd_banner.jpg", 0), "Ryzen 7 7800X3D", "CPU"),
                    (crop_slot_uri("tajmi3at_gaming_banner.jpg", 0), "Attack Shark X11", "MOUSE"),
                    (crop_slot_uri("tajmi3at_gaming_banner.jpg", 1), "GameSir Nova Lite", "PAD"),
                    (crop_slot_uri("tajmi3at_ssd_banner.jpg", 2), "CUSU SSD 480GB", "SSD"),
                ],
            ),
        ),
        # 3. Coins Bot @Alilo07BOT Promo
        (
            "dzaliexpress-promo-coins.jpg",
            build_coins_bot_banner(logo_b64),
        ),
        # 4. Audio, Smartwatches & Tech Accessories Promo
        (
            "dzaliexpress-promo-audio.jpg",
            build_product_grid_banner(
                logo_b64=logo_b64,
                accent="#334155",
                accent_bg="#EAEEF3",
                accent_border="#C7D2DE",
                accent_dark="#1E293B",
                eyebrow_tag="سماعات، ساعات ذكية وإكسسوارات",
                headline_top="أحسن عروض التقنية",
                headline_pill="بأسعار حقيقية",
                headline_tail="كل يوم",
                subcopy="سماعات عزل ضوضاء، كاسك قيمنق وساعات ذكية مجرّبة — مع الكوبونات المحدثة وتخفيض العملات المباشر.",
                perks=[
                    "روابط مباشرة لمنتجات مجرّبة ومضمونة",
                    'تنبيهات يومية على <span class="ltr-handle">@DzAliexpress0</span>',
                ],
                stamp_text="TECH &amp; AUDIO • DZ",
                cta_text="ادخل لقناة العروض",
                products=[
                    (crop_slot_uri("tajmi3at_audio_banner.jpg", 0), "CMF Buds 2a", "ANC"),
                    (crop_slot_uri("tajmi3at_audio_banner.jpg", 1), "Attack Shark L90", "HEADSET"),
                    (crop_slot_uri("tajmi3at_audio_banner.jpg", 2), "BlackShark GS3", "WATCH"),
                    (crop_slot_uri("tajmi3at_audio_banner.jpg", 3), "Honor Earbuds X7e", "TWS"),
                ],
            ),
        ),
    ]

    with sync_playwright() as p:
        try:
            browser = p.chromium.launch(headless=True)
        except Exception:
            browser = p.chromium.launch(channel="chrome", headless=True)
        page = browser.new_page(viewport={"width": 1280, "height": 720}, device_scale_factor=2)
        for filename, html in jobs:
            page.set_content(html, wait_until="networkidle")
            page.evaluate("() => document.fonts.ready")
            page.wait_for_timeout(300)
            out = ASSETS_DIR / filename
            page.screenshot(path=str(out), type="jpeg", quality=94)
            print(f"Rendered {out.name} ({out.stat().st_size:,} bytes)")
        browser.close()


if __name__ == "__main__":
    main()
