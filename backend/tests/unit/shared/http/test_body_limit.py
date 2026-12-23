"""T066: request body limits (FR-035; SPEC-013, plan R3-13; research R-09).

A configurable default limit plus per-path-prefix overrides (`/api/v1/calendar/` is
locked at 4 KiB). Oversized bodies — including chunked bodies without
`Content-Length` — get 413 `API_PAYLOAD_TOO_LARGE` and never reach the handler.
"""

from __future__ import annotations

import json

import pytest

from hbof.shared.config import load_settings
from hbof.shared.http.body_limit import BodyLimitMiddleware
from tests.unit.shared.support import SpyApp, http_scope, run_asgi

KIB = 1024
CALENDAR = "/api/v1/calendar/birth-moment"
OTHER = "/api/v1/yuan-chen-gong/narrative"


def _app(spy: SpyApp) -> BodyLimitMiddleware:
    return BodyLimitMiddleware(
        spy,
        default_max_bytes=64 * KIB,
        path_overrides=(("/api/v1/calendar/", 4 * KIB),),
    )


def _post(
    app: BodyLimitMiddleware,
    path: str,
    chunks: list[bytes],
    *,
    content_length: int | None = None,
):
    headers = [("Content-Type", "application/json")]
    if content_length is not None:
        headers.append(("Content-Length", str(content_length)))
    return run_asgi(app, http_scope(method="POST", path=path, headers=headers), chunks)


def _assert_413(body: bytes) -> None:
    payload = json.loads(body)
    assert payload["error"]["code"] == "API_PAYLOAD_TOO_LARGE"
    assert payload["error"]["details"] == {}


def test_calendar_prefix_accepts_exactly_4_kib() -> None:
    spy = SpyApp()
    body = b"x" * (4 * KIB)
    result = _post(_app(spy), CALENDAR, [body], content_length=len(body))
    assert result.status == 200
    assert spy.seen_bodies == [body]


def test_calendar_prefix_rejects_4_kib_plus_one() -> None:
    spy = SpyApp()
    body = b"x" * (4 * KIB + 1)
    result = _post(_app(spy), CALENDAR, [body], content_length=len(body))
    assert result.status == 413
    assert result.header("content-type") == "application/json"
    _assert_413(result.body)
    assert spy.calls == 0


def test_declared_content_length_over_limit_is_rejected_before_reading() -> None:
    spy = SpyApp()
    result = _post(_app(spy), CALENDAR, [], content_length=10 * KIB)
    assert result.status == 413
    assert result.receive_calls == 0
    assert spy.calls == 0


def test_chunked_body_without_content_length_is_counted() -> None:
    spy = SpyApp()
    chunks = [b"a" * (2 * KIB), b"b" * (2 * KIB), b"c"]
    result = _post(_app(spy), CALENDAR, chunks)
    assert result.status == 413
    _assert_413(result.body)
    assert spy.calls == 0


def test_chunked_body_within_limit_is_replayed_intact() -> None:
    spy = SpyApp()
    chunks = [b'{"a":', b"1", b"}"]
    result = _post(_app(spy), CALENDAR, chunks)
    assert result.status == 200
    assert spy.seen_bodies == [b'{"a":1}']


def test_understated_content_length_does_not_bypass_the_limit() -> None:
    spy = SpyApp()
    result = _post(_app(spy), CALENDAR, [b"x" * (8 * KIB)], content_length=10)
    assert result.status == 413
    assert spy.calls == 0


def test_other_prefixes_use_the_default_limit() -> None:
    spy = SpyApp()
    body = b"y" * (60 * KIB)  # far above 4 KiB, below the 64 KiB default
    assert _post(_app(spy), OTHER, [body], content_length=len(body)).status == 200
    too_big = b"y" * (64 * KIB + 1)
    result = _post(_app(spy), OTHER, [too_big], content_length=len(too_big))
    assert result.status == 413
    assert spy.calls == 1


def test_prefix_must_match_at_segment_boundary() -> None:
    spy = SpyApp()
    body = b"z" * (5 * KIB)
    # "/api/v1/calendarx" lacks the "/api/v1/calendar/" prefix: default limit applies.
    assert _post(_app(spy), "/api/v1/calendarx", [body]).status == 200


def test_longest_matching_prefix_wins() -> None:
    spy = SpyApp()
    app = BodyLimitMiddleware(
        spy,
        default_max_bytes=64 * KIB,
        path_overrides=(("/api/", 32 * KIB), ("/api/v1/calendar/", 4 * KIB)),
    )
    body = b"w" * (8 * KIB)
    assert _post(app, CALENDAR, [body]).status == 413
    assert _post(app, "/api/v1/other", [body]).status == 200


def test_get_without_body_passes() -> None:
    spy = SpyApp()
    result = run_asgi(_app(spy), http_scope(method="GET", path="/healthz"))
    assert result.status == 200
    assert spy.calls == 1


@pytest.mark.parametrize(
    "kwargs",
    [
        {"default_max_bytes": 0},
        {"default_max_bytes": 1024, "path_overrides": (("/api/", 0),)},
        {"default_max_bytes": 1024, "path_overrides": (("api/", 10),)},
    ],
)
def test_invalid_configuration_is_rejected(kwargs: dict[str, object]) -> None:
    with pytest.raises(ValueError):
        BodyLimitMiddleware(SpyApp(), **kwargs)


@pytest.mark.parametrize("default", ["1024", "65536"])
@pytest.mark.parametrize("chunked", [False, True])
@pytest.mark.parametrize(("size", "status"), [(4096, 200), (4097, 413)])
def test_bazi_body_limit_overrides_default(
    default: str, chunked: bool, size: int, status: int
) -> None:
    settings = load_settings({"HBOF_MAX_BODY_BYTES": default})
    spy = SpyApp()
    app = BodyLimitMiddleware(
        spy,
        default_max_bytes=settings.max_body_bytes,
        path_overrides=settings.body_limit_overrides,
    )
    chunks = [b"a" * 2048, b"b" * (size - 2048)]
    result = _post(
        app, "/api/v1/bazi/chart", chunks, content_length=None if chunked else size
    )
    assert result.status == status
    if status == 200:
        assert spy.seen_bodies == [b"".join(chunks)]
    else:
        _assert_413(result.body)
        assert spy.calls == 0
