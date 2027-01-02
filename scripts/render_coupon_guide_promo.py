"""
Renders an editorial warm-paper infographic explaining how AliExpress coupon
claiming / reservation works on Day 1 at 09:00 AM (DZ time) for @DzAliexpress0.

Outputs:
  assets/coupon-guide-9am-promo.jpg (2560x1440 at 2x scale)
"""
import base64
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT_DIR / "assets"
LOGO_PATH = ASSETS_DIR / "logo_circular.png"
OUT_PATH = ASSETS_DIR / "coupon-guide-9am-promo.jpg"

SVG_CLOCK = """<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round">
  <circle cx="12" cy="12" r="9"/>
  <path d="M12 7v5l3 2"/>
</svg>"""

SVG_TICKET = """<svg viewBox="0 0 24 24" width="19" height="19" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
  <path d="M3 9a2 2 0 0 0 0 6v3a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-3a2 2 0 0 0 0-6V6a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v3Z"/>
  <path d="M13 5v2m0 4v2m0 4v2"/>
</svg>"""

SVG_BOLT = """<svg viewBox="0 0 24 24" width="16" height="16" fill="currentColor">
  <path d="M13 2L4 14h7l-1 8 10-12h-7l1-8z"/>
</svg>"""

SVG_CHECK = """<svg viewBox="0 0 20 20" width="16" height="16" xmlns="http://www.w3.org/2000/svg">
  <circle cx="10" cy="10" r="10" fill="#0F6A78" fill-opacity="0.14"/>
  <path d="M6 10.4L8.6 13L14.2 7.4" fill="none" stroke="#0F6A78" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>
</svg>"""

SVG_TELEGRAM = """<svg viewBox="0 0 24 24" width="17" height="17" xmlns="http://www.w3.org/2000/svg">
  <path fill="#FFFDF8" d="M21.9 4.3L18.6 19.8C18.35 20.9 17.7 21.17 16.77 20.65L11.75 16.95L9.33 19.28C9.06 19.55 8.83 19.78 8.31 19.78L8.67 14.66L17.99 6.24C18.39 5.88 17.9 5.68 17.37 6.04L5.85 13.29L0.89 11.74C-0.19 11.4 -0.21 10.66 1.12 10.14L20.5 2.67C21.4 2.34 22.19 2.89 21.9 4.3Z"/>
</svg>"""

SVG_ARROW_LEFT = """<svg viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round">
  <path d="M19 12H5M11 6L5 12L11 18"/>
</svg>"""


def build_html(logo_b64: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="ar" dir="ltr">
<head>
<meta charset="UTF-8" />
<style>
  @import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans+Arabic:wght@400;500;600;700&family=Inter:wght@600;700;800;900&family=Readex+Pro:wght@600;700&family=JetBrains+Mono:wght@600;700;800&display=swap');

  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: 1280px; height: 720px; overflow: hidden;
    background: #F6F2E9; color: #1C1814;
    font-family: 'IBM Plex Sans Arabic', 'Inter', sans-serif;
    position: relative;
  }}

  /* Subtle warm editorial paper grid */
  .bg-grid {{
    position: absolute; inset: 0;
    background-image:
      linear-gradient(to right, rgba(28,24,20,0.038) 1px, transparent 1px),
      linear-gradient(to bottom, rgba(28,24,20,0.038) 1px, transparent 1px);
    background-size: 48px 48px;
    pointer-events: none;
  }}

  .frame {{
    position: relative; z-index: 2;
    width: 1280px; height: 720px;
    padding: 34px 44px 28px;
    display: flex; flex-direction: column; justify-content: space-between;
  }}

  /* Header Bar */
  .topbar {{
    display: flex; align-items: center; justify-content: space-between;
    padding-bottom: 18px;
    border-bottom: 1.5px solid rgba(28,24,20,0.14);
  }}
  .brand {{
    display: flex; align-items: center; gap: 12px;
  }}
  .brand img {{
    width: 44px; height: 44px; border-radius: 50%;
    border: 2px solid #1C1814;
    background: #FFFDF8;
  }}
  .brand-name {{
    font-family: 'Inter', sans-serif; font-weight: 900; font-size: 19px; letter-spacing: -0.02em;
    color: #1C1814; line-height: 1.1;
  }}
  .brand-sub {{
    font-family: 'JetBrains Mono', monospace; font-size: 11.5px; font-weight: 600;
    color: #6B6257; margin-top: 2px;
  }}
  .top-pill {{
    display: inline-flex; align-items: center; gap: 8px;
    background: #1C1814; color: #FFFDF8;
    padding: 8px 16px; border-radius: 999px;
    font-size: 13px; font-weight: 700; direction: rtl;
  }}
  .top-pill .dot {{
    width: 8px; height: 8px; border-radius: 50%; background: #D93829;
  }}

  /* Main Two-Column Content */
  .main {{
    display: grid; grid-template-columns: 1.02fr 1.08fr; gap: 38px;
    align-items: center; flex: 1; padding: 14px 0;
  }}

  /* Left visual column: tickets + timeline */
  .visual-col {{
    display: flex; flex-direction: column; gap: 15px;
  }}

  .clock-banner {{
    display: flex; align-items: center; justify-content: space-between;
    background: #1C1814; color: #FFFDF8;
    border-radius: 16px; padding: 16px 22px;
    border: 2px solid #1C1814;
    box-shadow: 6px 6px 0 rgba(217,56,41,0.92);
  }}
  .clock-time {{
    font-family: 'JetBrains Mono', monospace; font-size: 46px; font-weight: 800;
    letter-spacing: -0.03em; line-height: 1; color: #D4F72A;
  }}
  .clock-meta {{
    text-align: right; direction: rtl;
  }}
  .clock-meta .lbl {{
    display: inline-flex; align-items: center; gap: 6px;
    font-size: 12.5px; font-weight: 700; color: #F4EFE6; opacity: 0.85;
  }}
  .clock-meta .big {{
    font-family: 'Readex Pro', 'IBM Plex Sans Arabic', sans-serif;
    font-size: 20px; font-weight: 700; color: #FFFDF8; margin-top: 3px;
  }}

  /* Coupon Ticket Cards */
  .ticket {{
    position: relative;
    display: grid; grid-template-columns: 162px 1fr;
    border-radius: 16px; overflow: hidden;
    border: 2px solid #1C1814;
    background: #FFFDF8;
    box-shadow: 4px 4px 0 rgba(28,24,20,0.09);
  }}
  .ticket-big {{
    border-color: #B42318;
    box-shadow: 4px 4px 0 rgba(180,35,24,0.16);
  }}
  .ticket-small {{
    border-color: #0F6A78;
    box-shadow: 4px 4px 0 rgba(15,106,120,0.14);
  }}
  .ticket-left {{
    display: flex; flex-direction: column; align-items: center; justify-content: center;
    padding: 16px 10px; color: #FFFDF8;
    border-right: 2px dashed rgba(255,253,248,0.55);
  }}
  .ticket-big .ticket-left {{ background: #C83228; }}
  .ticket-small .ticket-left {{ background: #0F6A78; }}
  .ticket-val {{
    font-family: 'JetBrains Mono', monospace; font-size: 24px; font-weight: 800; line-height: 1.05;
    letter-spacing: -0.03em; white-space: nowrap; direction: ltr;
  }}
  .ticket-sub {{
    font-size: 11.5px; font-weight: 700; margin-top: 4px; opacity: 0.92; direction: rtl;
  }}
  .ticket-body {{
    padding: 15px 20px; display: flex; flex-direction: column; justify-content: center;
    direction: rtl; text-align: right;
  }}
  .ticket-row {{
    display: flex; align-items: center; justify-content: space-between; gap: 10px;
  }}
  .ticket-title {{
    font-family: 'Readex Pro', 'IBM Plex Sans Arabic', sans-serif;
    font-size: 19px; font-weight: 700; color: #1C1814;
  }}
  .badge {{
    display: inline-flex; align-items: center; gap: 5px;
    font-size: 12px; font-weight: 700; padding: 4px 10px; border-radius: 999px;
    white-space: nowrap;
  }}
  .badge-red {{ background: #FDECEA; color: #B42318; border: 1px solid #F3C3BE; }}
  .badge-teal {{ background: #E3F3F5; color: #0A4E58; border: 1px solid #B0DAE0; }}
  .ticket-desc {{
    font-size: 13.5px; color: #544B42; margin-top: 6px; font-weight: 500; line-height: 1.45;
  }}

  /* 3-Step Mini Flow */
  .steps {{
    display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px;
    direction: rtl;
  }}
  .step {{
    background: #FFFDF8; border: 1.5px solid rgba(28,24,20,0.18);
    border-radius: 12px; padding: 11px 12px; text-align: right;
  }}
  .step-num {{
    display: inline-block;
    font-family: 'JetBrains Mono', monospace; font-size: 11.5px; font-weight: 800;
    background: #EFE9DD; color: #1C1814;
    padding: 2px 7px; border-radius: 6px; margin-bottom: 5px;
  }}
  .step-num.hot {{ background: #D93829; color: #FFFDF8; }}
  .step-title {{
    font-size: 13px; font-weight: 700; color: #1C1814; line-height: 1.3;
  }}
  .step-desc {{
    font-size: 11.5px; color: #6B6257; margin-top: 2px; line-height: 1.35;
  }}

  /* Right text column (Arabic RTL editorial headline) */
  .text-col {{
    direction: rtl; text-align: right;
    display: flex; flex-direction: column; justify-content: center; gap: 16px;
  }}
  .eyebrow {{
    display: inline-flex; align-items: center; gap: 7px; align-self: flex-start;
    background: #EFE9DD; border: 1.5px solid rgba(28,24,20,0.16);
    color: #544B42; padding: 5px 13px; border-radius: 999px;
    font-size: 12.5px; font-weight: 700;
  }}
  h1 {{
    font-family: 'Readex Pro', 'IBM Plex Sans Arabic', sans-serif;
    font-size: 51px; font-weight: 700; line-height: 1.18; letter-spacing: -0.015em;
    color: #1C1814;
  }}
  .hl {{
    display: inline-block;
    background: #D4F72A; color: #1C1814;
    padding: 0 14px 4px; border-radius: 10px;
    border: 2px solid #1C1814;
    margin-top: 4px;
    transform: rotate(-0.8deg);
  }}
  .lead {{
    font-size: 18px; line-height: 1.6; color: #4A4239; font-weight: 500;
    max-width: 560px;
  }}
  .checks {{
    display: flex; flex-direction: column; gap: 9px; margin-top: 2px;
  }}
  .check-item {{
    display: flex; align-items: center; gap: 9px;
    font-size: 15px; font-weight: 600; color: #241F1A;
  }}
  .cta-row {{
    display: flex; align-items: center; gap: 14px; margin-top: 8px;
  }}
  .cta-btn {{
    display: inline-flex; align-items: center; gap: 10px;
    background: #1C1814; color: #FFFDF8;
    padding: 13px 24px; border-radius: 12px;
    font-size: 15.5px; font-weight: 700;
    border: 2px solid #1C1814;
    box-shadow: 4px 4px 0 #C83228;
  }}
  .cta-note {{
    font-size: 13px; color: #6B6257; font-weight: 600;
  }}

  /* Footer */
  .footer {{
    display: flex; align-items: center; justify-content: space-between;
    padding-top: 14px;
    border-top: 1.5px solid rgba(28,24,20,0.14);
    font-family: 'JetBrains Mono', monospace; font-size: 12px; font-weight: 700; color: #544B42;
  }}
  .footer-right {{
    direction: rtl; font-family: 'IBM Plex Sans Arabic', sans-serif;
    font-size: 12.5px; font-weight: 600; color: #6B6257;
  }}
  .stamp {{
    display: inline-flex; align-items: center; gap: 6px;
    background: #FDECEA; color: #B42318; border: 1px solid #F3C3BE;
    padding: 3px 10px; border-radius: 999px;
    font-family: 'IBM Plex Sans Arabic', sans-serif; font-weight: 700; font-size: 12px;
  }}
</style>
</head>
<body>
  <div class="bg-grid"></div>
  <div class="frame">
    <div class="topbar">
      <div class="brand">
        <img src="data:image/png;base64,{logo_b64}" alt="DealScout DZ" />
        <div>
          <div class="brand-name">DealScout DZ</div>
          <div class="brand-sub">@DzAliexpress0 · @Alilo07BOT</div>
        </div>
      </div>
      <div class="top-pill"><span class="dot"></span>تنبيه مهم للمتابعين الجدد</div>
    </div>

    <div class="main">
      <!-- Visual Side -->
      <div class="visual-col">
        <div class="clock-banner">
          <div class="clock-time">09:00</div>
          <div class="clock-meta">
            <div class="lbl">{SVG_CLOCK}<span>بتوقيت الجزائر · نهار لول</span></div>
            <div class="big">وقت الحجز الحقيقي للكوبونات</div>
          </div>
        </div>

        <div class="ticket ticket-big">
          <div class="ticket-left">
            <div class="ticket-val">$40 / $50</div>
            <div class="ticket-sub">كوبونات كبار</div>
          </div>
          <div class="ticket-body">
            <div class="ticket-row">
              <div class="ticket-title">تخلص في الثواني الأولى</div>
              <span class="badge badge-red">{SVG_BOLT}أول 5 دقايق</span>
            </div>
            <div class="ticket-desc">إذا تعطلت غير شوية يخلصو. مرّة على مرّة يرجعو — جرّب حظك كي ننشر تنبيه جديد.</div>
          </div>
        </div>

        <div class="ticket ticket-small">
          <div class="ticket-left">
            <div class="ticket-val">$2 / $7</div>
            <div class="ticket-sub">كوبونات صغار</div>
          </div>
          <div class="ticket-body">
            <div class="ticket-row">
              <div class="ticket-title">يمشيو عادي مدة أطول</div>
              <span class="badge badge-teal">أسهل للحجز</span>
            </div>
            <div class="ticket-desc">ملاح للمنتجات الصغيرة ومع تخفيض النقاط في <bdi dir="ltr" style="font-family:'JetBrains Mono',monospace;font-weight:700;color:#0A4E58;">@Alilo07BOT</bdi> تربح سعر أحسن.</div>
          </div>
        </div>

        <div class="steps">
          <div class="step">
            <span class="step-num">08:55</span>
            <div class="step-title">وجّد الحساب والكوبونات</div>
            <div class="step-desc">خلي الروابط والسلعة في السلة</div>
          </div>
          <div class="step">
            <span class="step-num hot">09:00</span>
            <div class="step-title">ادخل واحجز فوراً</div>
            <div class="step-desc">كل كوبون وحده قبل ما يخلص</div>
          </div>
          <div class="step">
            <span class="step-num">بعدها</span>
            <div class="step-title">جرّب مرة على مرة</div>
            <div class="step-desc">ننبهوك كي يرجع أي كود</div>
          </div>
        </div>
      </div>

      <!-- Editorial Copy Side -->
      <div class="text-col">
        <div class="eyebrow">{SVG_TICKET}<span>دليل الحجز السريع · AliExpress</span></div>
        <h1>
          علاش ما يمشيوش<br />
          <span class="hl">الكوبونات الكبار؟</span>
        </h1>
        <p class="lead">
          الحجز يبدا <strong>نهار لول تاع التخفيضات على <bdi dir="ltr">9:00</bdi> صباحاً</strong>. تتعطل 5 دقايق، الكوبونات تاع <strong><bdi dir="ltr">$40</bdi> و<bdi dir="ltr">$50</bdi></strong> تروح… بصح اللي يحجز في الثواني الأولى يربحها.
        </p>
        <div class="checks">
          <div class="check-item">{SVG_CHECK}<span>فعل إشعارات القناة باش ما تفوتكش الدقيقة اللولة</span></div>
          <div class="check-item">{SVG_CHECK}<span>جرّب الكوبونات الصغار (<bdi dir="ltr">$2 – $7</bdi>) مع النقاط كبديل مضمون</span></div>
          <div class="check-item">{SVG_CHECK}<span>كل ما يرجعو الكوبونات ولا تهبط أكواد جديدة ننشرولكم هنا</span></div>
        </div>
        <div class="cta-row">
          <div class="cta-btn">{SVG_TELEGRAM}<span>فعّل الإشعارات وتبع القناة</span>{SVG_ARROW_LEFT}</div>
          <div class="cta-note">تغفل… تتغفل!</div>
        </div>
      </div>
    </div>

    <div class="footer">
      <div>@DzAliexpress0 &nbsp;•&nbsp; @Alilo07BOT &nbsp;•&nbsp; dealscoutdz.vercel.app</div>
      <div class="footer-right"><span class="stamp">نصيحة مهمة · احتفظ بالبوست</span></div>
    </div>
  </div>
</body>
</html>"""


def main() -> None:
    logo_b64 = base64.b64encode(LOGO_PATH.read_bytes()).decode("ascii")
    html = build_html(logo_b64)
    with sync_playwright() as p:
        try:
            browser = p.chromium.launch(headless=True, channel="chrome")
        except Exception:
            browser = p.chromium.launch(headless=True, channel="msedge")
        page = browser.new_page(viewport={"width": 1280, "height": 720}, device_scale_factor=2)
        page.set_content(html, wait_until="networkidle")
        page.wait_for_timeout(1200)
        page.screenshot(path=str(OUT_PATH), type="jpeg", quality=93)
        browser.close()
    print(f"Rendered: {OUT_PATH} ({OUT_PATH.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
