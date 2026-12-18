"""T064: Origin guard (FR-035, SC-010; SPEC-004, plan R3-04; research R-09).

Requests carrying a non-allowed `Origin` (including the sandboxed-iframe `Origin: null`)
are rejected with a JSON 403 before reaching the handler; this includes preflights.
"""

from __future__ import annotations

import json

import pytest
from starlette.middleware.cors import CORSMiddleware

from hbof.shared.http.origin_guard import OriginGuardMiddleware
from tests.unit.shared.support import SpyApp, http_scope, run_asgi

ALLOWED = "https://app.example.com"


def _guard(spy: SpyApp, allowed: tuple[str, ...] = (ALLOWED,)) -> OriginGuardMiddleware:
    return OriginGuardMiddleware(spy, allowed_origins=allowed)


def _assert_forbidden(result_body: bytes) -> None:
    payload = json.loads(result_body)
    assert payload["error"]["code"] == "API_ORIGIN_NOT_ALLOWED"
    assert payload["error"]["details"] == {}


@pytest.mark.parametrize(
    "origin",
    [
        "null",
        "https://evil.example.net",
        "http://app.example.com",  # scheme differs
        "https://app.example.com:8443",  # port differs
        "https://app.example.com.evil.net",
        "https://sub.app.example.com",
        "*",
    ],
)
def test_disallowed_origin_is_403_json_and_handler_not_called(origin: str) -> None:
    spy = SpyApp()
    result = run_asgi(_guard(spy), http_scope(headers=[("Origin", origin)]))
    assert result.status == 403
    assert result.header("content-type") == "application/json"
    assert result.header("access-control-allow-origin") is None
    _assert_forbidden(result.body)
    assert spy.calls == 0
    assert origin.encode() not in result.body


@pytest.mark.parametrize("origin", ["null", "https://evil.example.net"])
def test_disallowed_preflight_is_403_json(origin: str) -> None:
    spy = SpyApp()
    scope = http_scope(
        method="OPTIONS",
        headers=[
            ("Origin", origin),
            ("Access-Control-Request-Method", "POST"),
            ("Access-Control-Request-Headers", "content-type"),
        ],
    )
    result = run_asgi(_guard(spy), scope)
    assert result.status == 403
    assert result.header("access-control-allow-origin") is None
    _assert_forbidden(result.body)
    assert spy.calls == 0


def test_disallowed_origin_never_reaches_cors_middleware() -> None:
    spy = SpyApp()
    cors = CORSMiddleware(spy, allow_origins=[ALLOWED], allow_methods=["GET", "POST"])
    app = OriginGuardMiddleware(cors, allowed_origins=(ALLOWED,))
    scope = http_scope(
        method="OPTIONS",
        headers=[("Origin", "null"), ("Access-Control-Request-Method", "POST")],
    )
    result = run_asgi(app, scope)
    # Starlette's CORSMiddleware would have answered 400 text/plain.
    assert result.status == 403
    assert result.header("content-type") == "application/json"


def test_allowed_origin_passes() -> None:
    spy = SpyApp()
    result = run_asgi(_guard(spy), http_scope(headers=[("Origin", ALLOWED)]))
    assert result.status == 200
    assert spy.calls == 1


def test_allowed_preflight_reaches_cors_and_gets_exact_origin() -> None:
    spy = SpyApp()
    cors = CORSMiddleware(spy, allow_origins=[ALLOWED], allow_methods=["GET", "POST"])
    app = OriginGuardMiddleware(cors, allowed_origins=(ALLOWED,))
    scope = http_scope(
        method="OPTIONS",
        headers=[("Origin", ALLOWED), ("Access-Control-Request-Method", "POST")],
    )
    result = run_asgi(app, scope)
    assert result.status == 200
    assert result.header("access-control-allow-origin") == ALLOWED
    assert spy.calls == 0  # answered by CORSMiddleware


def test_request_without_origin_is_served() -> None:
    spy = SpyApp()
    result = run_asgi(_guard(spy), http_scope())
    assert result.status == 200
    assert spy.calls == 1


def test_empty_allow_list_rejects_every_origin() -> None:
    spy = SpyApp()
    result = run_asgi(
        _guard(spy, allowed=()), http_scope(headers=[("Origin", ALLOWED)])
    )
    assert result.status == 403
    assert spy.calls == 0
    assert run_asgi(_guard(spy, allowed=()), http_scope()).status == 200


def test_multiple_origin_headers_are_rejected() -> None:
    spy = SpyApp()
    scope = http_scope(headers=[("Origin", ALLOWED), ("Origin", ALLOWED)])
    assert run_asgi(_guard(spy), scope).status == 403
    assert spy.calls == 0


@pytest.mark.parametrize("bad", ["*", "https://*.example.com", "null", ""])
def test_wildcards_are_never_accepted_as_allowed_origins(bad: str) -> None:
    with pytest.raises(ValueError):
        OriginGuardMiddleware(SpyApp(), allowed_origins=(bad,))
