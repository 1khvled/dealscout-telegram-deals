"""
Quick live verification script for the Admitad OAuth2 API integration.

Checks:
1. OAuth2 client_credentials authentication (never prints credentials or tokens).
2. Lists active ad spaces (/websites/) and finds the AliExpress campaign ID.
3. Fetches current account balance (/me/balance/).
4. Generates one sample affiliate deeplink for an AliExpress product URL.

Usage:
    py scripts/verify_admitad.py
    py scripts/verify_admitad.py --url "https://www.aliexpress.com/item/1005006382910245.html"
"""

import argparse
import asyncio
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.aliexpress.admitad import AdmitadClient, AdmitadError
from app.config.settings import settings

DEFAULT_SAMPLE_URL = "https://www.aliexpress.com/item/1005006382910245.html"


async def verify(sample_url: str) -> int:
    client = AdmitadClient()
    if not client.is_configured:
        print(
            "SKIP: ADMITAD_CLIENT_ID and ADMITAD_CLIENT_SECRET are not configured in .env."
        )
        return 2

    try:
        # 1. OAuth2 authentication
        token = await client.get_access_token()
        print(f"[OK] OAuth2 authentication succeeded (token acquired: {bool(token)}).")

        # 2. List active ad spaces & locate AliExpress campaign
        websites = await client.list_websites(active_only=True)
        print(f"[OK] Active ad spaces found: {len(websites)}")
        for site in websites[:5]:
            print(
                f"     - Website ID={site.get('id')} | Name={site.get('name')} | Status={site.get('status')}"
            )

        website_id, campaign = await client.find_aliexpress_campaign(
            website_id=settings.ADMITAD_WEBSITE_ID
        )
        campaign_id = int(campaign["id"])
        print(
            f"[OK] AliExpress campaign found: ID={campaign_id} | Name={campaign.get('name')} | Website ID={website_id}"
        )

        # 3. Account balance
        balances = await client.get_balance()
        print(f"[OK] Account balance entries: {len(balances)}")
        for entry in balances:
            currency = entry.get("currency", "?")
            balance = entry.get("balance", "0")
            print(f"     - {currency}: {balance}")

        # 4. Sample deeplink generation
        deeplink = await client.generate_deeplink(
            product_url=sample_url,
            website_id=website_id,
            campaign_id=campaign_id,
        )
        print(f"[OK] Sample deeplink generated: {deeplink}")
        return 0
    except AdmitadError as exc:
        print(f"[FAIL] Admitad verification failed: {exc}")
        return 1


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify Admitad OAuth2 API integration.")
    parser.add_argument(
        "--url",
        default=DEFAULT_SAMPLE_URL,
        help="Sample AliExpress product URL for deeplink generation.",
    )
    args = parser.parse_args()
    return asyncio.run(verify(args.url))


if __name__ == "__main__":
    raise SystemExit(main())
