"""Concurrency limits of the explain endpoints (003 T020; FR-020; research R-10)."""

from __future__ import annotations

import asyncio
from collections.abc import Callable, Coroutine
from typing import Any

import pytest

from hbof.explain.application.slots import BusyError, Slots


def run(test: Callable[[], Coroutine[Any, Any, None]]) -> None:
    asyncio.run(asyncio.wait_for(test(), timeout=10))


class Visit:
    """Holds one slot until told to leave."""

    def __init__(self, slots: Slots, source: str) -> None:
        self.entered = False
        self._leave = asyncio.Event()
        self.task = asyncio.create_task(self._visit(slots, source))

    async def _visit(self, slots: Slots, source: str) -> None:
        async with slots.hold(source):
            self.entered = True
            await self._leave.wait()

    async def leave(self) -> None:
        self._leave.set()
        await self.task


async def settle_down() -> None:
    for _ in range(5):
        await asyncio.sleep(0)


def slots(source: int = 1, total: int = 2, queue: int = 2, wait: float = 5) -> Slots:
    return Slots(
        source_limit=source, total_limit=total, queue_limit=queue, wait_seconds=wait
    )


def test_a_source_waits_for_its_own_slot_while_others_pass() -> None:
    async def scenario() -> None:
        gate = slots()
        first, second = Visit(gate, "a"), Visit(gate, "a")
        other = Visit(gate, "b")
        await settle_down()
        assert (first.entered, second.entered, other.entered) == (True, False, True)
        await first.leave()
        await settle_down()
        assert second.entered
        await second.leave()
        await other.leave()

    run(scenario)


def test_the_queue_is_first_come_first_served() -> None:
    async def scenario() -> None:
        gate = slots(source=5, total=1, queue=3)
        visits = [Visit(gate, str(n)) for n in range(4)]
        for n, visit in enumerate(visits):
            await settle_down()
            assert [v.entered for v in visits] == [m <= n for m in range(4)]
            await visit.leave()

    run(scenario)


def test_a_full_queue_is_refused_at_once() -> None:
    async def scenario() -> None:
        gate = slots(total=1, queue=1)
        first, second = Visit(gate, "a"), Visit(gate, "b")
        await settle_down()
        with pytest.raises(BusyError):
            async with gate.hold("c"):
                pass
        await first.leave()
        await second.leave()

    run(scenario)


def test_waiting_ends_after_the_time_limit() -> None:
    async def scenario() -> None:
        gate = slots(total=1, wait=0.02)
        first = Visit(gate, "a")
        await settle_down()
        with pytest.raises(BusyError):
            async with gate.hold("b"):
                pass
        await first.leave()
        # The one that gave up left nothing behind.
        async with gate.hold("c"):
            pass

    run(scenario)


def test_a_cancelled_visitor_gives_its_slot_back() -> None:
    async def scenario() -> None:
        gate = slots(total=1)
        first, waiting = Visit(gate, "a"), Visit(gate, "b")
        await settle_down()
        waiting.task.cancel()
        first.task.cancel()
        await asyncio.gather(first.task, waiting.task, return_exceptions=True)
        async with gate.hold("c"):
            pass

    run(scenario)


def test_a_slot_given_to_a_cancelled_waiter_is_not_lost() -> None:
    async def scenario() -> None:
        gate = slots(total=1)
        first, waiting = Visit(gate, "a"), Visit(gate, "b")
        await settle_down()
        # In the same step the slot is handed over and the waiter is cancelled.
        first.task.cancel()
        await asyncio.sleep(0)
        waiting.task.cancel()
        await asyncio.gather(first.task, waiting.task, return_exceptions=True)
        async with gate.hold("c"):
            pass

    run(scenario)
