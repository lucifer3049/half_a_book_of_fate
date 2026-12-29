"""The bucket of the explain endpoints (003 T020, T023; FR-020; research R-10)."""

from __future__ import annotations

import json

from hbof.shared.http.rate_limit import RateLimitMiddleware, TokenBucketRateLimiter
from tests.unit.shared.support import SpyApp, http_scope, run_asgi

ANSWERS = "/api/v1/explain/bazi/answers"


def limited() -> RateLimitMiddleware:
    def limiter(burst: int) -> TokenBucketRateLimiter:
        return TokenBucketRateLimiter(per_minute=60, burst=burst, clock=lambda: 0.0)

    return RateLimitMiddleware(SpyApp(), limiter=limiter(1), explain_limiter=limiter(2))


def code_for(middleware: RateLimitMiddleware, path: str) -> str | None:
    response = run_asgi(middleware, http_scope(path=path, method="POST"))
    if response.status != 429:
        return None
    assert int(response.header("retry-after") or 0) >= 1
    return json.loads(response.body)["error"]["code"]


def test_explain_has_its_own_bucket_and_code() -> None:
    middleware = limited()
    assert [code_for(middleware, ANSWERS) for _ in range(3)] == [
        None,
        None,
        "EXPLAIN_RATE_LIMITED",
    ]
    assert code_for(middleware, "/api/v1/bazi/chart") is None
    assert code_for(middleware, "/api/v1/calendar/birth-moment") is None


def test_status_is_not_counted() -> None:
    middleware = limited()
    for _ in range(5):
        assert code_for(middleware, "/api/v1/explain/status") is None
    assert code_for(middleware, ANSWERS) is None
