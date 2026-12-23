"""T063: token-bucket rate limiting (FR-035, SC-010; OD-10; research R-09).

Fully deterministic: the clock is injected. The limiter keys on the client address
already resolved by `TrustedProxyMiddleware` (`scope["client"]`) and never parses
`X-Forwarded-For` itself (SPEC-004, plan R3-04).
"""

from __future__ import annotations

import ipaddress
import json

import pytest

from hbof.shared.config import load_settings
from hbof.shared.http.rate_limit import (
    DEFAULT_MAX_KEYS,
    RateLimitMiddleware,
    TokenBucketRateLimiter,
    client_key,
)
from hbof.shared.http.trusted_proxy import TrustedProxyMiddleware
from tests.unit.shared.support import SpyApp, http_scope, run_asgi


class FakeClock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock()


# --- token bucket ---------------------------------------------------------------------


def test_defaults_are_burst_20_and_60_per_minute(clock: FakeClock) -> None:
    limiter = TokenBucketRateLimiter(clock=clock)
    assert limiter.burst == 20
    assert limiter.per_minute == 60
    assert limiter.max_keys == DEFAULT_MAX_KEYS == 10_000


def test_burst_of_20_then_rejected_with_retry_after(clock: FakeClock) -> None:
    limiter = TokenBucketRateLimiter(clock=clock)
    assert all(limiter.acquire("k") is None for _ in range(20))
    retry_after = limiter.acquire("k")
    assert retry_after is not None
    assert isinstance(retry_after, int)
    assert retry_after >= 1


def test_refills_60_per_minute(clock: FakeClock) -> None:
    limiter = TokenBucketRateLimiter(clock=clock)
    for _ in range(20):
        limiter.acquire("k")
    assert limiter.acquire("k") is not None
    clock.advance(1.0)  # one token per second
    assert limiter.acquire("k") is None
    assert limiter.acquire("k") is not None
    clock.advance(60.0)  # a full minute refills 60, capped at the burst of 20
    assert all(limiter.acquire("k") is None for _ in range(20))
    assert limiter.acquire("k") is not None


def test_retry_after_reflects_time_until_next_token(clock: FakeClock) -> None:
    limiter = TokenBucketRateLimiter(per_minute=6, burst=1, clock=clock)
    assert limiter.acquire("k") is None
    assert limiter.acquire("k") == 10  # 6/min → one token every 10 s
    clock.advance(4.0)
    assert limiter.acquire("k") == 6
    clock.advance(5.5)
    assert limiter.acquire("k") == 1  # never below 1
    clock.advance(0.5)
    assert limiter.acquire("k") is None


def test_each_key_is_counted_separately(clock: FakeClock) -> None:
    limiter = TokenBucketRateLimiter(burst=2, clock=clock)
    assert limiter.acquire("a") is None
    assert limiter.acquire("a") is None
    assert limiter.acquire("a") is not None
    assert limiter.acquire("b") is None


def test_tracked_keys_are_capped_with_lru_eviction(clock: FakeClock) -> None:
    limiter = TokenBucketRateLimiter(burst=1, max_keys=3, clock=clock)
    for key in ("a", "b", "c"):
        assert limiter.acquire(key) is None
    assert limiter.acquire("a") is not None  # touches "a" → "b" is now least recent
    assert limiter.acquire("d") is None  # evicts "b"
    assert len(limiter) == 3
    assert limiter.acquire("b") is None  # "b" starts again from a full bucket
    assert limiter.acquire("a") is not None  # "a" was kept (recently used)
    assert len(limiter) == 3


def test_key_count_never_exceeds_default_cap(clock: FakeClock) -> None:
    limiter = TokenBucketRateLimiter(clock=clock)
    for n in range(DEFAULT_MAX_KEYS + 50):
        limiter.acquire(str(ipaddress.IPv4Address(0x0A000000 + n)))
    assert len(limiter) == DEFAULT_MAX_KEYS


@pytest.mark.parametrize(
    ("kwargs"),
    [{"per_minute": 0}, {"burst": 0}, {"max_keys": 0}, {"per_minute": -1}],
)
def test_invalid_limiter_settings_are_rejected(kwargs: dict[str, int]) -> None:
    with pytest.raises(ValueError):
        TokenBucketRateLimiter(**kwargs)


# --- key derivation -------------------------------------------------------------------


def test_ipv4_key_is_the_full_address() -> None:
    assert client_key("203.0.113.5") == "203.0.113.5"
    assert client_key("203.0.113.6") != client_key("203.0.113.5")


def test_ipv6_is_keyed_by_slash_64() -> None:
    assert client_key("2001:db8:1:2::1") == client_key("2001:db8:1:2:ffff:ffff:ffff:9")
    assert client_key("2001:db8:1:2::1") != client_key("2001:db8:1:3::1")
    assert client_key("2001:db8:1:2::1") == "2001:db8:1:2::/64"


def test_ipv4_mapped_ipv6_is_keyed_as_ipv4() -> None:
    assert client_key("::ffff:203.0.113.5") == "203.0.113.5"


def test_non_ip_hosts_and_missing_client_still_get_a_key() -> None:
    assert client_key("testclient") == "testclient"
    assert client_key(None) == "<none>"


# --- middleware -----------------------------------------------------------------------


def _get(
    app: RateLimitMiddleware | TrustedProxyMiddleware,
    *,
    path: str = "/api/v1/calendar/solar-terms/2024",
    client: tuple[str, int] | None = ("198.51.100.7", 40000),
    headers: tuple[tuple[str, str], ...] = (),
):
    return run_asgi(
        app, http_scope(method="GET", path=path, client=client, headers=headers)
    )


def test_middleware_returns_429_with_retry_after_and_error_code(
    clock: FakeClock,
) -> None:
    spy = SpyApp()
    app = RateLimitMiddleware(
        spy, limiter=TokenBucketRateLimiter(burst=20, clock=clock)
    )
    statuses = [_get(app).status for _ in range(20)]
    assert statuses == [200] * 20
    limited = _get(app)
    assert limited.status == 429
    retry_after = limited.header("retry-after")
    assert retry_after is not None
    assert retry_after.isdigit()
    assert int(retry_after) >= 1
    assert b'"code":"CAL_RATE_LIMITED"' in limited.body
    assert limited.header("content-type") == "application/json"
    assert spy.calls == 20  # the handler is never reached once limited


def test_each_client_ip_has_its_own_bucket(clock: FakeClock) -> None:
    app = RateLimitMiddleware(
        SpyApp(), limiter=TokenBucketRateLimiter(burst=1, clock=clock)
    )
    assert _get(app, client=("198.51.100.7", 1)).status == 200
    assert _get(app, client=("198.51.100.7", 2)).status == 429
    assert _get(app, client=("198.51.100.8", 1)).status == 200


def test_ipv6_clients_in_same_slash_64_share_a_bucket(clock: FakeClock) -> None:
    app = RateLimitMiddleware(
        SpyApp(), limiter=TokenBucketRateLimiter(burst=1, clock=clock)
    )
    assert _get(app, client=("2001:db8:1:2::1", 1)).status == 200
    assert _get(app, client=("2001:db8:1:2::abcd", 1)).status == 429
    assert _get(app, client=("2001:db8:1:3::1", 1)).status == 200


def test_healthz_is_exempt(clock: FakeClock) -> None:
    app = RateLimitMiddleware(
        SpyApp(), limiter=TokenBucketRateLimiter(burst=1, clock=clock)
    )
    assert all(_get(app, path="/healthz").status == 200 for _ in range(25))
    assert _get(app).status == 200
    assert _get(app).status == 429


def test_forwarded_for_is_not_parsed_by_the_limiter(clock: FakeClock) -> None:
    # Without TrustedProxyMiddleware resolving it, a rotating X-Forwarded-For must not
    # buy new buckets: the limiter only reads the (already resolved) scope client.
    app = RateLimitMiddleware(
        SpyApp(), limiter=TokenBucketRateLimiter(burst=2, clock=clock)
    )
    statuses = [
        _get(app, headers=(("X-Forwarded-For", f"203.0.113.{n}"),)).status
        for n in range(1, 6)
    ]
    assert statuses == [200, 200, 429, 429, 429]


def test_limiter_uses_client_resolved_by_trusted_proxy_layer(clock: FakeClock) -> None:
    limited = RateLimitMiddleware(
        SpyApp(), limiter=TokenBucketRateLimiter(burst=1, clock=clock)
    )
    app = TrustedProxyMiddleware(
        limited, trusted_proxies=(ipaddress.ip_network("10.0.0.0/8"),)
    )
    proxy = ("10.0.0.1", 1)
    spoof_then_real = (("X-Forwarded-For", "6.6.6.6, 198.51.100.7"),)
    other_spoof = (("X-Forwarded-For", "7.7.7.7, 198.51.100.7"),)
    assert _get(app, client=proxy, headers=spoof_then_real).status == 200
    # Same real client behind the proxy, different forged left-most hop → still limited.
    assert _get(app, client=proxy, headers=other_spoof).status == 429
    # A different real client behind the same proxy has its own bucket.
    assert (
        _get(app, client=proxy, headers=(("X-Forwarded-For", "198.51.100.8"),)).status
        == 200
    )


def test_non_http_scopes_are_not_limited(clock: FakeClock) -> None:
    spy = SpyApp()
    app = RateLimitMiddleware(spy, limiter=TokenBucketRateLimiter(burst=1, clock=clock))
    scope = http_scope()
    scope["type"] = "websocket"
    run_asgi(app, scope)
    run_asgi(app, scope)
    assert spy.calls == 2


CALENDAR = "/api/v1/calendar/solar-terms/2024"
BAZI = "/api/v1/bazi/chart"


@pytest.mark.parametrize("order", [(CALENDAR, BAZI), (BAZI, CALENDAR)])
def test_independent_bursts_and_refill(
    clock: FakeClock, order: tuple[str, str]
) -> None:
    settings = load_settings({})
    limiter = TokenBucketRateLimiter(
        burst=settings.rate_limit_burst,
        per_minute=settings.rate_limit_per_minute,
        clock=clock,
    )
    app = RateLimitMiddleware(SpyApp(), limiter=limiter)
    for path in order:
        assert [_get(app, path=path).status for _ in range(20)] == [200] * 20
        limited = _get(app, path=path)
        assert limited.status == 429
        assert limited.header("retry-after") == "1"
        code = "BAZI_RATE_LIMITED" if path == BAZI else "CAL_RATE_LIMITED"
        assert json.loads(limited.body)["error"]["code"] == code
    assert _get(app, path="/healthz").status == 200
    clock.advance(1)
    for path in order:
        assert _get(app, path=path).status == 200
        assert _get(app, path=path).status == 429


@pytest.mark.parametrize("path", [CALENDAR, "/docs", "/missing", "/api/v1/bazix/"])
def test_non_bazi_paths_share_calendar_quota(path: str, clock: FakeClock) -> None:
    app = RateLimitMiddleware(
        SpyApp(), limiter=TokenBucketRateLimiter(burst=1, clock=clock)
    )
    assert _get(app, path=CALENDAR).status == 200
    limited = _get(app, path=path)
    assert limited.status == 429
    assert json.loads(limited.body)["error"]["code"] == "CAL_RATE_LIMITED"
    assert _get(app, path=BAZI).status == 200


@pytest.mark.parametrize(
    ("first", "same", "other"),
    [
        ("198.51.100.1", "198.51.100.1", "198.51.100.2"),
        ("2001:db8:1:2::1", "2001:db8:1:2::2", "2001:db8:1:3::1"),
    ],
)
def test_bazi_prefix_shares_custom_limits_per_source(
    first: str, same: str, other: str, clock: FakeClock
) -> None:
    app = RateLimitMiddleware(
        SpyApp(), limiter=TokenBucketRateLimiter(burst=1, per_minute=6, clock=clock)
    )
    assert _get(app, path=BAZI, client=(first, 1)).status == 200
    limited = _get(app, path="/api/v1/bazi/other", client=(same, 2))
    assert limited.status == 429
    assert limited.header("retry-after") == "10"
    assert json.loads(limited.body)["error"]["code"] == "BAZI_RATE_LIMITED"
    assert _get(app, path=BAZI, client=(other, 1)).status == 200
    clock.advance(10)
    assert _get(app, path=BAZI, client=(same, 1)).status == 200
