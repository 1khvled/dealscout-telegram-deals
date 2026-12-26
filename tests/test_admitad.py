import base64
import logging
from urllib.parse import parse_qs

import httpx
import pytest

from app.aliexpress.admitad import (
    AdmitadAuthError,
    AdmitadClient,
    AdmitadError,
    find_admitad_aliexpress_campaign,
    generate_admitad_deeplink,
    get_admitad_balance,
    list_admitad_websites,
)
from app.aliexpress.affiliate import (
    AdmitadProvider,
    AffiliateService,
    DirectAffiliateProvider,
    PortalsApiAffiliateProvider,
)
from app.config.settings import settings


def _make_basic(client_id: str, client_secret: str) -> str:
    raw = f"{client_id}:{client_secret}".encode("utf-8")
    return "Basic " + base64.b64encode(raw).decode("ascii")


@pytest.mark.asyncio
async def test_oauth2_client_credentials_basic_auth_and_caching():
    token_calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal token_calls
        if request.url.path == "/token/":
            token_calls += 1
            assert request.method == "POST"
            assert request.headers["Authorization"] == _make_basic("cid_123", "csec_456")
            body = parse_qs(request.content.decode("utf-8"))
            assert body["grant_type"] == ["client_credentials"]
            assert body["client_id"] == ["cid_123"]
            assert "websites" in body["scope"][0]
            assert "deeplink_generator" in body["scope"][0]
            assert "private_data_balance" in body["scope"][0]
            return httpx.Response(
                200,
                json={
                    "access_token": "tok_initial_secret",
                    "refresh_token": "ref_initial_secret",
                    "expires_in": 3600,
                    "token_type": "bearer",
                },
            )
        if request.url.path == "/me/balance/":
            assert request.headers["Authorization"] == "Bearer tok_initial_secret"
            return httpx.Response(200, json=[{"currency": "USD", "balance": "42.50"}])
        return httpx.Response(404)

    client = AdmitadClient(
        client_id="cid_123",
        client_secret="csec_456",
        transport=httpx.MockTransport(handler),
    )

    bal1 = await client.get_balance()
    bal2 = await client.get_balance()

    assert token_calls == 1
    assert bal1 == [{"currency": "USD", "balance": "42.50"}]
    assert bal2 == bal1


@pytest.mark.asyncio
async def test_oauth2_auto_refresh_before_expiry_uses_refresh_token():
    grant_types: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/token/":
            body = parse_qs(request.content.decode("utf-8"))
            grant = body["grant_type"][0]
            grant_types.append(grant)
            if grant == "client_credentials":
                return httpx.Response(
                    200,
                    json={
                        "access_token": "tok_1",
                        "refresh_token": "ref_1",
                        "expires_in": 10,
                    },
                )
            if grant == "refresh_token":
                assert body["client_id"] == ["cid_123"]
                assert body["client_secret"] == ["csec_456"]
                assert body["refresh_token"] == ["ref_1"]
                return httpx.Response(
                    200,
                    json={
                        "access_token": "tok_2",
                        "refresh_token": "ref_2",
                        "expires_in": 3600,
                    },
                )
        return httpx.Response(404)

    # refresh_buffer_seconds=60 means expires_in=10 is immediately considered near-expiry on next call
    client = AdmitadClient(
        client_id="cid_123",
        client_secret="csec_456",
        refresh_buffer_seconds=60,
        transport=httpx.MockTransport(handler),
    )

    t1 = await client.get_access_token()
    t2 = await client.get_access_token()
    t3 = await client.get_access_token()

    assert t1 == "tok_1"
    assert t2 == "tok_2"
    assert t3 == "tok_2"
    assert grant_types == ["client_credentials", "refresh_token"]


@pytest.mark.asyncio
async def test_oauth2_refresh_token_failure_falls_back_to_client_credentials():
    grant_types: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/token/":
            body = parse_qs(request.content.decode("utf-8"))
            grant = body["grant_type"][0]
            grant_types.append(grant)
            if grant == "refresh_token":
                return httpx.Response(400, json={"error": "invalid_grant"})
            return httpx.Response(
                200,
                json={
                    "access_token": f"tok_{len(grant_types)}",
                    "refresh_token": "ref_bad",
                    "expires_in": 3600,
                },
            )
        return httpx.Response(404)

    client = AdmitadClient(
        client_id="cid_123",
        client_secret="csec_456",
        transport=httpx.MockTransport(handler),
    )

    t1 = await client.get_access_token()
    # Force refresh -> tries refresh_token (400), falls back to client_credentials
    t2 = await client.get_access_token(force_refresh=True)

    assert t1 == "tok_1"
    assert t2 == "tok_3"
    assert grant_types == ["client_credentials", "refresh_token", "client_credentials"]


@pytest.mark.asyncio
async def test_api_401_triggers_single_token_refresh_and_retry():
    balance_calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal balance_calls
        if request.url.path == "/token/":
            body = parse_qs(request.content.decode("utf-8"))
            if body["grant_type"] == ["client_credentials"]:
                return httpx.Response(
                    200,
                    json={"access_token": "tok_stale", "refresh_token": "ref_ok", "expires_in": 3600},
                )
            return httpx.Response(
                200,
                json={"access_token": "tok_fresh", "refresh_token": "ref_ok2", "expires_in": 3600},
            )
        if request.url.path == "/me/balance/":
            balance_calls += 1
            if request.headers["Authorization"] == "Bearer tok_stale":
                return httpx.Response(401, json={"error": "invalid_token"})
            assert request.headers["Authorization"] == "Bearer tok_fresh"
            return httpx.Response(200, json=[{"currency": "EUR", "balance": "19.99"}])
        return httpx.Response(404)

    client = AdmitadClient(
        client_id="cid_123",
        client_secret="csec_456",
        transport=httpx.MockTransport(handler),
    )
    balance = await get_admitad_balance(client=client)
    assert balance_calls == 2
    assert balance == [{"currency": "EUR", "balance": "19.99"}]


@pytest.mark.asyncio
async def test_websites_campaign_discovery_and_deeplink_generation(monkeypatch):
    monkeypatch.setattr(settings, "ADMITAD_WEBSITE_ID", None)
    monkeypatch.setattr(settings, "ADMITAD_CAMPAIGN_ID", None)

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/token/":
            return httpx.Response(
                200,
                json={"access_token": "tok_ok", "expires_in": 3600},
            )
        if request.url.path == "/websites/":
            return httpx.Response(
                200,
                json={
                    "results": [
                        {"id": 1001, "name": "Old Site", "status": "suspended"},
                        {"id": 2002, "name": "DealScout Telegram", "status": "active"},
                    ]
                },
            )
        if request.url.path == "/advcampaigns/website/2002/":
            return httpx.Response(
                200,
                json={
                    "results": [
                        {"id": 999, "name": "Other Store", "connection_status": "active", "status": "active"},
                        {
                            "id": 6115,
                            "name": "AliExpress WW",
                            "connection_status": "active",
                            "status": "active",
                            "gotolink": "https://rzekl.com/g/example/",
                        },
                    ]
                },
            )
        if request.url.path == "/deeplink/2002/advcampaign/6115/":
            assert request.url.params["ulp"] == "https://www.aliexpress.com/item/1005006382910245.html"
            return httpx.Response(
                200,
                json=[
                    {
                        "link": "https://rzekl.com/g/example/?ulp=https%3A%2F%2Fwww.aliexpress.com%2Fitem%2F1005006382910245.html",
                        "is_affiliate_product": True,
                    }
                ],
            )
        return httpx.Response(404)

    client = AdmitadClient(
        client_id="cid_123",
        client_secret="csec_456",
        transport=httpx.MockTransport(handler),
    )

    websites = await list_admitad_websites(active_only=True, client=client)
    assert len(websites) == 1
    assert websites[0]["id"] == 2002

    w_id, campaign = await find_admitad_aliexpress_campaign(client=client)
    assert w_id == 2002
    assert campaign["id"] == 6115

    deeplink = await generate_admitad_deeplink(
        "https://www.aliexpress.com/item/1005006382910245.html",
        client=client,
    )
    assert deeplink.startswith("https://rzekl.com/g/example/")
    assert "1005006382910245" in deeplink


@pytest.mark.asyncio
async def test_deeplink_handles_string_list_response_format():
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/token/":
            return httpx.Response(200, json={"access_token": "tok_ok", "expires_in": 3600})
        if request.url.path == "/deeplink/2002/advcampaign/6115/":
            return httpx.Response(200, json=["https://ad.admitad.com/g/abc123/?ulp=test"])
        return httpx.Response(404)

    client = AdmitadClient(
        client_id="cid_123",
        client_secret="csec_456",
        website_id=2002,
        campaign_id=6115,
        transport=httpx.MockTransport(handler),
    )
    link = await client.generate_deeplink("https://www.aliexpress.com/item/1005006382910245.html")
    assert link == "https://ad.admitad.com/g/abc123/?ulp=test"


@pytest.mark.asyncio
async def test_credentials_and_tokens_are_never_logged_or_leaked(caplog):
    secret_id = "SUPER_SECRET_CLIENT_ID_999"
    secret_key = "SUPER_SECRET_CLIENT_SECRET_999"
    secret_tok = "SUPER_SECRET_ACCESS_TOKEN_999"

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/token/":
            return httpx.Response(401, json={"error": "invalid_client", "detail": secret_key})
        return httpx.Response(404)

    client = AdmitadClient(
        client_id=secret_id,
        client_secret=secret_key,
        transport=httpx.MockTransport(handler),
    )

    with caplog.at_level(logging.DEBUG):
        with pytest.raises(AdmitadAuthError) as exc_info:
            await client.get_access_token()

    error_text = str(exc_info.value)
    log_text = caplog.text
    for sensitive in (secret_id, secret_key, secret_tok):
        assert sensitive not in error_text
        assert sensitive not in log_text


@pytest.mark.asyncio
async def test_admitad_provider_generates_link_and_falls_back_on_error():
    def ok_handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/token/":
            return httpx.Response(200, json={"access_token": "tok_ok", "expires_in": 3600})
        if request.url.path == "/deeplink/2002/advcampaign/6115/":
            return httpx.Response(200, json=[{"link": "https://ad.admitad.com/g/ali/?ulp=ok"}])
        return httpx.Response(404)

    ok_client = AdmitadClient(
        client_id="cid",
        client_secret="csec",
        website_id=2002,
        campaign_id=6115,
        transport=httpx.MockTransport(ok_handler),
    )
    provider = AdmitadProvider(client=ok_client, tracking_id="fallback_track")
    url = "https://www.aliexpress.com/item/1005006382910245.html"
    assert await provider.generate_link(url, "1005006382910245") == "https://ad.admitad.com/g/ali/?ulp=ok"

    # Error path falls back to backup_provider (e.g. Portals API), then DirectAffiliateProvider
    def err_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(500, json={"error": "server_error"})

    err_client = AdmitadClient(
        client_id="cid",
        client_secret="csec",
        website_id=2002,
        campaign_id=6115,
        transport=httpx.MockTransport(err_handler),
    )

    class DummyBackupProvider:
        async def generate_link(self, product_url, product_id=None, deal_type="coin"):
            return "https://s.click.aliexpress.com/e/_backup123"

    backup_provider = AdmitadProvider(
        client=err_client,
        tracking_id="fallback_track",
        backup_provider=DummyBackupProvider(),
    )
    assert await backup_provider.generate_link(url, "1005006382910245") == "https://s.click.aliexpress.com/e/_backup123"

    # Without backup provider (or if backup fails), falls back to DirectAffiliateProvider
    class FailingBackupProvider:
        async def generate_link(self, product_url, product_id=None, deal_type="coin"):
            raise RuntimeError("portals down")

    err_provider = AdmitadProvider(
        client=err_client,
        tracking_id="fallback_track",
        backup_provider=FailingBackupProvider(),
    )
    fallback_link = await err_provider.generate_link(url, "1005006382910245")
    assert "aff_fcid=fallback_track" in fallback_link
    assert "1005006382910245" in fallback_link


@pytest.mark.asyncio
async def test_batch_deeplinks_and_ensure_affiliate_admitad_support():
    from api.coin_bot import ensure_affiliate

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/token/":
            return httpx.Response(200, json={"access_token": "tok_ok", "expires_in": 3600})
        if request.url.path == "/deeplink/3024533/advcampaign/6115/":
            ulps = request.url.params.get_list("ulp")
            assert len(ulps) == 2
            return httpx.Response(
                200,
                json=[
                    {"link": "https://rzekl.com/g/abc/?ulp=1", "is_affiliate_product": True},
                    {"link": "https://rzekl.com/g/abc/?ulp=2", "is_affiliate_product": True},
                ],
            )
        return httpx.Response(404)

    client = AdmitadClient(
        client_id="cid",
        client_secret="csec",
        website_id=3024533,
        campaign_id=6115,
        transport=httpx.MockTransport(handler),
    )
    links = await client.generate_deeplinks([
        "https://www.aliexpress.com/item/1.html",
        "https://www.aliexpress.com/item/2.html",
    ])
    assert links == ["https://rzekl.com/g/abc/?ulp=1", "https://rzekl.com/g/abc/?ulp=2"]
    assert ensure_affiliate(links[0]) == links[0]


def test_dual_link_caption_format_and_validation():
    from app.ai.generator import format_competitor_to_lody_1to1, format_deal_link_line
    from app.ai.validator import caption_validator

    admitad_url = "https://rzekl.com/g/abc/?ulp=https%3A%2F%2Fm.aliexpress.com%2Fp%2Fcoin-index%2Findex.html%3FproductIds%3D1005011778621042"
    portals_url = "https://s.click.aliexpress.com/e/_c44jdvGQ"

    link_block = format_deal_link_line(admitad_url, portals_url)
    assert '<a href="https://rzekl.com/g/abc/' in link_block
    assert "اضغط هنا للشراء من AliExpress 🛒" in link_block
    assert f"\nرابط بديل {portals_url}" in link_block

    raw_post = "تخفيض ممتاز لـ AMD Ryzen 7 5700X\nالسعر : 108.67$\nرابط https://s.click.aliexpress.com/e/_old\nخصم النقاط"
    caption = format_competitor_to_lody_1to1(
        raw_text=raw_post,
        affiliate_url=admitad_url,
        extracted_title="AMD Ryzen 7 5700X",
        usd_price=108.67,
        eur_price=99.98,
        backup_affiliate_url=portals_url,
    )
    assert "اضغط هنا للشراء من AliExpress 🛒" in caption
    assert f"رابط بديل {portals_url}" in caption

    res = caption_validator.validate(
        caption=caption,
        expected_title="AMD Ryzen 7 5700X",
        expected_usd_price=108.67,
        expected_eur_price=99.98,
        expected_affiliate_url=admitad_url,
        expected_points=True,
    )
    assert res.approved, f"Validation failed: {res.errors}"


def test_affiliate_service_provider_selection_preserves_existing_providers(monkeypatch):
    # 1. Explicit admitad provider when credentials exist
    monkeypatch.setattr(settings, "ALIEXPRESS_AFFILIATE_PROVIDER", "admitad")
    monkeypatch.setattr(settings, "ADMITAD_CLIENT_ID", "cid")
    monkeypatch.setattr(settings, "ADMITAD_CLIENT_SECRET", "csec")
    svc_admitad = AffiliateService()
    assert isinstance(svc_admitad.provider, AdmitadProvider)

    # 2. Existing portals provider remains untouched when provider != admitad
    monkeypatch.setattr(settings, "ALIEXPRESS_AFFILIATE_PROVIDER", "portals")
    monkeypatch.setattr(settings, "ALIEXPRESS_AFFILIATE_APP_KEY", "app_key")
    monkeypatch.setattr(settings, "ALIEXPRESS_AFFILIATE_APP_SECRET", "app_secret")
    svc_portals = AffiliateService()
    assert isinstance(svc_portals.provider, PortalsApiAffiliateProvider)

    # 3. Direct fallback when no keys are configured
    monkeypatch.setattr(settings, "ALIEXPRESS_AFFILIATE_APP_KEY", None)
    monkeypatch.setattr(settings, "ALIEXPRESS_AFFILIATE_APP_SECRET", None)
    monkeypatch.setattr(settings, "ALIEXPRESS_CUSTOM_AFFILIATE_PREFIX", None)
    svc_direct = AffiliateService()
    assert isinstance(svc_direct.provider, DirectAffiliateProvider)


@pytest.mark.asyncio
async def test_shein_url_detection_and_admitad_deeplink():
    from app.aliexpress.admitad import is_shein_url, clean_shein_url

    assert is_shein_url("https://www.shein.com/Dress-p-12345.html?utm_source=test")
    assert is_shein_url("https://fr.shein.com/Item-p-999.html")
    assert is_shein_url("https://onelink.shein.com/3/abcd1234")
    assert not is_shein_url("https://www.aliexpress.com/item/12345.html")
    assert not is_shein_url("https://fakeshein.com/item")

    cleaned = clean_shein_url("https://www.shein.com/Dress-p-12345.html?utm_source=x&goods_id=12345#top")
    assert "utm_source" not in cleaned
    assert "goods_id=12345" in cleaned

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/token/":
            return httpx.Response(200, json={"access_token": "tok_s", "expires_in": 3600})
        if request.url.path == "/advcampaigns/website/3024533/":
            return httpx.Response(
                200,
                json={
                    "results": [
                        {
                            "id": 15855,
                            "name": "SHEIN Many GEOs",
                            "site_url": "https://www.shein.com/",
                            "connection_status": "active",
                            "allow_deeplink": True,
                            "gotolink": "https://rzekl.com/g/shein_base/",
                        }
                    ]
                },
            )
        if request.url.path == "/deeplink/3024533/advcampaign/15855/":
            assert request.url.params.get("ulp") == "https://www.shein.com/Dress-p-12345.html?goods_id=12345"
            assert request.url.params.get("subid") == "coinbot_shein"
            return httpx.Response(200, json=["https://rzekl.com/g/shein_base/?ulp=encoded"])
        return httpx.Response(404)

    client = AdmitadClient(
        client_id="cid",
        client_secret="csec",
        website_id=3024533,
        transport=httpx.MockTransport(handler),
    )
    link = await client.generate_shein_deeplink(
        "https://www.shein.com/Dress-p-12345.html?utm_source=x&goods_id=12345",
        subid="coinbot_shein",
    )
    assert link == "https://rzekl.com/g/shein_base/?ulp=encoded"


@pytest.mark.asyncio
async def test_coin_bot_shein_response_connected_and_pending(monkeypatch):
    from api import coin_bot
    from app.aliexpress import admitad

    async def fake_ok(url, subid=None, **kwargs):
        return "https://rzekl.com/g/shein_ok/?ulp=123"

    monkeypatch.setattr(admitad, "generate_admitad_shein_deeplink", fake_ok)
    res_ar = await coin_bot.generate_shein_affiliate_response("https://www.shein.com/p-1.html", lang="ar")
    assert "https://rzekl.com/g/shein_ok/?ulp=123" in res_ar["text"]
    assert res_ar["reply_markup"]["inline_keyboard"][0][0]["url"] == "https://rzekl.com/g/shein_ok/?ulp=123"

    async def fake_not_connected(url, subid=None, **kwargs):
        raise AdmitadError("SHEIN campaign is not connected to Admitad ad space 3024533 yet.")

    monkeypatch.setattr(admitad, "generate_admitad_shein_deeplink", fake_not_connected)
    res_admin = await coin_bot.generate_shein_affiliate_response(
        "https://www.shein.com/p-1.html", lang="ar", is_user_admin=True
    )
    assert "15855" in res_admin["text"]
    assert "Admitad" in res_admin["text"]

    res_user = await coin_bot.generate_shein_affiliate_response(
        "https://www.shein.com/p-1.html", lang="fr", is_user_admin=False
    )
    assert "15855" not in res_user["text"]
    assert "activation" in res_user["text"].lower()

