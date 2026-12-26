"""
Renders the editorial DiaStore (@DiaSTORE1BOT) promo banner matching our
warm alabaster-paper & ink design system (#F6F2E9, #FFFDF8, #1C1814) with
REAL brand logos (DiaStore, Google Gemini, LinkedIn, Microsoft 365, Duolingo,
Surfshark, Proton VPN, Notion) — pure code + SVG, zero diffusion models.

Output: assets/diastore-promo.jpg (1280x720, 2x retina rasterized)
"""
import base64
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT_DIR = Path(__file__).resolve().parent.parent
LOGO_PATH = ROOT_DIR / "assets" / "diastore-logo.jpg"
OUT_PATH = ROOT_DIR / "assets" / "diastore-promo.jpg"

SVG_GEMINI = """<svg viewBox="0 0 24 24" width="22" height="22" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <linearGradient id="gemGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#4285F4"/>
      <stop offset="50%" stop-color="#9B72CB"/>
      <stop offset="100%" stop-color="#D96570"/>
    </linearGradient>
  </defs>
  <path fill="url(#gemGrad)" d="M12 1C12 7.075 16.925 12 23 12C16.925 12 12 16.925 12 23C12 16.925 7.075 12 1 12C7.075 12 12 7.075 12 1Z"/>
</svg>"""

SVG_LINKEDIN = """<svg viewBox="0 0 24 24" width="22" height="22" xmlns="http://www.w3.org/2000/svg">
  <rect width="24" height="24" rx="5" fill="#0A66C2"/>
  <path fill="#FFFFFF" d="M6.94 8.5H9.56V17H6.94V8.5ZM8.25 4.3C9.09 4.3 9.77 4.98 9.77 5.82C9.77 6.66 9.09 7.34 8.25 7.34C7.41 7.34 6.73 6.66 6.73 5.82C6.73 4.98 7.41 4.3 8.25 4.3ZM11.19 8.5H13.7V9.66H13.74C14.09 9 14.94 8.3 16.22 8.3C18.87 8.3 19.36 10.04 19.36 12.31V17H16.74V12.84C16.74 11.85 16.72 10.57 15.36 10.57C13.98 10.57 13.77 11.65 13.77 12.77V17H11.19V8.5Z"/>
</svg>"""

SVG_MICROSOFT = """<svg viewBox="0 0 24 24" width="21" height="21" xmlns="http://www.w3.org/2000/svg">
  <rect x="2" y="2" width="9.3" height="9.3" rx="1.2" fill="#F25022"/>
  <rect x="12.7" y="2" width="9.3" height="9.3" rx="1.2" fill="#7FBA00"/>
  <rect x="2" y="12.7" width="9.3" height="9.3" rx="1.2" fill="#00A4EF"/>
  <rect x="12.7" y="12.7" width="9.3" height="9.3" rx="1.2" fill="#FFB900"/>
</svg>"""

SVG_DUOLINGO = """<svg viewBox="0 0 24 24" width="22" height="22" xmlns="http://www.w3.org/2000/svg">
  <rect width="24" height="24" rx="6" fill="#58CC02"/>
  <circle cx="8.6" cy="11.2" r="3.1" fill="#FFFFFF"/>
  <circle cx="15.4" cy="11.2" r="3.1" fill="#FFFFFF"/>
  <circle cx="9.1" cy="11.2" r="1.45" fill="#1F2937"/>
  <circle cx="14.9" cy="11.2" r="1.45" fill="#1F2937"/>
  <path d="M10.4 14.4L12 16.4L13.6 14.4H10.4Z" fill="#FFC800"/>
</svg>"""

SVG_SURFSHARK = """<svg viewBox="0 0 24 24" width="22" height="22" xmlns="http://www.w3.org/2000/svg">
  <rect width="24" height="24" rx="6" fill="#178A9E"/>
  <path fill="#FFFFFF" d="M17.8 6.2C13.5 7.2 9.4 10.6 7.5 14.9C7 16 7.4 17.2 8.4 17.7C9.6 18.2 11.4 17.6 13.6 16.4C15.8 15.1 17.4 12.1 17.8 6.2ZM11.8 12.2C12.8 11.2 14.1 10.3 15.2 9.8C14.7 11.7 13.7 13.3 12.3 14.2C11.2 14.9 10.3 15.1 9.9 14.9C10.3 13.9 11 13 11.8 12.2Z"/>
</svg>"""

SVG_PROTON = """<svg viewBox="0 0 24 24" width="22" height="22" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <linearGradient id="protonGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#6D4AFF"/>
      <stop offset="100%" stop-color="#24ECC6"/>
    </linearGradient>
  </defs>
  <path fill="url(#protonGrad)" d="M3.6 6.2C3 5.1 3.8 3.8 5.1 3.9L19.6 5.2C20.9 5.3 21.6 6.7 20.9 7.8L13.3 19.8C12.6 20.9 11 20.8 10.4 19.7L3.6 6.2Z"/>
  <path fill="#FFFFFF" fill-opacity="0.28" d="M6.4 6.5L17.4 7.5L11.9 16.2L6.4 6.5Z"/>
</svg>"""

SVG_NOTION = """<svg viewBox="0 0 24 24" width="22" height="22" xmlns="http://www.w3.org/2000/svg">
  <rect x="2.5" y="2.5" width="19" height="19" rx="4" fill="#1C1814"/>
  <path fill="#FFFDF8" d="M7.6 17.2V6.8H9.8L14.3 13.6V6.8H16.4V17.2H14.3L9.7 10.3V17.2H7.6Z"/>
</svg>"""

SVG_CHECK = """<svg viewBox="0 0 20 20" width="16" height="16" xmlns="http://www.w3.org/2000/svg">
  <circle cx="10" cy="10" r="10" fill="#0E7A56" fill-opacity="0.14"/>
  <path d="M6 10.4L8.6 13L14.2 7.4" fill="none" stroke="#0E7A56" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>
</svg>"""

SVG_ARROW_LEFT = """<svg viewBox="0 0 24 24" width="18" height="18" xmlns="http://www.w3.org/2000/svg">
  <path d="M19 12H5M11 6L5 12L11 18" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>
</svg>"""

SVG_TELEGRAM = """<svg viewBox="0 0 24 24" width="18" height="18" xmlns="http://www.w3.org/2000/svg">
  <path fill="#FFFDF8" d="M21.9 4.3L18.6 19.8C18.35 20.9 17.7 21.17 16.77 20.65L11.75 16.95L9.33 19.28C9.06 19.55 8.83 19.78 8.31 19.78L8.67 14.66L17.99 6.24C18.39 5.88 17.9 5.68 17.37 6.04L5.85 13.29L0.89 11.74C-0.19 11.4 -0.21 10.66 1.12 10.14L20.5 2.67C21.4 2.34 22.19 2.89 21.9 4.3Z"/>
</svg>"""


def build_html(logo_b64: str) -> str:
    rows = [
        (SVG_GEMINI, "Google Gemini AI Pro", "Instant", True),
        (SVG_LINKEDIN, "LinkedIn Career · 3M", "0.95 USDT", False),
        (SVG_MICROSOFT, "MS Office 365 Plus · 12M", "1.20 USDT", False),
        (SVG_DUOLINGO, "Duolingo Super · 1M", "1.49 USDT", False),
        (SVG_SURFSHARK, "Surfshark VPN · 1M", "1.94 USDT", False),
        (SVG_PROTON, "Proton VPN Plus · 1M", "2.25 USDT", False),
        (SVG_NOTION, "Notion Plus · 12M", "2.93 USDT", False),
    ]
    rows_html = "\n".join(
        f"""
        <div class="item-row">
          <div class="item-left">
            <div class="item-icon">{icon}</div>
            <span class="item-name">{name}</span>
          </div>
          <span class="item-price {'instant' if is_instant else ''}">{price}</span>
        </div>"""
        for icon, name, price, is_instant in rows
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
    background: linear-gradient(90deg, #0E7A56 0%, #0E7A56 42%, #1C1814 42%, #1C1814 76%, #0F6A78 76%, #0F6A78 100%);
  }}
  .frame {{
    position: absolute; inset: 22px;
    border: 1.5px solid #DDD4C6; border-radius: 22px;
  }}
  .layout {{
    position: relative; z-index: 2;
    width: 1280px; height: 720px;
    padding: 46px 60px;
    display: flex; flex-direction: row-reverse;
    align-items: center; justify-content: space-between;
    gap: 50px;
  }}

  /* RIGHT: Editorial Brand & Headline */
  .copy-col {{
    flex: 1.02; direction: rtl; text-align: right;
    display: flex; flex-direction: column; gap: 20px;
  }}
  .brand-header {{
    display: flex; align-items: center; gap: 16px;
  }}
  .logo-box {{
    width: 72px; height: 72px; border-radius: 18px;
    overflow: hidden; border: 2px solid #1C1814;
    background: #0F1412; flex-shrink: 0;
    box-shadow: 5px 5px 0 #0E7A56;
  }}
  .logo-box img {{ width: 100%; height: 100%; object-fit: cover; display: block; }}
  .brand-meta {{ display: flex; flex-direction: column; gap: 4px; }}
  .brand-name {{
    font-family: 'Inter', sans-serif; font-size: 32px; font-weight: 900;
    color: #14110F; letter-spacing: -0.02em; direction: ltr; text-align: right;
  }}
  .brand-handle {{
    display: inline-flex; width: fit-content;
    font-family: 'JetBrains Mono', monospace; font-size: 13.5px; font-weight: 700;
    color: #0E7A56; background: #E3F3EC; border: 1px solid #B0DACA;
    padding: 2px 10px; border-radius: 999px; direction: ltr;
  }}
  .headline {{
    font-family: 'Readex Pro', 'IBM Plex Sans Arabic', sans-serif;
    font-size: 46px; font-weight: 700; line-height: 1.28;
    letter-spacing: -0.015em; color: #14110F;
  }}
  .pill-word {{
    display: inline-flex; align-items: center;
    background: #0E7A56; color: #FFFDF8;
    padding: 2px 16px 6px; border-radius: 12px;
    box-shadow: 4px 4px 0 #1C1814;
  }}
  .subcopy {{
    font-size: 19px; line-height: 1.62; color: #4A4036; font-weight: 500;
    max-width: 540px;
  }}
  .pay-row {{
    display: flex; align-items: center; flex-wrap: wrap; gap: 10px;
  }}
  .pay-pill {{
    background: #FFFDF8; border: 1.5px solid #D9CFC0; border-radius: 11px;
    padding: 7px 14px; font-size: 13.5px; font-weight: 700; color: #2E2720;
  }}
  .pay-pill.live {{
    background: #E3F3EC; border-color: #9DD1BD; color: #095C41;
  }}
  .features-row {{ display: flex; flex-wrap: wrap; gap: 16px; }}
  .feat {{
    display: inline-flex; align-items: center; gap: 7px;
    font-size: 14.5px; font-weight: 600; color: #2E2720;
  }}
  .cta-row {{ display: flex; align-items: center; gap: 12px; margin-top: 2px; }}
  .cta-btn {{
    display: inline-flex; align-items: center; gap: 9px;
    background: #0E7A56; color: #FFFDF8; padding: 12px 22px; border-radius: 14px;
    font-size: 17px; font-weight: 700; box-shadow: 0 4px 0 #084F37;
  }}
  .cta-handle {{
    font-family: 'JetBrains Mono', monospace; font-size: 14.5px; font-weight: 700;
    color: #14110F; background: #FFFDF8; border: 1.5px solid #D9CFC0;
    padding: 11px 16px; border-radius: 14px; direction: ltr;
  }}

  /* LEFT: Tactile Price Sheet Card */
  .sheet-col {{ width: 518px; flex-shrink: 0; position: relative; }}
  .stamp-badge {{
    position: absolute; top: -18px; right: -14px; z-index: 6;
    background: #0E7A56; color: #FFFDF8; border: 2.5px solid #FFFDF8;
    border-radius: 999px; padding: 6px 15px;
    font-family: 'Readex Pro', 'IBM Plex Sans Arabic', sans-serif;
    font-size: 13px; font-weight: 700; transform: rotate(5deg);
    box-shadow: 0 6px 14px rgba(28, 24, 20, 0.22); direction: rtl;
  }}
  .price-card {{
    background: #FFFDF8; border: 2px solid #1C1814; border-radius: 24px;
    overflow: hidden; box-shadow: 10px 10px 0 #DDD3C3;
  }}
  .card-head {{
    background: #1C1814; color: #FFFDF8; padding: 20px 22px 16px;
    display: flex; align-items: center; justify-content: space-between; direction: rtl;
  }}
  .card-title {{
    font-family: 'Readex Pro', 'IBM Plex Sans Arabic', sans-serif;
    font-size: 17px; font-weight: 700;
  }}
  .card-live {{
    font-size: 12px; font-weight: 700; color: #D7F5E8;
    background: #0E7A56; padding: 4px 11px; border-radius: 999px;
  }}
  .card-body {{
    padding: 14px 16px; background: #F8F4EC;
    display: flex; flex-direction: column; gap: 9px; direction: ltr;
  }}
  .item-row {{
    display: flex; align-items: center; justify-content: space-between;
    background: #FFFDF8; border: 1.5px solid #E2D9C9; border-radius: 13px;
    padding: 10px 14px;
  }}
  .item-left {{ display: flex; align-items: center; gap: 12px; }}
  .item-icon {{
    width: 30px; height: 30px; border-radius: 8px; background: #F4EFE6;
    display: flex; align-items: center; justify-content: center; flex-shrink: 0;
  }}
  .item-name {{
    font-family: 'Inter', sans-serif; font-size: 15px; font-weight: 700; color: #14110F;
  }}
  .item-price {{
    font-family: 'JetBrains Mono', monospace; font-size: 13px; font-weight: 700;
    color: #095C41; background: #E3F3EC; border: 1px solid #B5DFCF;
    padding: 4px 11px; border-radius: 9px;
  }}
  .item-price.instant {{
    color: #4C3385; background: #EFEAFD; border-color: #CFC2F4;
  }}
  .card-foot {{
    background: #FFFDF8; border-top: 1px dashed #D3C8B5;
    padding: 11px 18px; text-align: center;
    font-size: 13px; font-weight: 700; color: #5B5044; direction: rtl;
  }}
  .card-foot span {{ color: #0E7A56; }}
</style>
</head>
<body>
  <div class="paper-dots"></div>
  <div class="top-rule"></div>
  <div class="frame"></div>
  <div class="layout">
    <div class="copy-col">
      <div class="brand-header">
        <div class="logo-box"><img src="data:image/jpeg;base64,{logo_b64}" alt="DiaStore" /></div>
        <div class="brand-meta">
          <div class="brand-name">DiaStore</div>
          <div class="brand-handle">@DiaSTORE1BOT</div>
        </div>
      </div>

      <h1 class="headline">
        اشتراكات رقمية أصلية<br/>
        <span class="pill-word">بأسعار الجملة</span> في الجزائر
      </h1>

      <p class="subcopy">
        أكثر من 220 اشتراك رسمي بتسليم أوتوماتيكي فوري 24/7 مباشرة داخل بوت التيليغرام بدون انتظار.
      </p>

      <div class="pay-row">
        <span class="pay-pill live">تسليم فوري 24/7</span>
        <span class="pay-pill">BaridiMob</span>
        <span class="pay-pill">الذهبية / CIB</span>
        <span class="pay-pill">USDT</span>
      </div>

      <div class="features-row">
        <div class="feat">{SVG_CHECK}<span>تفعيل سريع ومضمون</span></div>
        <div class="feat">{SVG_CHECK}<span>دفع بالدينار والكريبتو</span></div>
      </div>

      <div class="cta-row">
        <div class="cta-btn">{SVG_TELEGRAM}<span>افتح البوت الآن</span>{SVG_ARROW_LEFT}</div>
        <div class="cta-handle">@DiaSTORE1BOT</div>
      </div>
    </div>

    <div class="sheet-col">
      <div class="stamp-badge">متوفر الآن</div>
      <div class="price-card">
        <div class="card-head">
          <span class="card-title">أبرز الاشتراكات المتوفرة</span>
          <span class="card-live">220+ منتج</span>
        </div>
        <div class="card-body">
          {rows_html}
        </div>
        <div class="card-foot">
          <span>+220 اشتراك آخر</span> · <span dir="ltr" style="color:#5B5044;display:inline-block;">ChatGPT · Canva · Spotify · ExpressVPN</span>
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
        page.wait_for_timeout(350)
        page.screenshot(path=str(OUT_PATH), type="jpeg", quality=94)
        browser.close()
    print(f"Rendered {OUT_PATH} ({OUT_PATH.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
