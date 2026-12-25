"""Abuse protection that a patient visitor never notices (003 T020; FR-020; SC-008)."""

from __future__ import annotations

import asyncio
from collections.abc import Coroutine
from typing import Any

from fastapi import FastAPI

from hbof.calendar import CalendarService
from hbof.shared.http.rate_limit import RateLimitMiddleware, TokenBucketRateLimiter
from hbof.shared.llm.provider import ProviderResult
from tests.integration.explain_support import (
    ANSWERS,
    STATUS,
    ScriptedProvider,
    ask,
    browser,
    explain_app,
    reply,
    with_limits,
)


def run(work: Coroutine[Any, Any, None]) -> None:
    asyncio.run(asyncio.wait_for(work, timeout=60))


class Clock:
    now = 0.0

    def __call__(self) -> float:
        return self.now


def use_clock(app: FastAPI, clock: Clock) -> None:
    """Before the first request: Starlette builds the middleware then."""
    (limit,) = [m for m in app.user_middleware if m.cls is RateLimitMiddleware]
    configured: Any = limit.kwargs["explain_limiter"]
    limit.kwargs["explain_limiter"] = TokenBucketRateLimiter(
        per_minute=configured.per_minute, burst=configured.burst, clock=clock
    )


def test_a_burst_is_refused_with_a_waiting_time(
    calendar_service: CalendarService,
) -> None:
    app, clock = explain_app(calendar_service, ScriptedProvider()), Clock()
    use_clock(app, clock)

    async def scenario() -> None:
        async with browser(app) as client:
            for _ in range(20):
                assert (await client.post(ANSWERS, json=ask())).status_code == 200
            refused = await client.post(ANSWERS, json=ask())
            assert refused.status_code == 429
            assert refused.json()["error"]["code"] == "EXPLAIN_RATE_LIMITED"
            assert refused.headers["retry-after"] == "1"
            assert (await client.get(STATUS)).status_code == 200
            clock.now += 1
            assert (await client.post(ANSWERS, json=ask())).status_code == 200

    run(scenario())


def test_100_questions_in_a_row_all_succeed(calendar_service: CalendarService) -> None:
    app, clock = explain_app(calendar_service, ScriptedProvider()), Clock()
    use_clock(app, clock)

    async def scenario() -> None:
        async with browser(app) as client:
            for _ in range(100):
                assert (await client.post(ANSWERS, json=ask())).status_code == 200
                clock.now += 5

    run(scenario())


def test_four_people_behind_one_address_ask_at_once(
    calendar_service: CalendarService,
) -> None:
    together = asyncio.Barrier(4)

    async def with_the_others() -> ProviderResult:
        await together.wait()  # passes only when all four are being answered
        return reply()

    app = explain_app(calendar_service, ScriptedProvider(with_the_others))

    async def scenario() -> None:
        async with browser(app) as client:
            answers = await asyncio.gather(
                *(client.post(ANSWERS, json=ask()) for _ in range(4))
            )
            assert [a.status_code for a in answers] == [200] * 4

    run(scenario())


def test_the_fifth_waits_for_its_turn_and_gives_up_in_the_end(
    calendar_service: CalendarService,
) -> None:
    leave = asyncio.Event()

    async def busy() -> ProviderResult:
        await leave.wait()
        return reply()

    provider = ScriptedProvider(busy)
    app = explain_app(calendar_service, provider, limits=with_limits(queue_seconds=0.3))

    async def scenario() -> None:
        async with browser(app) as client, browser(app, "198.51.100.4") as other:
            first = [
                asyncio.create_task(client.post(ANSWERS, json=ask())) for _ in range(4)
            ]
            while len(provider.requests) < 4:
                await asyncio.sleep(0.005)
            gave_up = await client.post(ANSWERS, json=ask())
            assert gave_up.json()["error"]["code"] == "EXPLAIN_RATE_LIMITED"
            assert int(gave_up.headers["retry-after"]) >= 1
            # Somebody else is not held up.
            elsewhere = asyncio.create_task(other.post(ANSWERS, json=ask()))
            while len(provider.requests) < 5:
                await asyncio.sleep(0.005)
            fifth = asyncio.create_task(client.post(ANSWERS, json=ask()))
            await asyncio.sleep(0.05)
            leave.set()
            done = await asyncio.gather(*first, elsewhere, fifth)
            assert [r.status_code for r in done] == [200] * 6

    run(scenario())
