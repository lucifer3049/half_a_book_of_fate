"""CalendarService: the single calendar entry point and its per-year tables.

Tasks T084; FR-033, FR-034; python-interface §2–§4; plan R3-11 (SPEC-011); research
R-05, R-11, R-14, R-15.

Assembly. `build_calendar_service` verifies and loads the local DE440s file (SHA-256,
`EphemerisIntegrityError` otherwise; never downloads), parses the versioned lunar
override table, and records the runtime facts of the rule manifest: the tz database
release of the pinned `tzdata` package, the ephemeris checksum, the astronomy engine and
the override table version. Nothing is computed eagerly.

Per-year tables (`CalendarTables`). Root finding for the whole 1899–2100 range takes
tens of seconds, so every table is computed lazily, once, per year:

- `solar_term_instants(Y)`: the 24 exact solar terms of Gregorian year Y.
- `lunar_calendar(Y)`: the month table of lunar year Y. GB/T 33661 numbers months
  between consecutive winter-solstice months, and lunar year Y (正月初一 of Y up to the
  next 正月初一) lies inside the two spans 冬至(Y−1) … 冬至(Y) … 冬至(Y+1). So it needs
  only the 中氣 of Gregorian years Y−1 (冬至), Y and Y+1 — taken from the solar-term
  cache, shared with neighbouring years — and the new moons from 35 days before
  冬至(Y−1) to 35 days after 冬至(Y+1): about 26 lunations, never the whole range.
  Override rows of lunar year Y and the row of the next 正月 (which fixes the length of
  month 12) are applied; a row of year Y naming a month the year does not have is
  rejected when the year is built.

Thread safety (python-interface §4 point 6). The service is immutable; its caches are
memoization of pure functions. Each cache uses double-checked locking with one
`threading.Lock` per year, so concurrent cold misses of the same year compute it once
and other years are not blocked by it. Every call into the events provider is
additionally serialized by one provider lock, because the real provider shares one
Skyfield `Timescale` and one SPK kernel. Lock order is always lunar-year lock →
solar-year lock → provider lock, so the nesting cannot deadlock. A failed computation
stores nothing and is retried by the next request.

Test seam. `AstronomicalEventsProvider` is the only abstraction (research R-15): unit
tests feed synthetic events through it; `EphemerisEventsProvider` is the real adapter.
"""

from __future__ import annotations

import importlib.metadata
import threading
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Final, Protocol

from hbof.calendar.astronomy import events
from hbof.calendar.astronomy.ephemeris import Ephemeris, load_ephemeris
from hbof.calendar.data.lunar_overrides import read_lunar_overrides_text
from hbof.calendar.domain.errors import CalendarError, CalendarErrorCode
from hbof.calendar.domain.lunar_builder import PrincipalTermInstant, build_lunar_months
from hbof.calendar.domain.lunar_calendar import (
    LunarCalendar,
    LunarOverride,
    parse_lunar_overrides,
)
from hbof.calendar.domain.models import (
    BirthMomentInput,
    CalendarResult,
    CalendarRuleSettings,
    CalendarRuleSettingsInput,
    LunarConversion,
    LunarDateInput,
    LunarYearInfo,
    RuleManifest,
    SolarTerm,
    SolarTermCode,
)
from hbof.calendar.domain.rule_version import CALENDAR_RULE_VERSION, build_rule_manifest
from hbof.calendar.timezone.resolver import tzdb_version

#: Gregorian years whose solar terms the tables compute: the public range 1900–2100
#: plus the winter solstices that bound lunar years 1899 and 2100.
SOLAR_TERM_YEARS: Final = range(1898, 2102)
#: Lunar years the tables build (python-interface §3, `lunar_year_info`).
LUNAR_YEARS: Final = range(1899, 2101)

#: 小寒 … 冬至: the provider's order; the last term of a year is always 冬至.
_TERM_LONGITUDES: Final = tuple(code.longitude_deg for code in SolarTermCode)
#: Margin around the bounding winter solstices: a month starts at most 30 days before
#: the 冬至 it holds, and the month holding the last 冬至 must end inside the window.
_NEW_MOON_MARGIN: Final = timedelta(days=35)
_ASTRONOMY_ENGINE_PACKAGE: Final = "skyfield"


@dataclass(frozen=True, slots=True, kw_only=True)
class SolarTermInstant:
    """One solar term: longitude (multiple of 15°) and its exact, aware UTC instant."""

    longitude_deg: int
    instant_utc: datetime


class AstronomicalEventsProvider(Protocol):
    """The single test seam of the calendar service (research R-15).

    Implementations need not be thread-safe: `CalendarTables` serializes every call.
    """

    def solar_term_instants(self, year: int) -> Sequence[SolarTermInstant]:
        """The 24 solar terms of Gregorian `year`, 小寒 … 冬至, in time order."""
        ...

    def new_moon_instants(
        self, start_utc: datetime, end_utc: datetime
    ) -> Sequence[datetime]:
        """Exact new moons with `start_utc ≤ instant < end_utc`, in time order."""
        ...


class EphemerisEventsProvider:
    """The real provider: root finding on the verified DE440s ephemeris (R-03, R-04)."""

    __slots__ = ("_ephemeris",)

    def __init__(self, ephemeris: Ephemeris) -> None:
        self._ephemeris = ephemeris

    def solar_term_instants(self, year: int) -> tuple[SolarTermInstant, ...]:
        return tuple(
            SolarTermInstant(longitude_deg=event.longitude_deg, instant_utc=event.utc)
            for event in events.solar_terms(self._ephemeris, year)
        )

    def new_moon_instants(
        self, start_utc: datetime, end_utc: datetime
    ) -> tuple[datetime, ...]:
        return tuple(
            moon.utc for moon in events.new_moons(self._ephemeris, start_utc, end_utc)
        )


class _YearCache[V]:
    """Memoizes `compute(year)`: double-checked locking with one lock per year."""

    __slots__ = ("_compute", "_guard", "_locks", "_values")

    def __init__(self, compute: Callable[[int], V]) -> None:
        self._compute = compute
        self._values: dict[int, V] = {}
        self._locks: dict[int, threading.Lock] = {}
        self._guard = threading.Lock()

    def get(self, year: int) -> V:
        if year in self._values:  # fast path: entries are never replaced or removed
            return self._values[year]
        with self._guard:
            lock = self._locks.setdefault(year, threading.Lock())
        with lock:
            if year not in self._values:
                self._values[year] = self._compute(year)
            return self._values[year]


def _require_year(value: object, supported: range) -> int:
    """Reject `bool` (SPEC-010) and years outside the computed range (bounds memory)."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError("year must be an int (bool is rejected)")
    if value not in supported:
        raise CalendarError(CalendarErrorCode.YEAR_OUT_OF_RANGE)
    return value


def _checked_solar_terms(
    terms: Sequence[SolarTermInstant],
) -> tuple[SolarTermInstant, ...]:
    result = tuple(terms)
    if tuple(term.longitude_deg for term in result) != _TERM_LONGITUDES:
        raise ValueError("the events provider returned an invalid solar-term sequence")
    for term in result:
        if term.instant_utc.utcoffset() is None:
            raise ValueError("the events provider returned a naive solar-term instant")
    for previous, current in zip(result, result[1:], strict=False):
        if current.instant_utc <= previous.instant_utc:
            raise ValueError("the events provider returned unordered solar-term times")
    return result


class CalendarTables:
    """Lazily computed, per-year cached solar terms and lunar month tables."""

    __slots__ = (
        "_lunar_calendars",
        "_overrides",
        "_provider",
        "_provider_lock",
        "_solar_terms",
    )

    def __init__(
        self,
        provider: AstronomicalEventsProvider,
        *,
        overrides: Sequence[LunarOverride] = (),
    ) -> None:
        self._provider = provider
        self._provider_lock = threading.Lock()
        self._overrides = tuple(overrides)
        self._solar_terms = _YearCache(self._compute_solar_terms)
        self._lunar_calendars = _YearCache(self._compute_lunar_calendar)

    def solar_term_instants(self, year: int) -> tuple[SolarTermInstant, ...]:
        """The 24 exact solar terms of Gregorian `year` (1898–2101), in time order."""
        return self._solar_terms.get(_require_year(year, SOLAR_TERM_YEARS))

    def lunar_calendar(self, lunar_year: int) -> LunarCalendar:
        """A calendar whose single complete lunar year is `lunar_year` (1899–2100)."""
        return self._lunar_calendars.get(_require_year(lunar_year, LUNAR_YEARS))

    def _compute_solar_terms(self, year: int) -> tuple[SolarTermInstant, ...]:
        with self._provider_lock:
            terms = self._provider.solar_term_instants(year)
        return _checked_solar_terms(terms)

    def _compute_lunar_calendar(self, lunar_year: int) -> LunarCalendar:
        previous, current, following = (
            self.solar_term_instants(year)
            for year in (lunar_year - 1, lunar_year, lunar_year + 1)
        )
        first_dongzhi, last_dongzhi = previous[-1], following[-1]
        principal_terms = [
            PrincipalTermInstant(
                longitude_deg=term.longitude_deg, instant_utc=term.instant_utc
            )
            for term in (first_dongzhi, *current, *following)
            if term.longitude_deg % 30 == 0
        ]
        with self._provider_lock:
            new_moons = tuple(
                self._provider.new_moon_instants(
                    first_dongzhi.instant_utc - _NEW_MOON_MARGIN,
                    last_dongzhi.instant_utc + _NEW_MOON_MARGIN,
                )
            )
        months = build_lunar_months(
            new_moons_utc=new_moons, principal_terms=principal_terms
        )
        next_new_year = (lunar_year + 1, 1, False)
        overrides = [
            row
            for row in self._overrides
            if row.lunar_year == lunar_year
            or (row.lunar_year, row.month, row.is_leap_month) == next_new_year
        ]
        return LunarCalendar(months, overrides=overrides)


@dataclass(frozen=True, slots=True, kw_only=True)
class RuleFacts:
    """Runtime facts of the rule manifest that only the adapters know (FR-030)."""

    tzdb_version: str
    ephemeris_sha256: str
    astronomy_engine: str
    lunar_override_table_version: str

    def manifest(self, settings: CalendarRuleSettings) -> RuleManifest:
        return build_rule_manifest(
            settings=settings,
            tzdb_version=self.tzdb_version,
            ephemeris_sha256=self.ephemeris_sha256,
            astronomy_engine=self.astronomy_engine,
            lunar_override_table_version=self.lunar_override_table_version,
        )


class CalendarService:
    """The single calendar entry point (python-interface §3); immutable, shareable."""

    __slots__ = ("_rule_facts", "_tables")

    _rule_facts: RuleFacts
    _tables: CalendarTables

    def __init__(self, *, tables: CalendarTables, rule_facts: RuleFacts) -> None:
        object.__setattr__(self, "_tables", tables)
        object.__setattr__(self, "_rule_facts", rule_facts)

    def __setattr__(self, name: str, value: object) -> None:
        raise AttributeError("CalendarService is immutable")

    def __delattr__(self, name: str) -> None:
        raise AttributeError("CalendarService is immutable")

    @property
    def rule_version(self) -> str:
        return CALENDAR_RULE_VERSION

    def warm_up(self, years: Iterable[int]) -> None:
        """Pre-compute the solar terms and the lunar year of each year (SPEC-011).

        Operational hook for `HBOF_WARMUP_YEARS` at start-up; results are unchanged.
        """
        for year in years:
            self._tables.solar_term_instants(year)
            self._tables.lunar_calendar(year)

    def resolve_birth_moment(self, inp: BirthMomentInput) -> CalendarResult:
        """User Stories 1–3, 5 (tasks T099, T112, T126, T153)."""
        raise NotImplementedError

    def solar_terms(self, year: int) -> tuple[SolarTerm, ...]:
        """User Story 1 (tasks T099)."""
        raise NotImplementedError

    def gregorian_to_lunar(
        self,
        d: date | str,
        *,
        settings: CalendarRuleSettingsInput | None = None,
        timezone: str | None = None,
    ) -> LunarConversion:
        """User Story 4 (tasks T136)."""
        raise NotImplementedError

    def lunar_to_gregorian(
        self,
        ld: LunarDateInput,
        *,
        settings: CalendarRuleSettingsInput | None = None,
        timezone: str | None = None,
    ) -> LunarConversion:
        """User Story 4 (tasks T136)."""
        raise NotImplementedError

    def lunar_year_info(self, lunar_year: int) -> LunarYearInfo:
        """User Story 4 (tasks T136)."""
        raise NotImplementedError


def build_calendar_service(
    *,
    ephemeris_path: Path,
    expected_sha256: str,
    lunar_overrides_path: Path | None = None,
) -> CalendarService:
    """Verify and load the local ephemeris and the override table; never downloads.

    Raises `EphemerisIntegrityError` when the ephemeris is missing, unreadable or fails
    `expected_sha256`; the application must then refuse to start (python-interface §2).
    """
    ephemeris = load_ephemeris(ephemeris_path, expected_sha256)
    overrides = parse_lunar_overrides(read_lunar_overrides_text(lunar_overrides_path))
    engine = importlib.metadata.version(_ASTRONOMY_ENGINE_PACKAGE)
    return CalendarService(
        tables=CalendarTables(
            EphemerisEventsProvider(ephemeris), overrides=overrides.rows
        ),
        rule_facts=RuleFacts(
            tzdb_version=tzdb_version(),
            ephemeris_sha256=ephemeris.sha256,
            astronomy_engine=f"{_ASTRONOMY_ENGINE_PACKAGE} {engine}",
            lunar_override_table_version=overrides.version,
        ),
    )
