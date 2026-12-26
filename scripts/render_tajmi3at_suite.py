"""
Renders the editorial Tajmi3at banner suite with REAL AliExpress product photos
from deals.db inside crisp ivory cards on warm alabaster paper (#F6F2E9), plus
updates assets/website-promo.jpg with a REAL screenshot of the redesigned site.

Generates:
  - assets/tajmi3at_phones_banner.jpg
  - assets/tajmi3at_ssd_banner.jpg
  - assets/tajmi3at_gaming_banner.jpg
  - assets/tajmi3at_audio_banner.jpg
  - assets/website-promo.jpg (when site_shot path is provided)
"""
import base64
import mimetypes
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT_DIR / "assets"
LOGO_PATH = ASSETS_DIR / "logo_circular.png"
PHOTOS_DIR = Path(
    sys.argv[1]
    if len(sys.argv) > 1
    else r"C:\Users\Abdelli\.gemini\antigravity\brain\f6be4abf-7784-49bd-9a83-b4c38fdecd1c\scratch\taj_photos"
)
SITE_SHOT_PATH = Path(
    sys.argv[2]
    if len(sys.argv) > 2
    else r"C:\Users\Abdelli\.gemini\antigravity\brain\f6be4abf-7784-49bd-9a83-b4c38fdecd1c\scratch\editorial_site_shot.png"
)

SVG_SPARK = """<svg viewBox="0 0 24 24" width="15" height="15" xmlns="http://www.w3.org/2000/svg">
  <path d="M12 2L14.2 8.8L21 11L14.2 13.2L12 20L9.8 13.2L3 11L9.8 8.8L12 2Z" fill="currentColor"/>
</svg>"""

SVG_CHECK = """<svg viewBox="0 0 20 20" width="16" height="16" xmlns="http://www.w3.org/2000/svg">
  <circle cx="10" cy="10" r="10" fill="#0F6A78" fill-opacity="0.14"/>
  <path d="M6 10.4L8.6 13L14.2 7.4" fill="none" stroke="#0F6A78" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>
</svg>"""

SVG_ARROW_LEFT = """<svg viewBox="0 0 24 24" width="18" height="18" xmlns="http://www.w3.org/2000/svg">
  <path d="M19 12H5M11 6L5 12L11 18" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>
</svg>"""

SVG_GLOBE = """<svg viewBox="0 0 24 24" width="18" height="18" xmlns="http://www.w3.org/2000/svg" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round">
  <circle cx="12" cy="12" r="9"/>
  <path d="M3.5 9h17M3.5 15h17M12 3c2.8 3.2 2.8 14.8 0 18M12 3c-2.8 3.2-2.8 14.8 0 18"/>
</svg>"""


def to_data_uri(path: Path) -> str:
    mime = mimetypes.guess_type(path.name)[0] or "image/jpeg"
    b64 = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{b64}"


def build_tajmi3at_html(
    logo_uri: str,
    accent: str,
    accent_bg: str,
    accent_border: str,
    accent_dark: str,
    tag_text: str,
    headline_line1: str,
    headline_pill: str,
    subcopy: str,
    stamp_text: str,
    chips: list[str],
    items: list[tuple[str, str, str]],  # (filename, label, sub)
) -> str:
    cards_html = []
    for fname, label, sub in items:
        img_uri = to_data_uri(PHOTOS_DIR / fname)
        cards_html.append(f"""
        <div class="prod-card">
          <div class="prod-img-wrap">
            <img src="{img_uri}" alt="{label}" />
          </div>
          <div class="prod-meta">
            <span class="prod-name">{label}</span>
            <span class="prod-tag">{sub}</span>
          </div>
        </div>""")
    cards_joined = "\n".join(cards_html)
    chips_joined = "\n".join(
        f'<div class="feat">{SVG_CHECK}<span>{c}</span></div>' for c in chips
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
    background: linear-gradient(90deg, {accent} 0%, {accent} 42%, #1C1814 42%, #1C1814 74%, #0F6A78 74%, #0F6A78 100%);
  }}
  .frame {{
    position: absolute; inset: 22px;
    border: 1.5px solid #DDD4C6; border-radius: 22px;
  }}
  .layout {{
    position: relative; z-index: 2;
    width: 1280px; height: 720px;
    padding: 48px 56px;
    display: flex; flex-direction: row-reverse;
    align-items: center; justify-content: space-between;
    gap: 44px;
  }}
  .copy-col {{
    flex: 0.94; direction: rtl; text-align: right;
    display: flex; flex-direction: column; gap: 19px;
  }}
  .eyebrow-row {{ display: flex; align-items: center; gap: 14px; }}
  .dealscout-logo {{
    width: 56px; height: 56px; border-radius: 999px;
    border: 2px solid #1C1814; background: #14110F; overflow: hidden; flex-shrink: 0;
    box-shadow: 0 4px 12px rgba(28, 24, 20, 0.14);
  }}
  .dealscout-logo img {{ width: 100%; height: 100%; object-fit: cover; display: block; }}
  .eyebrow-meta {{ display: flex; flex-direction: column; gap: 2px; }}
  .eyebrow-tag {{
    display: inline-flex; align-items: center; gap: 6px; width: fit-content;
    font-size: 13px; font-weight: 700; padding: 3px 11px; border-radius: 999px;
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
    box-shadow: 4px 4px 0 #1C1814; margin-top: 6px;
  }}
  .subcopy {{
    font-size: 19px; line-height: 1.62; color: #4A4036; font-weight: 500;
  }}
  .features-col {{
    display: flex; flex-direction: column; gap: 9px;
  }}
  .feat {{
    display: inline-flex; align-items: center; gap: 8px;
    font-size: 15.5px; font-weight: 600; color: #2E2720;
  }}
  .cta-row {{ display: flex; align-items: center; gap: 12px; margin-top: 4px; }}
  .cta-btn {{
    display: inline-flex; align-items: center; gap: 9px;
    background: #1C1814; color: #FFFDF8; padding: 12px 22px; border-radius: 14px;
    font-size: 17px; font-weight: 700; box-shadow: 0 4px 0 {accent};
  }}
  .cta-handle {{
    font-family: 'JetBrains Mono', monospace; font-size: 14.5px; font-weight: 700;
    color: #14110F; background: #FFFDF8; border: 1.5px solid #D9CFC0;
    padding: 11px 15px; border-radius: 14px; direction: ltr;
  }}

  /* 2x2 REAL PRODUCT PHOTO GALLERY */
  .gallery-col {{
    width: 600px; flex-shrink: 0; position: relative;
  }}
  .stamp-badge {{
    position: absolute; top: -18px; left: -14px; z-index: 6;
    background: {accent}; color: #FFFDF8; border: 2.5px solid #FFFDF8;
    border-radius: 999px; padding: 8px 16px;
    font-family: 'Readex Pro', 'IBM Plex Sans Arabic', sans-serif;
    font-size: 13.5px; font-weight: 700; transform: rotate(-5deg);
    box-shadow: 0 8px 18px rgba(28, 24, 20, 0.22); direction: rtl;
  }}
  .gallery-board {{
    background: #EBE4D6; border: 2px solid #1C1814; border-radius: 24px;
    padding: 16px; box-shadow: 10px 10px 0 #DDD3C3;
    display: grid; grid-template-columns: 1fr 1fr; gap: 14px;
  }}
  .prod-card {{
    background: #FFFDF8; border: 1.5px solid #D7CCB9; border-radius: 16px;
    overflow: hidden; display: flex; flex-direction: column;
  }}
  .prod-img-wrap {{
    height: 210px; background: #FFFFFF;
    display: flex; align-items: center; justify-content: center;
    padding: 8px; overflow: hidden; border-bottom: 1px solid #EDE6D9;
  }}
  .prod-img-wrap img {{
    max-width: 100%; max-height: 100%;
    object-fit: contain; display: block;
    border-radius: 8px;
  }}
  .prod-meta {{
    padding: 9px 12px; display: flex; align-items: center; justify-content: space-between;
    gap: 8px; direction: ltr;
  }}
  .prod-name {{
    font-family: 'Inter', sans-serif; font-size: 12.5px; font-weight: 800;
    color: #14110F; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
  }}
  .prod-tag {{
    font-family: 'JetBrains Mono', monospace; font-size: 10.5px; font-weight: 700;
    color: {accent_dark}; background: {accent_bg};
    padding: 2px 7px; border-radius: 999px; flex-shrink: 0;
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
        <div class="dealscout-logo"><img src="{logo_uri}" alt="DealScout" /></div>
        <div class="eyebrow-meta">
          <div class="eyebrow-tag">{SVG_SPARK}<span>{tag_text}</span></div>
          <div class="eyebrow-sub">@DzAliexpress0 • @Alilo07BOT</div>
        </div>
      </div>

      <h1 class="headline">
        {headline_line1}<br/>
        <span class="pill-word">{headline_pill}</span>
      </h1>

      <p class="subcopy">{subcopy}</p>

      <div class="features-col">{chips_joined}</div>

      <div class="cta-row">
        <div class="cta-btn"><span>شوف كل العروض</span>{SVG_ARROW_LEFT}</div>
        <div class="cta-handle">@DzAliexpress0</div>
      </div>
    </div>

    <div class="gallery-col">
      <div class="stamp-badge">{stamp_text}</div>
      <div class="gallery-board">
        {cards_joined}
      </div>
    </div>
  </div>
</body>
</html>"""


def build_website_real_html(logo_uri: str, site_uri: str) -> str:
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
    background: linear-gradient(90deg, #C43C24 0%, #C43C24 38%, #1C1814 38%, #1C1814 70%, #0F6A78 70%, #0F6A78 100%);
  }}
  .frame {{
    position: absolute; inset: 22px;
    border: 1.5px solid #DDD4C6; border-radius: 22px;
  }}
  .layout {{
    position: relative; z-index: 2;
    width: 1280px; height: 720px;
    padding: 50px 56px;
    display: flex; flex-direction: row-reverse;
    align-items: center; justify-content: space-between;
    gap: 44px;
  }}
  .copy-col {{
    flex: 0.88; direction: rtl; text-align: right;
    display: flex; flex-direction: column; gap: 19px;
  }}
  .eyebrow-row {{ display: flex; align-items: center; gap: 14px; }}
  .dealscout-logo {{
    width: 56px; height: 56px; border-radius: 999px;
    border: 2px solid #1C1814; background: #14110F; overflow: hidden; flex-shrink: 0;
    box-shadow: 0 4px 12px rgba(28, 24, 20, 0.14);
  }}
  .dealscout-logo img {{ width: 100%; height: 100%; object-fit: cover; display: block; }}
  .eyebrow-meta {{ display: flex; flex-direction: column; gap: 2px; }}
  .eyebrow-tag {{
    display: inline-flex; align-items: center; gap: 6px; width: fit-content;
    font-size: 13px; font-weight: 700; padding: 3px 11px; border-radius: 999px;
    color: #0F6A78; background: #E2F2F4; border: 1px solid #B2DAE0;
  }}
  .eyebrow-sub {{
    font-family: 'Inter', sans-serif; font-size: 13.5px; font-weight: 700;
    color: #6B5F52; direction: ltr; text-align: right;
  }}
  .headline {{
    font-family: 'Readex Pro', 'IBM Plex Sans Arabic', sans-serif;
    font-size: 46px; font-weight: 700; line-height: 1.25;
    letter-spacing: -0.015em; color: #14110F;
  }}
  .pill-word {{
    display: inline-flex; align-items: center;
    background: #C43C24; color: #FFFDF8;
    padding: 2px 16px 6px; border-radius: 12px;
    box-shadow: 4px 4px 0 #1C1814; margin-top: 6px;
  }}
  .subcopy {{
    font-size: 18.5px; line-height: 1.62; color: #4A4036; font-weight: 500;
  }}
  .features-col {{ display: flex; flex-direction: column; gap: 8px; }}
  .feat {{
    display: inline-flex; align-items: center; gap: 8px;
    font-size: 15px; font-weight: 600; color: #2E2720;
  }}
  .cta-row {{ display: flex; align-items: center; gap: 12px; margin-top: 4px; flex-wrap: wrap; }}
  .cta-btn {{
    display: inline-flex; align-items: center; gap: 9px;
    background: #0F6A78; color: #FFFDF8; padding: 12px 22px; border-radius: 14px;
    font-size: 17px; font-weight: 700; box-shadow: 0 4px 0 #0A4A54;
  }}
  .code-pill {{
    display: inline-flex; align-items: center;
    background: #FFFDF8; border: 1.5px dashed #BCAE99;
    padding: 10px 14px; border-radius: 14px;
    font-family: 'JetBrains Mono', monospace; font-size: 13.5px; font-weight: 700; color: #14110F;
  }}

  /* REAL WEBSITE BROWSER MOCKUP */
  .browser-col {{
    width: 676px; flex-shrink: 0; position: relative;
  }}
  .stamp-badge {{
    position: absolute; top: -18px; left: -14px; z-index: 6;
    background: #C43C24; color: #FFFDF8; border: 2.5px solid #FFFDF8;
    border-radius: 999px; padding: 8px 16px;
    font-family: 'Readex Pro', 'IBM Plex Sans Arabic', sans-serif;
    font-size: 13.5px; font-weight: 700; transform: rotate(-5deg);
    box-shadow: 0 8px 18px rgba(196, 60, 36, 0.25); direction: rtl;
  }}
  .browser {{
    background: #FFFDF8; border: 2px solid #1C1814; border-radius: 20px;
    overflow: hidden; box-shadow: 10px 10px 0 #DDD3C3;
  }}
  .b-chrome {{
    background: #1C1814; padding: 12px 16px; display: flex; align-items: center; gap: 12px; direction: ltr;
  }}
  .b-dots {{ display: flex; gap: 6px; }}
  .b-dots span {{ width: 10px; height: 10px; border-radius: 999px; }}
  .b-dots span:nth-child(1) {{ background: #C43C24; }}
  .b-dots span:nth-child(2) {{ background: #E0A83E; }}
  .b-dots span:nth-child(3) {{ background: #349FB0; }}
  .b-url {{
    flex: 1; background: #2D2621; color: #F1E9DD; border-radius: 8px;
    padding: 5px 12px; font-family: 'JetBrains Mono', monospace; font-size: 12px;
  }}
  .b-screen {{
    width: 100%; height: 412px; overflow: hidden; background: #F6F2E9;
  }}
  .b-screen img {{
    width: 100%; height: 100%; object-fit: contain; object-position: top center; display: block;
    background: #F6F2E9;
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
        <div class="dealscout-logo"><img src="{logo_uri}" alt="DealScout" /></div>
        <div class="eyebrow-meta">
          <div class="eyebrow-tag">{SVG_SPARK}<span>موقع الصفقات المباشر</span></div>
          <div class="eyebrow-sub">dealscoutgreen.vercel.app</div>
        </div>
      </div>

      <h1 class="headline">
        كل صفقات اليوم<br/>
        بالدينار <span class="pill-word">وفي بلاصة وحدة</span>
      </h1>

      <p class="subcopy">
        تصفّح عروض <strong>AliExpress</strong> مرتبة بالأقسام، شوف السعر المباشر بالدينار حسب السكوار، وانسخ الكوبونات الشغّالة بضغطة وحدة.
      </p>

      <div class="features-col">
        <div class="feat">{SVG_CHECK}<span>السعر المباشر بالـ $ و € و DZD</span></div>
        <div class="feat">{SVG_CHECK}<span>نسخ الكوبونات بضغطة وحدة</span></div>
        <div class="feat">{SVG_CHECK}<span>محدّث تلقائياً من القنوات</span></div>
      </div>

      <div class="cta-row">
        <div class="cta-btn">{SVG_GLOBE}<span>تصفّح الموقع الآن</span>{SVG_ARROW_LEFT}</div>
        <div class="code-pill">dealscoutgreen.vercel.app</div>
      </div>
    </div>

    <div class="browser-col">
      <div class="stamp-badge">صورة حقيقية للموقع</div>
      <div class="browser">
        <div class="b-chrome">
          <div class="b-dots"><span></span><span></span><span></span></div>
          <div class="b-url">https://dealscoutgreen.vercel.app</div>
        </div>
        <div class="b-screen">
          <img src="{site_uri}" alt="DealScout DZ live website" />
        </div>
      </div>
    </div>
  </div>
</body>
</html>"""


def main():
    logo_uri = to_data_uri(LOGO_PATH)

    jobs = [
        (
            "tajmi3at_phones_banner.jpg",
            build_tajmi3at_html(
                logo_uri=logo_uri,
                accent="#C43C24",
                accent_bg="#FBEAE5",
                accent_border="#EBC2B7",
                accent_dark="#962C1A",
                tag_text="تجميعة الهواتف",
                headline_line1="أقوى تخفيضات",
                headline_pill="الهواتف اليوم",
                subcopy="مقارنة سريعة بين أحسن عروض الهواتف في AliExpress مع الأسعار، الكوبونات، وروابط العملات الجاهزة.",
                stamp_text="تجميعة اليوم • <span dir='ltr'>PHONES</span>",
                chips=[
                    "نسخ عالمية وصينية مختارة",
                    "الأسعار مع الكوبون والعملات",
                    "تحديث يومي بأحسن العروض",
                ],
                items=[
                    ("phone_1.jpg", "Realme 15 5G", "5G"),
                    ("phone_2.jpg", "OnePlus 13T", "FLAGSHIP"),
                    ("phone_3.jpg", "Honor X9b", "12/256"),
                    ("phone_4.jpg", "POCO X7 Pro", "DEAL"),
                ],
            ),
        ),
        (
            "tajmi3at_ssd_banner.jpg",
            build_tajmi3at_html(
                logo_uri=logo_uri,
                accent="#0F6A78",
                accent_bg="#E2F2F4",
                accent_border="#B2DAE0",
                accent_dark="#0A4E58",
                tag_text="تجميعة قطع الـ PC",
                headline_line1="أحسن عروض",
                headline_pill="PC &amp; SSD",
                subcopy="معالجات Ryzen، رامات DDR4/DDR5، كارت مير، و SSD بأرخص الأسعار الموجودة هذا الأسبوع.",
                stamp_text="تجميعة <span dir='ltr'>PC PARTS</span>",
                chips=[
                    "معالجات ورامات وكارت مير",
                    "أقراص SSD و NVMe بأفضل سعر",
                    "روابط تخفيض العملات مباشرة",
                ],
                items=[
                    ("pc_1.jpg", "Ryzen 7 7800X3D", "CPU"),
                    ("pc_2.jpg", "XPG D35 DDR4", "RAM"),
                    ("pc_3.jpg", "CUSU SSD 480GB", "SSD"),
                    ("pc_4.jpg", "Gigabyte B650M", "AM5"),
                ],
            ),
        ),
        (
            "tajmi3at_gaming_banner.jpg",
            build_tajmi3at_html(
                logo_uri=logo_uri,
                accent="#B86B00",
                accent_bg="#FDF2DE",
                accent_border="#EBD09B",
                accent_dark="#8A5000",
                tag_text="تجميعة القيمنق",
                headline_line1="عتاد وإكسسوارات",
                headline_pill="القيمنق",
                subcopy="يدّات تحكم Hall Effect، ماوسات خفيفة، وكيبوردات ميكانيكية بأقوى خصومات العملات والكوبونات.",
                stamp_text="تجميعة <span dir='ltr'>GAMING</span>",
                chips=[
                    "يدّات تحكم لاسلكية Hall Effect",
                    "ماوسات وكيبوردات ميكانيكية",
                    "أسعار مدروسة مع الكوبونات",
                ],
                items=[
                    ("game_1.png", "Attack Shark X11", "MOUSE"),
                    ("game_2.jpg", "GameSir Nova Lite", "PAD"),
                    ("game_3.png", "AJAZZ NK61", "KB"),
                    ("game_4.jpg", "EasySMX X15", "PAD"),
                ],
            ),
        ),
        (
            "tajmi3at_audio_banner.jpg",
            build_tajmi3at_html(
                logo_uri=logo_uri,
                accent="#334155",
                accent_bg="#EAEEF3",
                accent_border="#C7D2DE",
                accent_dark="#1E293B",
                tag_text="تجميعة الصوت والساعات",
                headline_line1="أحسن عروض",
                headline_pill="السماعات والساعات",
                subcopy="سماعات عزل ضوضاء، كاسك قيمنق، وساعات ذكية مجرّبة بأقل سعر ممكن مع العملات.",
                stamp_text="تجميعة <span dir='ltr'>AUDIO</span>",
                chips=[
                    "سماعات ANC وأوديو يومي",
                    "ساعات ذكية ببطارية طويلة",
                    "أقوى خصومات العملات في البوت",
                ],
                items=[
                    ("audio_1.png", "CMF Buds 2a", "ANC"),
                    ("audio_2.png", "Attack Shark L90", "HEADSET"),
                    ("audio_3.jpg", "BlackShark GS3", "WATCH"),
                    ("audio_4.jpg", "Honor Earbuds X7e", "TWS"),
                ],
            ),
        ),
    ]

    if SITE_SHOT_PATH.exists():
        site_uri = to_data_uri(SITE_SHOT_PATH)
        jobs.append(("website-promo.jpg", build_website_real_html(logo_uri, site_uri)))
    else:
        print(f"WARNING: site screenshot not found at {SITE_SHOT_PATH}, skipping website-promo.jpg")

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
