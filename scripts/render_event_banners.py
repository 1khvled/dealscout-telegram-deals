"""
Replaces the old screaming 3D diffusion AI-slop event banners with crisp,
pure code + SVG warm editorial paper banners (#F6F2E9, #FFFDF8, #1C1814).

Overwrites in-place so all existing notifiers keep working:
  - assets/france_event_ended.png
  - assets/france_promo_deals_poster.png
  - assets/dealscout_event_ended.png
  - assets/dealscout_event_started.png
"""
import base64
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT_DIR / "assets"
LOGO_PATH = ASSETS_DIR / "logo_circular.png"
FR_LOGO_PATH = ASSETS_DIR / "france_channel_logo.jpg"

SVG_CLOCK = """<svg viewBox="0 0 28 28" width="26" height="26" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
  <circle cx="14" cy="14" r="10"/><path d="M14 8v6l4 2"/>
</svg>"""
SVG_BELL = """<svg viewBox="0 0 28 28" width="26" height="26" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
  <path d="M21 18H7l2-3v-4a5 5 0 0110 0v4l2 3z"/><path d="M12 21a2 2 0 004 0"/>
</svg>"""
SVG_TAG = """<svg viewBox="0 0 28 28" width="26" height="26" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
  <path d="M4 14.5V6a2 2 0 012-2h8.5L24 13.5 14.5 23 4 14.5z"/><circle cx="9.5" cy="9.5" r="1.6" fill="currentColor"/>
</svg>"""
SVG_CHECK = """<svg viewBox="0 0 20 20" width="16" height="16">
  <circle cx="10" cy="10" r="10" fill="#0F6A78" fill-opacity="0.14"/>
  <path d="M6 10.4L8.6 13L14.2 7.4" fill="none" stroke="#0F6A78" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>
</svg>"""
SVG_BAG = """<svg viewBox="0 0 28 28" width="26" height="26" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
  <path d="M9 10V8a5 5 0 0110 0v2"/><rect x="5" y="10" width="18" height="14" rx="3"/>
</svg>"""
SVG_TRUCK = """<svg viewBox="0 0 28 28" width="24" height="24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round">
  <rect x="3" y="7" width="14" height="12" rx="2"/><path d="M17 11h4l3 4v4h-7V11z"/><circle cx="8" cy="21" r="2"/><circle cx="20" cy="21" r="2"/>
</svg>"""
SVG_SHIELD = """<svg viewBox="0 0 28 28" width="24" height="24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round">
  <path d="M14 3l9 4v6c0 6-4 10-9 12-5-2-9-6-9-12V7l9-4z"/><path d="M10 14l2.8 2.8L18 11.6"/>
</svg>"""


def to_uri(path: Path, mime: str) -> str:
    return f"data:{mime};base64,{base64.b64encode(path.read_bytes()).decode('ascii')}"


def build_fr_event_ended(logo_uri: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="fr" dir="ltr"><head><meta charset="UTF-8" />
<style>
  @import url('https://fonts.googleapis.com/css2?family=Inter:wght@500;600;700;800;900&family=JetBrains+Mono:wght@600;700&display=swap');
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{ width: 1280px; height: 720px; overflow: hidden; background: #F6F2E9; color: #1C1814; font-family: 'Inter', sans-serif; position: relative; }}
  .paper-dots {{ position: absolute; inset: 0; background-image: radial-gradient(rgba(28,24,20,0.055) 1px, transparent 1px); background-size: 24px 24px; }}
  .top-rule {{ position: absolute; top: 0; left: 0; right: 0; height: 8px; background: linear-gradient(90deg, #1E3A8A 0%, #1E3A8A 33.3%, #FFFDF8 33.3%, #FFFDF8 66.6%, #C43C24 66.6%, #C43C24 100%); border-bottom: 1px solid #DDD4C6; }}
  .frame {{ position: absolute; inset: 24px; border: 1.5px solid #DDD4C6; border-radius: 22px; }}
  .layout {{ position: relative; z-index: 2; width: 1280px; height: 720px; padding: 56px 66px; display: flex; align-items: center; justify-content: space-between; gap: 56px; }}
  .left {{ flex: 1.15; display: flex; flex-direction: column; gap: 22px; }}
  .brand-row {{ display: flex; align-items: center; gap: 14px; }}
  .logo {{ width: 58px; height: 58px; border-radius: 999px; border: 2px solid #1C1814; overflow: hidden; flex-shrink: 0; background: #14110F; }}
  .logo img {{ width: 100%; height: 100%; object-fit: cover; }}
  .tag {{ display: inline-flex; width: fit-content; font-size: 12.5px; font-weight: 800; letter-spacing: 0.04em; text-transform: uppercase; color: #962C1A; background: #FBEAE5; border: 1px solid #EBC2B7; padding: 4px 12px; border-radius: 999px; }}
  .sub-brand {{ font-size: 13.5px; font-weight: 700; color: #6B5F52; margin-top: 2px; }}
  h1 {{ font-size: 56px; font-weight: 900; line-height: 1.08; letter-spacing: -0.03em; color: #14110F; }}
  .pill {{ display: inline-block; background: #1C1814; color: #FFFDF8; padding: 4px 18px 8px; border-radius: 14px; box-shadow: 5px 5px 0 #C43C24; margin-top: 8px; }}
  .desc {{ font-size: 20px; line-height: 1.55; color: #4A4036; font-weight: 500; max-width: 560px; }}
  .foot-row {{ display: flex; align-items: center; gap: 14px; margin-top: 6px; }}
  .handle {{ background: #1C1814; color: #FFFDF8; padding: 12px 22px; border-radius: 13px; font-family: 'JetBrains Mono', monospace; font-size: 15.5px; font-weight: 700; box-shadow: 0 4px 0 #1E3A8A; }}
  .site {{ background: #FFFDF8; border: 1.5px solid #D5CBB9; padding: 12px 18px; border-radius: 13px; font-family: 'JetBrains Mono', monospace; font-size: 14px; font-weight: 700; color: #14110F; }}
  .right {{ width: 416px; flex-shrink: 0; }}
  .card {{ background: #FFFDF8; border: 2px solid #1C1814; border-radius: 24px; padding: 28px; box-shadow: 10px 10px 0 #DDD3C3; display: flex; flex-direction: column; gap: 16px; }}
  .card-title {{ font-size: 13px; font-weight: 800; letter-spacing: 0.08em; text-transform: uppercase; color: #6B5F52; border-bottom: 1px dashed #D3C8B5; padding-bottom: 12px; }}
  .row {{ display: flex; align-items: flex-start; gap: 15px; padding: 14px; background: #F7F3EA; border: 1.5px solid #E4DCD0; border-radius: 14px; }}
  .ico {{ width: 44px; height: 44px; border-radius: 11px; background: #FFFDF8; border: 1.5px solid #D8CEBE; display: flex; align-items: center; justify-content: center; flex-shrink: 0; color: #1C1814; }}
  .rt {{ font-size: 16px; font-weight: 800; color: #14110F; }}
  .rd {{ font-size: 13.5px; font-weight: 500; color: #6B5F52; margin-top: 2px; line-height: 1.4; }}
</style></head>
<body>
  <div class="paper-dots"></div><div class="top-rule"></div><div class="frame"></div>
  <div class="layout">
    <div class="left">
      <div class="brand-row">
        <div class="logo"><img src="{logo_uri}"/></div>
        <div><div class="tag">Fin d'événement · France &amp; Europe</div><div class="sub-brand">France DealScout · AliExpress</div></div>
      </div>
      <h1>Promo terminée.<br/><span class="pill">Prochaine vague bientôt</span></h1>
      <p class="desc">Les codes promos de cette vague ont expiré. Restez abonnés : on poste les nouveaux coupons et les meilleurs prix dès l'ouverture du prochain événement.</p>
      <div class="foot-row">
        <div class="handle">@francedealsdz</div>
        <div class="site">dealscoutdz.vercel.app</div>
      </div>
    </div>
    <div class="right">
      <div class="card">
        <div class="card-title">Et maintenant ?</div>
        <div class="row"><div class="ico" style="color:#C43C24;">{SVG_CLOCK}</div><div><div class="rt">Codes désactivés</div><div class="rd">Attendez les prochains codes officiels avant de valider le panier.</div></div></div>
        <div class="row"><div class="ico" style="color:#0F6A78;">{SVG_TAG}</div><div><div class="rt">Bons plans hors-promo</div><div class="rd">Les baisses de prix et offres Coins restent actives chaque jour.</div></div></div>
        <div class="row"><div class="ico" style="color:#1E3A8A;">{SVG_BELL}</div><div><div class="rt">Alertes en direct</div><div class="rd">Activez les notifications pour ne pas rater la prochaine vague.</div></div></div>
      </div>
    </div>
  </div>
</body></html>"""


def build_fr_promo_deals(logo_uri: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="fr" dir="ltr"><head><meta charset="UTF-8" />
<style>
  @import url('https://fonts.googleapis.com/css2?family=Inter:wght@500;600;700;800;900&family=JetBrains+Mono:wght@600;700&display=swap');
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{ width: 1280px; height: 720px; overflow: hidden; background: #F6F2E9; color: #1C1814; font-family: 'Inter', sans-serif; position: relative; }}
  .paper-dots {{ position: absolute; inset: 0; background-image: radial-gradient(rgba(28,24,20,0.055) 1px, transparent 1px); background-size: 24px 24px; }}
  .top-rule {{ position: absolute; top: 0; left: 0; right: 0; height: 8px; background: linear-gradient(90deg, #1E3A8A 0%, #1E3A8A 33.3%, #FFFDF8 33.3%, #FFFDF8 66.6%, #C43C24 66.6%, #C43C24 100%); border-bottom: 1px solid #DDD4C6; }}
  .frame {{ position: absolute; inset: 24px; border: 1.5px solid #DDD4C6; border-radius: 22px; }}
  .layout {{ position: relative; z-index: 2; width: 1280px; height: 720px; padding: 56px 66px; display: flex; align-items: center; justify-content: space-between; gap: 56px; }}
  .left {{ flex: 1.15; display: flex; flex-direction: column; gap: 22px; }}
  .brand-row {{ display: flex; align-items: center; gap: 14px; }}
  .logo {{ width: 58px; height: 58px; border-radius: 999px; border: 2px solid #1C1814; overflow: hidden; flex-shrink: 0; background: #14110F; }}
  .logo img {{ width: 100%; height: 100%; object-fit: cover; }}
  .tag {{ display: inline-flex; width: fit-content; font-size: 12.5px; font-weight: 800; letter-spacing: 0.04em; text-transform: uppercase; color: #1E3A8A; background: #E6ECF8; border: 1px solid #B8C8EB; padding: 4px 12px; border-radius: 999px; }}
  .sub-brand {{ font-size: 13.5px; font-weight: 700; color: #6B5F52; margin-top: 2px; }}
  h1 {{ font-size: 58px; font-weight: 900; line-height: 1.06; letter-spacing: -0.03em; color: #14110F; }}
  .pill {{ display: inline-block; background: #C43C24; color: #FFFDF8; padding: 4px 18px 8px; border-radius: 14px; box-shadow: 5px 5px 0 #1C1814; margin-top: 8px; }}
  .desc {{ font-size: 20px; line-height: 1.55; color: #4A4036; font-weight: 500; max-width: 560px; }}
  .foot-row {{ display: flex; align-items: center; gap: 14px; margin-top: 6px; }}
  .handle {{ background: #0F6A78; color: #FFFDF8; padding: 12px 22px; border-radius: 13px; font-family: 'JetBrains Mono', monospace; font-size: 15.5px; font-weight: 700; box-shadow: 0 4px 0 #0A4A54; }}
  .site {{ background: #FFFDF8; border: 1.5px solid #D5CBB9; padding: 12px 18px; border-radius: 13px; font-family: 'JetBrains Mono', monospace; font-size: 14px; font-weight: 700; color: #14110F; }}
  .right {{ width: 416px; flex-shrink: 0; display: grid; grid-template-columns: 1fr 1fr; gap: 14px; }}
  .tile {{ background: #FFFDF8; border: 2px solid #1C1814; border-radius: 20px; padding: 22px 18px; box-shadow: 6px 6px 0 #E0D7C7; display: flex; flex-direction: column; gap: 12px; }}
  .ico {{ width: 46px; height: 46px; border-radius: 12px; display: flex; align-items: center; justify-content: center; }}
  .tt {{ font-size: 16.5px; font-weight: 800; color: #14110F; line-height: 1.25; }}
  .td {{ font-size: 13px; font-weight: 500; color: #6B5F52; line-height: 1.4; }}
</style></head>
<body>
  <div class="paper-dots"></div><div class="top-rule"></div><div class="frame"></div>
  <div class="layout">
    <div class="left">
      <div class="brand-row">
        <div class="logo"><img src="{logo_uri}"/></div>
        <div><div class="tag">Sélection du jour · FR / EU</div><div class="sub-brand">France DealScout · AliExpress</div></div>
      </div>
      <h1>Les meilleures<br/><span class="pill">offres du moment</span></h1>
      <p class="desc">Codes promos vérifiés, remises Pièces et sélection tech/maison livrés en France &amp; Europe — triés à la main chaque jour.</p>
      <div class="foot-row">
        <div class="handle">@francedealsdz</div>
        <div class="site">dealscoutdz.vercel.app</div>
      </div>
    </div>
    <div class="right">
      <div class="tile"><div class="ico" style="background:#FBEAE5;color:#C43C24;">{SVG_TAG}</div><div class="tt">Jusqu'à -70%</div><div class="td">Cumul promos + coupons + Pièces.</div></div>
      <div class="tile"><div class="ico" style="background:#E6ECF8;color:#1E3A8A;">{SVG_TRUCK}</div><div class="tt">Livraison France</div><div class="td">Expédition rapide depuis UE ou Choice.</div></div>
      <div class="tile"><div class="ico" style="background:#E2F2F4;color:#0F6A78;">{SVG_SHIELD}</div><div class="tt">Produits vérifiés</div><div class="td">Vendeurs notés et offres fiables.</div></div>
      <div class="tile"><div class="ico" style="background:#FBF1D9;color:#9A6700;">{SVG_BAG}</div><div class="tt">En direct</div><div class="td">Alertes publiées avant rupture.</div></div>
    </div>
  </div>
</body></html>"""


def build_dz_event(logo_uri: str, ended: bool) -> str:
    accent = "#C43C24" if ended else "#0F6A78"
    accent_bg = "#FBEAE5" if ended else "#E2F2F4"
    accent_bd = "#EBC2B7" if ended else "#B2DAE0"
    tag = "نهاية التخفيضات" if ended else "بداية التخفيضات رسمياً"
    h1 = "انتهت هذه الموجة<br/><span class='pill'>القادم قريباً</span>" if ended else "انطلاق عروض<br/><span class='pill'>AliExpress الآن</span>"
    desc = (
        "كوبونات هذه الفترة توقفت. خلي الإشعارات شغّالة باش يوصلك أول إعلان على الكوبونات الجديدة وأقوى التخفيضات."
        if ended
        else "الكوبونات الرسمية شغّالة الآن! استعمل بوت العملات قبل الدفع باش تحصل أعلى تخفيض ممكن."
    )
    items = (
        [
            (SVG_CLOCK, "#C43C24", "الكوبونات توقفت", "استنى الكودات الجديدة قبل ما تكمّل الشراء."),
            (SVG_TAG, "#0F6A78", "عروض العملات مستمرة", "صفقات Coins والتخفيضات اليومية تبقى شغّالة."),
            (SVG_BELL, "#9A6700", "تنبيه أول بأول", "فعّل إشعارات القناة باش ما يفوتك والو."),
        ]
        if ended
        else [
            (SVG_TAG, "#C43C24", "كوبونات رسمية شغّالة", "انسخ الكود مباشرة من القناة ولا الموقع."),
            (SVG_BAG, "#0F6A78", "تخفيض العملات حتى 70%", "ابعث أي رابط لبوت <span dir='ltr' style='display:inline-block'>@Alilo07BOT</span>."),
            (SVG_BELL, "#9A6700", "عروض يومية محدودة", "أحسن الصفقات تنزل فور ما تتوفر."),
        ]
    )
    rows = "\n".join(
        f'<div class="row"><div class="ico" style="color:{col};">{ic}</div><div><div class="rt">{t}</div><div class="rd">{d}</div></div></div>'
        for ic, col, t, d in items
    )
    return f"""<!DOCTYPE html>
<html lang="ar" dir="ltr"><head><meta charset="UTF-8" />
<style>
  @import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans+Arabic:wght@400;500;600;700&family=Inter:wght@700;800&family=Readex+Pro:wght@600;700&family=JetBrains+Mono:wght@600;700&display=swap');
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{ width: 1280px; height: 720px; overflow: hidden; background: #F6F2E9; color: #1C1814; font-family: 'IBM Plex Sans Arabic', 'Inter', sans-serif; position: relative; }}
  .paper-dots {{ position: absolute; inset: 0; background-image: radial-gradient(rgba(28,24,20,0.055) 1px, transparent 1px); background-size: 24px 24px; }}
  .top-rule {{ position: absolute; top: 0; left: 0; right: 0; height: 8px; background: linear-gradient(90deg, {accent} 0%, {accent} 45%, #1C1814 45%, #1C1814 78%, #9A6700 78%, #9A6700 100%); }}
  .frame {{ position: absolute; inset: 24px; border: 1.5px solid #DDD4C6; border-radius: 22px; }}
  .layout {{ position: relative; z-index: 2; width: 1280px; height: 720px; padding: 56px 66px; display: flex; flex-direction: row-reverse; align-items: center; justify-content: space-between; gap: 54px; }}
  .right-col {{ flex: 1.12; direction: rtl; text-align: right; display: flex; flex-direction: column; gap: 22px; }}
  .brand-row {{ display: flex; align-items: center; gap: 14px; }}
  .logo {{ width: 58px; height: 58px; border-radius: 999px; border: 2px solid #1C1814; overflow: hidden; flex-shrink: 0; background: #14110F; }}
  .logo img {{ width: 100%; height: 100%; object-fit: cover; }}
  .tag {{ display: inline-flex; width: fit-content; font-size: 13.5px; font-weight: 700; color: {accent}; background: {accent_bg}; border: 1px solid {accent_bd}; padding: 4px 12px; border-radius: 999px; }}
  .sub-brand {{ font-family: 'Inter', sans-serif; font-size: 13.5px; font-weight: 700; color: #6B5F52; direction: ltr; text-align: right; margin-top: 2px; }}
  h1 {{ font-family: 'Readex Pro', sans-serif; font-size: 50px; font-weight: 700; line-height: 1.24; color: #14110F; }}
  .pill {{ display: inline-flex; background: {accent}; color: #FFFDF8; padding: 3px 18px 8px; border-radius: 14px; box-shadow: 5px 5px 0 #1C1814; margin-top: 6px; }}
  .desc {{ font-size: 20px; line-height: 1.6; color: #4A4036; font-weight: 500; max-width: 550px; }}
  .foot-row {{ display: flex; align-items: center; gap: 12px; margin-top: 4px; }}
  .handle {{ background: #1C1814; color: #FFFDF8; padding: 12px 20px; border-radius: 13px; font-family: 'JetBrains Mono', monospace; font-size: 15px; font-weight: 700; box-shadow: 0 4px 0 {accent}; direction: ltr; }}
  .site {{ background: #FFFDF8; border: 1.5px solid #D5CBB9; padding: 12px 18px; border-radius: 13px; font-family: 'JetBrains Mono', monospace; font-size: 14px; font-weight: 700; color: #14110F; direction: ltr; }}
  .left-col {{ width: 422px; flex-shrink: 0; }}
  .card {{ background: #FFFDF8; border: 2px solid #1C1814; border-radius: 24px; padding: 26px; box-shadow: 10px 10px 0 #DDD3C3; display: flex; flex-direction: column; gap: 14px; direction: rtl; }}
  .card-title {{ font-size: 14px; font-weight: 700; color: #6B5F52; border-bottom: 1px dashed #D3C8B5; padding-bottom: 11px; }}
  .row {{ display: flex; align-items: flex-start; gap: 14px; padding: 14px; background: #F7F3EA; border: 1.5px solid #E4DCD0; border-radius: 14px; }}
  .ico {{ width: 44px; height: 44px; border-radius: 11px; background: #FFFDF8; border: 1.5px solid #D8CEBE; display: flex; align-items: center; justify-content: center; flex-shrink: 0; }}
  .rt {{ font-size: 16px; font-weight: 700; color: #14110F; }}
  .rd {{ font-size: 13.5px; font-weight: 500; color: #6B5F52; margin-top: 2px; line-height: 1.45; }}
</style></head>
<body>
  <div class="paper-dots"></div><div class="top-rule"></div><div class="frame"></div>
  <div class="layout">
    <div class="right-col">
      <div class="brand-row">
        <div class="logo"><img src="{logo_uri}"/></div>
        <div><div class="tag">{tag}</div><div class="sub-brand">@DzAliexpress0 · @Alilo07BOT</div></div>
      </div>
      <h1>{h1}</h1>
      <p class="desc">{desc}</p>
      <div class="foot-row">
        <div class="handle">@DzAliexpress0</div>
        <div class="site">dealscoutdz.vercel.app</div>
      </div>
    </div>
    <div class="left-col">
      <div class="card">
        <div class="card-title">{"واش دير درك؟" if ended else "كيفاش تربح أكثر؟"}</div>
        {rows}
      </div>
    </div>
  </div>
</body></html>"""


def main():
    dz_logo = to_uri(LOGO_PATH, "image/png")
    fr_logo = to_uri(FR_LOGO_PATH, "image/jpeg") if FR_LOGO_PATH.exists() else dz_logo
    jobs = [
        ("france_event_ended.png", build_fr_event_ended(fr_logo)),
        ("france_promo_deals_poster.png", build_fr_promo_deals(fr_logo)),
        ("dealscout_event_ended.png", build_dz_event(dz_logo, ended=True)),
        ("dealscout_event_started.png", build_dz_event(dz_logo, ended=False)),
    ]
    with sync_playwright() as p:
        try:
            browser = p.chromium.launch(headless=True)
        except Exception:
            browser = p.chromium.launch(channel="chrome", headless=True)
        page = browser.new_page(viewport={"width": 1280, "height": 720}, device_scale_factor=2)
        for name, html in jobs:
            page.set_content(html, wait_until="networkidle")
            page.evaluate("() => document.fonts.ready")
            page.wait_for_timeout(300)
            out = ASSETS_DIR / name
            page.screenshot(path=str(out), type="png")
            print(f"Rendered {out.name} ({out.stat().st_size:,} bytes)")
        browser.close()


if __name__ == "__main__":
    main()
