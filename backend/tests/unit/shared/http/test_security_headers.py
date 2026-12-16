"""T067: security headers and tiered `Cache-Control` (SPEC-015, plan R3-15; R-09).

Every response (errors included) carries `nosniff`, `no-referrer` and the CSP. POST,
`/healthz` and every 4xx/5xx are `no-store`; only 200 responses of the two public,
PII-free GET endpoints are `public, max-age=86400`.
"""

from __future__ import annotations

import pytest
from fastapi import FastAPI, Response
from fastapi.testclient import TestClient

from hbof.shared.errors import ApiError, ErrorCode, install_exception_handlers
from hbof.shared.http.security_headers import (
    PUBLIC_CACHE_CONTROL,
    PUBLIC_CACHEABLE_ROUTES,
    SecurityHeadersMiddleware,
)
from tests.unit.shared.support import (
    CANARY_DATETIME,
    CANARY_TIMEZONE,
    SpyApp,
    http_scope,
    run_asgi,
)

SECURITY_HEADERS = {
    "x-content-type-options": "nosniff",
    "referrer-policy": "no-referrer",
    "content-security-policy": "default-src 'none'; frame-ancestors 'none'",
}


def _build_app() -> FastAPI:
    app = FastAPI()
    install_exception_handlers(app)

    @app.get("/api/v1/calendar/solar-terms/{year}")
    def solar_terms(year: int) -> dict[str, int]:
        if year == 0:
            raise ApiError(ErrorCode.CAL_YEAR_OUT_OF_RANGE)
        return {"year": year}

    @app.get("/api/v1/calendar/lunar/years/{lunar_year}")
    def lunar_year(lunar_year: int) -> dict[str, int]:
        return {"lunar_year": lunar_year}

    @app.post("/api/v1/calendar/birth-moment")
    def birth_moment(response: Response) -> dict[str, str]:
        # A handler trying to make a POST cacheable must be overridden.
        response.headers["Cache-Control"] = "public, max-age=999"
        return {"ok": "yes"}

    @app.get("/healthz")
    def healthz() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/other")
    def other() -> dict[str, str]:
        return {"ok": "yes"}

    @app.get("/boom")
    def boom() -> dict[str, str]:
        raise RuntimeError(f"{CANARY_DATETIME} {CANARY_TIMEZONE}")

    app.add_middleware(SecurityHeadersMiddleware)
    return app


@pytest.fixture
def client() -> TestClient:
    return TestClient(_build_app())


def _assert_security_headers(headers: dict[str, str]) -> None:
    for name, value in SECURITY_HEADERS.items():
        assert headers.get(name) == value, name


def test_public_routes_constant() -> None:
    assert set(PUBLIC_CACHEABLE_ROUTES) == {
        "/api/v1/calendar/solar-terms/{year}",
        "/api/v1/calendar/lunar/years/{lunar_year}",
    }
    assert PUBLIC_CACHE_CONTROL == "public, max-age=86400"


@pytest.mark.parametrize(
    ("method", "path", "status", "cache_control"),
    [
        ("GET", "/api/v1/calendar/solar-terms/2024", 200, "public, max-age=86400"),
        ("GET", "/api/v1/calendar/lunar/years/2024", 200, "public, max-age=86400"),
        ("GET", "/api/v1/calendar/solar-terms/0", 422, "no-store"),
        ("GET", "/api/v1/calendar/solar-terms/not-a-year", 400, "no-store"),
        ("POST", "/api/v1/calendar/solar-terms/2024", 405, "no-store"),
        ("POST", "/api/v1/calendar/birth-moment", 200, "no-store"),
        ("GET", "/healthz", 200, "no-store"),
        ("GET", "/other", 200, "no-store"),
        ("GET", "/missing", 404, "no-store"),
        ("GET", "/boom", 500, "no-store"),
    ],
)
def test_security_headers_and_cache_control(
    client: TestClient, method: str, path: str, status: int, cache_control: str
) -> None:
    response = client.request(method, path)
    assert response.status_code == status
    _assert_security_headers(dict(response.headers))
    assert response.headers["cache-control"] == cache_control
    assert len(response.headers.get_list("cache-control")) == 1


def test_unhandled_exception_becomes_500_json_with_headers(client: TestClient) -> None:
    response = client.get("/boom")
    assert response.status_code == 500
    assert response.json()["error"]["code"] == "API_INTERNAL_ERROR"
    assert response.json()["error"]["details"] == {}
    assert CANARY_DATETIME not in response.text
    assert CANARY_TIMEZONE not in response.text


@pytest.mark.parametrize("status", [403, 413, 429, 503])
def test_errors_from_inner_middleware_are_no_store(status: int) -> None:
    app = SecurityHeadersMiddleware(SpyApp(status=status))
    result = run_asgi(
        app, http_scope(method="GET", path="/api/v1/calendar/solar-terms/2024")
    )
    assert result.status == status
    assert result.header("cache-control") == "no-store"
    for name, value in SECURITY_HEADERS.items():
        assert result.header(name) == value


def test_inner_middleware_crash_still_gets_headers() -> None:
    async def crashing_app(scope: object, receive: object, send: object) -> None:
        raise ValueError(CANARY_DATETIME)

    result = run_asgi(SecurityHeadersMiddleware(crashing_app), http_scope(method="GET"))
    assert result.status == 500
    assert result.header("cache-control") == "no-store"
    assert result.header("x-content-type-options") == "nosniff"
    assert CANARY_DATETIME.encode() not in result.body
    assert b"API_INTERNAL_ERROR" in result.body
