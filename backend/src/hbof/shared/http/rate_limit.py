"""Per-client token-bucket rate limiting (tasks T074; FR-035, SC-010; OD-10; R-09).

- Bucket capacity `burst` (default 20), refilled at `per_minute` tokens per minute
  (default 60). BaZi has independent buckets (OD-08). Over the limit → 429
  `BAZI_RATE_LIMITED` or `CAL_RATE_LIMITED` with `Retry-After` (at least 1 second).
  The AI explanation has its own buckets and rates (`EXPLAIN_RATE_LIMITED`, 003 R-10);
  its status, which every page load asks for, is not counted.
- The clock is injectable, so tests are fully deterministic.
- Keys: the IPv4 address, or the IPv6 /64 prefix (so rotating addresses inside one
  allocation does not buy new buckets). At most `max_keys` (default 10,000) buckets are
  tracked; the least recently used one is evicted first.
- The client address is `scope["client"]` as already resolved by
  `TrustedProxyMiddleware`; this module never reads `X-Forwarded-For` (SPEC-004).
- `/healthz` is exempt. In-process state: one worker per container (research R-09).

Pure ASGI. Bucket updates contain no `await`, so they are atomic on the event loop.
"""

from __future__ import annotations

import ipaddress
import math
import time
from collections import OrderedDict
from collections.abc import Callable, Collection
from dataclasses import dataclass

from starlette.types import ASGIApp, Receive, Scope, Send

from hbof.shared.config import BAZI_API_PREFIX, EXPLAIN_API_PREFIX
from hbof.shared.errors import ErrorCode, send_error

DEFAULT_MAX_KEYS = 10_000
EXEMPT_PATHS = ("/healthz", f"{EXPLAIN_API_PREFIX}status")
_IPV6_KEY_PREFIX = 64
_MISSING_CLIENT_KEY = "<none>"
# Absorbs float noise from repeated refills (e.g. 0.95 + 0.05 landing on 0.9999999…).
_EPSILON = 1e-9


def client_key(host: str | None) -> str:
    """Bucket key for a resolved client host: IPv4 address or IPv6 /64 network."""
    if host is None:
        return _MISSING_CLIENT_KEY
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        return host  # not an IP (e.g. a test client name): key on the value as-is
    if isinstance(address, ipaddress.IPv6Address):
        if address.ipv4_mapped is not None:
            return str(address.ipv4_mapped)
        network = ipaddress.IPv6Network((address, _IPV6_KEY_PREFIX), strict=False)
        return str(network)
    return str(address)


@dataclass(slots=True)
class _Bucket:
    tokens: float
    updated_at: float


class TokenBucketRateLimiter:
    """Token buckets keyed by client, with LRU-bounded key tracking."""

    def __init__(
        self,
        *,
        per_minute: int = 60,
        burst: int = 20,
        max_keys: int = DEFAULT_MAX_KEYS,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        for name, value in (
            ("per_minute", per_minute),
            ("burst", burst),
            ("max_keys", max_keys),
        ):
            if value <= 0:
                raise ValueError(f"{name} must be positive")
        self._per_minute = per_minute
        self._burst = burst
        self._max_keys = max_keys
        self._clock = clock
        self._rate_per_second = per_minute / 60.0
        self._buckets: OrderedDict[str, _Bucket] = OrderedDict()

    @property
    def per_minute(self) -> int:
        return self._per_minute

    @property
    def burst(self) -> int:
        return self._burst

    @property
    def max_keys(self) -> int:
        return self._max_keys

    def __len__(self) -> int:
        return len(self._buckets)

    def new_empty_limiter(self) -> TokenBucketRateLimiter:
        """Share settings and clock, keeping tokens and LRU eviction independent."""
        return TokenBucketRateLimiter(
            per_minute=self.per_minute,
            burst=self.burst,
            max_keys=self.max_keys,
            clock=self._clock,
        )

    def acquire(self, key: str) -> int | None:
        """Take a token for `key`: `None` if allowed, else `Retry-After` seconds."""
        now = self._clock()
        bucket = self._buckets.get(key)
        if bucket is None:
            bucket = _Bucket(tokens=float(self._burst), updated_at=now)
            self._buckets[key] = bucket
            while len(self._buckets) > self._max_keys:
                self._buckets.popitem(last=False)
        else:
            self._buckets.move_to_end(key)
            elapsed = max(0.0, now - bucket.updated_at)
            bucket.tokens = min(
                float(self._burst), bucket.tokens + elapsed * self._rate_per_second
            )
            bucket.updated_at = now
        if bucket.tokens >= 1.0 - _EPSILON:
            bucket.tokens = max(0.0, bucket.tokens - 1.0)
            return None
        missing = 1.0 - bucket.tokens
        return max(1, math.ceil(missing / self._rate_per_second - _EPSILON))


class RateLimitMiddleware:
    """Reject over-limit clients with 429 before the request reaches inner layers."""

    def __init__(
        self,
        app: ASGIApp,
        *,
        limiter: TokenBucketRateLimiter,
        explain_limiter: TokenBucketRateLimiter | None = None,
        exempt_paths: Collection[str] = EXEMPT_PATHS,
    ) -> None:
        self.app = app
        self._calendar_limiter = limiter
        self._bazi_limiter = limiter.new_empty_limiter()
        # Not `or`: a limiter without buckets yet counts as false.
        self._explain_limiter = (
            limiter.new_empty_limiter() if explain_limiter is None else explain_limiter
        )
        self._exempt_paths = frozenset(exempt_paths)

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or scope["path"] in self._exempt_paths:
            await self.app(scope, receive, send)
            return
        client = scope.get("client")
        host = client[0] if client else None
        if scope["path"].startswith(BAZI_API_PREFIX):
            limiter, code = self._bazi_limiter, ErrorCode.BAZI_RATE_LIMITED
        elif scope["path"].startswith(EXPLAIN_API_PREFIX):
            limiter, code = self._explain_limiter, ErrorCode.EXPLAIN_RATE_LIMITED
        else:
            limiter, code = self._calendar_limiter, ErrorCode.CAL_RATE_LIMITED
        retry_after = limiter.acquire(
            client_key(host if isinstance(host, str) else None)
        )
        if retry_after is not None:
            await send_error(
                scope,
                receive,
                send,
                code,
                headers={"Retry-After": str(retry_after)},
            )
            return
        await self.app(scope, receive, send)
