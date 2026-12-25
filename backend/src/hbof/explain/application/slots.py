"""Limits on answers in progress (003 T023; FR-020; research R-10).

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
    admitted: asyncio.Future[None]


class Slots:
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
    async def hold(self, source: str) -> AsyncGenerator[None]:
        """One slot for `source`, first come first served; `BusyError` if none."""
        if self._has_room(source):
            # Whoever is still queueing waits for its own source, not for this slot.
            self._active[source] += 1
        else:
            await self._wait(source)
        try:
            yield
        finally:
            self._release(source)

    def _has_room(self, source: str) -> bool:
        return (
            self._active.total() < self._total_limit
            and self._active[source] < self._source_limit
        )

    async def _wait(self, source: str) -> None:
        if len(self._queue) >= self._queue_limit:
            raise BusyError
        waiter = _Waiter(source, asyncio.get_running_loop().create_future())
        self._queue.append(waiter)
        try:
            async with asyncio.timeout(self._wait_seconds):
                await waiter.admitted
        except BaseException as error:  # a timeout or a cancellation
            if waiter in self._queue:
                self._queue.remove(waiter)
            else:  # admitted at the very moment it gave up
                self._release(source)
            if isinstance(error, TimeoutError):
                raise BusyError from None
            raise

    def _release(self, source: str) -> None:
        self._active[source] -= 1
        if not self._active[source]:
            del self._active[source]
        for waiter in list(self._queue):
            if not waiter.admitted.done() and self._has_room(waiter.source):
                self._active[waiter.source] += 1
                self._queue.remove(waiter)
                waiter.admitted.set_result(None)
