"""
Renders a razor-sharp, editorial OKX Card promo banner matching our warm
alabaster-paper & ink design system (#F6F2E9, #FFFDF8, #1C1814) with the
real OKX checkerboard pixel logo, Mastercard mark, and verified card specs.

Output: assets/okx-card-promo.jpg (1280x720, 2x retina rasterized)
"""
import base64
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT_DIR = Path(__file__).resolve().parent.parent
LOGO_PATH = ROOT_DIR / "assets" / "logo_circular.png"
OUT_PATH = ROOT_DIR / "assets" / "okx-card-promo.jpg"

# Real OKX 3x3 iconic pixel grid logo + wordmark (pure crisp geometric SVG)
SVG_OKX_MARK_DARK = """<svg viewBox="0 0 36 36" width="34" height="34" xmlns="http://www.w3.org/2000/svg">
  <rect width="36" height="36" rx="9" fill="#0B0B0C"/>
  <rect x="8" y="8" width="6.2" height="6.2" rx="1" fill="#FFFFFF"/>
  <rect x="21.8" y="8" width="6.2" height="6.2" rx="1" fill="#FFFFFF"/>
  <rect x="14.9" y="14.9" width="6.2" height="6.2" rx="1" fill="#FFFFFF"/>
  <rect x="8" y="21.8" width="6.2" height="6.2" rx="1" fill="#FFFFFF"/>
  <rect x="21.8" y="21.8" width="6.2" height="6.2" rx="1" fill="#FFFFFF"/>
</svg>"""

SVG_OKX_WORDMARK_WHITE = """<svg viewBox="0 0 112 34" width="96" height="29" xmlns="http://www.w3.org/2000/svg">
  <g fill="#FFFFFF">
    <rect x="0" y="3" width="8.5" height="8.5" rx="1.2"/>
    <rect x="17" y="3" width="8.5" height="8.5" rx="1.2"/>
    <rect x="8.5" y="11.5" width="8.5" height="8.5" rx="1.2"/>
    <rect x="0" y="20" width="8.5" height="8.5" rx="1.2"/>
    <rect x="17" y="20" width="8.5" height="8.5" rx="1.2"/>
  </g>
  <text x="36" y="25.5" fill="#FFFFFF" font-family="'Inter', Arial, sans-serif" font-size="25" font-weight="900" letter-spacing="1.5">OKX</text>
</svg>"""

SVG_MASTERCARD = """<svg viewBox="0 0 56 34" width="52" height="32" xmlns="http://www.w3.org/2000/svg">
  <circle cx="20" cy="17" r="14" fill="#EB001B"/>
  <circle cx="36" cy="17" r="14" fill="#F79E1B" fill-opacity="0.92"/>
  <path d="M28 5.4A14 14 0 0 1 34 17a14 14 0 0 1-6 11.6A14 14 0 0 1 22 17a14 14 0 0 1 6-11.6z" fill="#FF5F00"/>
</svg>"""

SVG_CHIP = """<svg viewBox="0 0 44 32" width="42" height="30" xmlns="http://www.w3.org/2000/svg">
  <rect x="1" y="1" width="42" height="30" rx="6" fill="#E6E8EC" stroke="#8C939E" stroke-width="1.5"/>
  <line x1="15" y1="1" x2="15" y2="31" stroke="#8C939E" stroke-width="1.3"/>
  <line x1="29" y1="1" x2="29" y2="31" stroke="#8C939E" stroke-width="1.3"/>
  <line x1="1" y1="11" x2="43" y2="11" stroke="#8C939E" stroke-width="1.3"/>
  <line x1="1" y1="21" x2="43" y2="21" stroke="#8C939E" stroke-width="1.3"/>
  <rect x="15" y="11" width="14" height="10" rx="2" fill="#D5D9E0" stroke="#8C939E" stroke-width="1.3"/>
</svg>"""

SVG_CONTACTLESS = """<svg viewBox="0 0 24 24" width="22" height="22" xmlns="http://www.w3.org/2000/svg" fill="none" stroke="#FFFFFF" stroke-width="2" stroke-linecap="round" opacity="0.8">
  <path d="M8.5 16.5C10.5 14 10.5 10 8.5 7.5"/>
  <path d="M12.5 19C15.5 15 15.5 9 12.5 5"/>
  <path d="M16.5 21C20.5 15.5 20.5 8.5 16.5 3"/>
</svg>"""

SVG_CHECK = """<svg viewBox="0 0 20 20" width="16" height="16" xmlns="http://www.w3.org/2000/svg">
  <circle cx="10" cy="10" r="10" fill="#1C1814" fill-opacity="0.1"/>
  <path d="M6 10.4L8.6 13L14.2 7.4" fill="none" stroke="#1C1814" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>
</svg>"""

SVG_ARROW_LEFT = """<svg viewBox="0 0 24 24" width="18" height="18" xmlns="http://www.w3.org/2000/svg">
  <path d="M19 12H5M11 6L5 12L11 18" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>
</svg>"""

SVG_SPARK = """<svg viewBox="0 0 24 24" width="15" height="15" xmlns="http://www.w3.org/2000/svg">
  <path d="M12 2L14.2 8.8L21 11L14.2 13.2L12 20L9.8 13.2L3 11L9.8 8.8L12 2Z" fill="currentColor"/>
</svg>"""


def build_html(logo_b64: str) -> str:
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
    background: linear-gradient(90deg, #0B0B0C 0%, #0B0B0C 48%, #BFFF00 48%, #BFFF00 72%, #0F6A78 72%, #0F6A78 100%);
  }}
  .frame {{
    position: absolute; inset: 22px;
    border: 1.5px solid #DDD4C6; border-radius: 22px;
  }}
  .layout {{
    position: relative; z-index: 2;
    width: 1280px; height: 720px;
    padding: 52px 64px;
    display: flex; flex-direction: row-reverse;
    align-items: center; justify-content: space-between;
    gap: 54px;
  }}

  /* RIGHT: Editorial Headline & Facts */
  .copy-col {{
    flex: 1.08; direction: rtl; text-align: right;
    display: flex; flex-direction: column; gap: 19px;
  }}
  .eyebrow-row {{ display: flex; align-items: center; gap: 14px; }}
  .dealscout-logo {{
    width: 56px; height: 56px; border-radius: 999px;
    border: 2px solid #1C1814; background: #14110F; overflow: hidden; flex-shrink: 0;
    box-shadow: 0 4px 12px rgba(28, 24, 20, 0.14);
  }}
  .dealscout-logo img {{ width: 100%; height: 100%; object-fit: cover; display: block; }}
  .eyebrow-meta {{ display: flex; flex-direction: column; gap: 3px; }}
  .eyebrow-tag {{
    display: inline-flex; align-items: center; gap: 6px; width: fit-content;
    font-size: 13px; font-weight: 700; padding: 3px 11px; border-radius: 999px;
    color: #0B0B0C; background: #E9FF9E; border: 1px solid #C2DF5B;
  }}
  .eyebrow-sub {{
    font-family: 'Inter', sans-serif; font-size: 13.5px; font-weight: 700;
    color: #6B5F52; direction: ltr; text-align: right;
  }}
  .headline {{
    font-family: 'Readex Pro', 'IBM Plex Sans Arabic', sans-serif;
    font-size: 48px; font-weight: 700; line-height: 1.25;
    letter-spacing: -0.015em; color: #14110F;
  }}
  .okx-pill {{
    display: inline-flex; align-items: center; gap: 10px;
    background: #0B0B0C; color: #FFFFFF;
    padding: 3px 18px 6px; border-radius: 13px;
    box-shadow: 4px 4px 0 #BFFF00;
    font-family: 'Inter', sans-serif; font-size: 40px; font-weight: 900;
    letter-spacing: 0.04em; vertical-align: middle; margin: 0 4px;
    direction: ltr;
  }}
  .subcopy {{
    font-size: 19px; line-height: 1.62; color: #4A4036; font-weight: 500;
    max-width: 570px;
  }}
  .wallets-row {{ display: flex; align-items: center; flex-wrap: wrap; gap: 10px; }}
  .w-pill {{
    background: #FFFDF8; border: 1.5px solid #D9CFC0; border-radius: 11px;
    padding: 7px 13px; font-family: 'Inter', sans-serif; font-size: 13.5px; font-weight: 800; color: #14110F;
    direction: ltr;
  }}
  .w-pill.volt {{
    background: #0B0B0C; color: #BFFF00; border-color: #0B0B0C;
  }}
  .features-row {{ display: flex; flex-wrap: wrap; gap: 16px; }}
  .feat {{
    display: inline-flex; align-items: center; gap: 7px;
    font-size: 15px; font-weight: 600; color: #2E2720;
  }}
  .cta-row {{ display: flex; align-items: center; gap: 13px; margin-top: 4px; }}
  .cta-btn {{
    display: inline-flex; align-items: center; gap: 9px;
    background: #0B0B0C; color: #FFFFFF; padding: 13px 24px; border-radius: 14px;
    font-size: 17.5px; font-weight: 700; box-shadow: 0 4px 0 #82AD00;
  }}
  .code-pill {{
    display: inline-flex; align-items: center; gap: 8px;
    background: #FFFDF8; border: 1.5px dashed #BCAE99;
    padding: 11px 16px; border-radius: 14px;
    font-size: 14px; font-weight: 700; color: #52473B;
  }}
  .code-pill code {{
    font-family: 'JetBrains Mono', monospace; font-size: 15.5px;
    font-weight: 700; color: #0B0B0C; direction: ltr;
  }}

  /* LEFT: Real Matte Black OKX Mastercard Mockup */
  .visual-col {{ width: 432px; flex-shrink: 0; position: relative; }}
  .stamp-badge {{
    position: absolute; top: -16px; right: -12px; z-index: 6;
    background: #BFFF00; color: #0B0B0C; border: 2.5px solid #0B0B0C;
    border-radius: 999px; padding: 6px 15px;
    font-family: 'Readex Pro', 'IBM Plex Sans Arabic', sans-serif;
    font-size: 13px; font-weight: 700; transform: rotate(5deg);
    box-shadow: 0 8px 18px rgba(11, 11, 12, 0.2); direction: rtl;
  }}
  .card-stack {{ position: relative; padding-top: 24px; }}
  .card-shadow {{
    position: absolute; top: 38px; left: 16px; right: -10px; height: 248px;
    border-radius: 22px; background: #DFDFD8; border: 1.5px solid #C5C5BB;
    transform: rotate(3.5deg);
  }}
  .okx-card {{
    position: relative; z-index: 2; width: 100%; height: 252px;
    border-radius: 22px;
    background: linear-gradient(145deg, #17171A 0%, #09090B 65%, #12160F 100%);
    color: #FFFFFF; padding: 24px 26px;
    display: flex; flex-direction: column; justify-content: space-between;
    border: 2px solid #0B0B0C;
    box-shadow: 0 20px 36px rgba(11, 11, 12, 0.26);
    overflow: hidden;
  }}
  .card-grid-bg {{
    position: absolute; right: -18px; top: -18px; width: 165px; height: 165px;
    opacity: 0.08;
    background-image:
      linear-gradient(#BFFF00 1px, transparent 1px),
      linear-gradient(90deg, #BFFF00 1px, transparent 1px);
    background-size: 28px 28px;
  }}
  .card-top {{ display: flex; align-items: center; justify-content: space-between; position: relative; z-index: 2; }}
  .card-mid {{ display: flex; align-items: center; gap: 14px; position: relative; z-index: 2; }}
  .card-num {{ font-family: 'JetBrains Mono', monospace; font-size: 18px; letter-spacing: 0.14em; color: #E4E4E7; }}
  .card-bot {{ display: flex; align-items: flex-end; justify-content: space-between; position: relative; z-index: 2; }}
  .card-meta-lbl {{ font-size: 10px; letter-spacing: 0.1em; text-transform: uppercase; color: #9CA3AF; }}
  .card-meta-val {{ font-family: 'Inter', sans-serif; font-size: 14px; font-weight: 700; color: #FFFFFF; }}
  .stats-strip {{
    margin-top: 26px; display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; direction: rtl;
  }}
  .stat-box {{
    background: #FFFDF8; border: 1.5px solid #D9CFC0; border-radius: 15px;
    padding: 13px 10px; text-align: center;
  }}
  .stat-val {{ font-family: 'Inter', sans-serif; font-size: 20px; font-weight: 900; color: #0B0B0C; direction: ltr; }}
  .stat-val.accent {{ color: #0F6A78; }}
  .stat-lbl {{ font-size: 12px; font-weight: 600; color: #6B5F52; margin-top: 2px; }}
  .region-note {{
    margin-top: 12px; text-align: center;
    font-size: 12px; font-weight: 600; color: #6B5F52; direction: rtl;
  }}
</style>
</head>
<body>
  <div class="paper-dots"></div>
  <div class="top-rule"></div>
  <div class="frame"></div>
  <div class="layout">
    <div class="copy-col">
      <div class="eyebrow-row">
        <div class="dealscout-logo"><img src="data:image/png;base64,{logo_b64}" alt="DealScout" /></div>
        <div class="eyebrow-meta">
          <div class="eyebrow-tag">{SVG_SPARK}<span>بطاقة Mastercard افتراضية</span></div>
          <div class="eyebrow-sub">@DzAliexpress0 • @francedealsdz</div>
        </div>
      </div>

      <h1 class="headline">
        بطاقة <span class="okx-pill">OKX</span><br/>
        كاشباك حتى 10% وبـ 0€
      </h1>

      <p class="subcopy">
        بطاقة <strong>Mastercard</strong> مربوطة مباشرة بمحفظة <strong>OKX Pay</strong> — تصرف بيها في <strong>AliExpress</strong> وأي متجر عالمي بـ 0€ اشتراك شهري وكاشباك على USDG.
      </p>

      <div class="wallets-row">
        <span class="w-pill volt">Apple Pay</span>
        <span class="w-pill volt">Google Pay</span>
        <span class="w-pill">0% OKX FX Fee</span>
        <span class="w-pill">EEA / Europe</span>
      </div>

      <div class="features-row">
        <div class="feat">{SVG_CHECK}<span>0€ إصدار و 0€ شهرياً</span></div>
        <div class="feat">{SVG_CHECK}<span>2% كاشباك (حتى 10% VIP)</span></div>
      </div>

      <div class="cta-row">
        <div class="cta-btn"><span>افتح حساب OKX</span>{SVG_ARROW_LEFT}</div>
        <div class="code-pill"><span>الكود:</span><code>62BH7F6C</code></div>
      </div>
    </div>

    <div class="visual-col">
      <div class="stamp-badge">كاشباك <span dir="ltr">2%–10%</span></div>
      <div class="card-stack">
        <div class="card-shadow"></div>
        <div class="okx-card">
          <div class="card-grid-bg"></div>
          <div class="card-top">
            {SVG_OKX_WORDMARK_WHITE}
            {SVG_CONTACTLESS}
          </div>
          <div class="card-mid">
            {SVG_CHIP}
            <div class="card-num">•••• •••• •••• 7F6C</div>
          </div>
          <div class="card-bot">
            <div>
              <div class="card-meta-lbl">OKX PAY · DEBIT</div>
              <div class="card-meta-val">VIRTUAL MASTERCARD</div>
            </div>
            {SVG_MASTERCARD}
          </div>
        </div>
      </div>
      <div class="stats-strip">
        <div class="stat-box"><div class="stat-val">0€</div><div class="stat-lbl">إصدار وشهري</div></div>
        <div class="stat-box"><div class="stat-val accent">2%</div><div class="stat-lbl">كاشباك أساسي</div></div>
        <div class="stat-box"><div class="stat-val">0.1%</div><div class="stat-lbl">فرق تحويل</div></div>
      </div>
      <div class="region-note">البطاقة متوفرة لحسابات أوروبا (EEA) · التسجيل بكود 62BH7F6C</div>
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
