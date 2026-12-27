"""
Polls both AliExpress Portals API and Admitad API for new affiliate purchases
and sends instant Telegram profit alerts to all DealScout admins via @DealscoutadminBOT.
"""
import asyncio
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from dotenv import load_dotenv
load_dotenv(ROOT_DIR / ".env")

from app.aliexpress.profit_tracker import check_and_notify_new_orders


async def main() -> None:
    notify_first = "--notify-existing" in sys.argv
    result = await check_and_notify_new_orders(days=30, notify_on_first_run=notify_first)
    print(
        f"[ProfitTracker] new_orders={result['new_orders']} "
        f"alerts_sent={result['alerts_sent']} "
        f"total=${result['combined_total_usd']:.2f} "
        f"(AE=${result['aliexpress_total_usd']:.2f}, Admitad=${result['admitad_total_usd']:.2f})"
    )


if __name__ == "__main__":
    asyncio.run(main())
