"""
Renders an editorial, pure code + SVG promotional banner announcing that
@Alilo07BOT now supports SHEIN affiliate discounts alongside AliExpress Coins.

Zero diffusion models. Crisp Readex Pro / IBM Plex Sans Arabic typography
with the real DealScout circular logo and inline SVG brand marks.

Output: assets/shein-bot-promo.jpg (1280x720, 2x retina rasterized)
"""
import base64
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT_DIR = Path(__file__).resolve().parent.parent
LOGO_PATH = ROOT_DIR / "assets" / "logo_circular.png"
OUT_PATH = ROOT_DIR / "assets" / "shein-bot-promo.jpg"

SVG_ALIEXPRESS_MARK = """<svg viewBox="0 0 36 36" width="32" height="32" xmlns="http://www.w3.org/2000/svg">
  <rect width="36" height="36" rx="9" fill="#C43C24"/>
  <path d="M12.5 13V10.5C12.5 7.46 14.96 5 18 5C21.04 5 23.5 7.46 23.5 10.5V13" fill="none" stroke="#FFFDF8" stroke-width="2.4" stroke-linecap="round"/>
  <rect x="8" y="13" width="20" height="17" rx="4" fill="#FFFDF8"/>
  <path d="M13 18.2C14.1 20.6 15.9 21.8 18 21.8C20.1 21.8 21.9 20.6 23 18.2" fill="none" stroke="#C43C24" stroke-width="2.4" stroke-linecap="round"/>
</svg>"""

SVG_SHEIN_MARK = """<svg viewBox="0 0 112 36" width="94" height="30" xmlns="http://www.w3.org/2000/svg">
  <text x="56" y="26.5" text-anchor="middle" fill="#14110F"
        font-family="'Inter', 'Helvetica Neue', Arial, sans-serif"
        font-size="25" font-weight="900" letter-spacing="4.2">SHEIN</text>
</svg>"""

SVG_SHEIN_ICON_SQUARE = """<svg viewBox="0 0 36 36" width="32" height="32" xmlns="http://www.w3.org/2000/svg">
  <rect width="36" height="36" rx="9" fill="#14110F"/>
  <text x="18" y="25.5" text-anchor="middle" fill="#FFFDF8"
        font-family="'Inter', 'Helvetica Neue', Arial, sans-serif"
        font-size="22" font-weight="900">S</text>
</svg>"""

SVG_TELEGRAM_MARK = """<svg viewBox="0 0 24 24" width="18" height="18" xmlns="http://www.w3.org/2000/svg">
  <path fill="#FFFDF8" d="M21.9 4.3L18.6 19.8C18.35 20.9 17.7 21.17 16.77 20.65L11.75 16.95L9.33 19.28C9.06 19.55 8.83 19.78 8.31 19.78L8.67 14.66L17.99 6.24C18.39 5.88 17.9 5.68 17.37 6.04L5.85 13.29L0.89 11.74C-0.19 11.4 -0.21 10.66 1.12 10.14L20.5 2.67C21.4 2.34 22.19 2.89 21.9 4.3Z"/>
</svg>"""

SVG_CHECK = """<svg viewBox="0 0 20 20" width="16" height="16" xmlns="http://www.w3.org/2000/svg">
  <circle cx="10" cy="10" r="10" fill="#0F6A78" fill-opacity="0.14"/>
  <path d="M6 10.4L8.6 13L14.2 7.4" fill="none" stroke="#0F6A78" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>
</svg>"""

SVG_ARROW_LEFT = """<svg viewBox="0 0 24 24" width="18" height="18" xmlns="http://www.w3.org/2000/svg">
  <path d="M19 12H5M11 6L5 12L11 18" fill="none" stroke="#FFFDF8" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>
</svg>"""

SVG_BAG_DECOR = """<svg viewBox="0 0 180 180" width="180" height="180" xmlns="http://www.w3.org/2000/svg" opacity="0.065">
  <path d="M56 62V44C56 25.2 71.2 10 90 10C108.8 10 124 25.2 124 44V62" fill="none" stroke="#1C1814" stroke-width="8" stroke-linecap="round"/>
  <rect x="28" y="62" width="124" height="104" rx="18" fill="none" stroke="#1C1814" stroke-width="8"/>
  <circle cx="64" cy="96" r="7" fill="#1C1814"/>
  <circle cx="116" cy="96" r="7" fill="#1C1814"/>
  <path d="M72 132L108 96" stroke="#C43C24" stroke-width="8" stroke-linecap="round"/>
  <circle cx="76" cy="100" r="6" fill="#C43C24"/>
  <circle cx="104" cy="128" r="6" fill="#C43C24"/>
</svg>"""

SVG_SCISSORS_SPARK = """<svg viewBox="0 0 24 24" width="16" height="16" xmlns="http://www.w3.org/2000/svg">
  <path d="M12 2L14.2 8.8L21 11L14.2 13.2L12 20L9.8 13.2L3 11L9.8 8.8L12 2Z" fill="#9A6700"/>
</svg>"""


def build_html(logo_b64: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="ar" dir="ltr">
<head>
<meta charset="UTF-8" />
<style>
  @import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans+Arabic:wght@400;500;600;700&family=Inter:wght@500;600;700;800;900&family=Readex+Pro:wght@600;700&family=JetBrains+Mono:wght@500;600&display=swap');

  * {{
    box-sizing: border-box;
    margin: 0;
    padding: 0;
  }}

  html, body {{
    width: 1280px;
    height: 720px;
    overflow: hidden;
    background: #F6F2E9;
    color: #1C1814;
    font-family: 'IBM Plex Sans Arabic', 'Inter', sans-serif;
    position: relative;
  }}

  /* Subtle warm editorial paper dot texture */
  .paper-dots {{
    position: absolute;
    inset: 0;
    background-image: radial-gradient(rgba(28, 24, 20, 0.055) 1px, transparent 1px);
    background-size: 24px 24px;
    pointer-events: none;
  }}

  /* Crisp editorial top rule */
  .top-rule {{
    position: absolute;
    top: 0;
    left: 0;
    right: 0;
    height: 7px;
    background: linear-gradient(90deg, #14110F 0%, #14110F 38%, #C43C24 38%, #C43C24 72%, #0F6A78 72%, #0F6A78 100%);
  }}

  .decor-bag {{
    position: absolute;
    bottom: -24px;
    right: -18px;
    transform: rotate(-10deg);
    pointer-events: none;
  }}

  /* Outer editorial frame */
  .frame {{
    position: absolute;
    inset: 24px;
    border: 1.5px solid #DDD4C6;
    border-radius: 22px;
    pointer-events: none;
  }}

  .layout {{
    position: relative;
    z-index: 2;
    width: 1280px;
    height: 720px;
    padding: 54px 66px 50px;
    display: flex;
    flex-direction: row-reverse;
    align-items: center;
    justify-content: space-between;
    gap: 54px;
  }}

  /* RIGHT COLUMN: Editorial Copy & Brand Marks */
  .copy-col {{
    flex: 1.12;
    direction: rtl;
    text-align: right;
    display: flex;
    flex-direction: column;
    gap: 20px;
  }}

  .eyebrow-row {{
    display: flex;
    align-items: center;
    gap: 14px;
  }}

  .dealscout-logo {{
    width: 58px;
    height: 58px;
    border-radius: 999px;
    border: 2px solid #1C1814;
    background: #14110F;
    overflow: hidden;
    flex-shrink: 0;
    box-shadow: 0 4px 12px rgba(28, 24, 20, 0.14);
  }}

  .dealscout-logo img {{
    width: 100%;
    height: 100%;
    object-fit: cover;
    display: block;
  }}

  .eyebrow-meta {{
    display: flex;
    flex-direction: column;
    gap: 2px;
  }}

  .eyebrow-tag {{
    display: inline-flex;
    align-items: center;
    gap: 6px;
    width: fit-content;
    font-size: 13px;
    font-weight: 700;
    letter-spacing: 0.02em;
    color: #9A6700;
    background: #FBF1D9;
    border: 1px solid #E8D29B;
    padding: 3px 11px;
    border-radius: 999px;
  }}

  .eyebrow-sub {{
    font-family: 'Inter', sans-serif;
    font-size: 13.5px;
    font-weight: 700;
    color: #6B5F52;
    direction: ltr;
    text-align: right;
  }}

  .headline {{
    font-family: 'Readex Pro', 'IBM Plex Sans Arabic', sans-serif;
    font-size: 50px;
    font-weight: 700;
    line-height: 1.24;
    letter-spacing: -0.015em;
    color: #14110F;
  }}

  .headline .shein-pill {{
    display: inline-flex;
    align-items: center;
    justify-content: center;
    background: #14110F;
    color: #FFFDF8;
    font-family: 'Inter', sans-serif;
    font-size: 38px;
    font-weight: 900;
    letter-spacing: 4.5px;
    padding: 3px 18px 5px 22px;
    border-radius: 12px;
    vertical-align: middle;
    margin: 0 4px;
    box-shadow: 4px 4px 0 #C43C24;
  }}

  .subcopy {{
    font-size: 20px;
    line-height: 1.62;
    color: #4A4036;
    font-weight: 500;
    max-width: 570px;
  }}

  /* Dual brand ticket bar */
  .stores-strip {{
    display: flex;
    align-items: center;
    gap: 12px;
    margin-top: 2px;
  }}

  .store-chip {{
    display: inline-flex;
    align-items: center;
    gap: 10px;
    background: #FFFDF8;
    border: 1.5px solid #D9CFC0;
    border-radius: 14px;
    padding: 9px 16px;
    box-shadow: 0 3px 0 rgba(28, 24, 20, 0.06);
  }}

  .store-chip-text {{
    font-family: 'Inter', sans-serif;
    font-size: 16px;
    font-weight: 800;
    color: #14110F;
    direction: ltr;
  }}

  .store-chip-note {{
    font-size: 12.5px;
    font-weight: 600;
    color: #6B5F52;
    padding-right: 6px;
    border-right: 1px solid #E4DCD0;
  }}

  .plus-badge {{
    width: 32px;
    height: 32px;
    border-radius: 999px;
    background: #E9E1D3;
    color: #1C1814;
    font-family: 'Inter', sans-serif;
    font-size: 19px;
    font-weight: 800;
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
  }}

  .features-row {{
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 18px;
    margin-top: 2px;
  }}

  .feat {{
    display: inline-flex;
    align-items: center;
    gap: 7px;
    font-size: 15px;
    font-weight: 600;
    color: #2E2720;
  }}

  /* CTA footer */
  .cta-row {{
    display: flex;
    align-items: center;
    gap: 14px;
    margin-top: 6px;
  }}

  .cta-btn {{
    display: inline-flex;
    align-items: center;
    gap: 10px;
    background: #0F6A78;
    color: #FFFDF8;
    padding: 13px 24px;
    border-radius: 14px;
    font-size: 18px;
    font-weight: 700;
    box-shadow: 0 4px 0 #0A4A54;
  }}

  .cta-handle {{
    font-family: 'JetBrains Mono', monospace;
    font-size: 16px;
    font-weight: 600;
    color: #14110F;
    background: #FFFDF8;
    border: 1.5px solid #D9CFC0;
    padding: 12px 18px;
    border-radius: 14px;
    direction: ltr;
  }}

  /* LEFT COLUMN: Clean Tactile Telegram Bot Preview Card */
  .phone-col {{
    width: 416px;
    flex-shrink: 0;
    position: relative;
  }}

  .stamp-badge {{
    position: absolute;
    top: -18px;
    left: -18px;
    z-index: 5;
    background: #C43C24;
    color: #FFFDF8;
    border: 2.5px solid #FFFDF8;
    border-radius: 999px;
    padding: 9px 16px;
    font-family: 'Readex Pro', 'IBM Plex Sans Arabic', sans-serif;
    font-size: 14.5px;
    font-weight: 700;
    transform: rotate(-7deg);
    box-shadow: 0 8px 18px rgba(196, 60, 36, 0.28);
    direction: rtl;
  }}

  .chat-card {{
    background: #FFFDF8;
    border: 2px solid #1C1814;
    border-radius: 26px;
    overflow: hidden;
    box-shadow: 10px 10px 0 #E3DACB;
  }}

  .chat-header {{
    background: #1C1814;
    color: #FFFDF8;
    padding: 16px 20px;
    display: flex;
    align-items: center;
    justify-content: space-between;
  }}

  .chat-bot-info {{
    display: flex;
    align-items: center;
    gap: 12px;
  }}

  .chat-avatar {{
    width: 42px;
    height: 42px;
    border-radius: 999px;
    overflow: hidden;
    border: 1.5px solid rgba(255, 253, 248, 0.35);
    flex-shrink: 0;
  }}

  .chat-avatar img {{
    width: 100%;
    height: 100%;
    object-fit: cover;
  }}

  .chat-bot-name {{
    font-family: 'Inter', sans-serif;
    font-size: 15.5px;
    font-weight: 800;
    letter-spacing: -0.01em;
  }}

  .chat-bot-status {{
    font-size: 12px;
    color: #CFC4B4;
    font-weight: 500;
  }}

  .chat-badge {{
    font-family: 'JetBrains Mono', monospace;
    font-size: 11px;
    font-weight: 600;
    color: #F6F2E9;
    background: #0F6A78;
    padding: 4px 10px;
    border-radius: 999px;
  }}

  .chat-body {{
    padding: 20px 18px 18px;
    background: #F1ECE1;
    display: flex;
    flex-direction: column;
    gap: 14px;
    direction: rtl;
  }}

  .msg-user {{
    align-self: flex-start;
    max-width: 90%;
    background: #1C1814;
    color: #FFFDF8;
    padding: 11px 14px;
    border-radius: 16px 16px 4px 16px;
    display: flex;
    flex-direction: column;
    gap: 4px;
  }}

  .msg-label {{
    font-size: 11px;
    color: #C7BBAA;
    font-weight: 600;
  }}

  .msg-url {{
    font-family: 'JetBrains Mono', monospace;
    font-size: 12.5px;
    color: #F3E9D8;
    direction: ltr;
    text-align: left;
    word-break: break-all;
  }}

  .msg-bot {{
    align-self: flex-end;
    width: 100%;
    background: #FFFDF8;
    border: 1.5px solid #D9CFC0;
    border-radius: 16px 16px 16px 4px;
    padding: 14px 15px;
    display: flex;
    flex-direction: column;
    gap: 11px;
  }}

  .msg-bot-title {{
    display: flex;
    align-items: center;
    gap: 9px;
    font-size: 15px;
    font-weight: 700;
    color: #14110F;
  }}

  .msg-bot-link-row {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    background: #F6F2E9;
    border: 1px dashed #CBBFA9;
    border-radius: 10px;
    padding: 9px 12px;
    font-size: 13px;
    font-weight: 600;
    color: #0F6A78;
  }}

  .msg-btn-primary {{
    background: #14110F;
    color: #FFFDF8;
    border-radius: 11px;
    padding: 10px 14px;
    text-align: center;
    font-size: 14.5px;
    font-weight: 700;
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 8px;
  }}

  .msg-btn-secondary {{
    background: #EFE9DC;
    color: #2E2720;
    border: 1px solid #D5CBB9;
    border-radius: 11px;
    padding: 9px 14px;
    text-align: center;
    font-size: 13.5px;
    font-weight: 700;
  }}

  /* Bottom AliExpress note inside chat */
  .dual-note {{
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 8px;
    background: #FFFDF8;
    border: 1px solid #DDD3C3;
    border-radius: 12px;
    padding: 9px 12px;
    font-size: 12.5px;
    font-weight: 600;
    color: #4A4036;
  }}

  .dual-note .dot-red {{
    width: 8px;
    height: 8px;
    border-radius: 999px;
    background: #C43C24;
  }}

  .dual-note .dot-black {{
    width: 8px;
    height: 8px;
    border-radius: 999px;
    background: #14110F;
  }}

  /* Channel footer strip */
  .chat-footer {{
    background: #FFFDF8;
    border-top: 1px solid #E4DCD0;
    padding: 12px 18px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    direction: ltr;
  }}

  .chat-footer-text {{
    font-family: 'Inter', sans-serif;
    font-size: 12px;
    font-weight: 700;
    color: #6B5F52;
  }}

  .chat-footer-flags {{
    display: inline-flex;
    align-items: center;
    gap: 6px;
    font-family: 'Inter', sans-serif;
    font-size: 12px;
    font-weight: 800;
    color: #1C1814;
  }}
</style>
</head>
<body>
  <div class="paper-dots"></div>
  <div class="top-rule"></div>
  <div class="frame"></div>
  <div class="decor-bag">{SVG_BAG_DECOR}</div>

  <div class="layout">
    <!-- RIGHT: Editorial Headline & Value -->
    <div class="copy-col">
      <div class="eyebrow-row">
        <div class="dealscout-logo">
          <img src="data:image/png;base64,{logo_b64}" alt="DealScout" />
        </div>
        <div class="eyebrow-meta">
          <div class="eyebrow-tag">{SVG_SCISSORS_SPARK}<span>تحديث جديد في البوت</span></div>
          <div class="eyebrow-sub">@Alilo07BOT • @DzAliexpress0</div>
        </div>
      </div>

      <h1 class="headline">
        درك بوتنا يدعم تخفيضات<br/>
        <span class="shein-pill">SHEIN</span> ثاني!
      </h1>

      <p class="subcopy">
        نفس البوت اللي تعرفو لعملات <strong>AliExpress</strong>، صار يحوّلك أي رابط من <strong>SHEIN</strong> مباشرة لرابط مخفّض — بسرعة وبدون أي تعقيد.
      </p>

      <div class="stores-strip">
        <div class="store-chip">
          {SVG_SHEIN_ICON_SQUARE}
          <span class="store-chip-text">SHEIN</span>
          <span class="store-chip-note">روابط وتخفيضات</span>
        </div>
        <div class="plus-badge">+</div>
        <div class="store-chip">
          {SVG_ALIEXPRESS_MARK}
          <span class="store-chip-text">AliExpress</span>
          <span class="store-chip-note">عملات حتى 70%</span>
        </div>
      </div>

      <div class="features-row">
        <div class="feat">{SVG_CHECK}<span>يدعم روابط التطبيق والويب</span></div>
        <div class="feat">{SVG_CHECK}<span>عربي &amp; فرنسي</span></div>
        <div class="feat">{SVG_CHECK}<span>مجاني 100%</span></div>
      </div>

      <div class="cta-row">
        <div class="cta-btn">
          {SVG_TELEGRAM_MARK}
          <span>جرّب البوت الآن</span>
          {SVG_ARROW_LEFT}
        </div>
        <div class="cta-handle">@Alilo07BOT</div>
      </div>
    </div>

    <!-- LEFT: Tactile Telegram Chat Mockup -->
    <div class="phone-col">
      <div class="stamp-badge">جديد • <span dir="ltr">DZ &amp; FR</span></div>
      <div class="chat-card">
        <div class="chat-header">
          <div class="chat-bot-info">
            <div class="chat-avatar">
              <img src="data:image/png;base64,{logo_b64}" alt="Bot" />
            </div>
            <div>
              <div class="chat-bot-name">DealScout Bot</div>
              <div class="chat-bot-status">@Alilo07BOT • online</div>
            </div>
          </div>
          <div class="chat-badge">2-in-1</div>
        </div>

        <div class="chat-body">
          <div class="msg-user">
            <span class="msg-label">ابعث رابط المنتج</span>
            <span class="msg-url">shein.com/product-p-42819...</span>
          </div>

          <div class="msg-bot">
            <div class="msg-bot-title">
              {SVG_SHEIN_ICON_SQUARE}
              <span>رابط الشراء من SHEIN جاهز!</span>
            </div>
            <div class="msg-bot-link-row">
              <span>اضغط هنا للشراء من SHEIN</span>
              <span>↗</span>
            </div>
            <div class="msg-btn-primary">
              <span>افتح المنتج في SHEIN</span>
            </div>
            <div class="msg-btn-secondary">
              قناة العروض اليومية <span dir="ltr" style="display:inline-block">@DzAliexpress0</span>
            </div>
          </div>

          <div class="dual-note">
            <span class="dot-black"></span>
            <span dir="ltr">SHEIN</span>
            <span>+</span>
            <span class="dot-red"></span>
            <span dir="ltr">AliExpress Coins</span>
            <span>في بوت واحد</span>
          </div>
        </div>

        <div class="chat-footer">
          <span class="chat-footer-text">t.me/Alilo07BOT</span>
          <span class="chat-footer-flags">DZ / FR</span>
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
    html = build_html(logo_b64)

    with sync_playwright() as p:
        try:
            browser = p.chromium.launch(headless=True)
        except Exception:
            browser = p.chromium.launch(channel="chrome", headless=True)
        page = browser.new_page(viewport={"width": 1280, "height": 720}, device_scale_factor=2)
        page.set_content(html, wait_until="networkidle")
        page.evaluate("() => document.fonts.ready")
        page.wait_for_timeout(400)
        page.screenshot(path=str(OUT_PATH), type="jpeg", quality=94)
        browser.close()

    print(f"Rendered {OUT_PATH} ({OUT_PATH.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
