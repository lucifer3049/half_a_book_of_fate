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
from typing import Final

_WORK: Final = re.compile(r"[一-龥]{1,8}(?:不|沒有?)(?:會|能)")
_TEXT: Final = "說明不多" * 250
#: How often that machine reads the text in a second (2026-12-28).
_ROUNDS_THERE: Final = 6_000
#: Long enough for a clock that only moves every 16 ms.
_MEASURED_SECONDS: Final = 0.25


def seconds_of(check: Callable[[], object]) -> float:
    pace = _slowness()  # before the clock starts
    started = time.thread_time()
    check()
    return (time.thread_time() - started) / pace


@cache
def _slowness() -> float:
    """1 on that machine and on a faster one."""
    rounds = 0
    started = time.thread_time()
    while (taken := time.thread_time() - started) < _MEASURED_SECONDS:
        _WORK.findall(_TEXT)
        rounds += 1
    return max(1.0, _ROUNDS_THERE * taken / rounds)
