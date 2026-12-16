"""T065: HTTPS guard (FR-035; SPEC-004, plan R3-04; research R-09).

In production the guard reads the scheme already resolved by `TrustedProxyMiddleware`
(`scope["scheme"]`) and never parses `X-Forwarded-Proto` itself.
"""

from __future__ import annotations

import ipaddress
import json

from hbof.shared.http.https_guard import HSTS_HEADER_VALUE, HttpsGuardMiddleware
from hbof.shared.http.trusted_proxy import TrustedProxyMiddleware
from tests.unit.shared.support import SpyApp, http_scope, run_asgi

PROXY = ("10.0.0.1", 1)


def test_hsts_value_is_at_least_one_year() -> None:
    assert HSTS_HEADER_VALUE.startswith("max-age=")
    max_age = int(HSTS_HEADER_VALUE.split(";")[0].removeprefix("max-age="))
    assert max_age >= 31_536_000


def test_production_rejects_plain_http_with_403() -> None:
    spy = SpyApp()
    app = HttpsGuardMiddleware(spy, enabled=True)
    result = run_asgi(app, http_scope(scheme="http"))
    assert result.status == 403
    assert result.header("content-type") == "application/json"
    payload = json.loads(result.body)
    assert payload["error"]["code"] == "API_HTTPS_REQUIRED"
    assert spy.calls == 0


def test_production_rejects_http_for_every_non_exempt_path() -> None:
    for path in ("/api/v1/calendar/birth-moment", "/unknown", "/healthz/", "/"):
        spy = SpyApp()
        result = run_asgi(
            HttpsGuardMiddleware(spy, enabled=True), http_scope(path=path)
        )
        assert result.status == 403
        assert json.loads(result.body)["error"]["code"] == "API_HTTPS_REQUIRED"
        assert spy.calls == 0


def test_production_plain_http_healthz_is_exempt_and_still_gets_hsts() -> None:
    # Owner decision 2026-12-16: the in-container HEALTHCHECK (T161) probes
    # http://127.0.0.1:8000/healthz, which carries no personal data.
    spy = SpyApp()
    result = run_asgi(
        HttpsGuardMiddleware(spy, enabled=True),
        http_scope(method="GET", path="/healthz", scheme="http"),
    )
    assert result.status == 200
    assert spy.calls == 1
    assert result.header("strict-transport-security") == HSTS_HEADER_VALUE


def test_exempt_paths_are_configurable() -> None:
    spy = SpyApp()
    app = HttpsGuardMiddleware(spy, enabled=True, exempt_paths=())
    assert run_asgi(app, http_scope(method="GET", path="/healthz")).status == 403
    assert spy.calls == 0


def test_production_serves_https_with_hsts() -> None:
    spy = SpyApp()
    result = run_asgi(
        HttpsGuardMiddleware(spy, enabled=True), http_scope(scheme="https")
    )
    assert result.status == 200
    assert result.header("strict-transport-security") == HSTS_HEADER_VALUE
    assert spy.calls == 1


def test_production_403_also_carries_hsts() -> None:
    result = run_asgi(HttpsGuardMiddleware(SpyApp(), enabled=True), http_scope())
    assert result.header("strict-transport-security") == HSTS_HEADER_VALUE


def test_guard_does_not_parse_forwarded_proto_itself() -> None:
    spy = SpyApp()
    app = HttpsGuardMiddleware(spy, enabled=True)
    scope = http_scope(
        scheme="http", client=PROXY, headers=[("X-Forwarded-Proto", "https")]
    )
    assert run_asgi(app, scope).status == 403
    assert spy.calls == 0


def test_guard_uses_scheme_resolved_by_trusted_proxy_layer() -> None:
    spy = SpyApp()
    app = TrustedProxyMiddleware(
        HttpsGuardMiddleware(spy, enabled=True),
        trusted_proxies=(ipaddress.ip_network("10.0.0.0/8"),),
    )
    trusted = http_scope(client=PROXY, headers=[("X-Forwarded-Proto", "https")])
    result = run_asgi(app, trusted)
    assert result.status == 200
    assert result.header("strict-transport-security") == HSTS_HEADER_VALUE

    untrusted = http_scope(
        client=("192.0.2.9", 1), headers=[("X-Forwarded-Proto", "https")]
    )
    assert run_asgi(app, untrusted).status == 403
    assert spy.calls == 1


def test_development_mode_is_inactive() -> None:
    spy = SpyApp()
    result = run_asgi(
        HttpsGuardMiddleware(spy, enabled=False), http_scope(scheme="http")
    )
    assert result.status == 200
    assert result.header("strict-transport-security") is None
    assert spy.calls == 1
