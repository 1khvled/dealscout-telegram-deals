"""
Generates the 4 reusable editorial Tajmi3at base templates (1280x720) with crisp
Readex Pro / IBM Plex Sans Arabic typography, real DealScout logo, category accent,
and 4 empty pure-white product photo slots.

Runtime code (app/media/tajmi3at_renderer.py) uses pure Pillow to drop REAL
product photos + short labels directly into those 4 exact slots in <0.1s —
works everywhere including GitHub Actions CI with zero Playwright required.
"""
import base64
import json
import mimetypes
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT_DIR / "assets"
TEMPLATES_DIR = ASSETS_DIR / "templates"
LOGO_PATH = ASSETS_DIR / "logo_circular.png"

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

THEMES = {
    "phones": {
        "accent": "#C43C24",
        "accent_bg": "#FBEAE5",
        "accent_border": "#EBC2B7",
        "accent_dark": "#962C1A",
        "tag_text": "تجميعة الهواتف",
        "headline_line1": "أقوى تخفيضات",
        "headline_pill": "الهواتف اليوم",
        "subcopy": "مقارنة سريعة بين أحسن عروض الهواتف في AliExpress مع الأسعار، الكوبونات، وروابط العملات الجاهزة.",
        "stamp_text": "تجميعة اليوم • <span dir='ltr'>PHONES</span>",
        "chips": [
            "نسخ عالمية وصينية مختارة",
            "الأسعار مع الكوبون والعملات",
            "تحديث يومي بأحسن العروض",
        ],
    },
    "pc": {
        "accent": "#0F6A78",
        "accent_bg": "#E2F2F4",
        "accent_border": "#B2DAE0",
        "accent_dark": "#0A4E58",
        "tag_text": "تجميعة قطع الـ PC",
        "headline_line1": "أحسن عروض",
        "headline_pill": "PC &amp; SSD",
        "subcopy": "معالجات Ryzen، رامات DDR4/DDR5، كارت مير، و SSD بأرخص الأسعار الموجودة هذا الأسبوع.",
        "stamp_text": "تجميعة <span dir='ltr'>PC PARTS</span>",
        "chips": [
            "معالجات ورامات وكارت مير",
            "أقراص SSD و NVMe بأفضل سعر",
            "روابط تخفيض العملات مباشرة",
        ],
    },
    "gaming": {
        "accent": "#B86B00",
        "accent_bg": "#FDF2DE",
        "accent_border": "#EBD09B",
        "accent_dark": "#8A5000",
        "tag_text": "تجميعة القيمنق",
        "headline_line1": "عتاد وإكسسوارات",
        "headline_pill": "القيمنق",
        "subcopy": "يدّات تحكم Hall Effect، ماوسات خفيفة، وكيبوردات ميكانيكية بأقوى خصومات العملات والكوبونات.",
        "stamp_text": "تجميعة <span dir='ltr'>GAMING</span>",
        "chips": [
            "يدّات تحكم لاسلكية Hall Effect",
            "ماوسات وكيبوردات ميكانيكية",
            "أسعار مدروسة مع الكوبونات",
        ],
    },
    "audio": {
        "accent": "#334155",
        "accent_bg": "#EAEEF3",
        "accent_border": "#C7D2DE",
        "accent_dark": "#1E293B",
        "tag_text": "تجميعة الصوت والساعات",
        "headline_line1": "أحسن عروض",
        "headline_pill": "السماعات والساعات",
        "subcopy": "سماعات عزل ضوضاء، كاسك قيمنق، وساعات ذكية مجرّبة بأقل سعر ممكن مع العملات.",
        "stamp_text": "تجميعة <span dir='ltr'>AUDIO</span>",
        "chips": [
            "سماعات ANC وأوديو يومي",
            "ساعات ذكية ببطارية طويلة",
            "أقوى خصومات العملات في البوت",
        ],
    },
    "general": {
        "accent": "#C43C24",
        "accent_bg": "#FBEAE5",
        "accent_border": "#EBC2B7",
        "accent_dark": "#962C1A",
        "tag_text": "تجميعة اليوم",
        "headline_line1": "مختارات اليوم من",
        "headline_pill": "AliExpress",
        "subcopy": "أحسن العروض والمنتجات المميّزة ليوم واحد مع الكوبونات الشغّالة وروابط تخفيض العملات الجاهزة.",
        "stamp_text": "تجميعة • <span dir='ltr'>DEALS</span>",
        "chips": [
            "روابط تخفيض العملات مباشرة",
            "كوبونات شغّالة ومجرّبة",
            "تحديث تلقائي من القنوات",
        ],
    },
}


def build_shell_html(logo_uri: str, cfg: dict) -> str:
    chips_html = "\n".join(
        f'<div class="feat">{SVG_CHECK}<span>{c}</span></div>' for c in cfg["chips"]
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
    background: linear-gradient(90deg, {cfg['accent']} 0%, {cfg['accent']} 42%, #1C1814 42%, #1C1814 74%, #0F6A78 74%, #0F6A78 100%);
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
    color: {cfg['accent_dark']}; background: {cfg['accent_bg']}; border: 1px solid {cfg['accent_border']};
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
    background: {cfg['accent']}; color: #FFFDF8;
    padding: 2px 18px 6px; border-radius: 13px;
    box-shadow: 4px 4px 0 #1C1814; margin-top: 6px;
  }}
  .subcopy {{
    font-size: 19px; line-height: 1.62; color: #4A4036; font-weight: 500;
  }}
  .features-col {{ display: flex; flex-direction: column; gap: 9px; }}
  .feat {{
    display: inline-flex; align-items: center; gap: 8px;
    font-size: 15.5px; font-weight: 600; color: #2E2720;
  }}
  .cta-row {{ display: flex; align-items: center; gap: 12px; margin-top: 4px; }}
  .cta-btn {{
    display: inline-flex; align-items: center; gap: 9px;
    background: #1C1814; color: #FFFDF8; padding: 12px 22px; border-radius: 14px;
    font-size: 17px; font-weight: 700; box-shadow: 0 4px 0 {cfg['accent']};
  }}
  .cta-handle {{
    font-family: 'JetBrains Mono', monospace; font-size: 14.5px; font-weight: 700;
    color: #14110F; background: #FFFDF8; border: 1.5px solid #D9CFC0;
    padding: 11px 15px; border-radius: 14px; direction: ltr;
  }}
  .gallery-col {{ width: 600px; flex-shrink: 0; position: relative; }}
  .stamp-badge {{
    position: absolute; top: -18px; left: -14px; z-index: 6;
    background: {cfg['accent']}; color: #FFFDF8; border: 2.5px solid #FFFDF8;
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
    height: 214px; background: #FFFFFF; border-bottom: 1px solid #EDE6D9;
  }}
  .prod-meta-slot {{
    height: 38px; background: #FFFDF8;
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
          <div class="eyebrow-tag">{SVG_SPARK}<span>{cfg['tag_text']}</span></div>
          <div class="eyebrow-sub">@DzAliexpress0 • @Alilo07BOT</div>
        </div>
      </div>
      <h1 class="headline">
        {cfg['headline_line1']}<br/>
        <span class="pill-word">{cfg['headline_pill']}</span>
      </h1>
      <p class="subcopy">{cfg['subcopy']}</p>
      <div class="features-col">{chips_html}</div>
      <div class="cta-row">
        <div class="cta-btn"><span>شوف كل العروض</span>{SVG_ARROW_LEFT}</div>
        <div class="cta-handle">@DzAliexpress0</div>
      </div>
    </div>
    <div class="gallery-col">
      <div class="stamp-badge">{cfg['stamp_text']}</div>
      <div class="gallery-board">
        <div class="prod-card" data-slot="0"><div class="prod-img-wrap"></div><div class="prod-meta-slot"></div></div>
        <div class="prod-card" data-slot="1"><div class="prod-img-wrap"></div><div class="prod-meta-slot"></div></div>
        <div class="prod-card" data-slot="2"><div class="prod-img-wrap"></div><div class="prod-meta-slot"></div></div>
        <div class="prod-card" data-slot="3"><div class="prod-img-wrap"></div><div class="prod-meta-slot"></div></div>
      </div>
    </div>
  </div>
</body>
</html>"""


def main():
    TEMPLATES_DIR.mkdir(parents=True, exist_ok=True)
    logo_uri = "data:" + (mimetypes.guess_type(LOGO_PATH.name)[0] or "image/png") + ";base64," + base64.b64encode(LOGO_PATH.read_bytes()).decode("ascii")
    slots_meta = {}

    with sync_playwright() as p:
        try:
            browser = p.chromium.launch(headless=True)
        except Exception:
            browser = p.chromium.launch(channel="chrome", headless=True)
        page = browser.new_page(viewport={"width": 1280, "height": 720}, device_scale_factor=1)
        for name, cfg in THEMES.items():
            page.set_content(build_shell_html(logo_uri, cfg), wait_until="networkidle")
            page.evaluate("() => document.fonts.ready")
            page.wait_for_timeout(250)
            if not slots_meta:
                slots_meta = page.evaluate("""() => {
                  const cards = Array.from(document.querySelectorAll('.prod-card'));
                  return cards.map(c => {
                    const img = c.querySelector('.prod-img-wrap').getBoundingClientRect();
                    const meta = c.querySelector('.prod-meta-slot').getBoundingClientRect();
                    return {
                      img: [Math.round(img.x), Math.round(img.y), Math.round(img.width), Math.round(img.height)],
                      meta: [Math.round(meta.x), Math.round(meta.y), Math.round(meta.width), Math.round(meta.height)]
                    };
                  });
                }""")
            out = TEMPLATES_DIR / f"tajmi3at_{name}.png"
            page.screenshot(path=str(out), type="png")
            print(f"Template saved: {out.name} ({out.stat().st_size:,} bytes)")
        browser.close()

    meta_path = TEMPLATES_DIR / "slots.json"
    meta_path.write_text(
        json.dumps(
            {
                "size": [1280, 720],
                "slots": slots_meta,
                "accents": {k: {"bg": v["accent_bg"], "fg": v["accent_dark"]} for k, v in THEMES.items()},
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"Saved slot coordinates to {meta_path}")


if __name__ == "__main__":
    main()
