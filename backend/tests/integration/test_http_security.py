"""T157: HTTP security on the five real endpoints (SC-010, FR-035; SPEC-004, SPEC-015).

The real app (`create_app()` with the real `CalendarService`) serves every case; the
middleware onion is the production one (research R-09, plan R3-04).

- Rate limit: every request over the token bucket gets 429 `CAL_RATE_LIMITED` with an
  integral `Retry-After` ≥ 1, on every endpoint; `/healthz` is never limited.
- Reverse-proxy headers (SPEC-004): behind a trusted proxy `X-Forwarded-For` is walked
  right to left, so a forged left-most address never buys a new bucket; from an
  untrusted socket peer `X-Forwarded-For` / `X-Forwarded-Proto` are ignored.
- Origin: every disallowed `Origin` — including `Origin: null` — gets 403 JSON
  `API_ORIGIN_NOT_ALLOWED` without `Access-Control-Allow-Origin`, also for preflight
  `OPTIONS` (not Starlette's 400 plain text); an allowed origin hitting 429 still gets
  `Access-Control-Allow-Origin`.
- Production: plain HTTP gets 403 `API_HTTPS_REQUIRED` with HSTS; HTTPS via a trusted
  proxy is served, with HSTS.
- `Cache-Control` tiers (SPEC-015): 200 answers of the public, PII-free GET endpoints
  are `public, max-age=86400`; POST endpoints, `/healthz` and every error response are
  `no-store`.
- BaZi endpoint (002 T169; FR-054, SC-012; OD-04, OD-08; R-12, R-17): the same Origin
  and reverse-proxy rules, `BAZI_RATE_LIMITED` with `Retry-After`, one bucket per
  source, and calendar endpoints that keep answering while it is limited.
"""

from __future__ import annotations

import ipaddress
from dataclasses import dataclass
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from hbof.calendar import CalendarService
from hbof.main import create_app
from hbof.shared.config import AppSettings, Environment
from hbof.shared.http.https_guard import HSTS_HEADER_VALUE

ALLOWED_ORIGIN = "https://app.example.com"
DISALLOWED_ORIGINS = (
    "null",
    "https://evil.example.net",
    "http://app.example.com",  # same host, other scheme
    "https://app.example.com:8443",  # same host, other port
    "https://app.example.com.evil.net",  # suffix trick
    "https://app.example.com/",  # not the exact origin string
)
TRUSTED_PROXY = ipaddress.ip_network("10.0.0.0/8")
PUBLIC_CACHE = "public, max-age=86400"
OVER_LIMIT = 25


@dataclass(frozen=True)
class Endpoint:
    id: str
    method: str
    path: str
    body: dict[str, Any] | None = None

    def send(self, client: TestClient, **kwargs: Any) -> Any:
        return client.request(self.method, self.path, json=self.body, **kwargs)


ENDPOINTS = (
    Endpoint(
        "birth-moment",
        "POST",
        "/api/v1/calendar/birth-moment",
        {
            "calendar": "gregorian",
            "gregorian_date": {"year": 2024, "month": 2, "day": 4},
            "time": {"precision": "minute", "hour": 17, "minute": 0},
            "timezone": "Asia/Taipei",
        },
    ),
    Endpoint("solar-terms", "GET", "/api/v1/calendar/solar-terms/2024"),
    Endpoint(
        "from-gregorian",
        "POST",
        "/api/v1/calendar/lunar/from-gregorian",
        {"date": "2025-08-01"},
    ),
    Endpoint(
        "to-gregorian",
        "POST",
        "/api/v1/calendar/lunar/to-gregorian",
        {"lunar_date": {"year": 2025, "month": 6, "is_leap_month": True, "day": 8}},
    ),
    Endpoint("lunar-years", "GET", "/api/v1/calendar/lunar/years/2033"),
)
PUBLIC_GET_IDS = frozenset({"solar-terms", "lunar-years"})


def _app(service: CalendarService, **overrides: Any) -> FastAPI:
    base: dict[str, Any] = {
        "env": Environment.DEVELOPMENT,
        "cors_allowed_origins": (ALLOWED_ORIGIN,),
        "rate_limit_per_minute": 10_000,
        "rate_limit_burst": 10_000,
    }
    base.update(overrides)
    app = create_app(AppSettings(**base), calendar_service=service)
    app.state.ready = True
    return app


def _limited(service: CalendarService, burst: int = 3, **overrides: Any) -> FastAPI:
    # One token per minute: nothing refills while the test runs.
    return _app(service, rate_limit_per_minute=1, rate_limit_burst=burst, **overrides)


def _assert_error(response: Any, status: int, code: str) -> None:
    assert response.status_code == status
    assert response.headers["content-type"].startswith("application/json")
    assert response.json()["error"]["code"] == code
    assert response.headers["cache-control"] == "no-store"


def _assert_rate_limited(response: Any) -> None:
    _assert_error(response, 429, "CAL_RATE_LIMITED")
    assert int(response.headers["retry-after"]) >= 1


def endpoint_ids(endpoint: Endpoint) -> str:
    return endpoint.id


# --- Rate limit -------------------------------------------------------------------


@pytest.mark.parametrize("endpoint", ENDPOINTS, ids=endpoint_ids)
def test_every_request_over_the_limit_is_429_with_retry_after(
    calendar_service: CalendarService, endpoint: Endpoint
) -> None:
    client = TestClient(_limited(calendar_service, burst=3))
    for _ in range(3):
        assert endpoint.send(client).status_code == 200
    over = [endpoint.send(client) for _ in range(OVER_LIMIT)]
    for response in over:
        _assert_rate_limited(response)


def test_the_bucket_is_shared_by_all_endpoints_of_one_client(
    calendar_service: CalendarService,
) -> None:
    client = TestClient(_limited(calendar_service, burst=len(ENDPOINTS)))
    for endpoint in ENDPOINTS:
        assert endpoint.send(client).status_code == 200
    for endpoint in ENDPOINTS:
        _assert_rate_limited(endpoint.send(client))


def test_healthz_is_never_rate_limited(calendar_service: CalendarService) -> None:
    client = TestClient(_limited(calendar_service, burst=1))
    assert ENDPOINTS[1].send(client).status_code == 200
    _assert_rate_limited(ENDPOINTS[1].send(client))
    for _ in range(OVER_LIMIT * 2):
        response = client.get("/healthz")
        assert response.status_code == 200
        assert response.json()["status"] == "ok"
        assert response.headers["cache-control"] == "no-store"


# --- Reverse-proxy header spoofing (SPEC-004) -------------------------------------


@pytest.mark.parametrize("endpoint", ENDPOINTS, ids=endpoint_ids)
def test_forged_left_most_forwarded_for_cannot_bypass_the_limit(
    calendar_service: CalendarService, endpoint: Endpoint
) -> None:
    app = _limited(calendar_service, burst=2, trusted_proxies=(TRUSTED_PROXY,))
    proxy = TestClient(app, client=("10.0.0.1", 40000))
    real_client = "203.0.113.7"

    def via_proxy(forged: str) -> Any:
        # The left-most entry is whatever the client sent; the proxy appends the peer.
        return endpoint.send(
            proxy, headers={"X-Forwarded-For": f"{forged}, {real_client}"}
        )

    for index in range(2):
        assert via_proxy(f"198.51.100.{index}").status_code == 200
    for index in range(2, 2 + OVER_LIMIT):
        _assert_rate_limited(via_proxy(f"198.51.100.{index}"))
    # Another real client behind the same proxy still has its own full bucket.
    other = endpoint.send(proxy, headers={"X-Forwarded-For": "203.0.113.8"})
    assert other.status_code == 200


def test_trusted_hops_are_stripped_right_to_left(
    calendar_service: CalendarService,
) -> None:
    app = _limited(calendar_service, burst=1, trusted_proxies=(TRUSTED_PROXY,))
    proxy = TestClient(app, client=("10.0.0.1", 40000))
    endpoint = ENDPOINTS[1]
    # Client 203.0.113.7 reached us through two trusted hops (10.1.1.1, 10.2.2.2).
    first = endpoint.send(
        proxy, headers={"X-Forwarded-For": "1.2.3.4, 203.0.113.7, 10.1.1.1, 10.2.2.2"}
    )
    assert first.status_code == 200
    # Same client through another trusted chain and another forged prefix: same bucket.
    again = endpoint.send(
        proxy, headers={"X-Forwarded-For": "5.6.7.8, 203.0.113.7, 10.9.9.9"}
    )
    _assert_rate_limited(again)


@pytest.mark.parametrize("endpoint", ENDPOINTS, ids=endpoint_ids)
def test_forwarded_for_from_an_untrusted_peer_is_ignored(
    calendar_service: CalendarService, endpoint: Endpoint
) -> None:
    app = _limited(calendar_service, burst=2, trusted_proxies=(TRUSTED_PROXY,))
    client = TestClient(app, client=("192.0.2.10", 40000))
    for index in range(2):
        response = endpoint.send(
            client, headers={"X-Forwarded-For": f"198.51.100.{index}"}
        )
        assert response.status_code == 200
    for index in range(2, 2 + OVER_LIMIT):
        _assert_rate_limited(
            endpoint.send(client, headers={"X-Forwarded-For": f"198.51.100.{index}"})
        )


def test_forwarded_headers_are_ignored_when_no_proxy_is_trusted(
    calendar_service: CalendarService,
) -> None:
    client = TestClient(_limited(calendar_service, burst=1), client=("10.0.0.1", 1))
    endpoint = ENDPOINTS[1]
    assert endpoint.send(client).status_code == 200
    _assert_rate_limited(
        endpoint.send(client, headers={"X-Forwarded-For": "203.0.113.99"})
    )


# --- Origin guard and CORS --------------------------------------------------------


@pytest.mark.parametrize("origin", DISALLOWED_ORIGINS)
@pytest.mark.parametrize("endpoint", ENDPOINTS, ids=endpoint_ids)
def test_disallowed_origin_is_403_json_without_cors_header(
    calendar_service: CalendarService, endpoint: Endpoint, origin: str
) -> None:
    client = TestClient(_app(calendar_service))
    response = endpoint.send(client, headers={"Origin": origin})
    _assert_error(response, 403, "API_ORIGIN_NOT_ALLOWED")
    assert "access-control-allow-origin" not in response.headers


@pytest.mark.parametrize("origin", DISALLOWED_ORIGINS)
@pytest.mark.parametrize("endpoint", ENDPOINTS, ids=endpoint_ids)
def test_disallowed_preflight_is_403_json_not_400_text(
    calendar_service: CalendarService, endpoint: Endpoint, origin: str
) -> None:
    client = TestClient(_app(calendar_service))
    response = client.options(
        endpoint.path,
        headers={
            "Origin": origin,
            "Access-Control-Request-Method": endpoint.method,
            "Access-Control-Request-Headers": "content-type",
        },
    )
    _assert_error(response, 403, "API_ORIGIN_NOT_ALLOWED")
    assert "access-control-allow-origin" not in response.headers


@pytest.mark.parametrize("endpoint", ENDPOINTS, ids=endpoint_ids)
def test_allowed_origin_is_served_with_cors_header(
    calendar_service: CalendarService, endpoint: Endpoint
) -> None:
    client = TestClient(_app(calendar_service))
    response = endpoint.send(client, headers={"Origin": ALLOWED_ORIGIN})
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == ALLOWED_ORIGIN
    preflight = client.options(
        endpoint.path,
        headers={
            "Origin": ALLOWED_ORIGIN,
            "Access-Control-Request-Method": endpoint.method,
            "Access-Control-Request-Headers": "content-type",
        },
    )
    assert preflight.status_code == 200
    assert preflight.headers["access-control-allow-origin"] == ALLOWED_ORIGIN


@pytest.mark.parametrize("endpoint", ENDPOINTS, ids=endpoint_ids)
def test_allowed_origin_keeps_cors_header_on_429(
    calendar_service: CalendarService, endpoint: Endpoint
) -> None:
    client = TestClient(_limited(calendar_service, burst=1))
    headers = {"Origin": ALLOWED_ORIGIN}
    assert endpoint.send(client, headers=headers).status_code == 200
    limited = endpoint.send(client, headers=headers)
    _assert_rate_limited(limited)
    assert limited.headers["access-control-allow-origin"] == ALLOWED_ORIGIN


# --- HTTPS guard (production) -----------------------------------------------------


@pytest.mark.parametrize("endpoint", ENDPOINTS, ids=endpoint_ids)
def test_production_plain_http_is_403_with_hsts(
    calendar_service: CalendarService, endpoint: Endpoint
) -> None:
    app = _app(calendar_service, env=Environment.PRODUCTION, cors_allowed_origins=())
    response = endpoint.send(TestClient(app))
    _assert_error(response, 403, "API_HTTPS_REQUIRED")
    assert response.headers["strict-transport-security"] == HSTS_HEADER_VALUE


@pytest.mark.parametrize("endpoint", ENDPOINTS, ids=endpoint_ids)
def test_production_https_via_trusted_proxy_is_served_with_hsts(
    calendar_service: CalendarService, endpoint: Endpoint
) -> None:
    app = _app(
        calendar_service,
        env=Environment.PRODUCTION,
        cors_allowed_origins=(),
        trusted_proxies=(TRUSTED_PROXY,),
    )
    proxy = TestClient(app, client=("10.0.0.1", 40000))
    response = endpoint.send(
        proxy,
        headers={"X-Forwarded-For": "203.0.113.7", "X-Forwarded-Proto": "https"},
    )
    assert response.status_code == 200
    assert response.headers["strict-transport-security"] == HSTS_HEADER_VALUE


@pytest.mark.parametrize("endpoint", ENDPOINTS, ids=endpoint_ids)
def test_production_forwarded_proto_from_untrusted_peer_is_ignored(
    calendar_service: CalendarService, endpoint: Endpoint
) -> None:
    app = _app(
        calendar_service,
        env=Environment.PRODUCTION,
        cors_allowed_origins=(),
        trusted_proxies=(TRUSTED_PROXY,),
    )
    client = TestClient(app, client=("192.0.2.77", 40000))
    response = endpoint.send(client, headers={"X-Forwarded-Proto": "https"})
    _assert_error(response, 403, "API_HTTPS_REQUIRED")
    assert response.headers["strict-transport-security"] == HSTS_HEADER_VALUE


# --- Cache-Control tiers (SPEC-015) -----------------------------------------------


@pytest.mark.parametrize("endpoint", ENDPOINTS, ids=endpoint_ids)
def test_success_cache_control_tiers(
    calendar_service: CalendarService, endpoint: Endpoint
) -> None:
    response = endpoint.send(TestClient(_app(calendar_service)))
    assert response.status_code == 200
    expected = PUBLIC_CACHE if endpoint.id in PUBLIC_GET_IDS else "no-store"
    assert response.headers["cache-control"] == expected


def test_healthz_is_no_store(calendar_service: CalendarService) -> None:
    response = TestClient(_app(calendar_service)).get("/healthz")
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"


NO_TIMEZONE = {
    "calendar": "gregorian",
    "gregorian_date": {"year": 2024, "month": 2, "day": 4},
    "time": {"precision": "minute", "hour": 17, "minute": 0},
}
ERROR_REQUESTS: tuple[tuple[str, str, dict[str, Any] | None, int, str], ...] = (
    ("POST", "/api/v1/calendar/birth-moment", NO_TIMEZONE, 422, "CAL_TIMEZONE_MISSING"),
    (
        "POST",
        "/api/v1/calendar/birth-moment",
        {"calendar": 1},
        400,
        "API_REQUEST_MALFORMED",
    ),
    ("GET", "/api/v1/calendar/solar-terms/1899", None, 422, "CAL_YEAR_OUT_OF_RANGE"),
    ("GET", "/api/v1/calendar/solar-terms/x", None, 400, "API_REQUEST_MALFORMED"),
    (
        "POST",
        "/api/v1/calendar/lunar/from-gregorian",
        {"date": "2023-02-30"},
        422,
        "CAL_INVALID_DATETIME",
    ),
    ("POST", "/api/v1/calendar/lunar/to-gregorian", {}, 400, "API_REQUEST_MALFORMED"),
    ("GET", "/api/v1/calendar/lunar/years/2101", None, 422, "CAL_YEAR_OUT_OF_RANGE"),
    ("GET", "/api/v1/calendar/lunar/years/x", None, 400, "API_REQUEST_MALFORMED"),
    (
        "DELETE",
        "/api/v1/calendar/solar-terms/2024",
        None,
        405,
        "API_METHOD_NOT_ALLOWED",
    ),
    ("GET", "/api/v1/calendar/lunar/years", None, 404, "API_NOT_FOUND"),
    (
        "POST",
        "/api/v1/calendar/birth-moment",
        {"pad": "x" * 5000},
        413,
        "API_PAYLOAD_TOO_LARGE",
    ),
)


@pytest.mark.parametrize(
    ("method", "path", "body", "status", "code"),
    ERROR_REQUESTS,
    ids=[f"{row[4]} {row[0]} {row[1]}" for row in ERROR_REQUESTS],
)
def test_error_responses_are_no_store(
    calendar_service: CalendarService,
    method: str,
    path: str,
    body: dict[str, Any] | None,
    status: int,
    code: str,
) -> None:
    response = TestClient(_app(calendar_service)).request(method, path, json=body)
    _assert_error(response, status, code)


def test_error_on_a_public_get_endpoint_is_never_publicly_cached(
    calendar_service: CalendarService,
) -> None:
    """The same route template answers 200 publicly but 422 / 429 with `no-store`."""
    client = TestClient(_limited(calendar_service, burst=2))
    ok = client.get("/api/v1/calendar/lunar/years/2024")
    assert ok.headers["cache-control"] == PUBLIC_CACHE
    _assert_error(
        client.get("/api/v1/calendar/lunar/years/1898"), 422, "CAL_YEAR_OUT_OF_RANGE"
    )
    _assert_rate_limited(client.get("/api/v1/calendar/lunar/years/2024"))


# --- BaZi endpoint (002 tasks T169; FR-054, SC-012; OD-04, OD-08; R-12, R-17) ---------

BAZI_CHART = Endpoint(
    "bazi-chart",
    "POST",
    "/api/v1/bazi/chart",
    {
        "calendar": "gregorian",
        "gregorian_date": {"year": 2024, "month": 2, "day": 4},
        "time": {"precision": "minute", "hour": 17, "minute": 0},
        "timezone": "Asia/Taipei",
        "gender": "male",
    },
)
PROXY_PEER = ("10.0.0.1", 40000)


def _assert_bazi_rate_limited(response: Any) -> None:
    _assert_error(response, 429, "BAZI_RATE_LIMITED")
    assert int(response.headers["retry-after"]) >= 1


@pytest.mark.parametrize("origin", DISALLOWED_ORIGINS)
def test_bazi_disallowed_origin_is_403_and_preflight_is_refused(
    calendar_service: CalendarService, origin: str
) -> None:
    client = TestClient(_app(calendar_service))
    preflight = client.options(
        BAZI_CHART.path,
        headers={
            "Origin": origin,
            "Access-Control-Request-Method": BAZI_CHART.method,
            "Access-Control-Request-Headers": "content-type",
        },
    )
    for response in (
        BAZI_CHART.send(client, headers={"Origin": origin}),
        preflight,
    ):
        _assert_error(response, 403, "API_ORIGIN_NOT_ALLOWED")
        assert "access-control-allow-origin" not in response.headers
        assert "access-control-allow-methods" not in response.headers


def test_bazi_allowed_origin_is_served_and_keeps_cors_header_on_429(
    calendar_service: CalendarService,
) -> None:
    client = TestClient(_limited(calendar_service, burst=1))
    headers = {"Origin": ALLOWED_ORIGIN}
    served = BAZI_CHART.send(client, headers=headers)
    assert served.status_code == 200
    limited = BAZI_CHART.send(client, headers=headers)
    _assert_bazi_rate_limited(limited)
    for response in (served, limited):
        # The exact origin, never the wildcard (FR-054).
        assert response.headers["access-control-allow-origin"] == ALLOWED_ORIGIN


@pytest.mark.parametrize("trusted", [(TRUSTED_PROXY,), ()], ids=["listed", "none"])
def test_bazi_forwarded_for_from_an_untrusted_peer_is_ignored(
    calendar_service: CalendarService, trusted: tuple[Any, ...]
) -> None:
    app = _limited(calendar_service, burst=2, trusted_proxies=trusted)
    client = TestClient(app, client=("192.0.2.10", 40000))
    responses = [
        BAZI_CHART.send(client, headers={"X-Forwarded-For": f"198.51.100.{index}"})
        for index in range(2 + OVER_LIMIT)
    ]
    assert [r.status_code for r in responses[:2]] == [200, 200]
    for response in responses[2:]:
        _assert_bazi_rate_limited(response)


def test_bazi_multi_hop_takes_the_first_untrusted_address_from_the_right(
    calendar_service: CalendarService,
) -> None:
    app = _limited(calendar_service, burst=1, trusted_proxies=(TRUSTED_PROXY,))
    proxy = TestClient(app, client=PROXY_PEER)

    def via(forwarded_for: str) -> Any:
        return BAZI_CHART.send(proxy, headers={"X-Forwarded-For": forwarded_for})

    assert via("1.2.3.4, 203.0.113.7, 10.1.1.1, 10.2.2.2").status_code == 200
    # Same client: other forged prefix, other trusted chain, or no extra hop at all.
    for chain in (
        "5.6.7.8, 203.0.113.7, 10.9.9.9",
        "203.0.113.7",
        "203.0.113.8, 203.0.113.7, 10.1.1.1",
    ):
        _assert_bazi_rate_limited(via(chain))
    # Another client that forges the first one's address keeps its own bucket.
    assert via("203.0.113.7, 203.0.113.8, 10.1.1.1").status_code == 200
    # The forged left-most address was never charged.
    assert via("1.2.3.4").status_code == 200


def test_bazi_sources_are_limited_independently(
    calendar_service: CalendarService,
) -> None:
    app = _limited(calendar_service, burst=2, trusted_proxies=(TRUSTED_PROXY,))
    direct = TestClient(app, client=("192.0.2.10", 40000))
    other = TestClient(app, client=("192.0.2.11", 40000))
    proxied = TestClient(app, client=PROXY_PEER)
    behind_proxy = {"X-Forwarded-For": "203.0.113.7"}
    for _ in range(2):
        assert BAZI_CHART.send(direct).status_code == 200
    _assert_bazi_rate_limited(BAZI_CHART.send(direct))
    for _ in range(2):
        assert BAZI_CHART.send(other).status_code == 200
        assert BAZI_CHART.send(proxied, headers=behind_proxy).status_code == 200
    _assert_bazi_rate_limited(BAZI_CHART.send(other))
    _assert_bazi_rate_limited(BAZI_CHART.send(proxied, headers=behind_proxy))


def test_bazi_over_limit_leaves_calendar_endpoints_unaffected(
    calendar_service: CalendarService,
) -> None:
    client = TestClient(_limited(calendar_service, burst=len(ENDPOINTS)))
    for _ in ENDPOINTS:
        assert BAZI_CHART.send(client).status_code == 200
    # Every request over the limit is refused (SC-012), and between the refusals each
    # calendar endpoint still answers from its own full bucket.
    for endpoint in ENDPOINTS:
        for _ in range(OVER_LIMIT // len(ENDPOINTS)):
            _assert_bazi_rate_limited(BAZI_CHART.send(client))
        assert endpoint.send(client).status_code == 200
    _assert_rate_limited(ENDPOINTS[0].send(client))  # its own code and quota


def test_calendar_over_limit_leaves_the_bazi_endpoint_unaffected(
    calendar_service: CalendarService,
) -> None:
    client = TestClient(_limited(calendar_service, burst=1))
    assert ENDPOINTS[0].send(client).status_code == 200
    _assert_rate_limited(ENDPOINTS[0].send(client))
    assert BAZI_CHART.send(client).status_code == 200
    _assert_bazi_rate_limited(BAZI_CHART.send(client))
