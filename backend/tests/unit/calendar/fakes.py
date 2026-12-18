"""Synthetic astronomical events provider (tasks T084; research R-15).

`AstronomicalEventsProvider` is the single test seam of the calendar service. This fake
implements it with a mean-motion model, so service tests need no ephemeris:

- Solar terms: a mean tropical year counted from a nominal March equinox, 15° per
  1/24 year; the 24 terms of Gregorian year Y run from 小寒 (285°) to 冬至 (270°).
- New moons: a mean synodic month counted from a mean new moon epoch.
- Equation of time: one constant number of seconds chosen by the test (default 0), so a
  test can set the total true-solar-time correction exactly (tasks T145).

The values are synthetic (not astronomy) and are never used as reference expectations;
they only have the right *structure* (29/30-day months, 12/13-month winter-solstice
spans, months without a principal term), which is all the service's assembly needs.

The provider records every call and the highest number of calls running at the same
time, and can sleep inside each call to widen race windows in concurrency tests.
"""

from __future__ import annotations

import math
import threading
import time
from datetime import UTC, datetime, timedelta
from typing import Final

from hbof.calendar.application.service import SolarTermInstant

TROPICAL_YEAR_DAYS: Final = 365.2422
SYNODIC_MONTH_DAYS: Final = 29.530588861
#: Nominal March equinox of 2000 and a mean new moon (synthetic anchors).
EQUINOX_2000: Final = datetime(2000, 3, 20, 7, 35, tzinfo=UTC)
NEW_MOON_EPOCH: Final = datetime(2000, 1, 6, 18, 14, tzinfo=UTC)
#: 小寒 (285°) … 冬至 (270°): the Gregorian-year order of the 24 terms.
TERM_LONGITUDES: Final = tuple((285 + 15 * index) % 360 for index in range(24))


def synthetic_solar_terms(year: int) -> tuple[SolarTermInstant, ...]:
    equinox = EQUINOX_2000 + timedelta(days=(year - 2000) * TROPICAL_YEAR_DAYS)
    return tuple(
        SolarTermInstant(
            longitude_deg=longitude,
            instant_utc=equinox
            + timedelta(days=((longitude + 75) % 360 - 75) / 360 * TROPICAL_YEAR_DAYS),
        )
        for longitude in TERM_LONGITUDES
    )


def synthetic_new_moons(start_utc: datetime, end_utc: datetime) -> tuple[datetime, ...]:
    month = timedelta(days=SYNODIC_MONTH_DAYS)
    first = math.floor((start_utc - NEW_MOON_EPOCH) / month)
    last = math.ceil((end_utc - NEW_MOON_EPOCH) / month)
    moons = (NEW_MOON_EPOCH + k * month for k in range(first, last + 1))
    return tuple(moon for moon in moons if start_utc <= moon < end_utc)


class SyntheticEventsProvider:
    """Mean-motion `AstronomicalEventsProvider` that records its calls."""

    def __init__(self, *, delay_seconds: float = 0.0, eot_seconds: int = 0) -> None:
        self.delay_seconds = delay_seconds
        self.eot_seconds = eot_seconds
        self.solar_term_calls: list[int] = []
        self.new_moon_calls: list[tuple[datetime, datetime]] = []
        self.eot_calls: list[datetime] = []
        self.max_concurrent_calls = 0
        self.fail_next_call = False
        self._active = 0
        self._lock = threading.Lock()

    def solar_term_instants(self, year: int) -> tuple[SolarTermInstant, ...]:
        with self._lock:
            self.solar_term_calls.append(year)
        self._run()
        return synthetic_solar_terms(year)

    def new_moon_instants(
        self, start_utc: datetime, end_utc: datetime
    ) -> tuple[datetime, ...]:
        with self._lock:
            self.new_moon_calls.append((start_utc, end_utc))
        self._run()
        return synthetic_new_moons(start_utc, end_utc)

    def equation_of_time_seconds(self, instant_utc: datetime) -> int:
        with self._lock:
            self.eot_calls.append(instant_utc)
        self._run()
        return self.eot_seconds

    @property
    def call_count(self) -> int:
        return len(self.solar_term_calls) + len(self.new_moon_calls)

    def _run(self) -> None:
        with self._lock:
            self._active += 1
            self.max_concurrent_calls = max(self.max_concurrent_calls, self._active)
            fail, self.fail_next_call = self.fail_next_call, False
        try:
            if self.delay_seconds:
                time.sleep(self.delay_seconds)
            if fail:
                raise RuntimeError("synthetic provider failure")
        finally:
            with self._lock:
                self._active -= 1


class AnchoredEventsProvider(SyntheticEventsProvider):
    """The synthetic provider with every solar term shifted by one constant offset.

    The shift puts the term `term_index` (0 = 小寒 … 23 = 冬至) of Gregorian year
    `year` exactly at `instant` (a whole minute, so rounding keeps it), which lets a
    test place a jie at a chosen local minute (tasks T116, T117). New moons are not
    shifted. The values stay synthetic: they are never reference expectations.
    """

    def __init__(
        self, *, year: int, term_index: int, instant: datetime, eot_seconds: int = 0
    ) -> None:
        super().__init__(eot_seconds=eot_seconds)
        self.shift = instant - synthetic_solar_terms(year)[term_index].instant_utc

    def solar_term_instants(self, year: int) -> tuple[SolarTermInstant, ...]:
        return tuple(
            SolarTermInstant(
                longitude_deg=term.longitude_deg,
                instant_utc=term.instant_utc + self.shift,
            )
            for term in super().solar_term_instants(year)
        )
