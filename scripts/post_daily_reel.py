"""
Posts the next unposted DealScout vertical 9:16 video to the DealScout Facebook
Page as a native Facebook Reel (1/day queue). Never double-posts.
Tracks progress in `storage/state/posted_reels.json`.
"""
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

import httpx

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from app.config.settings import settings

STATE_PATH = ROOT_DIR / "storage" / "state" / "posted_reels.json"
VIDEOS_BASE = Path(r"D:\faceless-videos\dealscout")
PROMO_FINAL_BASE = ROOT_DIR / "promo-final"

QUEUE = [
    (
        "ep07-under-10-deals",
        VIDEOS_BASE / "ep07-under-10-deals" / "out" / "dealscout-ep07-under-10-deals.mp4",
        "أرخص 4 عروض تحت 10$ في الجزائر 🔥\n\n📢 كل الروابط والكوبونات اليومية: https://t.me/DzAliexpress0\n🌐 الموقع بالدينار: https://dealscoutdz.vercel.app\n🪙 بوت العملات: https://t.me/Alilo07BOT\n\n#الجزائر #AliExpress #عروض #DealScoutDZ",
    ),
    (
        "ep10-ryzen-upgrade",
        VIDEOS_BASE / "ep10-ryzen-upgrade" / "out" / "dealscout-ep10-ryzen-upgrade.mp4",
        "أحسن تطويرة Ryzen لـ PC قيمنق بأقل سعر في الجزائر 💻🔥\n\n📢 كل الروابط والكوبونات اليومية: https://t.me/DzAliexpress0\n🌐 الموقع بالدينار: https://dealscoutdz.vercel.app\n🪙 بوت العملات: https://t.me/Alilo07BOT\n\n#الجزائر #PCGaming #Ryzen #AliExpress #DealScoutDZ",
    ),
    (
        "ep08-resell-phones",
        VIDEOS_BASE / "ep08-resell-phones" / "out" / "dealscout-ep08-resell-phones.mp4",
        "هواتف تشريها من AliExpress وتعاود تبيعها بفايدة في الجزائر 📱💰\n\n📢 كل الروابط والكوبونات اليومية: https://t.me/DzAliexpress0\n🌐 الموقع بالدينار: https://dealscoutdz.vercel.app\n\n#الجزائر #هواتف #AliExpress #DealScoutDZ",
    ),
    (
        "ep09-resell-android",
        VIDEOS_BASE / "ep09-resell-android" / "out" / "dealscout-ep09-resell-android.mp4",
        "أحسن هواتف Android للربح وإعادة البيع في الجزائر 📱🔥\n\n📢 كل الروابط اليومية: https://t.me/DzAliexpress0\n🌐 الموقع بالدينار: https://dealscoutdz.vercel.app\n\n#الجزائر #Android #AliExpress #DealScoutDZ",
    ),
    (
        "ep03-budget-phones",
        VIDEOS_BASE / "ep03-budget-phones" / "out" / "dealscout-ep03-budget-phones.mp4",
        "أرخص هواتف اقتصادية مليحة في AliExpress مقارنة بالجزائر 📱\n\n📢 كل الروابط اليومية: https://t.me/DzAliexpress0\n🌐 الموقع بالدينار: https://dealscoutdz.vercel.app\n\n#الجزائر #هواتف #AliExpress #DealScoutDZ",
    ),
    (
        "ep04-gaming-setup",
        VIDEOS_BASE / "ep04-gaming-setup" / "out" / "dealscout-ep04-gaming-setup.mp4",
        "سيتاب قيمنق كامل بأقل سعر ممكن من AliExpress 🎮🔥\n\n📢 كل الروابط اليومية: https://t.me/DzAliexpress0\n🌐 الموقع بالدينار: https://dealscoutdz.vercel.app\n\n#الجزائر #Gaming #AliExpress #DealScoutDZ",
    ),
    (
        "ep05-gaming-mice",
        VIDEOS_BASE / "ep05-gaming-mice" / "out" / "dealscout-ep05-gaming-mice.mp4",
        "أحسن ماوسات قيمنق خفيفة بأرخص سعر في الجزائر 🖱️🔥\n\n📢 كل الروابط اليومية: https://t.me/DzAliexpress0\n🌐 الموقع بالدينار: https://dealscoutdz.vercel.app\n\n#الجزائر #GamingMouse #AliExpress #DealScoutDZ",
    ),
    (
        "ep06-ssd-deals",
        VIDEOS_BASE / "ep06-ssd-deals" / "out" / "dealscout-ep06-ssd-deals.mp4",
        "أحسن عروض SSD و NVMe بأرخص سعر مقارنة بالجزائر 💾🔥\n\n📢 كل الروابط اليومية: https://t.me/DzAliexpress0\n🌐 الموقع بالدينار: https://dealscoutdz.vercel.app\n\n#الجزائر #SSD #PC #AliExpress #DealScoutDZ",
    ),
    (
        "ep02-gaming-deals",
        VIDEOS_BASE / "ep02-gaming-deals" / "out" / "dealscout-ep02-gaming.mp4",
        "أقوى عروض إكسسوارات القيمنق في AliExpress للجزائر 🎮\n\n📢 كل الروابط اليومية: https://t.me/DzAliexpress0\n🌐 الموقع بالدينار: https://dealscoutdz.vercel.app\n\n#الجزائر #Gaming #AliExpress #DealScoutDZ",
    ),
    (
        "promo-01-twin-price",
        PROMO_FINAL_BASE / "01-twin-price.mp4",
        "نفس المنتج… بصح شحال الفرق في السعر؟ 👀🔥\n\n📢 كل العروض اليومية: https://t.me/DzAliexpress0\n🌐 https://dealscoutdz.vercel.app\n\n#الجزائر #AliExpress #DealScoutDZ",
    ),
    (
        "promo-02-stamp-australia",
        PROMO_FINAL_BASE / "02-stamp-australia.mp4",
        "سر تغيير دولة التطبيق باش ينقص السعر أكثر 🇦🇺💡\n\n📢 كل العروض اليومية: https://t.me/DzAliexpress0\n🪙 https://t.me/Alilo07BOT\n\n#الجزائر #AliExpress #DealScoutDZ",
    ),
    (
        "promo-03-podium-cheapest",
        PROMO_FINAL_BASE / "03-podium-cheapest.mp4",
        "أرخص 3 صفقات اليوم في الجزائر 🏆\n\n📢 كل الروابط والكوبونات: https://t.me/DzAliexpress0\n🌐 https://dealscoutdz.vercel.app\n\n#الجزائر #AliExpress #DealScoutDZ",
    ),
]


def load_state() -> dict:
    if STATE_PATH.exists():
        try:
            return json.loads(STATE_PATH.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"posted": {}}


def save_state(state: dict):
    STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    STATE_PATH.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")


def main():
    dry_run = "--dry-run" in sys.argv
    state = load_state()
    posted = state.setdefault("posted", {})

    next_item = None
    for slug, path, desc in QUEUE:
        if slug in posted:
            continue
        if path.exists():
            next_item = (slug, path, desc)
            break

    if not next_item:
        print("QUEUE_EMPTY: All DealScout Reels have already been posted.")
        return

    slug, path, desc = next_item
    if dry_run:
        print(f"DRY_RUN next={slug} path={path} ({path.stat().st_size:,} bytes)")
        return

    tok = settings.FACEBOOK_PAGE_ACCESS_TOKEN or os.getenv("FACEBOOK_PAGE_ACCESS_TOKEN")
    page_id = settings.FACEBOOK_PAGE_ID or os.getenv("FACEBOOK_PAGE_ID")
    if not tok or not page_id:
        raise SystemExit("Missing FACEBOOK_PAGE_ACCESS_TOKEN or FACEBOOK_PAGE_ID")

    size = path.stat().st_size
    with httpx.Client(timeout=180) as c:
        r1 = c.post(
            f"https://graph.facebook.com/v21.0/{page_id}/video_reels",
            data={"upload_phase": "start", "access_token": tok},
        )
        r1.raise_for_status()
        j1 = r1.json()
        video_id, upload_url = j1["video_id"], j1["upload_url"]

        r2 = c.post(
            upload_url,
            headers={"Authorization": f"OAuth {tok}", "offset": "0", "file_size": str(size)},
            content=path.read_bytes(),
        )
        r2.raise_for_status()

        r3 = c.post(
            f"https://graph.facebook.com/v21.0/{page_id}/video_reels",
            data={
                "access_token": tok,
                "video_id": video_id,
                "upload_phase": "finish",
                "video_state": "PUBLISHED",
                "description": desc,
            },
        )
        r3.raise_for_status()
        j3 = r3.json()

    posted[slug] = {
        "video_id": video_id,
        "post_id": j3.get("post_id"),
        "posted_at": datetime.now(timezone.utc).isoformat(),
    }
    save_state(state)
    print(f"PUBLISHED {slug} video_id={video_id} post_id={j3.get('post_id')}")


if __name__ == "__main__":
    main()
