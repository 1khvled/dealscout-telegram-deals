"""
Renders crisp FRENCH editorial card/crypto promo banners for @francedealsdz
matching our warm alabaster-paper & ink design system (#F6F2E9, #FFFDF8, #1C1814)
with real logos (OKX, Bybit, Binance, RedotPay, Mastercard, Visa, DealScout).

Outputs:
  - assets/okx-card-promo-fr.jpg
  - assets/bybit-card-promo-fr.jpg
  - assets/binance-p2p-promo-fr.jpg
  - assets/redotpay-card-promo-fr.jpg
"""
import base64
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT_DIR = Path(__file__).resolve().parent.parent
LOGO_PATH = ROOT_DIR / "assets" / "logo_circular.png"
ASSETS_DIR = ROOT_DIR / "assets"

SVG_CHECK = """<svg viewBox="0 0 20 20" width="16" height="16" xmlns="http://www.w3.org/2000/svg">
  <circle cx="10" cy="10" r="10" fill="#0F6A78" fill-opacity="0.14"/>
  <path d="M6 10.4L8.6 13L14.2 7.4" fill="none" stroke="#0F6A78" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>
</svg>"""
SVG_ARROW_RIGHT = """<svg viewBox="0 0 24 24" width="18" height="18" xmlns="http://www.w3.org/2000/svg">
  <path d="M5 12h14M13 6l6 6-6 6" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>
</svg>"""
SVG_SPARK = """<svg viewBox="0 0 24 24" width="15" height="15" xmlns="http://www.w3.org/2000/svg">
  <path d="M12 2L14.2 8.8L21 11L14.2 13.2L12 20L9.8 13.2L3 11L9.8 8.8L12 2Z" fill="currentColor"/>
</svg>"""
SVG_CHIP = """<svg viewBox="0 0 44 32" width="42" height="30" xmlns="http://www.w3.org/2000/svg">
  <rect x="1" y="1" width="42" height="30" rx="6" fill="#E6C987" stroke="#A68232" stroke-width="1.5"/>
  <line x1="15" y1="1" x2="15" y2="31" stroke="#A68232" stroke-width="1.3"/>
  <line x1="29" y1="1" x2="29" y2="31" stroke="#A68232" stroke-width="1.3"/>
  <line x1="1" y1="11" x2="43" y2="11" stroke="#A68232" stroke-width="1.3"/>
  <line x1="1" y1="21" x2="43" y2="21" stroke="#A68232" stroke-width="1.3"/>
  <rect x="15" y="11" width="14" height="10" rx="2" fill="#D9B66B" stroke="#A68232" stroke-width="1.3"/>
</svg>"""
SVG_CHIP_SILVER = """<svg viewBox="0 0 44 32" width="42" height="30" xmlns="http://www.w3.org/2000/svg">
  <rect x="1" y="1" width="42" height="30" rx="6" fill="#E6E8EC" stroke="#8C939E" stroke-width="1.5"/>
  <line x1="15" y1="1" x2="15" y2="31" stroke="#8C939E" stroke-width="1.3"/>
  <line x1="29" y1="1" x2="29" y2="31" stroke="#8C939E" stroke-width="1.3"/>
  <line x1="1" y1="11" x2="43" y2="11" stroke="#8C939E" stroke-width="1.3"/>
  <line x1="1" y1="21" x2="43" y2="21" stroke="#8C939E" stroke-width="1.3"/>
  <rect x="15" y="11" width="14" height="10" rx="2" fill="#D5D9E0" stroke="#8C939E" stroke-width="1.3"/>
</svg>"""
SVG_CONTACTLESS = """<svg viewBox="0 0 24 24" width="22" height="22" xmlns="http://www.w3.org/2000/svg" fill="none" stroke="#FFFFFF" stroke-width="2" stroke-linecap="round" opacity="0.82">
  <path d="M8.5 16.5C10.5 14 10.5 10 8.5 7.5"/><path d="M12.5 19C15.5 15 15.5 9 12.5 5"/><path d="M16.5 21C20.5 15.5 20.5 8.5 16.5 3"/>
</svg>"""
SVG_MASTERCARD = """<svg viewBox="0 0 56 34" width="52" height="32" xmlns="http://www.w3.org/2000/svg">
  <circle cx="20" cy="17" r="14" fill="#EB001B"/><circle cx="36" cy="17" r="14" fill="#F79E1B" fill-opacity="0.92"/>
  <path d="M28 5.4A14 14 0 0 1 34 17a14 14 0 0 1-6 11.6A14 14 0 0 1 22 17a14 14 0 0 1 6-11.6z" fill="#FF5F00"/>
</svg>"""
SVG_VISA = """<svg viewBox="0 0 64 22" width="56" height="19" xmlns="http://www.w3.org/2000/svg">
  <text x="64" y="19" text-anchor="end" fill="#FFFDF8" font-family="Inter, Arial, sans-serif" font-size="22" font-weight="900" font-style="italic" letter-spacing="1.2">VISA</text>
</svg>"""
SVG_OKX_WORDMARK = """<svg viewBox="0 0 112 34" width="96" height="29" xmlns="http://www.w3.org/2000/svg">
  <g fill="#FFFFFF"><rect x="0" y="3" width="8.5" height="8.5" rx="1.2"/><rect x="17" y="3" width="8.5" height="8.5" rx="1.2"/><rect x="8.5" y="11.5" width="8.5" height="8.5" rx="1.2"/><rect x="0" y="20" width="8.5" height="8.5" rx="1.2"/><rect x="17" y="20" width="8.5" height="8.5" rx="1.2"/></g>
  <text x="36" y="25.5" fill="#FFFFFF" font-family="'Inter', Arial, sans-serif" font-size="25" font-weight="900" letter-spacing="1.5">OKX</text>
</svg>"""
SVG_BINANCE_LOGO = """<svg viewBox="0 0 36 36" width="34" height="34" xmlns="http://www.w3.org/2000/svg">
  <rect width="36" height="36" rx="9" fill="#181A20"/>
  <g fill="#F0B90B"><path d="M18 7.6L13.1 12.5L15 14.4L18 11.4L21 14.4L22.9 12.5L18 7.6Z"/><path d="M24.9 14.5L23 16.4L24.9 18.3L26.8 16.4L24.9 14.5Z"/><path d="M18 24.6L15 21.6L13.1 23.5L18 28.4L22.9 23.5L21 21.6L18 24.6Z"/><path d="M11.1 14.5L9.2 16.4L11.1 18.3L13 16.4L11.1 14.5Z"/><path d="M18 15.2L15.2 18L18 20.8L20.8 18L18 15.2Z"/></g>
</svg>"""
SVG_REDOTPAY_LOGO = """<svg viewBox="0 0 36 36" width="34" height="34" xmlns="http://www.w3.org/2000/svg">
  <rect width="36" height="36" rx="9" fill="#D92638"/><circle cx="15" cy="18" r="6.8" fill="none" stroke="#FFFFFF" stroke-width="2.7"/><circle cx="24" cy="18" r="3.4" fill="#FFFFFF"/>
</svg>"""
SVG_SWAP = """<svg viewBox="0 0 24 24" width="18" height="18" xmlns="http://www.w3.org/2000/svg" fill="none" stroke="#181A20" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round">
  <path d="M17 4l4 4-4 4"/><path d="M3 8h18"/><path d="M7 20l-4-4 4-4"/><path d="M21 16H3"/>
</svg>"""


def page_shell(rule: str, body: str, extra_css: str = "") -> str:
    return f"""<!DOCTYPE html>
<html lang="fr" dir="ltr">
<head><meta charset="UTF-8" />
<style>
  @import url('https://fonts.googleapis.com/css2?family=Inter:wght@500;600;700;800;900&family=JetBrains+Mono:wght@500;600;700&display=swap');
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{ width: 1280px; height: 720px; overflow: hidden; background: #F6F2E9; color: #1C1814; font-family: 'Inter', sans-serif; position: relative; }}
  .paper-dots {{ position: absolute; inset: 0; background-image: radial-gradient(rgba(28,24,20,0.055) 1px, transparent 1px); background-size: 24px 24px; }}
  .top-rule {{ position: absolute; top: 0; left: 0; right: 0; height: 7px; background: {rule}; }}
  .frame {{ position: absolute; inset: 22px; border: 1.5px solid #DDD4C6; border-radius: 22px; }}
  .layout {{ position: relative; z-index: 2; width: 1280px; height: 720px; padding: 52px 64px; display: flex; align-items: center; justify-content: space-between; gap: 54px; }}
  .copy-col {{ flex: 1.08; display: flex; flex-direction: column; gap: 19px; }}
  .eyebrow-row {{ display: flex; align-items: center; gap: 14px; }}
  .dealscout-logo {{ width: 56px; height: 56px; border-radius: 999px; border: 2px solid #1C1814; background: #14110F; overflow: hidden; flex-shrink: 0; box-shadow: 0 4px 12px rgba(28,24,20,0.14); }}
  .dealscout-logo img {{ width: 100%; height: 100%; object-fit: cover; display: block; }}
  .eyebrow-meta {{ display: flex; flex-direction: column; gap: 3px; }}
  .eyebrow-tag {{ display: inline-flex; align-items: center; gap: 6px; width: fit-content; font-size: 12.5px; font-weight: 800; padding: 4px 11px; border-radius: 999px; border: 1px solid transparent; }}
  .eyebrow-sub {{ font-size: 13px; font-weight: 700; color: #6B5F52; }}
  .headline {{ font-size: 46px; font-weight: 900; line-height: 1.14; letter-spacing: -0.025em; color: #14110F; }}
  .subcopy {{ font-size: 18px; line-height: 1.58; color: #4A4036; font-weight: 500; max-width: 560px; }}
  .chips-row {{ display: flex; align-items: center; flex-wrap: wrap; gap: 9px; }}
  .chip {{ background: #FFFDF8; border: 1.5px solid #D9CFC0; border-radius: 10px; padding: 6px 12px; font-size: 13px; font-weight: 800; color: #14110F; }}
  .features-row {{ display: flex; flex-wrap: wrap; gap: 15px; }}
  .feat {{ display: inline-flex; align-items: center; gap: 7px; font-size: 14.5px; font-weight: 600; color: #2E2720; }}
  .cta-row {{ display: flex; align-items: center; gap: 12px; margin-top: 4px; }}
  .cta-btn {{ display: inline-flex; align-items: center; gap: 9px; padding: 13px 22px; border-radius: 14px; font-size: 16.5px; font-weight: 800; }}
  .code-pill {{ display: inline-flex; align-items: center; gap: 8px; background: #FFFDF8; border: 1.5px dashed #BCAE99; padding: 11px 15px; border-radius: 14px; font-size: 13.5px; font-weight: 700; color: #52473B; }}
  .code-pill code {{ font-family: 'JetBrains Mono', monospace; font-size: 14.5px; font-weight: 700; color: #14110F; }}
  .visual-col {{ width: 432px; flex-shrink: 0; position: relative; }}
  .stamp-badge {{ position: absolute; top: -16px; right: -12px; z-index: 6; border: 2.5px solid #FFFDF8; border-radius: 999px; padding: 7px 15px; font-size: 12.5px; font-weight: 800; transform: rotate(5deg); box-shadow: 0 8px 18px rgba(11,11,12,0.2); }}
  .card-stack {{ position: relative; padding-top: 24px; }}
  .card-shadow {{ position: absolute; top: 38px; left: 16px; right: -10px; height: 248px; border-radius: 22px; background: #E3DACB; border: 1.5px solid #D1C6B4; transform: rotate(3.5deg); }}
  .bank-card {{ position: relative; z-index: 2; width: 100%; height: 252px; border-radius: 22px; color: #FFFFFF; padding: 24px 26px; display: flex; flex-direction: column; justify-content: space-between; overflow: hidden; box-shadow: 0 20px 36px rgba(11,11,12,0.24); }}
  .card-top, .card-mid, .card-bot {{ display: flex; align-items: center; justify-content: space-between; position: relative; z-index: 2; }}
  .card-mid {{ justify-content: flex-start; gap: 14px; }}
  .card-bot {{ align-items: flex-end; }}
  .card-num {{ font-family: 'JetBrains Mono', monospace; font-size: 18px; letter-spacing: 0.14em; color: #E4E4E7; }}
  .card-meta-lbl {{ font-size: 10px; letter-spacing: 0.1em; text-transform: uppercase; opacity: 0.68; }}
  .card-meta-val {{ font-size: 13.5px; font-weight: 700; }}
  .stats-strip {{ margin-top: 24px; display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; }}
  .stat-box {{ background: #FFFDF8; border: 1.5px solid #D9CFC0; border-radius: 15px; padding: 13px 10px; text-align: center; }}
  .stat-val {{ font-size: 20px; font-weight: 900; color: #14110F; }}
  .stat-lbl {{ font-size: 11.5px; font-weight: 600; color: #6B5F52; margin-top: 2px; }}
  {extra_css}
</style></head>
<body><div class="paper-dots"></div><div class="top-rule"></div><div class="frame"></div>{body}</body></html>"""


def build_okx_fr(logo: str) -> str:
    extra = """
    .okx-pill { display: inline-flex; background: #0B0B0C; color: #FFF; padding: 2px 16px 5px; border-radius: 12px; box-shadow: 4px 4px 0 #BFFF00; letter-spacing: 0.04em; }
    .card-grid-bg { position: absolute; right: -18px; top: -18px; width: 165px; height: 165px; opacity: 0.08; background-image: linear-gradient(#BFFF00 1px, transparent 1px), linear-gradient(90deg, #BFFF00 1px, transparent 1px); background-size: 28px 28px; }
    """
    body = f"""<div class="layout">
      <div class="copy-col">
        <div class="eyebrow-row"><div class="dealscout-logo"><img src="data:image/png;base64,{logo}"/></div>
          <div class="eyebrow-meta"><div class="eyebrow-tag" style="color:#0B0B0C;background:#E9FF9E;border-color:#C2DF5B;">{SVG_SPARK}<span>Carte Mastercard Virtuelle</span></div><div class="eyebrow-sub">@francedealsdz · Europe / EEA</div></div>
        </div>
        <h1 class="headline">Carte <span class="okx-pill">OKX</span><br/>0€ frais &amp; jusqu'à 10%<br/>de cashback</h1>
        <p class="subcopy">Carte de débit virtuelle liée à <strong>OKX Pay</strong>. Dépensez sur <strong>AliExpress</strong> et partout en Europe avec 0€ d'abonnement et cashback en USDG.</p>
        <div class="chips-row"><span class="chip" style="background:#0B0B0C;color:#BFFF00;border-color:#0B0B0C;">Apple Pay</span><span class="chip" style="background:#0B0B0C;color:#BFFF00;border-color:#0B0B0C;">Google Pay</span><span class="chip">0% frais FX OKX</span><span class="chip">EEA</span></div>
        <div class="features-row"><div class="feat">{SVG_CHECK}<span>0€ d'émission &amp; mensuel</span></div><div class="feat">{SVG_CHECK}<span>2% cashback (10% VIP)</span></div></div>
        <div class="cta-row"><div class="cta-btn" style="background:#0B0B0C;color:#FFF;box-shadow:0 4px 0 #82AD00;"><span>Ouvrir OKX Card</span>{SVG_ARROW_RIGHT}</div><div class="code-pill"><span>Code :</span><code>62BH7F6C</code></div></div>
      </div>
      <div class="visual-col">
        <div class="stamp-badge" style="background:#BFFF00;color:#0B0B0C;border-color:#0B0B0C;">2%–10% Cashback</div>
        <div class="card-stack"><div class="card-shadow"></div>
          <div class="bank-card" style="background:linear-gradient(145deg,#17171A,#09090B 65%,#12160F);border:2px solid #0B0B0C;">
            <div class="card-grid-bg"></div>
            <div class="card-top">{SVG_OKX_WORDMARK}{SVG_CONTACTLESS}</div>
            <div class="card-mid">{SVG_CHIP_SILVER}<div class="card-num">•••• •••• •••• 7F6C</div></div>
            <div class="card-bot"><div><div class="card-meta-lbl">OKX PAY · DEBIT</div><div class="card-meta-val">VIRTUAL MASTERCARD</div></div>{SVG_MASTERCARD}</div>
          </div>
        </div>
        <div class="stats-strip">
          <div class="stat-box"><div class="stat-val">0€</div><div class="stat-lbl">Frais mensuels</div></div>
          <div class="stat-box"><div class="stat-val" style="color:#0F6A78;">2%</div><div class="stat-lbl">Cashback base</div></div>
          <div class="stat-box"><div class="stat-val">0.1%</div><div class="stat-lbl">Spread</div></div>
        </div>
      </div>
    </div>"""
    return page_shell("linear-gradient(90deg, #0B0B0C 0%, #0B0B0C 48%, #BFFF00 48%, #BFFF00 72%, #0F6A78 72%, #0F6A78 100%)", body, extra)


def build_bybit_fr(logo: str) -> str:
    extra = """
    .bybit-pill { display: inline-flex; background: #17181E; color: #FFF; padding: 2px 16px 5px; border-radius: 12px; box-shadow: 4px 4px 0 #F7A600; }
    .card-accent { position: absolute; right: -44px; top: -44px; width: 170px; height: 170px; border-radius: 999px; border: 26px solid rgba(247,166,0,0.22); }
    """
    body = f"""<div class="layout">
      <div class="copy-col">
        <div class="eyebrow-row"><div class="dealscout-logo"><img src="data:image/png;base64,{logo}"/></div>
          <div class="eyebrow-meta"><div class="eyebrow-tag" style="color:#8F5F00;background:#FFF2D6;border-color:#EBC980;">{SVG_SPARK}<span>Carte Virtuelle Gratuite</span></div><div class="eyebrow-sub">@francedealsdz · Europe / EEA</div></div>
        </div>
        <h1 class="headline">Carte <span class="bybit-pill">BYB<span style="color:#F7A600;">I</span>T</span><br/>100% gratuite &amp;<br/>cashback AliExpress</h1>
        <p class="subcopy">Zéro abonnement mensuel, zéro frais de change. Compatible <strong>Apple Pay</strong> &amp; <strong>Google Pay</strong>, idéale pour vos achats en ligne et AliExpress.</p>
        <div class="chips-row"><span class="chip">0€ émission</span><span class="chip">Apple / Google Pay</span><span class="chip">Jusqu'à 10% Cashback</span></div>
        <div class="features-row"><div class="feat">{SVG_CHECK}<span>Recharge crypto instantanée</span></div><div class="feat">{SVG_CHECK}<span>0€ de frais mensuels</span></div></div>
        <div class="cta-row"><div class="cta-btn" style="background:#F7A600;color:#17181E;box-shadow:0 4px 0 #B87900;"><span>Commander gratuitement</span>{SVG_ARROW_RIGHT}</div><div class="code-pill"><span>Code :</span><code>L9LLRP5</code></div></div>
      </div>
      <div class="visual-col">
        <div class="stamp-badge" style="background:#17181E;color:#F7A600;">0€ Frais</div>
        <div class="card-stack"><div class="card-shadow"></div>
          <div class="bank-card" style="background:#17181E;border:2px solid #17181E;">
            <div class="card-accent"></div>
            <div class="card-top"><div style="font-size:24px;font-weight:900;letter-spacing:0.04em;">BYB<span style="color:#F7A600;">I</span>T</div>{SVG_CONTACTLESS}</div>
            <div class="card-mid">{SVG_CHIP}<div class="card-num">•••• •••• •••• 2026</div></div>
            <div class="card-bot"><div><div class="card-meta-lbl">VIRTUAL CARD</div><div class="card-meta-val">ALIEXPRESS READY</div></div>{SVG_MASTERCARD}</div>
          </div>
        </div>
        <div class="stats-strip">
          <div class="stat-box"><div class="stat-val" style="color:#B87900;">0€</div><div class="stat-lbl">Émission</div></div>
          <div class="stat-box"><div class="stat-val">0€</div><div class="stat-lbl">Par mois</div></div>
          <div class="stat-box"><div class="stat-val" style="color:#B87900;">10%</div><div class="stat-lbl">Cashback max</div></div>
        </div>
      </div>
    </div>"""
    return page_shell("linear-gradient(90deg, #17181E 0%, #17181E 45%, #F7A600 45%, #F7A600 80%, #0F6A78 80%, #0F6A78 100%)", body, extra)


def build_redotpay_fr(logo: str) -> str:
    extra = """
    .rp-pill { display: inline-flex; background: #D92638; color: #FFF; padding: 2px 16px 5px; border-radius: 12px; box-shadow: 4px 4px 0 #1C1814; }
    .card-ring { position: absolute; left: -36px; bottom: -56px; width: 190px; height: 190px; border-radius: 999px; border: 28px solid rgba(255,253,248,0.11); }
    .bonus-bar { margin-top: 24px; background: #FFFDF8; border: 2px solid #D92638; border-radius: 16px; padding: 14px 18px; display: flex; align-items: center; justify-content: space-between; box-shadow: 6px 6px 0 #F1D3D5; }
    """
    body = f"""<div class="layout">
      <div class="copy-col">
        <div class="eyebrow-row"><div class="dealscout-logo"><img src="data:image/png;base64,{logo}"/></div>
          <div class="eyebrow-meta"><div class="eyebrow-tag" style="color:#A61B29;background:#FCE8EA;border-color:#EEB8BE;">{SVG_SPARK}<span>5$ Offerts à l'inscription</span></div><div class="eyebrow-sub">@francedealsdz · Carte Visa</div></div>
        </div>
        <h1 class="headline">Carte <span class="rp-pill">RedotPay</span><br/>Visa virtuelle +<br/>5$ offerts</h1>
        <p class="subcopy">Utilisable immédiatement sur <strong>AliExpress</strong>, <strong>Amazon</strong>, <strong>PayPal</strong> et vos abonnements. Rechargez en USDT quand vous voulez.</p>
        <div class="chips-row"><span class="chip">Acceptation mondiale</span><span class="chip">PayPal &amp; Amazon</span><span class="chip">Recharge USDT</span></div>
        <div class="features-row"><div class="feat">{SVG_CHECK}<span>Activation rapide</span></div><div class="feat">{SVG_CHECK}<span>Bonus immédiat de 5$</span></div></div>
        <div class="cta-row"><div class="cta-btn" style="background:#D92638;color:#FFF;box-shadow:0 4px 0 #8F1522;"><span>Activer ma carte</span>{SVG_ARROW_RIGHT}</div><div class="code-pill"><span>Code :</span><code>djbt3</code></div></div>
      </div>
      <div class="visual-col">
        <div class="stamp-badge" style="background:#1C1814;color:#FFF;">+$5 Offerts</div>
        <div class="card-stack"><div class="card-shadow" style="background:#EAD2D0;border-color:#D9B4B1;"></div>
          <div class="bank-card" style="background:linear-gradient(135deg,#B91C2C,#D92638 62%,#E84752);border:2px solid #8F1522;">
            <div class="card-ring"></div>
            <div class="card-top"><div style="display:flex;align-items:center;gap:9px;font-size:20px;font-weight:800;">{SVG_REDOTPAY_LOGO}<span>RedotPay</span></div>{SVG_CONTACTLESS}</div>
            <div class="card-mid">{SVG_CHIP}<div class="card-num">4912 •••• •••• 8840</div></div>
            <div class="card-bot"><div><div class="card-meta-lbl">GLOBAL PAYMENT</div><div class="card-meta-val">WELCOME BONUS +$5</div></div>{SVG_VISA}</div>
          </div>
        </div>
        <div class="bonus-bar">
          <div><div style="font-size:14px;font-weight:800;color:#1C1814;">Bonus de bienvenue</div><div style="font-size:12px;font-weight:600;color:#6B5F52;">Avec le code <code style="font-family:JetBrains Mono,monospace;color:#14110F;">djbt3</code></div></div>
          <div style="font-size:28px;font-weight:900;color:#D92638;">+$5</div>
        </div>
      </div>
    </div>"""
    return page_shell("linear-gradient(90deg, #D92638 0%, #D92638 45%, #1C1814 45%, #1C1814 78%, #0F6A78 78%, #0F6A78 100%)", body, extra)


def build_binance_fr(logo: str) -> str:
    extra = """
    .bin-pill { display: inline-flex; background: #181A20; color: #F0B90B; padding: 2px 16px 5px; border-radius: 12px; box-shadow: 4px 4px 0 #F0B90B; }
    .ticket { background: #FFFDF8; border: 2px solid #181A20; border-radius: 24px; overflow: hidden; box-shadow: 10px 10px 0 #E3DACB; }
    .t-head { background: #181A20; color: #FFF; padding: 18px 22px; display: flex; align-items: center; justify-content: space-between; }
    .t-body { padding: 20px; display: flex; flex-direction: column; gap: 12px; background: #FAF6EE; }
    .step-row { display: flex; align-items: center; gap: 13px; background: #FFFDF8; border: 1.5px solid #DDD3C2; border-radius: 14px; padding: 13px 15px; }
    .step-num { width: 32px; height: 32px; border-radius: 9px; flex-shrink: 0; background: #181A20; color: #F0B90B; font-family: 'JetBrains Mono', monospace; font-size: 15px; font-weight: 700; display: flex; align-items: center; justify-content: center; }
    .flow-bar { background: #FFF5D6; border: 1.5px solid #E9CA68; border-radius: 13px; padding: 11px 13px; display: flex; align-items: center; justify-content: space-between; }
    .flow-chip { font-size: 12.5px; font-weight: 800; color: #181A20; background: #FFFDF8; border: 1px solid #E2C66E; padding: 5px 10px; border-radius: 9px; }
    .t-foot { border-top: 1px dashed #D3C8B5; background: #FFFDF8; padding: 11px 20px; display: flex; justify-content: space-between; font-family: 'JetBrains Mono', monospace; font-size: 11.5px; font-weight: 600; color: #6B5F52; }
    """
    body = f"""<div class="layout">
      <div class="copy-col">
        <div class="eyebrow-row"><div class="dealscout-logo"><img src="data:image/png;base64,{logo}"/></div>
          <div class="eyebrow-meta"><div class="eyebrow-tag" style="color:#8A5A00;background:#FFF2CC;border-color:#EAD083;">{SVG_SPARK}<span>Europe · SEPA &amp; P2P</span></div><div class="eyebrow-sub">@francedealsdz · DealScout</div></div>
        </div>
        <h1 class="headline">Dépôts SEPA 0€ &amp;<br/>P2P sur <span class="bin-pill">Binance</span></h1>
        <p class="subcopy">La solution rapide pour investir en crypto, faire du P2P ou recharger vos cartes virtuelles (Bybit, RedotPay, OKX) sans frais bancaires inutiles.</p>
        <div class="features-row"><div class="feat">{SVG_CHECK}<span>Virements SEPA 0€</span></div><div class="feat">{SVG_CHECK}<span>P2P vérifié &amp; SAFU</span></div><div class="feat">{SVG_CHECK}<span>Crypto &amp; Actions</span></div></div>
        <div class="cta-row"><div class="cta-btn" style="background:#181A20;color:#F0B90B;box-shadow:0 4px 0 #B38600;"><span>Créer un compte Binance</span>{SVG_ARROW_RIGHT}</div><div class="code-pill"><span>Code :</span><code>GRO_28502_3WGQR</code></div></div>
      </div>
      <div class="visual-col">
        <div class="stamp-badge" style="background:#F0B90B;color:#181A20;">0€ SEPA · P2P</div>
        <div class="ticket">
          <div class="t-head"><div style="display:flex;align-items:center;gap:12px;">{SVG_BINANCE_LOGO}<div><div style="font-size:17px;font-weight:800;color:#F0B90B;">BINANCE EUROPE</div><div style="font-size:12px;color:#C9C3B9;">Démarrage en 3 étapes</div></div></div><div style="font-family:JetBrains Mono,monospace;font-size:11px;font-weight:700;background:#F0B90B;color:#181A20;padding:4px 9px;border-radius:999px;">EU</div></div>
          <div class="t-body">
            <div class="step-row"><div class="step-num">1</div><div><div style="font-size:14.5px;font-weight:800;">Ouvrez votre compte</div><div style="font-size:12px;color:#6B5F52;">Vérification KYC rapide</div></div></div>
            <div class="step-row"><div class="step-num">2</div><div><div style="font-size:14.5px;font-weight:800;">Déposez en EUR (SEPA 0€)</div><div style="font-size:12px;color:#6B5F52;">Ou achetez via P2P vérifié</div></div></div>
            <div class="step-row"><div class="step-num">3</div><div><div style="font-size:14.5px;font-weight:800;">Rechargez vos cartes</div><div style="font-size:12px;color:#6B5F52;">Bybit, RedotPay ou OKX</div></div></div>
            <div class="flow-bar"><span class="flow-chip">SEPA €</span>{SVG_SWAP}<span class="flow-chip" style="background:#181A20;color:#F0B90B;border-color:#181A20;">USDC/USDT</span>{SVG_SWAP}<span class="flow-chip">Cartes</span></div>
          </div>
          <div class="t-foot"><span>binance.com</span><span>@francedealsdz</span></div>
        </div>
      </div>
    </div>"""
    return page_shell("linear-gradient(90deg, #181A20 0%, #181A20 40%, #F0B90B 40%, #F0B90B 78%, #0F6A78 78%, #0F6A78 100%)", body, extra)


def main():
    logo = base64.b64encode(LOGO_PATH.read_bytes()).decode("ascii")
    jobs = [
        ("okx-card-promo-fr.jpg", build_okx_fr(logo)),
        ("bybit-card-promo-fr.jpg", build_bybit_fr(logo)),
        ("redotpay-card-promo-fr.jpg", build_redotpay_fr(logo)),
        ("binance-p2p-promo-fr.jpg", build_binance_fr(logo)),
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
            page.screenshot(path=str(out), type="jpeg", quality=94)
            print(f"Rendered {out.name} ({out.stat().st_size:,} bytes)")
        browser.close()


if __name__ == "__main__":
    main()
