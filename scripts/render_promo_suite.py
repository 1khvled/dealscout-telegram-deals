"""
Renders a cohesive, pure code + SVG editorial promo banner suite matching
assets/shein-bot-promo.jpg (warm alabaster paper #F6F2E9, deep espresso ink
#1C1814, real DealScout circular logo, crisp inline SVG brand marks — zero
diffusion models, zero glassmorphism slop).

Generates:
  - assets/binance-p2p-promo.jpg
  - assets/bybit-card-promo.jpg
  - assets/redotpay-card-promo.jpg
  - assets/website-promo.jpg
"""
import base64
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT_DIR = Path(__file__).resolve().parent.parent
LOGO_PATH = ROOT_DIR / "assets" / "logo_circular.png"
ASSETS_DIR = ROOT_DIR / "assets"

SVG_CHECK_TEAL = """<svg viewBox="0 0 20 20" width="16" height="16" xmlns="http://www.w3.org/2000/svg">
  <circle cx="10" cy="10" r="10" fill="#0F6A78" fill-opacity="0.14"/>
  <path d="M6 10.4L8.6 13L14.2 7.4" fill="none" stroke="#0F6A78" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>
</svg>"""

SVG_ARROW_LEFT = """<svg viewBox="0 0 24 24" width="18" height="18" xmlns="http://www.w3.org/2000/svg">
  <path d="M19 12H5M11 6L5 12L11 18" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>
</svg>"""

# Official-style clean geometric brand SVGs
SVG_BINANCE_LOGO = """<svg viewBox="0 0 36 36" width="34" height="34" xmlns="http://www.w3.org/2000/svg">
  <rect width="36" height="36" rx="9" fill="#181A20"/>
  <g fill="#F0B90B">
    <path d="M18 7.6L13.1 12.5L15 14.4L18 11.4L21 14.4L22.9 12.5L18 7.6Z"/>
    <path d="M24.9 14.5L23 16.4L24.9 18.3L26.8 16.4L24.9 14.5Z"/>
    <path d="M18 24.6L15 21.6L13.1 23.5L18 28.4L22.9 23.5L21 21.6L18 24.6Z"/>
    <path d="M11.1 14.5L9.2 16.4L11.1 18.3L13 16.4L11.1 14.5Z"/>
    <path d="M18 15.2L15.2 18L18 20.8L20.8 18L18 15.2Z"/>
  </g>
</svg>"""

SVG_BYBIT_LOGO = """<svg viewBox="0 0 36 36" width="34" height="34" xmlns="http://www.w3.org/2000/svg">
  <rect width="36" height="36" rx="9" fill="#17181E"/>
  <text x="18" y="24" text-anchor="middle" fill="#FFFFFF" font-family="Inter, Arial, sans-serif" font-size="13.5" font-weight="900" letter-spacing="-0.4">BYB<tspan fill="#F7A600">I</tspan>T</text>
</svg>"""

SVG_REDOTPAY_LOGO = """<svg viewBox="0 0 36 36" width="34" height="34" xmlns="http://www.w3.org/2000/svg">
  <rect width="36" height="36" rx="9" fill="#D92638"/>
  <circle cx="15" cy="18" r="6.8" fill="none" stroke="#FFFFFF" stroke-width="2.7"/>
  <circle cx="24" cy="18" r="3.4" fill="#FFFFFF"/>
</svg>"""

SVG_VISA = """<svg viewBox="0 0 64 22" width="56" height="19" xmlns="http://www.w3.org/2000/svg">
  <text x="64" y="19" text-anchor="end" fill="#FFFDF8" font-family="Inter, Arial, sans-serif" font-size="22" font-weight="900" font-style="italic" letter-spacing="1.2">VISA</text>
</svg>"""

SVG_CHIP = """<svg viewBox="0 0 44 32" width="42" height="30" xmlns="http://www.w3.org/2000/svg">
  <rect x="1" y="1" width="42" height="30" rx="6" fill="#E6C987" stroke="#A68232" stroke-width="1.5"/>
  <line x1="15" y1="1" x2="15" y2="31" stroke="#A68232" stroke-width="1.3"/>
  <line x1="29" y1="1" x2="29" y2="31" stroke="#A68232" stroke-width="1.3"/>
  <line x1="1" y1="11" x2="43" y2="11" stroke="#A68232" stroke-width="1.3"/>
  <line x1="1" y1="21" x2="43" y2="21" stroke="#A68232" stroke-width="1.3"/>
  <rect x="15" y="11" width="14" height="10" rx="2" fill="#D9B66B" stroke="#A68232" stroke-width="1.3"/>
</svg>"""

SVG_CONTACTLESS = """<svg viewBox="0 0 24 24" width="22" height="22" xmlns="http://www.w3.org/2000/svg" fill="none" stroke="#FFFDF8" stroke-width="2" stroke-linecap="round" opacity="0.82">
  <path d="M8.5 16.5C10.5 14 10.5 10 8.5 7.5"/>
  <path d="M12.5 19C15.5 15 15.5 9 12.5 5"/>
  <path d="M16.5 21C20.5 15.5 20.5 8.5 16.5 3"/>
</svg>"""

SVG_SPARK = """<svg viewBox="0 0 24 24" width="15" height="15" xmlns="http://www.w3.org/2000/svg">
  <path d="M12 2L14.2 8.8L21 11L14.2 13.2L12 20L9.8 13.2L3 11L9.8 8.8L12 2Z" fill="currentColor"/>
</svg>"""

SVG_GLOBE = """<svg viewBox="0 0 24 24" width="18" height="18" xmlns="http://www.w3.org/2000/svg" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round">
  <circle cx="12" cy="12" r="9"/>
  <path d="M3.5 9h17M3.5 15h17M12 3c2.8 3.2 2.8 14.8 0 18M12 3c-2.8 3.2-2.8 14.8 0 18"/>
</svg>"""

SVG_SWAP = """<svg viewBox="0 0 24 24" width="18" height="18" xmlns="http://www.w3.org/2000/svg" fill="none" stroke="#181A20" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round">
  <path d="M17 4l4 4-4 4"/>
  <path d="M3 8h18"/>
  <path d="M7 20l-4-4 4-4"/>
  <path d="M21 16H3"/>
</svg>"""


def base_page(logo_b64: str, rule_colors: str, body_html: str, extra_css: str = "") -> str:
    return f"""<!DOCTYPE html>
<html lang="ar" dir="ltr">
<head>
<meta charset="UTF-8" />
<style>
  @import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans+Arabic:wght@400;500;600;700&family=Inter:wght@500;600;700;800;900&family=Readex+Pro:wght@600;700&family=JetBrains+Mono:wght@500;600;700&display=swap');

  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: 1280px;
    height: 720px;
    overflow: hidden;
    background: #F6F2E9;
    color: #1C1814;
    font-family: 'IBM Plex Sans Arabic', 'Inter', sans-serif;
    position: relative;
  }}
  .paper-dots {{
    position: absolute; inset: 0;
    background-image: radial-gradient(rgba(28, 24, 20, 0.055) 1px, transparent 1px);
    background-size: 24px 24px;
    pointer-events: none;
  }}
  .top-rule {{
    position: absolute; top: 0; left: 0; right: 0; height: 7px;
    background: {rule_colors};
  }}
  .frame {{
    position: absolute; inset: 24px;
    border: 1.5px solid #DDD4C6;
    border-radius: 22px;
    pointer-events: none;
  }}
  .layout {{
    position: relative; z-index: 2;
    width: 1280px; height: 720px;
    padding: 54px 66px 50px;
    display: flex; flex-direction: row-reverse;
    align-items: center; justify-content: space-between;
    gap: 54px;
  }}
  .copy-col {{
    flex: 1.1; direction: rtl; text-align: right;
    display: flex; flex-direction: column; gap: 19px;
  }}
  .eyebrow-row {{ display: flex; align-items: center; gap: 14px; }}
  .dealscout-logo {{
    width: 56px; height: 56px; border-radius: 999px;
    border: 2px solid #1C1814; background: #14110F;
    overflow: hidden; flex-shrink: 0;
    box-shadow: 0 4px 12px rgba(28, 24, 20, 0.14);
  }}
  .dealscout-logo img {{ width: 100%; height: 100%; object-fit: cover; display: block; }}
  .eyebrow-meta {{ display: flex; flex-direction: column; gap: 2px; }}
  .eyebrow-tag {{
    display: inline-flex; align-items: center; gap: 6px; width: fit-content;
    font-size: 13px; font-weight: 700; padding: 3px 11px; border-radius: 999px;
    border: 1px solid transparent;
  }}
  .eyebrow-sub {{
    font-family: 'Inter', sans-serif; font-size: 13.5px; font-weight: 700;
    color: #6B5F52; direction: ltr; text-align: right;
  }}
  .headline {{
    font-family: 'Readex Pro', 'IBM Plex Sans Arabic', sans-serif;
    font-size: 48px; font-weight: 700; line-height: 1.24;
    letter-spacing: -0.015em; color: #14110F;
  }}
  .subcopy {{
    font-size: 19.5px; line-height: 1.62; color: #4A4036; font-weight: 500;
    max-width: 575px;
  }}
  .features-row {{
    display: flex; align-items: center; flex-wrap: wrap; gap: 16px;
  }}
  .feat {{
    display: inline-flex; align-items: center; gap: 7px;
    font-size: 15px; font-weight: 600; color: #2E2720;
  }}
  .cta-row {{ display: flex; align-items: center; gap: 14px; margin-top: 6px; }}
  .cta-btn {{
    display: inline-flex; align-items: center; gap: 10px;
    padding: 13px 24px; border-radius: 14px;
    font-size: 18px; font-weight: 700;
  }}
  .code-pill {{
    display: inline-flex; align-items: center; gap: 8px;
    background: #FFFDF8; border: 1.5px dashed #BCAE99;
    padding: 11px 16px; border-radius: 14px;
    font-size: 14px; font-weight: 700; color: #52473B;
  }}
  .code-pill code {{
    font-family: 'JetBrains Mono', monospace; font-size: 15.5px;
    font-weight: 700; color: #14110F; direction: ltr;
  }}
  .visual-col {{ width: 426px; flex-shrink: 0; position: relative; }}
  .stamp-badge {{
    position: absolute; top: -18px; left: -16px; z-index: 5;
    border: 2.5px solid #FFFDF8; border-radius: 999px;
    padding: 8px 16px; font-family: 'Readex Pro', 'IBM Plex Sans Arabic', sans-serif;
    font-size: 14px; font-weight: 700; transform: rotate(-6deg);
    box-shadow: 0 8px 18px rgba(28, 24, 20, 0.2); direction: rtl;
  }}
  {extra_css}
</style>
</head>
<body>
  <div class="paper-dots"></div>
  <div class="top-rule"></div>
  <div class="frame"></div>
  {body_html}
</body>
</html>"""


def build_binance(logo_b64: str) -> str:
    extra = """
    .ticket {
      background: #FFFDF8; border: 2px solid #181A20; border-radius: 26px;
      overflow: hidden; box-shadow: 10px 10px 0 #E3DACB;
    }
    .ticket-head {
      background: #181A20; color: #FFFDF8; padding: 18px 22px;
      display: flex; align-items: center; justify-content: space-between;
    }
    .t-brand { display: flex; align-items: center; gap: 12px; }
    .t-title { font-family: 'Inter', sans-serif; font-size: 18px; font-weight: 800; color: #F0B90B; letter-spacing: 0.02em; }
    .t-sub { font-size: 12px; color: #C9C3B9; font-weight: 500; }
    .t-tag {
      font-family: 'JetBrains Mono', monospace; font-size: 11.5px; font-weight: 700;
      background: #F0B90B; color: #181A20; padding: 4px 10px; border-radius: 999px;
    }
    .ticket-body {
      padding: 22px 20px; display: flex; flex-direction: column; gap: 13px; direction: rtl;
      background: #FAF6EE;
    }
    .step-row {
      display: flex; align-items: center; gap: 13px;
      background: #FFFDF8; border: 1.5px solid #DDD3C2; border-radius: 15px;
      padding: 13px 15px;
    }
    .step-num {
      width: 34px; height: 34px; border-radius: 10px; flex-shrink: 0;
      background: #181A20; color: #F0B90B;
      font-family: 'JetBrains Mono', monospace; font-size: 16px; font-weight: 700;
      display: flex; align-items: center; justify-content: center;
    }
    .step-copy { display: flex; flex-direction: column; gap: 1px; }
    .step-t { font-size: 15.5px; font-weight: 700; color: #14110F; }
    .step-d { font-size: 12.5px; font-weight: 500; color: #6B5F52; }
    .flow-bar {
      margin-top: 2px; background: #FFF5D6; border: 1.5px solid #E9CA68;
      border-radius: 14px; padding: 11px 14px;
      display: flex; align-items: center; justify-content: space-between; direction: ltr;
    }
    .flow-chip {
      font-family: 'Inter', sans-serif; font-size: 13px; font-weight: 800; color: #181A20;
      background: #FFFDF8; border: 1px solid #E2C66E; padding: 5px 11px; border-radius: 9px;
    }
    .ticket-foot {
      border-top: 1px dashed #D3C8B5; background: #FFFDF8; padding: 12px 20px;
      display: flex; align-items: center; justify-content: space-between; direction: ltr;
      font-family: 'JetBrains Mono', monospace; font-size: 12px; font-weight: 600; color: #6B5F52;
    }
    """
    body = f"""
    <div class="layout">
      <div class="copy-col">
        <div class="eyebrow-row">
          <div class="dealscout-logo"><img src="data:image/png;base64,{logo_b64}" alt="DealScout" /></div>
          <div class="eyebrow-meta">
            <div class="eyebrow-tag" style="color:#8A5A00;background:#FFF2CC;border-color:#EAD083;">{SVG_SPARK}<span>دليل الشحن للجزائر</span></div>
            <div class="eyebrow-sub">@DzAliexpress0 • Square Rate</div>
          </div>
        </div>
        <h1 class="headline">
          اشحن بطاقتك بـ <span style="display:inline-flex;align-items:center;background:#181A20;color:#F0B90B;padding:2px 16px 5px;border-radius:12px;box-shadow:4px 4px 0 #F0B90B;">Binance</span><br/>
          وبلا وسطاء!
        </h1>
        <p class="subcopy">
          بدل ما تشري الأورو غالي عند الوسطاء، اشري <strong>USDT</strong> مباشرة بـ <strong>BaridiMob</strong> بسعر السكوار، وابعتو لبطاقتك في دقيقتين.
        </p>
        <div class="features-row">
          <div class="feat">{SVG_CHECK_TEAL}<span>دفع بـ BaridiMob و CCP</span></div>
          <div class="feat">{SVG_CHECK_TEAL}<span>سعر السكوار الحقيقي</span></div>
          <div class="feat">{SVG_CHECK_TEAL}<span>دعم 0€ SEPA لأوروبا</span></div>
        </div>
        <div class="cta-row">
          <div class="cta-btn" style="background:#181A20;color:#F0B90B;box-shadow:0 4px 0 #B38600;">
            <span>افتح حساب Binance</span>{SVG_ARROW_LEFT}
          </div>
          <div class="code-pill"><span>الكود:</span><code>GRO_28502_3WGQR</code></div>
        </div>
      </div>

      <div class="visual-col">
        <div class="stamp-badge" style="background:#F0B90B;color:#181A20;">P2P • <span dir="ltr">BaridiMob</span></div>
        <div class="ticket">
          <div class="ticket-head">
            <div class="t-brand">
              {SVG_BINANCE_LOGO}
              <div>
                <div class="t-title">BINANCE P2P</div>
                <div class="t-sub">شرح في 3 خطوات بسيطة</div>
              </div>
            </div>
            <div class="t-tag">DZ / EU</div>
          </div>
          <div class="ticket-body">
            <div class="step-row">
              <div class="step-num">1</div>
              <div class="step-copy">
                <div class="step-t">افتح حساب Binance وفعّل KYC</div>
                <div class="step-d">باستعمال كود الدعوة في الأسفل</div>
              </div>
            </div>
            <div class="step-row">
              <div class="step-num">2</div>
              <div class="step-copy">
                <div class="step-t">اشري USDT مباشرة بـ BaridiMob</div>
                <div class="step-d">من قسم P2P مع بائعين موثّقين</div>
              </div>
            </div>
            <div class="step-row">
              <div class="step-num">3</div>
              <div class="step-copy">
                <div class="step-t">اشحن بطاقتك واشري من AliExpress</div>
                <div class="step-d">Bybit أو RedotPay — في ثوانٍ</div>
              </div>
            </div>
            <div class="flow-bar">
              <span class="flow-chip">BaridiMob</span>
              {SVG_SWAP}
              <span class="flow-chip" style="background:#181A20;color:#F0B90B;border-color:#181A20;">USDT</span>
              {SVG_SWAP}
              <span class="flow-chip">Bybit / Visa</span>
            </div>
          </div>
          <div class="ticket-foot">
            <span>squarealgerie.com</span>
            <span>@DzAliexpress0</span>
          </div>
        </div>
      </div>
    </div>
    """
    return base_page(logo_b64, "linear-gradient(90deg, #181A20 0%, #181A20 40%, #F0B90B 40%, #F0B90B 78%, #0F6A78 78%, #0F6A78 100%)", body, extra)


def build_bybit(logo_b64: str) -> str:
    extra = """
    .card-stack { position: relative; padding-top: 24px; }
    .card-shadow {
      position: absolute; top: 38px; left: 16px; right: -10px; height: 244px;
      border-radius: 22px; background: #E3DACB; border: 1.5px solid #D1C6B4;
      transform: rotate(3.5deg);
    }
    .bank-card {
      position: relative; z-index: 2; width: 100%; height: 248px;
      border-radius: 22px; background: #17181E; color: #FFFDF8;
      padding: 24px 26px; display: flex; flex-direction: column; justify-content: space-between;
      border: 2px solid #17181E; box-shadow: 0 18px 34px rgba(23, 24, 30, 0.22);
      overflow: hidden;
    }
    .card-accent {
      position: absolute; right: -44px; top: -44px; width: 170px; height: 170px;
      border-radius: 999px; border: 26px solid rgba(247, 166, 0, 0.22);
    }
    .card-top { display: flex; align-items: center; justify-content: space-between; position: relative; z-index: 2; }
    .bybit-word { font-family: 'Inter', sans-serif; font-size: 24px; font-weight: 900; letter-spacing: 0.04em; }
    .bybit-word span { color: #F7A600; }
    .card-mid { display: flex; align-items: center; gap: 14px; position: relative; z-index: 2; }
    .card-num { font-family: 'JetBrains Mono', monospace; font-size: 18px; letter-spacing: 0.14em; color: #E4DED2; }
    .card-bot { display: flex; align-items: flex-end; justify-content: space-between; position: relative; z-index: 2; }
    .card-meta-lbl { font-size: 10px; letter-spacing: 0.1em; text-transform: uppercase; color: #9E988E; }
    .card-meta-val { font-family: 'Inter', sans-serif; font-size: 14px; font-weight: 700; color: #FFFDF8; }
    .stats-strip {
      margin-top: 26px; display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; direction: rtl;
    }
    .stat-box {
      background: #FFFDF8; border: 1.5px solid #D9CFC0; border-radius: 15px;
      padding: 13px 10px; text-align: center;
    }
    .stat-val { font-family: 'Inter', sans-serif; font-size: 20px; font-weight: 900; color: #17181E; }
    .stat-val.amber { color: #B87900; }
    .stat-lbl { font-size: 12px; font-weight: 600; color: #6B5F52; margin-top: 2px; }
    """
    body = f"""
    <div class="layout">
      <div class="copy-col">
        <div class="eyebrow-row">
          <div class="dealscout-logo"><img src="data:image/png;base64,{logo_b64}" alt="DealScout" /></div>
          <div class="eyebrow-meta">
            <div class="eyebrow-tag" style="color:#8F5F00;background:#FFF2D6;border-color:#EBC980;">{SVG_SPARK}<span>بطاقة افتراضية مجانية</span></div>
            <div class="eyebrow-sub">@DzAliexpress0 • @francedealsdz</div>
          </div>
        </div>
        <h1 class="headline">
          بطاقة <span dir="ltr" style="display:inline-flex;align-items:center;background:#17181E;color:#FFFDF8;padding:2px 16px 5px;border-radius:12px;box-shadow:4px 4px 0 #F7A600;">BYB<span style="color:#F7A600;">I</span>T</span><br/>
          مجانية 100% للـ AliExpress
        </h1>
        <p class="subcopy">
          تفتحها في دقائق بـ <strong>0 دج مصاريف</strong> وبدون اشتراك شهري. تمشي في <strong>AliExpress</strong> و<strong>PayPal</strong> وتشحنها وحدك بـ BaridiMob عبر P2P.
        </p>
        <div class="features-row">
          <div class="feat">{SVG_CHECK_TEAL}<span>0 دج إصدار واشتراك</span></div>
          <div class="feat">{SVG_CHECK_TEAL}<span>شحن فوري بالـ USDT</span></div>
          <div class="feat">{SVG_CHECK_TEAL}<span>كاشباك حتى 10%</span></div>
        </div>
        <div class="cta-row">
          <div class="cta-btn" style="background:#F7A600;color:#17181E;box-shadow:0 4px 0 #B87900;">
            <span>افتح البطاقة مجاناً</span>{SVG_ARROW_LEFT}
          </div>
          <div class="code-pill"><span>الكود:</span><code>L9LLRP5</code></div>
        </div>
      </div>

      <div class="visual-col">
        <div class="stamp-badge" style="background:#17181E;color:#F7A600;">مجانية • <span dir="ltr">0 FEES</span></div>
        <div class="card-stack">
          <div class="card-shadow"></div>
          <div class="bank-card">
            <div class="card-accent"></div>
            <div class="card-top">
              <div class="bybit-word">BYB<span>I</span>T</div>
              {SVG_CONTACTLESS}
            </div>
            <div class="card-mid">
              {SVG_CHIP}
              <div class="card-num">•••• •••• •••• 2026</div>
            </div>
            <div class="card-bot">
              <div>
                <div class="card-meta-lbl">VIRTUAL CARD</div>
                <div class="card-meta-val">ALIEXPRESS READY</div>
              </div>
              <div style="font-family:Inter,sans-serif;font-weight:900;font-size:15px;letter-spacing:0.06em;color:#F7A600;">MASTERCARD</div>
            </div>
          </div>
        </div>
        <div class="stats-strip">
          <div class="stat-box"><div class="stat-val amber">0 دج</div><div class="stat-lbl">فتح البطاقة</div></div>
          <div class="stat-box"><div class="stat-val">0€</div><div class="stat-lbl">اشتراك شهري</div></div>
          <div class="stat-box"><div class="stat-val amber">10%</div><div class="stat-lbl">كاشباك</div></div>
        </div>
      </div>
    </div>
    """
    return base_page(logo_b64, "linear-gradient(90deg, #17181E 0%, #17181E 45%, #F7A600 45%, #F7A600 80%, #0F6A78 80%, #0F6A78 100%)", body, extra)


def build_redotpay(logo_b64: str) -> str:
    extra = """
    .card-stack { position: relative; padding-top: 24px; }
    .card-shadow {
      position: absolute; top: 38px; left: 16px; right: -10px; height: 244px;
      border-radius: 22px; background: #EAD2D0; border: 1.5px solid #D9B4B1;
      transform: rotate(3.5deg);
    }
    .visa-card {
      position: relative; z-index: 2; width: 100%; height: 248px;
      border-radius: 22px; background: linear-gradient(135deg, #B91C2C 0%, #D92638 62%, #E84752 100%);
      color: #FFFDF8; padding: 24px 26px;
      display: flex; flex-direction: column; justify-content: space-between;
      border: 2px solid #8F1522; box-shadow: 0 18px 34px rgba(185, 28, 44, 0.28);
      overflow: hidden;
    }
    .card-ring {
      position: absolute; left: -36px; bottom: -56px; width: 190px; height: 190px;
      border-radius: 999px; border: 28px solid rgba(255, 253, 248, 0.11);
    }
    .card-top { display: flex; align-items: center; justify-content: space-between; position: relative; z-index: 2; }
    .rp-brand { display: flex; align-items: center; gap: 9px; font-family: 'Inter', sans-serif; font-size: 20px; font-weight: 800; }
    .card-mid { display: flex; align-items: center; gap: 14px; position: relative; z-index: 2; }
    .card-num { font-family: 'JetBrains Mono', monospace; font-size: 18px; letter-spacing: 0.14em; color: #FFF5F5; }
    .card-bot { display: flex; align-items: flex-end; justify-content: space-between; position: relative; z-index: 2; }
    .card-meta-lbl { font-size: 10px; letter-spacing: 0.1em; text-transform: uppercase; color: rgba(255,253,248,0.72); }
    .card-meta-val { font-family: 'Inter', sans-serif; font-size: 14px; font-weight: 700; }
    .bonus-bar {
      margin-top: 24px; background: #FFFDF8; border: 2px solid #D92638; border-radius: 16px;
      padding: 14px 18px; display: flex; align-items: center; justify-content: space-between;
      direction: rtl; box-shadow: 6px 6px 0 #F1D3D5;
    }
    .bonus-amt {
      font-family: 'Inter', sans-serif; font-size: 28px; font-weight: 900; color: #D92638;
      direction: ltr;
    }
    .bonus-text { font-size: 14px; font-weight: 700; color: #1C1814; }
    .bonus-sub { font-size: 12px; font-weight: 500; color: #6B5F52; }
    """
    body = f"""
    <div class="layout">
      <div class="copy-col">
        <div class="eyebrow-row">
          <div class="dealscout-logo"><img src="data:image/png;base64,{logo_b64}" alt="DealScout" /></div>
          <div class="eyebrow-meta">
            <div class="eyebrow-tag" style="color:#A61B29;background:#FCE8EA;border-color:#EEB8BE;">{SVG_SPARK}<span>هدية ترحيبية 5$</span></div>
            <div class="eyebrow-sub">@DzAliexpress0 • @francedealsdz</div>
          </div>
        </div>
        <h1 class="headline">
          بطاقة <span style="display:inline-flex;align-items:center;background:#D92638;color:#FFFDF8;padding:2px 16px 5px;border-radius:12px;box-shadow:4px 4px 0 #1C1814;">RedotPay</span><br/>
          فيزا + بونص 5$ فوري
        </h1>
        <p class="subcopy">
          بطاقة فيزا افتراضية تمشي في <strong>AliExpress</strong> و<strong>Amazon</strong> و<strong>PayPal</strong> والاشتراكات — كي تسجّل بالكود يدخلوك <strong>5$</strong> مباشرة في الحساب.
        </p>
        <div class="features-row">
          <div class="feat">{SVG_CHECK_TEAL}<span>مقبولة عالمياً (Visa)</span></div>
          <div class="feat">{SVG_CHECK_TEAL}<span>تفعيل PayPal والاشتراكات</span></div>
          <div class="feat">{SVG_CHECK_TEAL}<span>شحن مرن بالـ USDT</span></div>
        </div>
        <div class="cta-row">
          <div class="cta-btn" style="background:#D92638;color:#FFFDF8;box-shadow:0 4px 0 #8F1522;">
            <span>سجّل واربح 5$</span>{SVG_ARROW_LEFT}
          </div>
          <div class="code-pill"><span>الكود:</span><code>djbt3</code></div>
        </div>
      </div>

      <div class="visual-col">
        <div class="stamp-badge" style="background:#1C1814;color:#FFFDF8;">بونص <span dir="ltr">+$5</span></div>
        <div class="card-stack">
          <div class="card-shadow"></div>
          <div class="visa-card">
            <div class="card-ring"></div>
            <div class="card-top">
              <div class="rp-brand">{SVG_REDOTPAY_LOGO}<span>RedotPay</span></div>
              {SVG_CONTACTLESS}
            </div>
            <div class="card-mid">
              {SVG_CHIP}
              <div class="card-num">4912 •••• •••• 8840</div>
            </div>
            <div class="card-bot">
              <div>
                <div class="card-meta-lbl">GLOBAL PAYMENT</div>
                <div class="card-meta-val">WELCOME BONUS +$5</div>
              </div>
              {SVG_VISA}
            </div>
          </div>
        </div>
        <div class="bonus-bar">
          <div>
            <div class="bonus-text">رصيد ترحيبي عند التسجيل</div>
            <div class="bonus-sub">استعمل كود الدعوة <code style="font-family:JetBrains Mono,monospace;font-weight:700;color:#14110F;">djbt3</code></div>
          </div>
          <div class="bonus-amt">+$5</div>
        </div>
      </div>
    </div>
    """
    return base_page(logo_b64, "linear-gradient(90deg, #D92638 0%, #D92638 45%, #1C1814 45%, #1C1814 78%, #0F6A78 78%, #0F6A78 100%)", body, extra)


def build_website(logo_b64: str) -> str:
    extra = """
    .browser {
      background: #FFFDF8; border: 2px solid #1C1814; border-radius: 22px;
      overflow: hidden; box-shadow: 10px 10px 0 #E3DACB;
    }
    .b-chrome {
      background: #1C1814; padding: 12px 16px; display: flex; align-items: center; gap: 10px; direction: ltr;
    }
    .b-dots { display: flex; gap: 6px; }
    .b-dots span { width: 10px; height: 10px; border-radius: 999px; background: #5B5247; }
    .b-dots span:first-child { background: #C43C24; }
    .b-dots span:nth-child(2) { background: #E0A83E; }
    .b-dots span:nth-child(3) { background: #349FB0; }
    .b-url {
      flex: 1; background: #2B2520; color: #EFE7DB; border-radius: 8px;
      padding: 5px 11px; font-family: 'JetBrains Mono', monospace; font-size: 11.5px;
    }
    .b-page { background: #F6F2E9; padding: 16px; display: flex; flex-direction: column; gap: 11px; direction: rtl; }
    .b-nav { display: flex; align-items: center; justify-content: space-between; border-bottom: 1px solid #E2DACE; padding-bottom: 9px; }
    .b-brand { font-family: 'Readex Pro', sans-serif; font-size: 14px; font-weight: 700; color: #1C1814; }
    .b-rate {
      font-family: 'JetBrains Mono', monospace; font-size: 11px; font-weight: 700;
      background: #FFFDF8; border: 1px solid #DDD3C3; color: #0F6A78;
      padding: 3px 8px; border-radius: 999px; direction: ltr;
    }
    .b-tabs { display: flex; gap: 6px; }
    .b-tab { font-size: 11px; font-weight: 700; padding: 4px 10px; border-radius: 999px; background: #EBE4D6; color: #4A4036; }
    .b-tab.active { background: #C43C24; color: #FFFDF8; }
    .b-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
    .mini-card {
      background: #FFFDF8; border: 1px solid #E2DACE; border-radius: 13px; padding: 10px;
      display: flex; flex-direction: column; gap: 6px;
    }
    .mini-img {
      height: 76px; border-radius: 9px; background: #EFE9DC;
      display: flex; align-items: center; justify-content: center;
      font-family: 'Inter', sans-serif; font-size: 12px; font-weight: 800; color: #6B5F52;
    }
    .mini-title { font-size: 11.5px; font-weight: 700; color: #1C1814; line-height: 1.3; }
    .mini-price { display: flex; align-items: center; justify-content: space-between; }
    .mini-usd { font-family: 'JetBrains Mono', monospace; font-size: 13px; font-weight: 700; color: #C43C24; direction: ltr; }
    .mini-dzd { font-size: 10.5px; font-weight: 600; color: #6B5F52; }
    .mini-coupon {
      background: #FBF1D9; border: 1px dashed #DFC278; border-radius: 10px;
      padding: 8px 11px; display: flex; align-items: center; justify-content: space-between;
      font-size: 11.5px; font-weight: 700; color: #7C5200;
    }
    .mini-coupon code { font-family: 'JetBrains Mono', monospace; color: #1C1814; direction: ltr; }
    """
    body = f"""
    <div class="layout">
      <div class="copy-col">
        <div class="eyebrow-row">
          <div class="dealscout-logo"><img src="data:image/png;base64,{logo_b64}" alt="DealScout" /></div>
          <div class="eyebrow-meta">
            <div class="eyebrow-tag" style="color:#0F6A78;background:#E2F2F4;border-color:#B2DAE0;">{SVG_SPARK}<span>موقع الصفقات المباشر</span></div>
            <div class="eyebrow-sub">dealscoutgreen.vercel.app</div>
          </div>
        </div>
        <h1 class="headline">
          كل صفقات اليوم<br/>
          بالدينار <span style="display:inline-flex;align-items:center;background:#C43C24;color:#FFFDF8;padding:2px 16px 5px;border-radius:12px;box-shadow:4px 4px 0 #1C1814;">وفي بلاصة وحدة</span>
        </h1>
        <p class="subcopy">
          تصفّح عروض <strong>AliExpress</strong> مرتبة بالأقسام، شوف السعر المباشر بالدينار حسب السكوار، وانسخ الكوبونات الشغّالة بضغطة وحدة.
        </p>
        <div class="features-row">
          <div class="feat">{SVG_CHECK_TEAL}<span>السعر بالـ $ و € و DZD</span></div>
          <div class="feat">{SVG_CHECK_TEAL}<span>نسخ الكوبون بضغطة</span></div>
          <div class="feat">{SVG_CHECK_TEAL}<span>محدّث تلقائياً</span></div>
        </div>
        <div class="cta-row">
          <div class="cta-btn" style="background:#0F6A78;color:#FFFDF8;box-shadow:0 4px 0 #0A4A54;">
            {SVG_GLOBE}<span>تصفّح الموقع الآن</span>{SVG_ARROW_LEFT}
          </div>
          <div class="code-pill"><code>dealscoutgreen.vercel.app</code></div>
        </div>
      </div>

      <div class="visual-col">
        <div class="stamp-badge" style="background:#C43C24;color:#FFFDF8;">سعر السكوار</div>
        <div class="browser">
          <div class="b-chrome">
            <div class="b-dots"><span></span><span></span><span></span></div>
            <div class="b-url">dealscoutgreen.vercel.app</div>
          </div>
          <div class="b-page">
            <div class="b-nav">
              <div class="b-brand">DealScout DZ</div>
              <div class="b-rate">USDT / DZD Live</div>
            </div>
            <div class="b-tabs">
              <span class="b-tab active">الكل</span>
              <span class="b-tab">قيمنق</span>
              <span class="b-tab">هواتف</span>
              <span class="b-tab">سماعات</span>
            </div>
            <div class="b-grid">
              <div class="mini-card">
                <div class="mini-img">
                  <svg viewBox="0 0 80 48" width="68" height="40"><rect x="10" y="14" width="60" height="20" rx="5" fill="#1C1814"/><rect x="18" y="21" width="16" height="6" rx="2" fill="#C43C24"/><circle cx="55" cy="24" r="4" fill="#E0A83E"/></svg>
                </div>
                <div class="mini-title">NVMe SSD 1TB</div>
                <div class="mini-price"><span class="mini-usd">$45.50</span><span class="mini-dzd">بالدينار ✓</span></div>
              </div>
              <div class="mini-card">
                <div class="mini-img">
                  <svg viewBox="0 0 80 48" width="68" height="40"><path d="M22 30v-6a18 18 0 0136 0v6" fill="none" stroke="#1C1814" stroke-width="5" stroke-linecap="round"/><rect x="17" y="26" width="11" height="16" rx="5" fill="#0F6A78"/><rect x="52" y="26" width="11" height="16" rx="5" fill="#0F6A78"/></svg>
                </div>
                <div class="mini-title">سماعات ANC لاسلكية</div>
                <div class="mini-price"><span class="mini-usd">$12.50</span><span class="mini-dzd">عملات 🪙</span></div>
              </div>
            </div>
            <div class="mini-coupon">
              <span>كوبون جاهز للنسخ</span>
              <code>BDQT06 • $6/$59</code>
            </div>
          </div>
        </div>
      </div>
    </div>
    """
    return base_page(logo_b64, "linear-gradient(90deg, #C43C24 0%, #C43C24 38%, #1C1814 38%, #1C1814 70%, #0F6A78 70%, #0F6A78 100%)", body, extra)


def main():
    logo_b64 = base64.b64encode(LOGO_PATH.read_bytes()).decode("ascii")
    jobs = [
        ("binance-p2p-promo.jpg", build_binance(logo_b64)),
        ("bybit-card-promo.jpg", build_bybit(logo_b64)),
        ("redotpay-card-promo.jpg", build_redotpay(logo_b64)),
        ("website-promo.jpg", build_website(logo_b64)),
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
