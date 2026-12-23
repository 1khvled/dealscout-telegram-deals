"""
Renders a razor-sharp, retina-quality DiaStore (@DiaSTORE1BOT) promo banner
using HTML/CSS + Playwright Chromium with REAL brand logos (DiaStore, Google Gemini,
LinkedIn, Microsoft 365, Duolingo, Surfshark, Proton VPN, Notion).

Output: assets/diastore-promo.jpg
"""
import base64
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT_DIR = Path(__file__).resolve().parent.parent
LOGO_PATH = ROOT_DIR / "assets" / "diastore-logo.jpg"
OUT_PATH = ROOT_DIR / "assets" / "diastore-promo.jpg"

# Crisp inline SVG brand logos (real brand marks & official colors)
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
  <rect x="2.5" y="2.5" width="19" height="19" rx="4" fill="#FFFFFF"/>
  <path fill="#111827" d="M7.6 17.2V6.8H9.8L14.3 13.6V6.8H16.4V17.2H14.3L9.7 10.3V17.2H7.6Z"/>
</svg>"""


def build_html(logo_b64: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="ar" dir="ltr">
<head>
<meta charset="UTF-8" />
<style>
  @import url('https://fonts.googleapis.com/css2?family=Cairo:wght@600;700;800;900&family=Inter:wght@600;700;800&display=swap');

  * {{
    box-sizing: border-box;
    margin: 0;
    padding: 0;
  }}

  html, body {{
    width: 1280px;
    height: 720px;
    overflow: hidden;
    background: #080B10;
    color: #F8FAFC;
    font-family: 'Cairo', 'Segoe UI', Tahoma, sans-serif;
    position: relative;
  }}

  .bg-grid {{
    position: absolute;
    inset: 0;
    background-image:
      linear-gradient(rgba(255,255,255,0.028) 1px, transparent 1px),
      linear-gradient(90deg, rgba(255,255,255,0.028) 1px, transparent 1px);
    background-size: 48px 48px;
    mask-image: radial-gradient(ellipse 85% 85% at 50% 50%, black 45%, transparent 100%);
  }}

  .glow-1 {{
    position: absolute;
    width: 640px;
    height: 640px;
    top: -180px;
    right: -120px;
    background: radial-gradient(circle, rgba(16, 185, 129, 0.22) 0%, rgba(16, 185, 129, 0) 70%);
    filter: blur(20px);
  }}

  .glow-2 {{
    position: absolute;
    width: 560px;
    height: 560px;
    bottom: -200px;
    left: -80px;
    background: radial-gradient(circle, rgba(66, 133, 244, 0.14) 0%, rgba(16, 185, 129, 0) 70%);
    filter: blur(24px);
  }}

  .container {{
    position: relative;
    z-index: 2;
    width: 1280px;
    height: 720px;
    padding: 46px 56px;
    display: flex;
    flex-direction: row-reverse;
    align-items: center;
    justify-content: space-between;
    gap: 48px;
  }}

  /* Right side = Brand & Value Prop */
  .brand-col {{
    flex: 1.03;
    min-width: 0;
    direction: rtl;
    text-align: right;
    display: flex;
    flex-direction: column;
    justify-content: center;
    gap: 22px;
  }}

  .brand-header {{
    display: flex;
    align-items: center;
    gap: 20px;
  }}

  .logo-box {{
    width: 96px;
    height: 96px;
    border-radius: 24px;
    overflow: hidden;
    border: 2px solid rgba(16, 185, 129, 0.6);
    box-shadow: 0 0 40px rgba(16, 185, 129, 0.3), 0 12px 28px rgba(0,0,0,0.65);
    flex-shrink: 0;
  }}

  .logo-box img {{
    width: 100%;
    height: 100%;
    object-fit: cover;
    display: block;
  }}

  .brand-meta {{
    display: flex;
    flex-direction: column;
    gap: 7px;
  }}

  .brand-name {{
    font-family: 'Inter', 'Segoe UI', sans-serif;
    font-size: 42px;
    font-weight: 800;
    letter-spacing: -0.03em;
    color: #FFFFFF;
    line-height: 1;
    direction: ltr;
    text-align: right;
  }}

  .brand-handle {{
    display: inline-flex;
    align-items: center;
    gap: 8px;
    width: fit-content;
    padding: 4px 14px;
    border-radius: 999px;
    background: rgba(16, 185, 129, 0.14);
    border: 1px solid rgba(16, 185, 129, 0.38);
    color: #34D399;
    font-family: 'Inter', sans-serif;
    font-size: 16px;
    font-weight: 700;
    direction: ltr;
  }}

  .headline {{
    font-size: 44px;
    font-weight: 900;
    line-height: 1.24;
    color: #FFFFFF;
    letter-spacing: -0.01em;
  }}

  .headline span {{
    color: #10B981;
  }}

  .subheadline {{
    font-size: 20px;
    font-weight: 600;
    color: #94A3B8;
    line-height: 1.6;
  }}

  .features-row {{
    display: flex;
    align-items: center;
    gap: 10px;
    flex-wrap: nowrap;
    margin-top: 6px;
  }}

  .pill {{
    display: inline-flex;
    align-items: center;
    gap: 7px;
    padding: 9px 14px;
    border-radius: 12px;
    background: rgba(255, 255, 255, 0.045);
    border: 1px solid rgba(255, 255, 255, 0.1);
    font-size: 15px;
    font-weight: 700;
    color: #E2E8F0;
    white-space: nowrap;
  }}

  .pill.accent {{
    background: rgba(16, 185, 129, 0.13);
    border-color: rgba(16, 185, 129, 0.4);
    color: #6EE7B7;
  }}

  .dot {{
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background: #10B981;
    box-shadow: 0 0 10px #10B981;
  }}

  /* Left side = Product Showcase Card */
  .card-col {{
    flex: 0.97;
    background: linear-gradient(160deg, rgba(22, 28, 38, 0.92), rgba(12, 16, 23, 0.96));
    border: 1px solid rgba(255, 255, 255, 0.09);
    border-radius: 28px;
    padding: 24px 28px;
    box-shadow: 0 28px 64px rgba(0, 0, 0, 0.65), inset 0 1px 0 rgba(255,255,255,0.06);
    display: flex;
    flex-direction: column;
    gap: 12px;
  }}

  .card-top {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    direction: rtl;
    padding-bottom: 10px;
    border-bottom: 1px solid rgba(255,255,255,0.07);
  }}

  .card-title {{
    font-size: 20px;
    font-weight: 800;
    color: #F1F5F9;
  }}

  .live-badge {{
    display: inline-flex;
    align-items: center;
    gap: 7px;
    padding: 5px 12px;
    border-radius: 999px;
    background: rgba(16, 185, 129, 0.15);
    color: #34D399;
    font-size: 14px;
    font-weight: 800;
  }}

  .items {{
    display: flex;
    flex-direction: column;
    gap: 9px;
  }}

  .item-row {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 10px 16px;
    border-radius: 14px;
    background: rgba(255, 255, 255, 0.032);
    border: 1px solid rgba(255, 255, 255, 0.06);
    direction: ltr;
  }}

  .item-row.featured {{
    background: linear-gradient(90deg, rgba(66, 133, 244, 0.12), rgba(155, 114, 203, 0.10), rgba(16, 185, 129, 0.08));
    border-color: rgba(155, 114, 203, 0.35);
  }}

  .item-left {{
    display: flex;
    align-items: center;
    gap: 13px;
  }}

  .brand-icon {{
    width: 34px;
    height: 34px;
    border-radius: 10px;
    background: rgba(255, 255, 255, 0.06);
    border: 1px solid rgba(255, 255, 255, 0.08);
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
  }}

  .item-name {{
    font-family: 'Inter', 'Segoe UI', sans-serif;
    font-size: 17px;
    font-weight: 700;
    color: #F8FAFC;
  }}

  .item-price {{
    font-family: 'Inter', 'Segoe UI', sans-serif;
    font-size: 16px;
    font-weight: 800;
    color: #10B981;
    background: rgba(16, 185, 129, 0.12);
    border: 1px solid rgba(16, 185, 129, 0.28);
    padding: 4px 12px;
    border-radius: 10px;
    white-space: nowrap;
  }}

  .item-price.gemini {{
    color: #C4B5FD;
    background: rgba(139, 92, 246, 0.16);
    border-color: rgba(167, 139, 250, 0.38);
  }}

  .card-footer {{
    margin-top: 2px;
    direction: rtl;
    text-align: center;
    font-size: 15px;
    font-weight: 700;
    color: #94A3B8;
  }}

  .card-footer strong {{
    color: #34D399;
  }}
</style>
</head>
<body>
  <div class="bg-grid"></div>
  <div class="glow-1"></div>
  <div class="glow-2"></div>

  <div class="container">
    <div class="brand-col">
      <div class="brand-header">
        <div class="logo-box">
          <img src="data:image/jpeg;base64,{logo_b64}" alt="DiaStore Logo" />
        </div>
        <div class="brand-meta">
          <div class="brand-name">DiaStore</div>
          <div class="brand-handle">@DiaSTORE1BOT</div>
        </div>
      </div>

      <div class="headline">
        اشتراكات رقمية أصلية<br />
        <span>بأسعار الجملة</span> في الجزائر
      </div>

      <div class="subheadline">
        أكثر من 220 اشتراك رسمي بتسليم أوتوماتيكي فوري 24/7<br />
        مباشرة داخل بوت التيليجرام بدون انتظار.
      </div>

      <div class="features-row">
        <div class="pill accent"><span class="dot"></span> تسليم فوري 24/7</div>
        <div class="pill">BaridiMob</div>
        <div class="pill">الذهبية / CIB</div>
        <div class="pill">USDT</div>
      </div>
    </div>

    <div class="card-col">
      <div class="card-top">
        <div class="card-title">أبرز الاشتراكات المتوفرة</div>
        <div class="live-badge"><span class="dot"></span> متوفر الآن</div>
      </div>

      <div class="items">
        <div class="item-row featured">
          <div class="item-left"><div class="brand-icon">{SVG_GEMINI}</div><div class="item-name">Google Gemini AI Pro</div></div>
          <div class="item-price gemini">Instant ⚡</div>
        </div>
        <div class="item-row">
          <div class="item-left"><div class="brand-icon">{SVG_LINKEDIN}</div><div class="item-name">LinkedIn Career · 3M</div></div>
          <div class="item-price">0.95 USDT</div>
        </div>
        <div class="item-row">
          <div class="item-left"><div class="brand-icon">{SVG_MICROSOFT}</div><div class="item-name">MS Office 365 Plus · 12M</div></div>
          <div class="item-price">1.20 USDT</div>
        </div>
        <div class="item-row">
          <div class="item-left"><div class="brand-icon">{SVG_DUOLINGO}</div><div class="item-name">Duolingo Super · 1M</div></div>
          <div class="item-price">1.49 USDT</div>
        </div>
        <div class="item-row">
          <div class="item-left"><div class="brand-icon">{SVG_SURFSHARK}</div><div class="item-name">Surfshark VPN · 1M</div></div>
          <div class="item-price">1.94 USDT</div>
        </div>
        <div class="item-row">
          <div class="item-left"><div class="brand-icon">{SVG_PROTON}</div><div class="item-name">Proton VPN Plus · 1M</div></div>
          <div class="item-price">2.25 USDT</div>
        </div>
        <div class="item-row">
          <div class="item-left"><div class="brand-icon">{SVG_NOTION}</div><div class="item-name">Notion Plus · 12M</div></div>
          <div class="item-price">2.93 USDT</div>
        </div>
      </div>

      <div class="card-footer">
        و <strong>+220 اشتراك آخر</strong> (ChatGPT · Canva · Spotify · ExpressVPN...)
      </div>
    </div>
  </div>
</body>
</html>
"""


def render() -> Path:
    logo_b64 = base64.b64encode(LOGO_PATH.read_bytes()).decode("ascii")
    html_content = build_html(logo_b64)
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as p:
        browser = None
        for ch in ("chrome", "msedge", None):
            try:
                browser = p.chromium.launch(channel=ch) if ch else p.chromium.launch()
                break
            except Exception:
                continue
        if browser is None:
            raise RuntimeError("No Chromium/Chrome/Edge browser available for Playwright.")
        page = browser.new_page(viewport={"width": 1280, "height": 720}, device_scale_factor=2)
        page.set_content(html_content, wait_until="networkidle")
        page.wait_for_timeout(400)
        page.screenshot(path=str(OUT_PATH), type="jpeg", quality=94)
        browser.close()

    print(f"Rendered DiaStore banner with real logos + Gemini -> {OUT_PATH} ({OUT_PATH.stat().st_size:,} bytes)")
    return OUT_PATH


if __name__ == "__main__":
    render()
