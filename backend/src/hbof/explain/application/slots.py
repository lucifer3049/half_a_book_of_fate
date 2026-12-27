"""Limits on answers in progress (003 T023, T059b; FR-020; research R-10, R-16).

Used on one event loop; nothing here blocks a thread.
"""

from __future__ import annotations

import asyncio
from collections import Counter
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from dataclasses import dataclass


class BusyError(Exception):
    """The queue is full, or no slot came free in time."""


@dataclass(frozen=True, slots=True, eq=False)
class _Waiter:
    source: str
    count: int
    admitted: asyncio.Future[None]


class Slots:
    """Visitors are admitted in the order of their arrival.

    A source that waits for its own slots holds up its later visitors only. Whoever
    waits for the total holds up everybody behind: a report needs two slots at once, and
    single questions would otherwise take every slot that comes free before it.
    """

    def __init__(
        self,
        *,
        source_limit: int,
        total_limit: int,
        queue_limit: int,
        wait_seconds: float,
    ) -> None:
        self._source_limit = source_limit
        self._total_limit = total_limit
        self._queue_limit = queue_limit
        self._wait_seconds = wait_seconds
        self._active: Counter[str] = Counter()
        self._queue: list[_Waiter] = []

    @asynccontextmanager
    async def hold(self, source: str, count: int = 1) -> AsyncGenerator[None]:
        """`count` slots for `source`, all at once; `BusyError` if there are none."""
        await self._enter(source, count)
        try:
            yield
        finally:
            self._release(source, count)

    async def _enter(self, source: str, count: int) -> None:
        waiter = _Waiter(source, count, asyncio.get_running_loop().create_future())
        self._queue.append(waiter)
        self._admit()
        if waiter.admitted.done():
            return
        if len(self._queue) > self._queue_limit:
            self._queue.remove(waiter)
            raise BusyError
        try:
            async with asyncio.timeout(self._wait_seconds):
                await waiter.admitted
        except BaseException as error:  # a timeout or a cancellation
            if waiter in self._queue:
                self._queue.remove(waiter)
                self._admit()  # those behind may have waited for this one only
            else:  # admitted at the very moment it gave up
                self._release(source, count)
            if isinstance(error, TimeoutError):
                raise BusyError from None
            raise

    def _release(self, source: str, count: int) -> None:
        self._active[source] -= count
        if not self._active[source]:
            del self._active[source]
        self._admit()

    def _admit(self) -> None:
        held_up: set[str] = set()
        for waiter in list(self._queue):
            if waiter.admitted.done() or waiter.source in held_up:
                continue  # `done` here: cancelled, and about to leave the queue
            if self._active[waiter.source] + waiter.count > self._source_limit:
                held_up.add(waiter.source)
            elif self._active.total() + waiter.count > self._total_limit:
                return
            else:
                self._active[waiter.source] += waiter.count
                self._queue.remove(waiter)
                waiter.admitted.set_result(None)
