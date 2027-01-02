import os
import asyncio
import re
from abc import ABC, abstractmethod
from typing import Optional
from urllib.parse import urlencode, quote
from app.config.settings import settings
from app.utils.logger import logger
from app.aliexpress.admitad import (
    AdmitadClient,
    AdmitadError,
    list_admitad_websites,
    find_admitad_aliexpress_campaign,
    generate_admitad_deeplink,
    get_admitad_balance,
)

class AffiliateProvider(ABC):
    @abstractmethod
    async def generate_link(self, product_url: str, product_id: Optional[str] = None, deal_type: str = "item") -> str:
        """Takes a clean canonical product URL and returns an affiliate URL."""
        pass

class DirectAffiliateProvider(AffiliateProvider):
    """
    Direct AliExpress link with official affiliate tracking ID.
    Produces clean, direct aliexpress.com URLs with aff_fcid tracking parameter.
    For coin deals (90%+): returns coin index link.
    For bundle deals: returns Choice/bundle link with sourceType=562.
    """
    def __init__(self, tracking_id: Optional[str] = None):
        self.tracking_id = tracking_id or settings.ALIEXPRESS_AFFILIATE_TRACKING_ID or os.getenv("ALIEXPRESS_AFFILIATE_TRACKING_ID", "") or "dzkhvled16"

    async def generate_link(self, product_url: str, product_id: Optional[str] = None, deal_type: str = "item") -> str:
        if deal_type == "auto":
            from app.aliexpress.parser import detect_source_deal_type_from_url
            deal_type = detect_source_deal_type_from_url(product_url)
        pid = product_id
        if not pid:
            m = re.search(r'/item/(\d+)\.html', product_url)
            if m:
                pid = m.group(1)
            else:
                m_pid = re.search(r'productIds?=(\d+)', product_url)
                if m_pid:
                    pid = m_pid.group(1)

        if pid:
            if deal_type == "bundle":
                return f"https://www.aliexpress.com/ssr/300000512/BundleDeals2?disableNav=YES&pha_manifest=ssr&_immersiveMode=true&productIds={pid}&aff_fcid={self.tracking_id}"
            elif deal_type == "super":
                return f"https://www.aliexpress.com/item/{pid}.html?sourceType=561&channel=superdeal&aff_fcid={self.tracking_id}"
            elif deal_type == "coin_item":
                return f"https://www.aliexpress.com/item/{pid}.html?sourceType=620&channel=coin&aff_fcid={self.tracking_id}"
            elif deal_type == "coin":
                return f"https://m.aliexpress.com/p/coin-index/index.html?_immersiveMode=true&tabname=configTab_1926001&productIds={pid}&aff_fcid={self.tracking_id}"
            else:
                return f"https://www.aliexpress.com/item/{pid}.html?aff_fcid={self.tracking_id}"

        # Clean campaign URLs to strip noisy tracking parameters
        clean_url = product_url.split("?")[0] if ("aliexpress.com" in product_url and "?" in product_url) else product_url
        if deal_type == "bundle":
            return f"https://www.aliexpress.com/ssr/300000512/BundleDeals2?disableNav=YES&pha_manifest=ssr&_immersiveMode=true&aff_fcid={self.tracking_id}"
        elif deal_type == "super":
            return f"{clean_url}?sourceType=561&channel=superdeal&aff_fcid={self.tracking_id}"
        separator = "&" if "?" in clean_url else "?"
        return f"{clean_url}{separator}aff_fcid={self.tracking_id}"

class CustomNetworkAffiliateProvider(AffiliateProvider):
    def __init__(self, prefix: str):
        self.prefix = prefix

    async def generate_link(self, product_url: str, product_id: Optional[str] = None, deal_type: str = "item") -> str:
        if not self.prefix:
            return product_url
        sep = "&ulp=" if "?" in self.prefix else "?ulp="
        return f"{self.prefix}{sep}{quote(product_url, safe='')}"

_PORTALS_API_LOCK = asyncio.Lock()
_LAST_PORTALS_CALL_TIME = 0.0

class PortalsApiAffiliateProvider(AffiliateProvider):
    """
    Official AliExpress Open Platform Portals API provider.
    Uses 'python-aliexpress-api' (aliexpress.affiliate.link.generate) to generate
    official https://s.click.aliexpress.com/e/_... short links.
    Generates genuine Coin links (90%+) or Bundle links directly.
    """
    def __init__(self, app_key: Optional[str] = None, app_secret: Optional[str] = None, tracking_id: Optional[str] = None):
        self.app_key = app_key or settings.ALIEXPRESS_AFFILIATE_APP_KEY
        self.app_secret = app_secret or settings.ALIEXPRESS_AFFILIATE_APP_SECRET
        self.tracking_id = tracking_id or settings.ALIEXPRESS_AFFILIATE_TRACKING_ID or os.getenv("ALIEXPRESS_AFFILIATE_TRACKING_ID", "") or "affiliate"
        self.fallback = DirectAffiliateProvider(self.tracking_id)
        self.api = None

        if self.app_key and self.app_secret:
            try:
                from aliexpress_api import AliexpressApi, models
                self.api = AliexpressApi(
                    self.app_key,
                    self.app_secret,
                    models.Language.EN,
                    models.Currency.USD,
                    self.tracking_id or "default"
                )
                logger.info("AliExpress Portals API initialized successfully.")
            except Exception as e:
                logger.error(f"Failed to initialize AliexpressApi: {e}")

    async def generate_link(self, product_url: str, product_id: Optional[str] = None, deal_type: str = "item") -> str:
        if deal_type == "auto":
            from app.aliexpress.parser import detect_source_deal_type_from_url
            deal_type = detect_source_deal_type_from_url(product_url)
        pid = product_id
        if not pid:
            m = re.search(r'/item/(\d+)\.html', product_url)
            if m:
                pid = m.group(1)
            else:
                m_pid = re.search(r'productIds?=(\d+)', product_url)
                if m_pid:
                    pid = m_pid.group(1)

        # Target URL determination based on deal_type
        if pid:
            if deal_type == "bundle":
                target_url = f"https://www.aliexpress.com/ssr/300000512/BundleDeals2?disableNav=YES&pha_manifest=ssr&_immersiveMode=true&productIds={pid}"
            elif deal_type == "super":
                target_url = f"https://www.aliexpress.com/item/{pid}.html?sourceType=561&channel=superdeal"
            elif deal_type == "coin_item":
                target_url = f"https://www.aliexpress.com/item/{pid}.html?sourceType=620&channel=coin"
            elif deal_type == "coin":
                target_url = f"https://m.aliexpress.com/p/coin-index/index.html?_immersiveMode=true&tabname=configTab_1926001&productIds={pid}"
            else:
                target_url = f"https://www.aliexpress.com/item/{pid}.html"
        else:
            if deal_type == "bundle":
                target_url = "https://www.aliexpress.com/ssr/300000512/BundleDeals2?disableNav=YES&pha_manifest=ssr&_immersiveMode=true"
            elif deal_type == "super":
                sep = "&" if "?" in product_url else "?"
                target_url = f"{product_url}{sep}sourceType=561&channel=superdeal"
            else:
                target_url = product_url

        if self.api:
            global _LAST_PORTALS_CALL_TIME
            async with _PORTALS_API_LOCK:
                import time
                elapsed = time.time() - _LAST_PORTALS_CALL_TIME
                if elapsed < 1.5:
                    await asyncio.sleep(1.5 - elapsed)
                _LAST_PORTALS_CALL_TIME = time.time()

                for attempt in range(1, 4):
                    try:
                        aff_links = await asyncio.to_thread(self.api.get_affiliate_links, target_url)
                        if aff_links and len(aff_links) > 0:
                            link = getattr(aff_links[0], "promotion_link", None) or getattr(aff_links[0], "promotion_url", None)
                            if link:
                                return link
                        break
                    except Exception as e:
                        logger.warning(f"AliExpress Portals API attempt {attempt}/3 failed: {e}")
                        if attempt < 3:
                            await asyncio.sleep(2.0 * attempt)
                            _LAST_PORTALS_CALL_TIME = time.time()
                            continue
        return await self.fallback.generate_link(product_url, product_id, deal_type=deal_type)

class AdmitadProvider(AffiliateProvider):
    """
    Admitad OAuth2 API affiliate provider.
    Generates Admitad deeplinks for AliExpress product/deal URLs, with automatic backup
    fallback to PortalsApiAffiliateProvider (if configured) and then DirectAffiliateProvider.
    """
    def __init__(
        self,
        client: Optional[AdmitadClient] = None,
        client_id: Optional[str] = None,
        client_secret: Optional[str] = None,
        website_id: Optional[int] = None,
        campaign_id: Optional[int] = None,
        tracking_id: Optional[str] = None,
        backup_provider: Optional[AffiliateProvider] = None,
    ):
        self.tracking_id = (
            tracking_id
            or settings.ALIEXPRESS_AFFILIATE_TRACKING_ID
            or os.getenv("ALIEXPRESS_AFFILIATE_TRACKING_ID", "")
            or "affiliate"
        )
        self.fallback = DirectAffiliateProvider(self.tracking_id)
        if backup_provider is not None:
            self.backup_provider: Optional[AffiliateProvider] = backup_provider
        elif settings.ALIEXPRESS_AFFILIATE_APP_KEY and settings.ALIEXPRESS_AFFILIATE_APP_SECRET:
            self.backup_provider = PortalsApiAffiliateProvider(
                settings.ALIEXPRESS_AFFILIATE_APP_KEY,
                settings.ALIEXPRESS_AFFILIATE_APP_SECRET,
                self.tracking_id,
            )
        else:
            self.backup_provider = None

        self.client = client or AdmitadClient(
            client_id=client_id,
            client_secret=client_secret,
            website_id=website_id,
            campaign_id=campaign_id,
        )

    @staticmethod
    def _build_target_url(product_url: str, product_id: Optional[str] = None, deal_type: str = "item") -> str:
        pid = product_id
        if not pid:
            m = re.search(r'/item/(\d+)\.html', product_url)
            if m:
                pid = m.group(1)
            else:
                m_pid = re.search(r'productIds?=(\d+)', product_url)
                if m_pid:
                    pid = m_pid.group(1)

        if pid:
            if deal_type == "bundle":
                return f"https://www.aliexpress.com/ssr/300000512/BundleDeals2?disableNav=YES&pha_manifest=ssr&_immersiveMode=true&productIds={pid}"
            elif deal_type == "super":
                return f"https://www.aliexpress.com/item/{pid}.html?sourceType=561&channel=superdeal"
            elif deal_type == "coin_item":
                return f"https://www.aliexpress.com/item/{pid}.html?sourceType=620&channel=coin"
            elif deal_type == "coin":
                return f"https://m.aliexpress.com/p/coin-index/index.html?_immersiveMode=true&tabname=configTab_1926001&productIds={pid}"
            else:
                return f"https://www.aliexpress.com/item/{pid}.html"

        if deal_type == "bundle":
            return "https://www.aliexpress.com/ssr/300000512/BundleDeals2?disableNav=YES&pha_manifest=ssr&_immersiveMode=true"
        elif deal_type == "super":
            sep = "&" if "?" in product_url else "?"
            return f"{product_url}{sep}sourceType=561&channel=superdeal"
        return product_url

    @staticmethod
    def _strip_competitor_tracking(url: str) -> str:
        from urllib.parse import urlparse, parse_qsl, urlencode, urlunparse
        try:
            parsed = urlparse(url)
            bad_keys = {
                "aff_fcid", "aff_fsk", "aff_platform", "sk",
                "aff_trace_key", "terminal_id", "afSmartRedirect",
            }
            kept = [(k, v) for k, v in parse_qsl(parsed.query, keep_blank_values=True) if k not in bad_keys]
            return urlunparse(parsed._replace(query=urlencode(kept)))
        except Exception:
            return url.split("&aff_fcid=")[0].split("?aff_fcid=")[0]

    @classmethod
    async def _resolve_clean_target_url(
        cls,
        product_url: str,
        product_id: Optional[str] = None,
        deal_type: str = "item",
    ) -> tuple[str, Optional[str]]:
        """
        Ensures we NEVER wrap a competitor `s.click.aliexpress.com` shortlink inside Admitad's `ulp=`.
        Resolves shorteners first and strips competitor tracking params.
        Returns `(clean_target_url, resolved_product_id)`.
        """
        pid = product_id
        url = (product_url or "").strip()

        if not pid and any(d in url.lower() for d in ("s.click.aliexpress.com", "a.aliexpress.com", "star.aliexpress.com")):
            try:
                from app.aliexpress.resolver import url_resolver
                resolved = await url_resolver.resolve(url)
                url = resolved.final_url or resolved.canonical_url or url
                if resolved.product_id:
                    pid = resolved.product_id
            except Exception as e:
                logger.warning(f"Failed to resolve shortlink before Admitad deeplink: {e}")

        if not pid:
            m = re.search(r'/item/(\d+)\.html', url) or re.search(r'productIds?=(\d+)', url)
            if m:
                pid = m.group(1)

        if deal_type == "auto":
            from app.aliexpress.parser import detect_source_deal_type_from_url
            deal_type = detect_source_deal_type_from_url(url)

        if "coin-index" in url and pid and deal_type == "coin":
            return f"https://m.aliexpress.com/p/coin-index/index.html?_immersiveMode=true&tabname=configTab_1926001&productIds={pid}", pid

        target = cls._build_target_url(url, pid, deal_type=deal_type)
        return cls._strip_competitor_tracking(target), pid

    async def generate_link(self, product_url: str, product_id: Optional[str] = None, deal_type: str = "item") -> str:
        target_url, resolved_pid = await self._resolve_clean_target_url(product_url, product_id, deal_type=deal_type)
        if self.client.is_configured:
            try:
                return await self.client.generate_deeplink(target_url)
            except AdmitadError as e:
                logger.warning(f"Admitad deeplink generation failed, falling back to backup provider: {e}")
            except Exception as e:
                logger.warning(f"Unexpected Admitad error, falling back to backup provider: {type(e).__name__}")
        if self.backup_provider is not None:
            try:
                return await self.backup_provider.generate_link(target_url, resolved_pid, deal_type=deal_type)
            except Exception as e:
                logger.warning(f"Backup affiliate provider failed, falling back to Direct: {type(e).__name__}")
        return await self.fallback.generate_link(target_url, resolved_pid, deal_type=deal_type)


AdmitadAffiliateProvider = AdmitadProvider


class AffiliateService:
    def __init__(self):
        provider_pref = (settings.ALIEXPRESS_AFFILIATE_PROVIDER or "").strip().lower()
        if provider_pref == "admitad" and settings.ADMITAD_CLIENT_ID and settings.ADMITAD_CLIENT_SECRET:
            self.provider: AffiliateProvider = AdmitadProvider(
                client_id=settings.ADMITAD_CLIENT_ID,
                client_secret=settings.ADMITAD_CLIENT_SECRET,
                website_id=settings.ADMITAD_WEBSITE_ID,
                campaign_id=settings.ADMITAD_CAMPAIGN_ID,
                tracking_id=settings.ALIEXPRESS_AFFILIATE_TRACKING_ID,
            )
        # Automatically use Portals API if keys are configured, otherwise Direct
        elif settings.ALIEXPRESS_AFFILIATE_APP_KEY and settings.ALIEXPRESS_AFFILIATE_APP_SECRET:
            self.provider = PortalsApiAffiliateProvider(
                settings.ALIEXPRESS_AFFILIATE_APP_KEY,
                settings.ALIEXPRESS_AFFILIATE_APP_SECRET,
                settings.ALIEXPRESS_AFFILIATE_TRACKING_ID
            )
        elif provider_pref == "custom" and settings.ALIEXPRESS_CUSTOM_AFFILIATE_PREFIX:
            self.provider = CustomNetworkAffiliateProvider(
                settings.ALIEXPRESS_CUSTOM_AFFILIATE_PREFIX
            )
        else:
            self.provider = DirectAffiliateProvider(
                settings.ALIEXPRESS_AFFILIATE_TRACKING_ID
            )

    async def create_affiliate_link(self, product_url: str, product_id: Optional[str] = None, deal_type: str = "item") -> str:
        """Converts raw/canonical AliExpress URL to our verified affiliate URL on aliexpress.com domain."""
        return await self.provider.generate_link(product_url, product_id, deal_type=deal_type)

    async def create_affiliate_links_pair(
        self,
        product_url: str,
        product_id: Optional[str] = None,
        deal_type: str = "item",
    ) -> tuple[str, Optional[str]]:
        """
        Returns `(primary_url, backup_url)`.
        When Admitad is active with a Portals backup provider, generates both in parallel
        so captions can show the masked Admitad link with the `s.click` Portals link right under it.
        """
        if (
            isinstance(self.provider, AdmitadProvider)
            and self.provider.client.is_configured
            and self.provider.backup_provider is not None
        ):
            target_url, resolved_pid = await self.provider._resolve_clean_target_url(
                product_url, product_id, deal_type=deal_type
            )

            async def _try_admitad() -> Optional[str]:
                try:
                    return await self.provider.client.generate_deeplink(target_url)
                except Exception as e:
                    logger.warning(f"Admitad primary link failed in pair generation: {type(e).__name__}")
                    return None

            async def _try_backup() -> Optional[str]:
                try:
                    return await self.provider.backup_provider.generate_link(
                        target_url, resolved_pid, deal_type=deal_type
                    )
                except Exception as e:
                    logger.warning(f"Backup link failed in pair generation: {type(e).__name__}")
                    return None

            admitad_link, backup_link = await asyncio.gather(_try_admitad(), _try_backup())
            if admitad_link:
                return admitad_link, backup_link
            if backup_link:
                return backup_link, None
            return await self.provider.fallback.generate_link(product_url, product_id, deal_type=deal_type), None

        primary = await self.create_affiliate_link(product_url, product_id, deal_type=deal_type)
        return primary, None

    generate_affiliate_link = create_affiliate_link

affiliate_service = AffiliateService()
