import asyncio
import base64
import time
from typing import Any, Optional

import httpx

from app.config.settings import settings
from app.utils.logger import logger

ADMITAD_API_BASE_URL = "https://api.admitad.com"
ADMITAD_TOKEN_URL = f"{ADMITAD_API_BASE_URL}/token/"
DEFAULT_ADMITAD_SCOPES = (
    "websites advcampaigns advcampaigns_for_website deeplink_generator private_data_balance"
)
DEFAULT_REFRESH_BUFFER_SECONDS = 60
ADMITAD_LINK_DOMAINS = (
    "rzekl.com",
    "ad.admitad.com",
    "alitems.site",
    "alitems.co",
    "wextap.com",
    "fas.st",
    "lenkmio.com",
)


def is_admitad_link(url: Optional[str]) -> bool:
    """Returns True if `url` is an Admitad affiliate/deeplink URL."""
    if not url:
        return False
    low = url.lower()
    return any(domain in low for domain in ADMITAD_LINK_DOMAINS)


SHEIN_DOMAIN_SUFFIXES = (
    "shein.com",
    "shein.fr",
    "shein.eu",
    "shein.es",
    "shein.de",
    "shein.it",
    "shein.co.uk",
    "shein.sa",
    "shein.com.mx",
    "shein.com.au",
    "shein.se",
    "shein.pl",
    "shein.nl",
    "shein.com.br",
    "shein.tw",
    "sheingsp.com",
    "shein.top",
)


def is_shein_url(url: Optional[str]) -> bool:
    """Returns True if `url` belongs to an official SHEIN web or share domain."""
    if not url:
        return False
    from urllib.parse import urlparse
    raw = url.strip()
    if not raw.lower().startswith(("http://", "https://")):
        raw = f"https://{raw}"
    try:
        host = (urlparse(raw).hostname or "").lower().rstrip(".")
    except Exception:
        return False
    return any(host == d or host.endswith(f".{d}") for d in SHEIN_DOMAIN_SUFFIXES)


def clean_shein_url(url: str) -> str:
    """Strips noisy share/tracking query params while keeping essential SHEIN product path."""
    from urllib.parse import urlparse, parse_qsl, urlencode, urlunparse
    raw = url.strip()
    if not raw.lower().startswith(("http://", "https://")):
        raw = f"https://{raw}"
    try:
        parsed = urlparse(raw)
        keep_keys = {"goods_id", "sku", "id", "src_identifier"}
        kept = [(k, v) for k, v in parse_qsl(parsed.query, keep_blank_values=False) if k.lower() in keep_keys]
        return urlunparse((parsed.scheme or "https", parsed.netloc, parsed.path, "", urlencode(kept), ""))
    except Exception:
        return raw.split("#")[0]


class AdmitadError(Exception):
    """Base exception for Admitad API failures (never contains raw credentials or tokens)."""


class AdmitadAuthError(AdmitadError):
    """Raised when Admitad OAuth2 authentication or token refresh fails."""


class AdmitadClient:
    """
    Async Admitad OAuth2 API client with:
    - Basic-authenticated `client_credentials` token acquisition
    - In-memory token caching and automatic refresh before expiry
    - `refresh_token` grant support with automatic fallback to `client_credentials`
    - Strict redaction: never logs or raises raw credentials or tokens
    """

    def __init__(
        self,
        client_id: Optional[str] = None,
        client_secret: Optional[str] = None,
        scopes: Optional[str] = None,
        website_id: Optional[int] = None,
        campaign_id: Optional[int] = None,
        base_url: str = ADMITAD_API_BASE_URL,
        token_url: str = ADMITAD_TOKEN_URL,
        refresh_buffer_seconds: int = DEFAULT_REFRESH_BUFFER_SECONDS,
        timeout: float = 20.0,
        transport: Optional[httpx.AsyncBaseTransport] = None,
    ):
        self._client_id = (
            client_id if client_id is not None else settings.ADMITAD_CLIENT_ID
        )
        self._client_secret = (
            client_secret if client_secret is not None else settings.ADMITAD_CLIENT_SECRET
        )
        self.scopes = scopes or settings.ADMITAD_SCOPES or DEFAULT_ADMITAD_SCOPES
        self.website_id = (
            website_id if website_id is not None else settings.ADMITAD_WEBSITE_ID
        )
        self.campaign_id = (
            campaign_id if campaign_id is not None else settings.ADMITAD_CAMPAIGN_ID
        )
        self.base_url = base_url.rstrip("/")
        self.token_url = token_url
        self.refresh_buffer_seconds = max(0, int(refresh_buffer_seconds))
        self.timeout = timeout
        self._transport = transport

        # In-memory token cache (never logged)
        self._access_token: Optional[str] = None
        self._refresh_token: Optional[str] = None
        self._token_expires_at: float = 0.0
        self._token_lock = asyncio.Lock()

        # In-memory discovery cache
        self._cached_website_id: Optional[int] = self.website_id
        self._cached_campaign_id: Optional[int] = self.campaign_id
        self._cached_shein_campaign_id: Optional[int] = getattr(settings, "ADMITAD_SHEIN_CAMPAIGN_ID", 15855)

    @property
    def is_configured(self) -> bool:
        return bool(self._client_id and self._client_secret)

    def _build_basic_auth_header(self) -> str:
        if not self._client_id or not self._client_secret:
            raise AdmitadAuthError(
                "Admitad credentials are not configured (set ADMITAD_CLIENT_ID and ADMITAD_CLIENT_SECRET)."
            )
        raw = f"{self._client_id}:{self._client_secret}".encode("utf-8")
        encoded = base64.b64encode(raw).decode("ascii")
        return f"Basic {encoded}"

    def _is_token_valid(self) -> bool:
        if not self._access_token:
            return False
        return time.monotonic() < (self._token_expires_at - self.refresh_buffer_seconds)

    def _make_http_client(self) -> httpx.AsyncClient:
        kwargs: dict[str, Any] = {"timeout": self.timeout}
        if self._transport is not None:
            kwargs["transport"] = self._transport
        return httpx.AsyncClient(**kwargs)

    def _store_token_payload(self, payload: dict[str, Any]) -> str:
        access_token = payload.get("access_token")
        if not access_token:
            raise AdmitadAuthError("Admitad token response did not include an access_token.")

        expires_in_raw = payload.get("expires_in", 3600)
        try:
            expires_in = max(1, int(expires_in_raw))
        except (TypeError, ValueError):
            expires_in = 3600

        self._access_token = str(access_token)
        if payload.get("refresh_token"):
            self._refresh_token = str(payload["refresh_token"])
        self._token_expires_at = time.monotonic() + expires_in
        return self._access_token

    async def _request_token_client_credentials(self, client: httpx.AsyncClient) -> str:
        headers = {
            "Authorization": self._build_basic_auth_header(),
            "Content-Type": "application/x-www-form-urlencoded;charset=UTF-8",
        }
        data = {
            "grant_type": "client_credentials",
            "client_id": self._client_id,
            "scope": self.scopes,
        }
        try:
            response = await client.post(self.token_url, headers=headers, data=data)
        except httpx.HTTPError as exc:
            raise AdmitadAuthError(f"Admitad OAuth2 network error: {type(exc).__name__}") from exc

        if response.status_code != 200:
            error_code = self._safe_error_code(response)
            raise AdmitadAuthError(
                f"Admitad OAuth2 client_credentials failed (HTTP {response.status_code}: {error_code})."
            )

        try:
            payload = response.json()
        except ValueError as exc:
            raise AdmitadAuthError("Admitad OAuth2 returned invalid JSON.") from exc

        logger.info("Admitad OAuth2 token acquired via client_credentials.")
        return self._store_token_payload(payload)

    async def _request_token_refresh(self, client: httpx.AsyncClient) -> Optional[str]:
        if not self._refresh_token or not self._client_id or not self._client_secret:
            return None

        headers = {
            "Content-Type": "application/x-www-form-urlencoded;charset=UTF-8",
        }
        data = {
            "grant_type": "refresh_token",
            "client_id": self._client_id,
            "client_secret": self._client_secret,
            "refresh_token": self._refresh_token,
        }
        try:
            response = await client.post(self.token_url, headers=headers, data=data)
        except httpx.HTTPError:
            logger.warning("Admitad refresh_token request encountered a network error; falling back to client_credentials.")
            return None

        if response.status_code != 200:
            error_code = self._safe_error_code(response)
            logger.warning(
                f"Admitad refresh_token rejected (HTTP {response.status_code}: {error_code}); falling back to client_credentials."
            )
            self._refresh_token = None
            return None

        try:
            payload = response.json()
        except ValueError:
            self._refresh_token = None
            return None

        logger.info("Admitad OAuth2 token refreshed via refresh_token.")
        return self._store_token_payload(payload)

    @staticmethod
    def _safe_error_code(response: httpx.Response) -> str:
        """Extracts non-sensitive error code/type from an API error response."""
        try:
            body = response.json()
            if isinstance(body, dict):
                code = body.get("error") or body.get("error_code") or body.get("status_code")
                if code:
                    return str(code)
        except ValueError:
            pass
        return response.reason_phrase or "error"

    async def get_access_token(self, force_refresh: bool = False) -> str:
        """
        Returns a valid OAuth2 access token from cache, refreshing automatically
        before expiry (via `refresh_token` if available, else `client_credentials`).
        """
        if not force_refresh and self._is_token_valid():
            return self._access_token  # type: ignore[return-value]

        async with self._token_lock:
            if not force_refresh and self._is_token_valid():
                return self._access_token  # type: ignore[return-value]

            if not self.is_configured:
                raise AdmitadAuthError(
                    "Admitad credentials are not configured (set ADMITAD_CLIENT_ID and ADMITAD_CLIENT_SECRET)."
                )

            async with self._make_http_client() as client:
                if self._refresh_token:
                    refreshed = await self._request_token_refresh(client)
                    if refreshed:
                        return refreshed
                return await self._request_token_client_credentials(client)

    async def _request(
        self,
        method: str,
        path: str,
        params: Optional[Any] = None,
    ) -> Any:
        url = f"{self.base_url}/{path.lstrip('/')}"
        token = await self.get_access_token()

        async with self._make_http_client() as client:
            for attempt in range(2):
                headers = {"Authorization": f"Bearer {token}"}
                try:
                    response = await client.request(method, url, headers=headers, params=params)
                except httpx.HTTPError as exc:
                    raise AdmitadError(
                        f"Admitad API network error on {path}: {type(exc).__name__}"
                    ) from exc

                if response.status_code == 401 and attempt == 0:
                    logger.info("Admitad API returned 401; refreshing OAuth2 token and retrying.")
                    token = await self.get_access_token(force_refresh=True)
                    continue

                if response.status_code >= 400:
                    error_code = self._safe_error_code(response)
                    raise AdmitadError(
                        f"Admitad API request failed on {path} (HTTP {response.status_code}: {error_code})."
                    )

                try:
                    return response.json()
                except ValueError as exc:
                    raise AdmitadError(f"Admitad API returned invalid JSON on {path}.") from exc

        raise AdmitadError(f"Admitad API request failed after retry on {path}.")

    async def list_websites(self, active_only: bool = True, limit: int = 100) -> list[dict[str, Any]]:
        """Lists ad spaces (websites) registered in the Admitad account."""
        payload = await self._request("GET", "/websites/", params={"limit": limit})
        results = payload.get("results", []) if isinstance(payload, dict) else payload
        if not isinstance(results, list):
            return []

        if active_only:
            active = [
                w for w in results
                if str(w.get("status", "")).lower() == "active"
            ]
            return active if active else results
        return results

    async def list_campaigns(
        self,
        website_id: int,
        connection_status: Optional[str] = "active",
        limit: int = 500,
    ) -> list[dict[str, Any]]:
        """Lists affiliate campaigns available for a given ad space (`w_id`)."""
        params: dict[str, Any] = {"limit": limit}
        if connection_status:
            params["connection_status"] = connection_status
        payload = await self._request(
            "GET",
            f"/advcampaigns/website/{int(website_id)}/",
            params=params,
        )
        results = payload.get("results", []) if isinstance(payload, dict) else payload
        return results if isinstance(results, list) else []

    async def find_aliexpress_campaign(
        self,
        website_id: Optional[int] = None,
    ) -> tuple[int, dict[str, Any]]:
        """
        Finds the connected AliExpress campaign for an active ad space.
        Returns `(website_id, campaign_dict)`.
        """
        resolved_w_id = website_id or self._cached_website_id
        if not resolved_w_id:
            websites = await self.list_websites(active_only=True)
            if not websites:
                raise AdmitadError("No active Admitad ad spaces (websites) found.")
            resolved_w_id = int(websites[0]["id"])
            self._cached_website_id = resolved_w_id

        campaigns = await self.list_campaigns(resolved_w_id, connection_status="active")
        if not campaigns:
            campaigns = await self.list_campaigns(resolved_w_id, connection_status=None)

        aliexpress_matches = [
            c for c in campaigns
            if "aliexpress" in str(c.get("name", "")).lower()
            or "aliexpress" in str(c.get("site_url", "")).lower()
        ]
        if not aliexpress_matches:
            raise AdmitadError(
                f"No AliExpress campaign found for Admitad ad space {resolved_w_id}."
            )

        # Prefer active/connected campaigns with a valid gotolink
        def _score(c: dict[str, Any]) -> tuple[int, int, int]:
            conn_active = 1 if str(c.get("connection_status", "")).lower() == "active" else 0
            status_active = 1 if str(c.get("status", "")).lower() == "active" else 0
            has_gotolink = 1 if c.get("gotolink") else 0
            return (conn_active, status_active, has_gotolink)

        best = max(aliexpress_matches, key=_score)
        self._cached_website_id = int(resolved_w_id)
        self._cached_campaign_id = int(best["id"])
        return int(resolved_w_id), best

    async def find_shein_campaign(
        self,
        website_id: Optional[int] = None,
    ) -> tuple[int, dict[str, Any]]:
        """
        Finds the connected SHEIN campaign across active Admitad ad spaces
        (prioritizing `website_id` / `ADMITAD_SHEIN_WEBSITE_ID`, then scanning all
        other active ad spaces automatically). Returns `(website_id, campaign_dict)`.
        """
        candidate_ids: list[int] = []
        shein_pref = getattr(settings, "ADMITAD_SHEIN_WEBSITE_ID", None)
        for wid in (website_id, shein_pref, self._cached_website_id):
            if wid and int(wid) not in candidate_ids:
                candidate_ids.append(int(wid))

        if not website_id:
            try:
                websites = await self.list_websites(active_only=True)
                for w in websites:
                    wid = int(w["id"])
                    if wid not in candidate_ids:
                        candidate_ids.append(wid)
            except AdmitadError:
                pass

        if not candidate_ids:
            raise AdmitadError("No active Admitad ad spaces (websites) found.")

        for wid in candidate_ids:
            try:
                campaigns = await self.list_campaigns(wid, connection_status="active")
            except AdmitadError:
                continue
            shein_matches = [
                c for c in campaigns
                if str(c.get("connection_status", "")).lower() == "active"
                and (
                    "shein" in str(c.get("name", "")).lower()
                    or "shein" in str(c.get("site_url", "")).lower()
                )
            ]
            if shein_matches:
                best = max(
                    shein_matches,
                    key=lambda c: (
                        1 if c.get("allow_deeplink") else 0,
                        1 if c.get("gotolink") else 0,
                    ),
                )
                self._cached_shein_campaign_id = int(best["id"])
                return int(wid), best

        raise AdmitadError(
            f"SHEIN campaign is not connected/active on any Admitad ad space yet (checked {candidate_ids})."
        )

    async def generate_shein_deeplink(
        self,
        product_url: str,
        website_id: Optional[int] = None,
        campaign_id: Optional[int] = None,
        subid: Optional[str] = None,
    ) -> str:
        """
        Generates an Admitad affiliate deeplink for a SHEIN product or page URL.
        Always verifies active campaign connection via `find_shein_campaign` when
        no explicit `campaign_id` override is passed.
        """
        if not product_url or not is_shein_url(product_url):
            raise AdmitadError("product_url must be a valid SHEIN URL.")

        target_url = clean_shein_url(product_url)
        w_id = website_id or self._cached_website_id
        c_id = campaign_id
        if not c_id or not w_id:
            discovered_w_id, campaign = await self.find_shein_campaign(website_id=w_id)
            w_id = w_id or discovered_w_id
            c_id = c_id or int(campaign["id"])

        return await self.generate_deeplink(
            product_url=target_url,
            website_id=w_id,
            campaign_id=c_id,
            subid=subid,
        )

    async def generate_deeplinks(
        self,
        product_urls: list[str],
        website_id: Optional[int] = None,
        campaign_id: Optional[int] = None,
        subid: Optional[str] = None,
    ) -> list[Optional[str]]:
        """
        Generates multiple Admitad affiliate deeplinks in a single HTTP request via:
        `GET /deeplink/{w_id}/advcampaign/{c_id}/?ulp=...&ulp=...`
        """
        cleaned = [u.strip() for u in product_urls if u and u.strip()]
        if not cleaned:
            return []

        w_id = website_id or self._cached_website_id
        c_id = campaign_id or self._cached_campaign_id

        if not w_id or not c_id:
            discovered_w_id, campaign = await self.find_aliexpress_campaign(website_id=w_id)
            w_id = w_id or discovered_w_id
            c_id = c_id or int(campaign["id"])

        params: list[tuple[str, str]] = [("ulp", u) for u in cleaned]
        if subid:
            params.append(("subid", subid))

        payload = await self._request(
            "GET",
            f"/deeplink/{int(w_id)}/advcampaign/{int(c_id)}/",
            params=params,
        )

        links: list[Optional[str]] = []
        if isinstance(payload, list):
            for item in payload:
                if isinstance(item, str) and item.strip():
                    links.append(item.strip())
                elif isinstance(item, dict) and item.get("link"):
                    links.append(str(item["link"]).strip())
                else:
                    links.append(None)
        elif isinstance(payload, dict) and payload.get("link"):
            links.append(str(payload["link"]).strip())

        return links

    async def generate_deeplink(
        self,
        product_url: str,
        website_id: Optional[int] = None,
        campaign_id: Optional[int] = None,
        subid: Optional[str] = None,
    ) -> str:
        """
        Generates an Admitad affiliate deeplink via:
        `GET /deeplink/{w_id}/advcampaign/{c_id}/?ulp=...`
        """
        if not product_url or not product_url.strip():
            raise AdmitadError("product_url must be a non-empty URL.")

        links = await self.generate_deeplinks(
            [product_url],
            website_id=website_id,
            campaign_id=campaign_id,
            subid=subid,
        )
        if links and links[0]:
            return links[0]

        raise AdmitadError("Admitad deeplink response did not contain a generated link.")

    async def get_balance(self, extended: bool = False) -> list[dict[str, Any]]:
        """Fetches current Admitad account balance/stats from `/me/balance/`."""
        path = "/me/balance/extended/" if extended else "/me/balance/"
        payload = await self._request("GET", path)
        if isinstance(payload, list):
            return payload
        if isinstance(payload, dict):
            results = payload.get("results")
            if isinstance(results, list):
                return results
            return [payload]
        return []


_default_admitad_client: Optional[AdmitadClient] = None


def get_default_admitad_client() -> AdmitadClient:
    global _default_admitad_client
    if _default_admitad_client is None:
        _default_admitad_client = AdmitadClient()
    return _default_admitad_client


async def list_admitad_websites(
    active_only: bool = True,
    client: Optional[AdmitadClient] = None,
) -> list[dict[str, Any]]:
    """Helper to list active Admitad ad spaces (`/websites/`)."""
    return await (client or get_default_admitad_client()).list_websites(active_only=active_only)


async def find_admitad_aliexpress_campaign(
    website_id: Optional[int] = None,
    client: Optional[AdmitadClient] = None,
) -> tuple[int, dict[str, Any]]:
    """Helper to find the AliExpress campaign ID for an active ad space."""
    return await (client or get_default_admitad_client()).find_aliexpress_campaign(
        website_id=website_id
    )


async def generate_admitad_deeplink(
    product_url: str,
    website_id: Optional[int] = None,
    campaign_id: Optional[int] = None,
    subid: Optional[str] = None,
    client: Optional[AdmitadClient] = None,
) -> str:
    """Helper to generate an Admitad affiliate deeplink for an AliExpress product URL."""
    return await (client or get_default_admitad_client()).generate_deeplink(
        product_url=product_url,
        website_id=website_id,
        campaign_id=campaign_id,
        subid=subid,
    )


async def get_admitad_balance(
    extended: bool = False,
    client: Optional[AdmitadClient] = None,
) -> list[dict[str, Any]]:
    """Helper to fetch Admitad account balance/stats (`/me/balance/`)."""
    return await (client or get_default_admitad_client()).get_balance(extended=extended)


async def find_admitad_shein_campaign(
    website_id: Optional[int] = None,
    client: Optional[AdmitadClient] = None,
) -> tuple[int, dict[str, Any]]:
    """Helper to find the connected SHEIN campaign for an active Admitad ad space."""
    return await (client or get_default_admitad_client()).find_shein_campaign(
        website_id=website_id
    )


async def generate_admitad_shein_deeplink(
    product_url: str,
    website_id: Optional[int] = None,
    campaign_id: Optional[int] = None,
    subid: Optional[str] = None,
    client: Optional[AdmitadClient] = None,
) -> str:
    """Helper to generate an Admitad affiliate deeplink for a SHEIN URL."""
    return await (client or get_default_admitad_client()).generate_shein_deeplink(
        product_url=product_url,
        website_id=website_id,
        campaign_id=campaign_id,
        subid=subid,
    )
