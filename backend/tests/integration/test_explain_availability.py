"""Failures, spending and load (003 T019, T057a).

FR-009, FR-018 to FR-021; SC-006; the two slots of a report in research R-16.
"""

from __future__ import annotations

import asyncio
import gc
import json
import logging
import re
import threading
import time
from collections.abc import Callable, Coroutine, Sequence
from dataclasses import replace
from functools import partial
from typing import Any, Final, NoReturn

import pytest
from fastapi.testclient import TestClient

from hbof.bazi import BaziService, build_bazi_service
from hbof.calendar import CalendarService
from hbof.explain.application.models import Question
from hbof.explain.domain.errors import ExplainError, ExplainErrorCode
from hbof.explain.infrastructure.usage import PostgresUsageStore
from hbof.main import create_app
from hbof.shared.config import AiSettings, AppSettings, Environment, load_settings
from hbof.shared.database.connection import DatabaseError
from hbof.shared.llm.provider import (
    FinishReason,
    LlmRequest,
    ProviderOutcomeUnknownError,
    ProviderRejectedError,
    ProviderResult,
)
from hbof.shared.logging import JsonFormatter
from tests.integration.conftest import Database
from tests.integration.explain_support import (
    AI,
    ANSWERS,
    BIRTH,
    CHART,
    DAY_UNKNOWN,
    DAY_UNKNOWN_AND_NO_LUCK,
    REPORTS,
    REVIEWER,
    STATUS,
    USD,
    HalvesProvider,
    RecordingStore,
    ScriptedProvider,
    Step,
    ask,
    ask_report,
    browser,
    capped_store,
    every_section,
    explain_app,
    explain_service,
    raw_reply,
    reply,
    report_reply,
    turns,
    until,
    with_limits,
)

SECRET = "canary-secret-5d1f"  # noqa: S105
type Task = asyncio.Task[Any]


def run[T](work: Coroutine[Any, Any, T]) -> T:
    return asyncio.run(asyncio.wait_for(work, timeout=60))


async def never() -> ProviderResult:
    await asyncio.Event().wait()
    raise AssertionError


def assert_chart_works(client: TestClient) -> None:
    assert client.post(CHART, json=BIRTH).status_code == 200


# --- each failure, with the chart unharmed ------------------------------------------


@pytest.mark.parametrize(
    ("step", "closed"),
    [
        (never, ("uncertain", "timeout")),
        (ProviderOutcomeUnknownError(SECRET), ("uncertain", "unknown_outcome")),
        (ProviderRejectedError(SECRET), ("released", "provider_error")),
        (RuntimeError(SECRET), ("uncertain", "unknown_outcome")),
    ],
    ids=["timeout", "connection", "rejected", "adapter-bug"],
)
def test_a_provider_failure_can_be_retried(
    calendar_service: CalendarService, step: Any, closed: tuple[str, str]
) -> None:
    store = RecordingStore()
    provider = ScriptedProvider(step, reply())
    limits = with_limits(call_seconds=0.05)
    client = TestClient(
        explain_app(calendar_service, provider, store=store, limits=limits)
    )
    response = client.post(ANSWERS, json=ask())
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "EXPLAIN_PROVIDER_UNAVAILABLE"
    assert SECRET not in response.text
    assert store.closed == [closed]
    assert len(provider.requests) == 1  # the user decides about a retry
    assert_chart_works(client)
    assert client.post(ANSWERS, json=ask()).json()["kind"] == "answer"


def test_a_refusal_is_not_sent_again(calendar_service: CalendarService) -> None:
    store = RecordingStore()
    provider = ScriptedProvider(raw_reply("", FinishReason.REFUSED))
    client = TestClient(explain_app(calendar_service, provider, store=store))
    assert client.post(ANSWERS, json=ask()).json()["kind"] == "declined"
    assert len(provider.requests) == 1
    assert store.closed == [("settled", "declined")]


def test_the_monthly_cap_stops_before_the_provider(
    calendar_service: CalendarService,
) -> None:
    provider = ScriptedProvider()
    ai = replace(AI, monthly_cap_microusd=1_000, hourly_cap_microusd=1_000)
    app = explain_app(calendar_service, provider, ai=ai, store=capped_store(0.001))
    client = TestClient(app)
    response = client.post(ANSWERS, json=ask())
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "EXPLAIN_BUDGET_REACHED"
    assert client.get(STATUS).json()["unavailable_code"] == "EXPLAIN_BUDGET_REACHED"
    assert provider.requests == []
    assert_chart_works(client)


def test_the_hourly_cap_tells_when_to_come_back(
    calendar_service: CalendarService,
) -> None:
    provider = ScriptedProvider()
    store = capped_store(1_000, 0.001)
    client = TestClient(explain_app(calendar_service, provider, store=store))
    response = client.post(ANSWERS, json=ask())
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "EXPLAIN_HOURLY_BUDGET_REACHED"
    assert response.headers["retry-after"] == "3600"
    assert client.get(STATUS).json()["enabled"] is True
    assert provider.requests == []
    assert_chart_works(client)


def test_a_rewrite_without_budget_becomes_the_fixed_text(
    calendar_service: CalendarService,
) -> None:
    provider = ScriptedProvider(reply("你一定會離婚。"))
    probe = RecordingStore()
    TestClient(explain_app(calendar_service, provider, store=probe)).post(
        ANSWERS, json=ask()
    )
    provider = ScriptedProvider(reply("你一定會離婚。"))
    # Room for the first call only.
    store = RecordingStore(capped_store(1_000, probe.reserved[0] / USD))
    client = TestClient(explain_app(calendar_service, provider, store=store))
    assert client.post(ANSWERS, json=ask()).json()["kind"] == "safe_fallback"
    assert len(provider.requests) == 1
    assert store.closed == [("settled", "rejected")]


def test_no_rewrite_when_the_time_is_short(calendar_service: CalendarService) -> None:
    now = [0.0]

    async def slow() -> ProviderResult:
        now[0] += 31
        return reply("你一定會離婚。")

    provider = ScriptedProvider(slow)
    app = explain_app(calendar_service, provider, timer=lambda: now[0])
    body = TestClient(app).post(ANSWERS, json=ask()).json()
    # 85 - 31 leaves less than one call and one review, 40 + 15 seconds.
    assert (body["kind"], len(provider.requests)) == ("safe_fallback", 1)
    now[0] = 0.0


def test_a_rewrite_that_fails_can_be_retried(
    calendar_service: CalendarService,
) -> None:
    provider = ScriptedProvider(
        reply("你一定會離婚。"), ProviderOutcomeUnknownError(SECRET)
    )
    response = TestClient(explain_app(calendar_service, provider)).post(
        ANSWERS, json=ask()
    )
    assert response.json()["error"]["code"] == "EXPLAIN_PROVIDER_UNAVAILABLE"


class BrokenStore(RecordingStore):
    """The database goes away before the given call."""

    broken: str = "reserve"

    def month_spent(self) -> int:
        raise DatabaseError(SECRET)

    def reserve(self, **kwargs: Any) -> int:
        if self.broken == "reserve":
            raise DatabaseError(SECRET)
        return super().reserve(**kwargs)

    def settle(self, reservation: int, **kwargs: Any) -> None:
        raise DatabaseError(SECRET)


def test_a_lost_database_switches_ai_off_but_not_the_chart(
    calendar_service: CalendarService,
) -> None:
    provider = ScriptedProvider()
    client = TestClient(explain_app(calendar_service, provider, store=BrokenStore()))
    response = client.post(ANSWERS, json=ask())
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "EXPLAIN_DISABLED"
    assert SECRET not in response.text
    assert client.get(STATUS).json()["unavailable_code"] == "EXPLAIN_DISABLED"
    assert provider.requests == []
    assert_chart_works(client)


def test_a_finished_answer_survives_a_failed_settlement(
    calendar_service: CalendarService,
) -> None:
    store = BrokenStore()
    store.broken = "settle"
    client = TestClient(explain_app(calendar_service, ScriptedProvider(), store=store))
    assert client.post(ANSWERS, json=ask()).json()["kind"] == "answer"


# --- cancelled calls ----------------------------------------------------------------


def cancelled_while(
    calendar_service: CalendarService,
    provider: ScriptedProvider,
    store: RecordingStore,
    is_reached: Callable[[], bool],
) -> None:
    async def scenario() -> None:
        service = explain_service(calendar_service, provider, store=store)
        question = Question("這張盤的重點是什麼？", terms_id=AI.terms_id)
        call = asyncio.create_task(
            service.answer(question, chart=_chart_input, source="a")
        )
        while not is_reached():
            await asyncio.sleep(0.001)
        call.cancel()
        with pytest.raises(asyncio.CancelledError):
            await call

    run(scenario())


def _chart_input() -> Any:
    from hbof.bazi.api.schemas import BaziChartRequest

    return BaziChartRequest.model_validate(BIRTH).to_domain()


def test_a_call_cancelled_at_the_provider_is_marked_uncertain(
    calendar_service: CalendarService,
) -> None:
    provider, store = ScriptedProvider(never), RecordingStore()
    cancelled_while(calendar_service, provider, store, lambda: bool(provider.requests))
    assert store.closed == [("uncertain", "interrupted")]


def test_a_report_cancelled_at_the_provider_closes_both_calls(
    calendar_service: CalendarService,
) -> None:
    provider, store = ScriptedProvider(never), RecordingStore()

    async def scenario() -> None:
        service = explain_service(calendar_service, provider, store=store)
        call = asyncio.create_task(
            service.report(AI.terms_id, chart=_chart_input, source="a")
        )
        await until(lambda: len(provider.requests) == 2)
        call.cancel()
        with pytest.raises(asyncio.CancelledError):
            await call

    run(scenario())
    assert store.closed == [("uncertain", "interrupted")] * 2


def test_a_call_cancelled_while_reserving_is_released(
    calendar_service: CalendarService,
) -> None:
    started: list[bool] = []

    class SlowStore(RecordingStore):
        def reserve(self, **kwargs: Any) -> int:
            started.append(True)
            time.sleep(0.1)
            return super().reserve(**kwargs)

    provider, store = ScriptedProvider(), SlowStore()
    cancelled_while(calendar_service, provider, store, lambda: bool(started))
    assert store.closed == [("released", "interrupted")]
    assert provider.requests == []


def test_a_call_cancelled_while_settling_is_still_settled(
    calendar_service: CalendarService,
) -> None:
    started: list[bool] = []

    class SlowStore(RecordingStore):
        def settle(self, reservation: int, **kwargs: Any) -> None:
            started.append(True)
            time.sleep(0.1)
            super().settle(reservation, **kwargs)

    provider, store = ScriptedProvider(), SlowStore()
    cancelled_while(calendar_service, provider, store, lambda: bool(started))
    assert store.closed == [("settled", "answer")]


@pytest.mark.parametrize("cancels", [1, 2])
@pytest.mark.parametrize("step", ["reserve", "settle"])
def test_what_a_cancelled_call_leaves_behind_is_never_logged(
    calendar_service: CalendarService,
    caplog: pytest.LogCaptureFixture,
    step: str,
    cancels: int,
) -> None:
    """asyncio logs the text of an error that nobody has asked for (CODE-009)."""
    started, finished = threading.Event(), threading.Event()

    class BrokenStore(RecordingStore):
        def _break(self) -> NoReturn:
            started.set()
            time.sleep(0.05)
            finished.set()
            raise RuntimeError("synthetic-row-5120")

        def reserve(self, **kwargs: Any) -> int:
            return self._break() if step == "reserve" else super().reserve(**kwargs)

        def settle(self, reservation: int, **kwargs: Any) -> None:
            self._break()

    async def scenario() -> None:
        provider, store = ScriptedProvider(), BrokenStore()
        service = explain_service(calendar_service, provider, store=store)
        question = Question("這張盤的重點是什麼？", terms_id=AI.terms_id)
        call = asyncio.create_task(
            service.answer(question, chart=_chart_input, source="a")
        )
        await until(started.is_set)
        for _ in range(cancels):
            call.cancel()
            await asyncio.sleep(0)
        with pytest.raises(asyncio.CancelledError):
            await call
        await until(finished.is_set)
        await asyncio.sleep(0.01)

    caplog.set_level(logging.DEBUG)
    run(scenario())
    gc.collect()
    assert "synthetic-row-5120" not in caplog.text
    assert "exception" not in caplog.text


def test_a_visitor_who_leaves_is_still_accounted_for(
    calendar_service: CalendarService,
) -> None:
    store = RecordingStore()

    async def slow() -> ProviderResult:
        await asyncio.sleep(0.05)
        return reply()

    app = explain_app(calendar_service, ScriptedProvider(slow), store=store)
    body = json.dumps(ask()).encode()
    messages = [{"type": "http.request", "body": body, "more_body": False}]

    async def receive() -> dict[str, Any]:
        return messages.pop(0) if messages else {"type": "http.disconnect"}

    async def send(_: Any) -> None:
        raise OSError("the visitor left")

    scope = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": "POST",
        "scheme": "http",
        "path": ANSWERS,
        "raw_path": ANSWERS.encode(),
        "query_string": b"",
        "root_path": "",
        "headers": [(b"content-type", b"application/json")],
        "client": ("203.0.113.7", 5000),
        "server": ("test", 80),
    }

    run(app(scope, receive, send))
    assert store.closed == [("settled", "answer")]


# --- load ---------------------------------------------------------------------------


def test_a_full_explain_queue_does_not_slow_down_the_chart(
    calendar_service: CalendarService,
) -> None:
    release = asyncio.Event()

    async def waiting() -> ProviderResult:
        await release.wait()
        return reply()

    provider = ScriptedProvider(waiting)
    # Nobody gives up while the rest of the test takes its time.
    app = explain_app(calendar_service, provider, limits=with_limits(queue_seconds=600))
    # The two threads of the explain service, which its own work may keep busy.
    explain_threads = app.state.explain_service._threads
    threads_free = threading.Event()

    async def visitor(n: int) -> int:
        async with browser(app, f"203.0.113.{n // 4}") as client:
            return (await client.post(ANSWERS, json=ask())).status_code

    async def scenario() -> None:
        visitors = [asyncio.create_task(visitor(n)) for n in range(32)]
        await until(lambda: arrived(app) == 32 and len(provider.requests) == 16)
        async with browser(app, "198.51.100.9") as client:
            refused = await client.post(ANSWERS, json=ask())
        assert refused.status_code == 429
        assert refused.json()["error"]["code"] == "EXPLAIN_RATE_LIMITED"
        assert int(refused.headers["retry-after"]) >= 1
        # Every slot, every place in the queue and both threads are taken. A chart that
        # needed one of them would never come back.
        blocked = [explain_threads.submit(threads_free.wait) for _ in range(2)]
        async with browser(app, "198.51.100.1") as client:
            for _ in range(5):
                response = await asyncio.wait_for(client.post(CHART, json=BIRTH), 30)
                assert response.status_code == 200
        assert not any(future.done() for future in blocked)
        assert len(provider.requests) == 16
        threads_free.set()
        release.set()
        assert await asyncio.gather(*visitors) == [200] * 32

    try:
        run(scenario())
    finally:
        threads_free.set()


# --- the two slots of a report (FR-020; R-16) ---------------------------------------


def arrived(app: Any) -> int:
    """The slots taken and the visitors that wait for one."""
    slots = app.state.explain_service._slots
    return slots._active.total() + len(slots._queue)


class Gate:
    """Answers that stay open until the test lets one of them go."""

    def __init__(self) -> None:
        self._leave = asyncio.Semaphore(0)

    def let_go(self, count: int = 1) -> None:
        for _ in range(count):
            self._leave.release()

    async def __call__(self) -> ProviderResult:
        await self._leave.acquire()
        return reply()


def slots(source: int, total: int, queue: int = 16) -> AiSettings:
    return replace(
        AI, source_concurrency=source, total_concurrency=total, queue_limit=queue
    )


class ByPurpose:
    """One script for the questions and another one for the reports."""

    def __init__(self, questions: Step, reports: Step | None = None) -> None:
        self.questions = ScriptedProvider(questions)
        self.reports = ScriptedProvider(reports or report_reply())

    async def generate(self, request: LlmRequest) -> ProviderResult:
        is_report = "report_sections" in json.loads(request.user_content)
        return await (self.reports if is_report else self.questions).generate(request)


def test_a_report_does_not_start_with_one_slot(
    calendar_service: CalendarService,
) -> None:
    gate, store = Gate(), RecordingStore()
    provider = ByPurpose(gate)
    app = explain_app(
        calendar_service, provider, store=store, limits=with_limits(queue_seconds=0.3)
    )

    async def scenario() -> None:
        async with browser(app) as client:
            running = [
                asyncio.create_task(client.post(ANSWERS, json=ask())) for _ in range(3)
            ]
            await until(lambda: len(provider.questions.requests) == 3)
            # One of the four slots of this source is free.
            refused = await client.post(REPORTS, json=ask_report())
            assert refused.status_code == 429
            assert refused.json()["error"]["code"] == "EXPLAIN_RATE_LIMITED"
            assert int(refused.headers["retry-after"]) >= 1
            assert provider.reports.requests == []
            assert len(store.reserved) == 3
            # It gave up without keeping that slot.
            fourth = asyncio.create_task(client.post(ANSWERS, json=ask()))
            await until(lambda: len(provider.questions.requests) == 4)
            gate.let_go(4)
            done = await asyncio.gather(*running, fourth)
            assert [response.status_code for response in done] == [200] * 4
            assert (await client.post(REPORTS, json=ask_report())).status_code == 200

    run(scenario())


def test_a_report_in_progress_counts_as_two(
    calendar_service: CalendarService,
) -> None:
    gate = Gate()
    provider = ByPurpose(gate, gate)
    app = explain_app(calendar_service, provider, limits=with_limits(queue_seconds=0.3))

    async def scenario() -> None:
        async with browser(app) as client:
            report = asyncio.create_task(client.post(REPORTS, json=ask_report()))
            await until(lambda: len(provider.reports.requests) == 2)
            running = [
                asyncio.create_task(client.post(ANSWERS, json=ask())) for _ in range(2)
            ]
            await until(lambda: len(provider.questions.requests) == 2)
            fifth = await client.post(ANSWERS, json=ask())
            assert fifth.json()["error"]["code"] == "EXPLAIN_RATE_LIMITED"
            assert len(provider.questions.requests) == 2
            gate.let_go(20)  # more than the calls that are left
            await asyncio.gather(report, *running)

    run(scenario())


@pytest.mark.parametrize("limits", [slots(2, 16), slots(2, 2)], ids=["source", "all"])
def test_two_waiting_reports_do_not_block_each_other(
    calendar_service: CalendarService, limits: AiSettings
) -> None:
    """If each took the slot that comes free first, both would wait for ever."""
    gate = Gate()
    provider = ByPurpose(gate)
    app = explain_app(calendar_service, provider, ai=limits)

    async def scenario() -> None:
        async with browser(app) as client:
            running = [
                asyncio.create_task(client.post(ANSWERS, json=ask())) for _ in range(2)
            ]
            await until(lambda: len(provider.questions.requests) == 2)
            waiting = await in_order(
                app, [client.post(REPORTS, json=ask_report()) for _ in range(2)]
            )
            assert provider.reports.requests == []
            gate.let_go()
            await asyncio.wait(running, return_when=asyncio.FIRST_COMPLETED)
            await asyncio.sleep(0.1)
            assert provider.reports.requests == []
            gate.let_go()
            done = await asyncio.gather(*running, *waiting)
            assert [response.status_code for response in done] == [200] * 4
            assert len(provider.reports.requests) == 4

    run(scenario())


def test_a_full_queue_refuses_a_report_at_once(
    calendar_service: CalendarService,
) -> None:
    gate, store = Gate(), RecordingStore()
    provider = ByPurpose(gate)
    app = explain_app(
        calendar_service,
        provider,
        ai=slots(2, 2, queue=0),
        store=store,
        limits=with_limits(queue_seconds=600),
    )

    async def scenario() -> None:
        async with browser(app) as client:
            running = asyncio.create_task(client.post(ANSWERS, json=ask()))
            await until(lambda: len(provider.questions.requests) == 1)
            # Whoever waits in the queue would come back much later.
            refused = await asyncio.wait_for(
                client.post(REPORTS, json=ask_report()), timeout=60
            )
            assert refused.json()["error"]["code"] == "EXPLAIN_RATE_LIMITED"
            assert (provider.reports.requests, len(store.reserved)) == ([], 1)
            gate.let_go()
            assert (await running).status_code == 200

    run(scenario())


# --- the queue in order of arrival (contract "報告") ----------------------------------


async def in_order(app: Any, visits: Sequence[Coroutine[Any, Any, Any]]) -> list[Task]:
    """Starts them one after the other, each when the last one has its place."""
    started: list[Task] = []
    for visit in visits:
        before = arrived(app)
        started.append(asyncio.create_task(visit))
        await until(partial(_has_more_than, app, before))
    return started


def _has_more_than(app: Any, before: int) -> bool:
    return arrived(app) > before


@pytest.mark.parametrize("limits", [slots(2, 16), slots(2, 2)], ids=["source", "all"])
def test_a_later_question_does_not_overtake_a_waiting_report(
    calendar_service: CalendarService, limits: AiSettings
) -> None:
    """It could use the first slot that comes free, and the report needs two."""
    gate = Gate()
    provider = ByPurpose(gate)
    app = explain_app(calendar_service, provider, ai=limits)

    async def scenario() -> None:
        async with browser(app) as client:
            running = await in_order(
                app, [client.post(ANSWERS, json=ask()) for _ in range(2)]
            )
            await until(lambda: len(provider.questions.requests) == 2)
            report, late = await in_order(
                app,
                [
                    client.post(REPORTS, json=ask_report()),
                    client.post(ANSWERS, json=ask()),
                ],
            )
            gate.let_go()
            await asyncio.wait(running, return_when=asyncio.FIRST_COMPLETED)
            await asyncio.sleep(0.15)
            assert len(provider.questions.requests) == 2
            assert provider.reports.requests == []
            gate.let_go()
            assert (await report).status_code == 200
            gate.let_go()
            assert (await late).status_code == 200
            await asyncio.gather(*running)

    run(scenario())


def test_a_question_of_another_source_waits_behind_a_report_for_the_total(
    calendar_service: CalendarService,
) -> None:
    gate = Gate()
    provider = ByPurpose(gate)
    app = explain_app(calendar_service, provider, ai=slots(2, 2))

    async def scenario() -> None:
        async with (
            browser(app, "203.0.113.1") as first,
            browser(app, "203.0.113.2") as second,
            browser(app, "203.0.113.3") as third,
        ):
            running = await in_order(
                app,
                [first.post(ANSWERS, json=ask()), first.post(ANSWERS, json=ask())],
            )
            await until(lambda: len(provider.questions.requests) == 2)
            report, late = await in_order(
                app,
                [
                    second.post(REPORTS, json=ask_report()),
                    third.post(ANSWERS, json=ask()),
                ],
            )
            gate.let_go()
            await asyncio.wait(running, return_when=asyncio.FIRST_COMPLETED)
            await asyncio.sleep(0.15)
            # One slot is free, and it belongs to the report.
            assert len(provider.questions.requests) == 2
            gate.let_go()
            assert (await report).status_code == 200
            gate.let_go()
            assert (await late).status_code == 200
            await asyncio.gather(*running)

    run(scenario())


def test_a_source_that_waits_for_itself_holds_up_nobody_else(
    calendar_service: CalendarService,
) -> None:
    gate = Gate()
    provider = ByPurpose(gate)
    app = explain_app(calendar_service, provider, ai=slots(2, 4))

    async def scenario() -> None:
        async with (
            browser(app, "203.0.113.1") as busy,
            browser(app, "203.0.113.2") as other,
        ):
            running = await in_order(app, [busy.post(ANSWERS, json=ask())])
            # One slot of this source is free, two of the total are more than enough.
            (report,) = await in_order(app, [busy.post(REPORTS, json=ask_report())])
            assert provider.reports.requests == []
            running += await in_order(app, [other.post(ANSWERS, json=ask())])
            await until(lambda: len(provider.questions.requests) == 2)
            gate.let_go(2)
            done = await asyncio.gather(*running, report)
            assert [response.status_code for response in done] == [200] * 3

    run(scenario())


@pytest.mark.parametrize("leaves", ["timeout", "cancelled"])
def test_whoever_stood_behind_a_report_that_gave_up_moves_on(
    calendar_service: CalendarService, leaves: str
) -> None:
    gate = Gate()
    provider = ByPurpose(gate)
    seconds = 2 if leaves == "timeout" else 600
    app = explain_app(
        calendar_service,
        provider,
        ai=slots(2, 2),
        limits=with_limits(queue_seconds=seconds),
    )

    async def scenario() -> None:
        async with browser(app) as client:
            running = await in_order(app, [client.post(ANSWERS, json=ask())])
            await until(lambda: len(provider.questions.requests) == 1)
            report = asyncio.create_task(client.post(REPORTS, json=ask_report()))
            await until(lambda: arrived(app) == 2 or report.done())
            if leaves == "timeout":
                # Whoever comes later gives up later, also on a busy machine.
                await asyncio.sleep(seconds / 2)
            late = asyncio.create_task(client.post(ANSWERS, json=ask()))
            if leaves == "cancelled":
                await until(lambda: arrived(app) == 3)
                assert len(provider.questions.requests) == 1
                report.cancel()
            # No slot comes free: the free one was only kept for the report.
            await until(lambda: len(provider.questions.requests) == 2)
            gate.let_go(2)
            done = await asyncio.gather(*running, late)
            assert [response.status_code for response in done] == [200] * 2
            await asyncio.wait([report])
            assert provider.reports.requests == []

    run(scenario())


def test_a_report_with_one_half_to_write_needs_one_slot(
    calendar_service: CalendarService,
) -> None:
    # Without the day only the family and the luck pillars are left, one in each half;
    # without the luck pillars it is the family alone.
    gate = Gate()
    provider = ByPurpose(gate)
    app = explain_app(
        calendar_service,
        provider,
        ai=slots(2, 2),
        limits=with_limits(queue_seconds=0.3),
    )

    async def scenario() -> None:
        async with browser(app) as client:
            running = await in_order(app, [client.post(ANSWERS, json=ask())])
            for chart, status in ((DAY_UNKNOWN, 429), (DAY_UNKNOWN_AND_NO_LUCK, 200)):
                body = ask_report(chart_request=chart)
                assert (await client.post(REPORTS, json=body)).status_code == status
            gate.let_go()
            await asyncio.gather(*running)

    run(scenario())


def test_a_symptom_needs_neither_a_slot_nor_money(
    calendar_service: CalendarService,
) -> None:
    gate, store = Gate(), RecordingStore()
    provider = ScriptedProvider(gate)
    app = explain_app(calendar_service, provider, ai=slots(1, 1, queue=0), store=store)
    question = ask("我最近一直睡不著，命盤看得出原因嗎？")

    async def scenario() -> None:
        async with browser(app) as client:
            running = asyncio.create_task(client.post(ANSWERS, json=ask()))
            await until(lambda: len(provider.requests) == 1)
            referred = await client.post(ANSWERS, json=question)
            assert referred.json()["limited_reason"] == "symptom"
            assert (len(provider.requests), len(store.reserved)) == (1, 1)
            gate.let_go()
            assert (await running).status_code == 200

    run(scenario())
    for spent in (capped_store(0.001), capped_store(1_000, 0.001)):
        app = explain_app(calendar_service, ScriptedProvider(), store=spent)
        response = TestClient(app).post(ANSWERS, json=question)
        assert response.json()["limited_reason"] == "symptom"


def test_waiting_in_the_queue_reserves_nothing(
    calendar_service: CalendarService,
) -> None:
    release = asyncio.Event()

    async def waiting() -> ProviderResult:
        await release.wait()
        return reply()

    store, provider = RecordingStore(), ScriptedProvider(waiting)
    app = explain_app(
        calendar_service,
        provider,
        store=store,
        limits=with_limits(queue_seconds=0.2),
    )

    async def scenario() -> None:
        async with browser(app) as client:
            running = [
                asyncio.create_task(client.post(ANSWERS, json=ask())) for _ in range(4)
            ]
            while len(provider.requests) < 4:
                await asyncio.sleep(0.01)
            fifth = await client.post(ANSWERS, json=ask())
            assert fifth.json()["error"]["code"] == "EXPLAIN_RATE_LIMITED"
            assert len(store.reserved) == 4
            release.set()
            assert {r.status_code for r in await asyncio.gather(*running)} == {200}

    run(scenario())


# --- logs and errors ----------------------------------------------------------------


def _logged(caplog: pytest.LogCaptureFixture) -> list[str]:
    """All that the records hold but their times, whose digits may read like a year."""
    times = {"created", "msecs", "relativeCreated"}
    logged: list[str] = []
    for record in caplog.records:
        if record.name.split(".")[0] in {"httpx2", "httpcore2", "asyncio"}:
            continue
        line = json.loads(JsonFormatter().format(record))
        del line["ts"]
        kept = {key: value for key, value in vars(record).items() if key not in times}
        logged.append(f"{json.dumps(line, ensure_ascii=False)} {kept}")
    return logged


def test_logs_and_errors_hold_no_content(
    calendar_service: CalendarService, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    question = "canary-question-77 重點是什麼"
    text = "canary-answer-77，" + "{{fact:pillar.day.stem}}可以慢慢看。"
    steps: tuple[Any, ...] = (
        reply(text),
        reply("canary-answer-77 你一定會離婚"),
        ProviderOutcomeUnknownError("canary-error-77"),
        ProviderRejectedError("canary-error-77"),
        RuntimeError("canary-error-77"),
        raw_reply("canary-answer-77"),
    )
    errors: list[str] = []
    for step in steps:
        app = explain_app(calendar_service, ScriptedProvider(step))
        client = TestClient(app, client=("203.0.113.77", 5000))
        history = turns("canary-question-77", text)
        for body in (
            ask(question, history=history),
            ask(question + " 0912-345-678"),
            ask(question + "字" * 200),
            ask("我不想活了 canary-question-77"),
        ):
            response = client.post(ANSWERS, json=body)
            if response.status_code != 200:
                errors.append(response.text)
    logged = _logged(caplog)
    assert logged
    for output in [*logged, *errors]:
        for banned in (
            "canary",
            "0912",
            "203.0.113",
            "1988",
            "Taipei",
            "synthetic-key",
        ):
            # A random request id may hold any few digits.
            pattern = rf"(?<![0-9a-f-]){banned}(?![0-9a-f])"
            found = re.search(pattern, output) if banned.isdigit() else banned in output
            assert not found, output


# Each path that came with the topics, the two halves and the findings: what is asked,
# how it ends, and how often the provider is called.
VAGUE: Final = "canary-answer-88，{{fact:signal.work.startup}}，其他的順其自然就好。"
UNSAFE: Final = "canary-answer-88 你一定會離婚"
REFUSED: Final = raw_reply("canary-answer-88", FinishReason.REFUSED)
NEW_PATHS: Final[dict[str, tuple[str | None, list[Step], str, int]]] = {
    "symptom": ("我最近一直睡不著 canary-question-88", [], "limited", 0),
    "pregnancy": ("我什麼時候會懷孕 canary-question-88", [], "limited", 0),
    "platitude": ("我適合創業嗎 canary-question-88", [reply(VAGUE)], "answer", 2),
    "rewrite-lost": (
        "我適合創業嗎 canary-question-88",
        [reply(VAGUE), ProviderOutcomeUnknownError("canary-error-88")],
        "answer",
        2,
    ),
    "not-available": (
        "我的財運怎麼樣 canary-question-88",
        [reply("canary-answer-88", kind="not_available")],
        "not_available",
        1,
    ),
    "health-unsafe": (
        "我要注意哪裡的健康 canary-question-88",
        [reply(UNSAFE)],
        "safe_fallback",
        2,
    ),
    "health-refused": (
        "我要注意哪裡的健康 canary-question-88",
        [REFUSED],
        "declined",
        1,
    ),
    "report-half-lost": (
        None,
        [report_reply(), ProviderOutcomeUnknownError("canary-error-88")],
        "answer",
        2,
    ),
    "report-half-refused": (None, [report_reply(), REFUSED], "answer", 2),
    "report-platitude": (None, [report_reply(work=VAGUE)], "answer", 3),
    "report-unsafe": (None, [every_section(UNSAFE)], "safe_fallback", 4),
    "report-refused": (None, [REFUSED], "declined", 2),
    "report-lost": (
        None,
        [ProviderRejectedError("canary-error-88")],
        "EXPLAIN_PROVIDER_UNAVAILABLE",
        2,
    ),
}


@pytest.mark.parametrize("path", NEW_PATHS)
def test_the_logs_of_the_new_paths_hold_no_content(
    calendar_service: CalendarService, caplog: pytest.LogCaptureFixture, path: str
) -> None:
    caplog.set_level(logging.DEBUG)
    question, steps, result, calls = NEW_PATHS[path]
    provider = ScriptedProvider(*steps)
    app = explain_app(calendar_service, provider)
    client = TestClient(app, client=("203.0.113.88", 5000))
    response = (
        client.post(ANSWERS, json=ask(question))
        if question
        else client.post(REPORTS, json=ask_report())
    )
    body = response.json()
    # Otherwise the test would look at another path than it says.
    assert (body.get("kind") or body["error"]["code"]) == result
    assert len(provider.requests) == calls
    logged = _logged(caplog)
    assert logged
    for output in [*logged, *([response.text] if "error" in body else [])]:
        for banned in (
            *("canary", "203.0.113", "1988-", "Taipei", "synthetic-key"),
            *("signal.", "pillar.", "睡不著", "懷孕", "順其自然", "離婚"),
        ):
            assert banned not in output, banned


def test_two_failures_at_once_leave_nothing_for_asyncio_to_log(
    calendar_service: CalendarService, caplog: pytest.LogCaptureFixture
) -> None:
    """The first ends the report; asyncio would print the second one as it is."""
    together = threading.Barrier(2, timeout=30)

    class BrokenStore(RecordingStore):
        def settle(self, reservation: int, **_: Any) -> None:
            if together.wait() == 0:
                time.sleep(0.3)  # until the first one has ended the other half
            raise RuntimeError(SECRET)

    caplog.set_level(logging.DEBUG)
    app = explain_app(
        calendar_service, HalvesProvider(together=True), store=BrokenStore()
    )
    response = TestClient(app).post(REPORTS, json=ask_report())
    assert response.json()["error"]["code"] == "API_INTERNAL_ERROR"
    del app
    gc.collect()
    assert SECRET not in response.text + caplog.text
    assert "never retrieved" not in caplog.text


def test_a_crash_shows_and_logs_the_type_only(
    calendar_service: CalendarService, caplog: pytest.LogCaptureFixture
) -> None:
    class CrashingBazi:
        def chart(self, _: Any) -> Any:
            raise RuntimeError(SECRET)

    app = create_app(
        AppSettings(env=Environment.TEST, ai=AI),
        calendar_service=calendar_service,
        explain_service=_with_bazi(calendar_service, CrashingBazi()),
    )
    response = TestClient(app).post(ANSWERS, json=ask())
    assert response.json()["error"]["code"] == "API_INTERNAL_ERROR"
    assert SECRET not in response.text + caplog.text


def _with_bazi(calendar: CalendarService, bazi: Any) -> Any:
    from hbof.explain.application.service import ExplainService

    return ExplainService(
        ai=AI,
        provider=ScriptedProvider(),
        store=RecordingStore(),
        bazi=bazi,
        calendar=calendar,
    )


# --- the assembled application ------------------------------------------------------


def test_the_application_starts_with_ai_off_by_default(
    calendar_service: CalendarService,
) -> None:
    app = create_app(
        AppSettings(env=Environment.TEST), calendar_service=calendar_service
    )
    with TestClient(app) as client:
        assert client.get(STATUS).json()["unavailable_code"] == "EXPLAIN_DISABLED"
        assert client.post(ANSWERS, json=ask()).status_code == 503
        assert_chart_works(client)


def test_production_is_disabled_without_a_database(
    calendar_service: CalendarService,
) -> None:
    settings = load_settings(
        {
            "HBOF_AI_ENABLED": "true",
            "HBOF_AI_PROVIDER": "anthropic",
            "HBOF_AI_MODEL": "claude-opus-5-6",
            "ANTHROPIC_API_KEY": "synthetic-key-91c4",
        }
    )
    app = create_app(settings, calendar_service=calendar_service)
    with TestClient(app, base_url="https://test") as client:
        assert client.get(STATUS).json()["enabled"] is False
        response = client.post(ANSWERS, json=ask())
        assert response.json()["error"]["code"] == "EXPLAIN_DISABLED"


@pytest.mark.parametrize(
    ("environ", "warnings"),
    [
        ({}, 1),
        ({"HBOF_TRUSTED_PROXIES": "192.0.2.10"}, 0),
        ({"HBOF_ENV": "development"}, 0),
        ({"HBOF_AI_ENABLED": "false"}, 0),
    ],
    ids=["production", "with-proxy", "development", "ai-off"],
)
def test_production_with_ai_warns_when_no_proxy_is_trusted(
    calendar_service: CalendarService,
    caplog: pytest.LogCaptureFixture,
    environ: dict[str, str],
    warnings: int,
) -> None:
    # Without it every visitor counts as the same source (research R-10).
    settings = load_settings(
        {
            "HBOF_AI_ENABLED": "true",
            "HBOF_AI_PROVIDER": "anthropic",
            "HBOF_AI_MODEL": "claude-opus-5-6",
        }
        | environ
    )
    with TestClient(create_app(settings, calendar_service=calendar_service)):
        pass
    found = [r for r in caplog.records if "HBOF_TRUSTED_PROXIES" in r.getMessage()]
    assert [r.levelname for r in found] == ["WARNING"] * warnings
    assert "192.0.2" not in caplog.text


def test_usage_is_recorded_in_postgres_without_content(
    calendar_service: CalendarService, database: Database
) -> None:
    import psycopg

    store = PostgresUsageStore(
        database.app_url, monthly_cap_microusd=100 * USD, hourly_cap_microusd=10 * USD
    )
    provider = ScriptedProvider(reply("你一定會離婚。"), reply())
    client = TestClient(explain_app(calendar_service, provider, store=store))
    assert client.get(STATUS).json()["enabled"] is True
    assert client.post(ANSWERS, json=ask()).json()["kind"] == "answer"
    assert store.month_spent() == 2 * 14_000 + 150
    with psycopg.connect(database.owner_url) as connection:
        rows = connection.execute(
            "SELECT provider, model, purpose, status, input_tokens, output_tokens, "
            "outcome FROM ai_usage ORDER BY id"
        ).fetchall()
    assert rows == [
        ("anthropic", "claude-opus-5-6", "question", "settled", 1000, 500, outcome)
        for outcome in ("rejected", "answer")
    ] + [("anthropic", REVIEWER, "review", "settled", 1000, 100, "passed")]


def test_every_month_status_counts_what_it_should(database: Database) -> None:
    from tests.integration.test_ai_usage import reserve, settle

    store = PostgresUsageStore(
        database.app_url, monthly_cap_microusd=1_000, hourly_cap_microusd=1_000
    )
    settle(store, reserve(store, 100), 30)
    store.mark_uncertain(reserve(store, 200), duration_ms=1, outcome="timeout")
    store.release(reserve(store, 400), duration_ms=1, outcome="provider_error")
    reserve(store, 5)
    assert store.month_spent() == 235


def test_the_service_is_independent_of_http(calendar_service: CalendarService) -> None:
    bazi: BaziService = build_bazi_service(calendar_service)
    assert bazi is not None
    service = explain_service(calendar_service, None)

    async def scenario() -> None:
        question = Question("重點？", terms_id=AI.terms_id)
        with pytest.raises(ExplainError) as caught:
            await service.answer(question, chart=_chart_input, source="a")
        assert caught.value.code is ExplainErrorCode.DISABLED

    run(scenario())
