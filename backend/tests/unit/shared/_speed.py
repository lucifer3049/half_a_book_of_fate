"""The time a check takes, whatever else the machine is doing (003 QA-010).

A limit on the clock fails on a slow machine, or on one that is busy with other tests.
So only the time of this thread counts, and it is given in seconds of the machine the
limits were set on: a slower one is measured with the same kind of work first.
"""

from __future__ import annotations

import re
import time
from collections.abc import Callable
from functools import cache
from typing import Final, Self

_WORK: Final = re.compile(r"[一-龥]{1,8}(?:不|沒有?)(?:會|能)")
_TEXT: Final = "說明不多" * 250
#: How often that machine reads the text in a second (2026-12-28).
_ROUNDS_THERE: Final = 6_000
#: What a slower machine may add. A check that needs more is slow by itself, or the
#: measure is wrong; then the limits would mean nothing.
_SLOWEST: Final = 4.0
#: Long enough for a clock that only moves every 16 ms.
_MEASURED_SECONDS: Final = 0.25


class Seconds(float):
    """With the pace of the machine in it, which a failed limit has to show."""

    pace: float

    def __new__(cls, measured: float, pace: float) -> Self:
        seconds = super().__new__(cls, measured / pace)
        seconds.pace = pace
        return seconds

    def __repr__(self) -> str:
        return f"{float(self):.3f} s (this machine counts as {self.pace:.2f}x slower)"


def seconds_of(check: Callable[[], object], rounds: int = 1) -> Seconds:
    """The mean of the rounds. One is off by up to 16 ms, a step of the clock."""
    pace = _slowness()  # before the clock starts
    started = time.thread_time()
    for _ in range(rounds):
        check()
    return Seconds((time.thread_time() - started) / rounds, pace)


@cache
def _slowness() -> float:
    """1 on that machine and on a faster one, and never more than `_SLOWEST`."""
    rounds = 0
    started = time.thread_time()
    while (taken := time.thread_time() - started) < _MEASURED_SECONDS:
        _WORK.findall(_TEXT)
        rounds += 1
    return min(max(1.0, _ROUNDS_THERE * taken / rounds), _SLOWEST)
