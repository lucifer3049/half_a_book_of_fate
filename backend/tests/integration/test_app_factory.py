"""T069: `create_app()` wiring (FR-035; SPEC-004, SPEC-011, SPEC-013; R-09, R-17).

Red is confirmed together with T083 (Phase 2F) — `hbof.main` does not exist before then.
The readiness state is driven directly through `app.state.ready` (research R-17), so
the factory tests never run the lifespan and never need the ephemeris file. The
lifespan tests at the end (added in Phase 2F for T086) run it: it builds the service
from the verified ephemeris (fail-fast otherwise), or uses an injected one, and flips
`app.state.ready`.
"""

from __future__ import annotations

import ipaddress
import logging
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from starlette.middleware.cors import CORSMiddleware

from hbof.shared.config import AppSettings, Environment
from hbof.shared.http.access_log import ACCESS_LOGGER_NAME, AccessLogMiddleware
from hbof.shared.http.body_limit import BodyLimitMiddleware
from hbof.shared.http.https_guard import HttpsGuardMiddleware
from hbof.shared.http.origin_guard import OriginGuardMiddleware
from hbof.shared.http.rate_limit import RateLimitMiddleware
from hbof.shared.http.security_headers import SecurityHeadersMiddleware
from hbof.shared.http.trusted_proxy import TrustedProxyMiddleware
from tests.conftest import real_ephemeris_path

ALLOWED_ORIGIN = "https://app.example.com"
SECURITY_HEADERS = {
    "x-content-type-options": "nosniff",
    "referrer-policy": "no-referrer",
    "content-security-policy": "default-src 'none'; frame-ancestors 'none'",
}


def _dev_settings(**overrides: object) -> AppSettings:
    base: dict[str, object] = {
        "env": Environment.DEVELOPMENT,
        "cors_allowed_origins": (ALLOWED_ORIGIN,),
    }
    base.update(overrides)
    return AppSettings(**base)


def create_app(settings: AppSettings) -> FastAPI:
    # Imported lazily: `hbof.main` and the `hbof.calendar` exports only appear in Phase
    # 2F (T083/T085). Until then each test fails on its own instead of aborting the
    # collection of the whole suite.
    from hbof.main import create_app as factory

    return factory(settings)


def _calendar_rule_version() -> str:
    from hbof.calendar import CALENDAR_RULE_VERSION

    return CALENDAR_RULE_VERSION


def _ready_app(settings: AppSettings) -> FastAPI:
    app = create_app(settings)
    app.state.ready = True
    return app


def _assert_security_headers(headers: dict[str, str]) -> None:
    for name, value in SECURITY_HEADERS.items():
        assert headers.get(name) == value, name
    assert headers.get("x-request-id")


# --- docs pages -----------------------------------------------------------------------


@pytest.mark.parametrize("path", ["/docs", "/redoc", "/openapi.json"])
def test_production_disables_docs(path: str) -> None:
    app = _ready_app(AppSettings(env=Environment.PRODUCTION))
    client = TestClient(app, base_url="https://testserver")
    response = client.get(path)
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "API_NOT_FOUND"


def test_development_keeps_docs() -> None:
    client = TestClient(_ready_app(_dev_settings()))
    assert client.get("/docs").status_code == 200


# --- /healthz -------------------------------------------------------------------------


def test_healthz_ready_returns_status_and_rule_version() -> None:
    client = TestClient(_ready_app(_dev_settings()))
    response = client.get("/healthz")
    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "calendar_rule_version": _calendar_rule_version(),
    }
    assert response.headers["cache-control"] == "no-store"
    _assert_security_headers(dict(response.headers))


@pytest.mark.parametrize("ready", [False, None])
def test_healthz_not_ready_or_shutting_down_is_503(ready: bool | None) -> None:
    app = create_app(_dev_settings())
    if ready is not None:
        app.state.ready = ready  # e.g. graceful shutdown flips it back to False
    response = TestClient(app).get("/healthz")
    assert response.status_code == 503
    error = response.json()["error"]
    assert error["code"] == "API_SERVICE_UNAVAILABLE"
    assert error["details"] == {}
    assert response.headers["cache-control"] == "no-store"


# --- middleware onion (outer → inner) -------------------------------------------------


def test_full_middleware_onion_order_is_locked() -> None:
    app = create_app(_dev_settings())
    assert [m.cls for m in app.user_middleware] == [
        AccessLogMiddleware,
        SecurityHeadersMiddleware,
        TrustedProxyMiddleware,
        HttpsGuardMiddleware,
        OriginGuardMiddleware,
        CORSMiddleware,
        RateLimitMiddleware,
        BodyLimitMiddleware,
    ]


def test_calendar_prefix_body_limit_is_4_kib() -> None:
    client = TestClient(_ready_app(_dev_settings()))
    response = client.post(
        "/api/v1/calendar/birth-moment",
        content=b"{" + b" " * (4 * 1024) + b"}",
        headers={"content-type": "application/json"},
    )
    assert response.status_code == 413
    assert response.json()["error"]["code"] == "API_PAYLOAD_TOO_LARGE"
    _assert_security_headers(dict(response.headers))


def test_unmatched_404_gets_headers_and_access_log(
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.INFO, logger=ACCESS_LOGGER_NAME)
    client = TestClient(_ready_app(_dev_settings()))
    response = client.get("/no-such-route/canary_segment_77")
    assert response.status_code == 404
    _assert_security_headers(dict(response.headers))
    assert response.headers["cache-control"] == "no-store"
    records = [r for r in caplog.records if r.name == ACCESS_LOGGER_NAME]
    assert [r.__dict__["route"] for r in records] == ["<unmatched>"]
    assert records[0].__dict__["request_id"] == response.headers["x-request-id"]


# --- Origin guard vs CORS -------------------------------------------------------------


@pytest.mark.parametrize("origin", ["null", "https://evil.example.net"])
def test_disallowed_preflight_is_403_json_not_cors_400(origin: str) -> None:
    client = TestClient(_ready_app(_dev_settings()))
    response = client.options(
        "/api/v1/calendar/birth-moment",
        headers={
            "Origin": origin,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        },
    )
    assert response.status_code == 403
    assert response.headers["content-type"].startswith("application/json")
    assert response.json()["error"]["code"] == "API_ORIGIN_NOT_ALLOWED"
    assert "access-control-allow-origin" not in response.headers
    _assert_security_headers(dict(response.headers))


def test_allowed_origin_keeps_cors_header_on_429() -> None:
    client = TestClient(
        _ready_app(_dev_settings(rate_limit_burst=1, rate_limit_per_minute=1))
    )
    headers = {"Origin": ALLOWED_ORIGIN}
    first = client.get("/no-such-route", headers=headers)
    assert first.status_code == 404
    limited = client.get("/no-such-route", headers=headers)
    assert limited.status_code == 429
    assert limited.json()["error"]["code"] == "CAL_RATE_LIMITED"
    assert int(limited.headers["retry-after"]) >= 1
    assert limited.headers["access-control-allow-origin"] == ALLOWED_ORIGIN
    _assert_security_headers(dict(limited.headers))


def test_allowed_preflight_does_not_consume_rate_limit() -> None:
    client = TestClient(
        _ready_app(_dev_settings(rate_limit_burst=1, rate_limit_per_minute=1))
    )
    for _ in range(3):
        preflight = client.options(
            "/api/v1/calendar/birth-moment",
            headers={
                "Origin": ALLOWED_ORIGIN,
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "content-type",
            },
        )
        assert preflight.status_code == 200
        assert preflight.headers["access-control-allow-origin"] == ALLOWED_ORIGIN
    assert (
        client.get("/no-such-route", headers={"Origin": ALLOWED_ORIGIN}).status_code
        == 404
    )


# --- HTTPS guard + trusted proxy ------------------------------------------------------


def test_production_plain_http_is_403() -> None:
    client = TestClient(_ready_app(AppSettings(env=Environment.PRODUCTION)))
    response = client.get("/api/v1/calendar/birth-moment")
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "API_HTTPS_REQUIRED"
    _assert_security_headers(dict(response.headers))
    assert "strict-transport-security" in response.headers


def test_production_plain_http_healthz_is_exempt_for_container_healthcheck() -> None:
    # Owner decision 2026-12-16: T161's in-container HEALTHCHECK probes plain-HTTP
    # /healthz; it carries no personal data. HSTS is still attached.
    client = TestClient(_ready_app(AppSettings(env=Environment.PRODUCTION)))
    response = client.get("/healthz")
    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "calendar_rule_version": _calendar_rule_version(),
    }
    _assert_security_headers(dict(response.headers))
    assert "strict-transport-security" in response.headers


def test_production_https_via_trusted_proxy_is_served_with_hsts() -> None:
    settings = AppSettings(
        env=Environment.PRODUCTION,
        trusted_proxies=(ipaddress.ip_network("10.0.0.0/8"),),
    )
    client = TestClient(_ready_app(settings), client=("10.0.0.1", 40000))
    # A non-exempt path: passing the guard means reaching routing (404), not 403.
    response = client.get("/no-such-route", headers={"X-Forwarded-Proto": "https"})
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "API_NOT_FOUND"
    assert "strict-transport-security" in response.headers


def test_production_forwarded_proto_from_untrusted_peer_is_ignored() -> None:
    settings = AppSettings(
        env=Environment.PRODUCTION,
        trusted_proxies=(ipaddress.ip_network("10.0.0.0/8"),),
    )
    client = TestClient(_ready_app(settings), client=("192.0.2.77", 40000))
    response = client.get(
        "/api/v1/calendar/birth-moment", headers={"X-Forwarded-Proto": "https"}
    )
    assert response.status_code == 403


# --- lifespan: service wiring and readiness (T086; R-17, SPEC-011) --------------------


def test_lifespan_builds_the_service_and_flips_readiness() -> None:
    from hbof.calendar import CalendarService

    app = create_app(_dev_settings(ephemeris_path=real_ephemeris_path()))
    with TestClient(app) as client:
        assert isinstance(app.state.calendar_service, CalendarService)
        assert client.get("/healthz").status_code == 200
    # Shut down: readiness is withdrawn again.
    assert app.state.ready is False
    assert TestClient(app).get("/healthz").status_code == 503


@pytest.mark.parametrize("configured", [False, True])
def test_lifespan_refuses_to_start_without_a_verified_ephemeris(
    tmp_path: Path, configured: bool
) -> None:
    from hbof.calendar import EphemerisIntegrityError

    path = tmp_path / "missing.bsp" if configured else None
    app = create_app(_dev_settings(ephemeris_path=path))
    with pytest.raises(EphemerisIntegrityError), TestClient(app):
        pass
    assert getattr(app.state, "ready", False) is False


def test_injected_service_is_used_without_loading_the_ephemeris(
    calendar_service: object,
) -> None:
    from hbof.main import create_app as factory

    app = factory(_dev_settings(), calendar_service=calendar_service)
    assert app.state.calendar_service is calendar_service
    with TestClient(app) as client:
        assert client.get("/healthz").status_code == 200
    assert app.state.calendar_service is calendar_service
