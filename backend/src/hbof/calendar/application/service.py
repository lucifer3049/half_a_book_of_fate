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
Besides the cached solar terms and new moons it answers the equation of time of one
instant (User Story 5); that value is per request and never cached.
"""

from __future__ import annotations

import importlib.metadata
import itertools
import math
import threading
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import UTC, date, datetime, time, timedelta
from pathlib import Path
from typing import Final, Protocol
from zoneinfo import ZoneInfo

from hbof.calendar.astronomy import events
from hbof.calendar.astronomy.ephemeris import Ephemeris, load_ephemeris
from hbof.calendar.astronomy.equation_of_time import equation_of_time_seconds
from hbof.calendar.data.local_lunar_table_regions import has_local_lunar_table
from hbof.calendar.data.lunar_overrides import read_lunar_overrides_text
from hbof.calendar.domain.data_quality import (
    OffsetSpan,
    clock_window,
    grade_of,
    window_dates,
)
from hbof.calendar.domain.errors import CalendarError, CalendarErrorCode
from hbof.calendar.domain.flags import (
    dst_in_effect,
    late_zi_hour,
    leap_month,
    local_lunar_table_may_differ,
    lunar_conversion_flags,
    near_jie_transition,
    near_shichen_boundary,
    true_solar_time_sensitive,
    year_boundary_differs,
)
from hbof.calendar.domain.lunar_builder import PrincipalTermInstant, build_lunar_months
from hbof.calendar.domain.lunar_calendar import (
    LunarCalendar,
    LunarOverride,
    days_in_gregorian_month,
    parse_conversion_date,
    parse_lunar_overrides,
)
from hbof.calendar.domain.models import (
    BirthMomentInput,
    BoundaryFlag,
    CalendarResult,
    CalendarRuleSettings,
    CalendarRuleSettingsInput,
    CandidateCondition,
    CandidateSet,
    DataQualityGrade,
    Evidence,
    GanZhi,
    GregorianDateParts,
    InputCalendar,
    JieInterval,
    JudgmentBasis,
    Limitation,
    LimitationCode,
    LunarConversion,
    LunarDate,
    LunarDateInput,
    LunarDateParts,
    LunarMonthSource,
    LunarYearInfo,
    MinuteTime,
    MomentInstant,
    MomentKind,
    NormalizedMoment,
    Occurrence,
    RuleManifest,
    ShichenResult,
    ShichenTime,
    SolarTerm,
    SolarTermCode,
    SolarTermKind,
    SolarTermTransition,
    TimeInput,
    TrueSolarTime,
    TrueSolarTimeNotAppliedReason,
    YearBoundary,
    YearPillarByBoundary,
    ZiPart,
)
from hbof.calendar.domain.rule_version import CALENDAR_RULE_VERSION, build_rule_manifest
from hbof.calendar.domain.settings import DEFAULT_RULE_SETTINGS, resolve_rule_settings
from hbof.calendar.domain.sexagenary import (
    day_ganzhi,
    hour_ganzhi,
    month_ganzhi,
    year_ganzhi,
)
from hbof.calendar.domain.shichen import judge_shichen
from hbof.calendar.domain.solar_terms import (
    build_year_terms,
    is_at_or_after,
    jie_interval_at,
    lichun_reference_year,
)
from hbof.calendar.domain.true_solar_time import (
    true_solar_time_applied,
    true_solar_time_not_applied,
)
from hbof.calendar.timezone.resolver import (
    LocalTimeResolution,
    format_offset,
    load_zone,
    resolve_clock_window,
    resolve_local_time,
    tzdb_version,
)

#: Gregorian years whose solar terms the tables compute: the public range 1900–2100
#: plus the winter solstices that bound lunar years 1899 and 2100.
SOLAR_TERM_YEARS: Final = range(1898, 2102)
#: Lunar years the tables build (python-interface §3, `lunar_year_info`).
LUNAR_YEARS: Final = range(1899, 2101)
#: Supported Gregorian input years and civil dates (FR-031, research R-10).
GREGORIAN_YEARS: Final = range(1900, 2101)
FIRST_CIVIL_DATE: Final = date(1900, 1, 1)
LAST_CIVIL_DATE: Final = date(2100, 12, 31)

#: 小寒 … 冬至: the provider's order; the last term of a year is always 冬至.
_TERM_LONGITUDES: Final = tuple(code.longitude_deg for code in SolarTermCode)
#: Margin around the bounding winter solstices: a month starts at most 30 days before
#: the 冬至 it holds, and the month holding the last 冬至 must end inside the window.
_NEW_MOON_MARGIN: Final = timedelta(days=35)
#: The equation of time stays within about ±17 minutes (li-fa-he-xin.md §2.7).
_MAX_EQUATION_OF_TIME_SECONDS: Final = 30 * 60
_ASTRONOMY_ENGINE_PACKAGE: Final = "skyfield"
#: `jie_interval_at` (OD-01): the jie covered by the solar-term tables.
_JIE_RANGE_MESSAGE: Final = "instant outside the supported range [1898 小寒, 2101 大雪)"
_ONE_MINUTE: Final = timedelta(minutes=1)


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

    def equation_of_time_seconds(self, instant_utc: datetime) -> int:
        """The equation of time at an aware civil instant, whole seconds (R-12)."""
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

    def equation_of_time_seconds(self, instant_utc: datetime) -> int:
        return equation_of_time_seconds(self._ephemeris, instant_utc)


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

    def equation_of_time_seconds(self, instant_utc: datetime) -> int:
        """The equation of time at `instant_utc` (not cached; User Story 5)."""
        with self._provider_lock:
            value = self._provider.equation_of_time_seconds(instant_utc)
        if abs(value) > _MAX_EQUATION_OF_TIME_SECONDS:
            raise ValueError("the events provider returned an invalid equation of time")
        return value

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
        # The rows that shape a month of this table that is ever read from it: lunar
        # year Y itself; the next 正月, which sets the length of Y's last month; and
        # months 11–12 (leap ones too) of Y−1, which open this table (from 冬至 Y−1) and
        # can run into January of Gregorian Y, whose dates are read from this table.
        next_new_year = (lunar_year + 1, 1, False)
        overrides = [
            row
            for row in self._overrides
            if row.lunar_year == lunar_year
            or (row.lunar_year, row.month, row.is_leap_month) == next_new_year
            or (row.lunar_year == lunar_year - 1 and row.month >= 11)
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


# --- Birth-moment input validation (research R-10; tasks T099) ----------------------

_OCCURRENCES: Final = {member.value: member for member in Occurrence}
_ZI_PARTS: Final = frozenset(member.value for member in ZiPart)


@dataclass(frozen=True, slots=True, kw_only=True)
class _ValidBirthMoment:
    """What validation established; every R-10 check before time resolution passed."""

    zone: ZoneInfo
    settings: CalendarRuleSettings
    calendar: InputCalendar
    civil_date: date
    original_lunar_input: LunarDateInput | None
    occurrence: Occurrence | None


def _error(code: CalendarErrorCode) -> CalendarError:
    return CalendarError(code)


def _input_calendar(value: str) -> InputCalendar:
    for member in InputCalendar:
        if value == member.value:
            return member
    raise _error(CalendarErrorCode.INVALID_DATETIME)


def _require_complete_date(inp: BirthMomentInput, calendar: InputCalendar) -> None:
    """Grades E and F (data-model §2.2): CAL_INSUFFICIENT_INPUT."""
    if inp.date_uncertain:
        raise _error(CalendarErrorCode.INSUFFICIENT_INPUT)
    if calendar is InputCalendar.GREGORIAN:
        parts = inp.gregorian_date
        if parts is None or parts.month is None or parts.day is None:
            raise _error(CalendarErrorCode.INSUFFICIENT_INPUT)
        return
    lunar = inp.lunar_date
    if (
        lunar is None
        or lunar.month is None
        or lunar.day is None
        or lunar.is_leap_month is None
    ):
        raise _error(CalendarErrorCode.INSUFFICIENT_INPUT)


def _require_zi_part(clock: TimeInput) -> None:
    if isinstance(clock, ShichenTime) and clock.branch == 0 and clock.zi_part is None:
        raise _error(CalendarErrorCode.ZI_HOUR_UNSPECIFIED)


def _check_gregorian_syntax(parts: GregorianDateParts) -> None:
    month, day = parts.month, parts.day
    if month is None or day is None or not 1 <= month <= 12:
        raise _error(CalendarErrorCode.INVALID_DATETIME)
    if not 1 <= day <= days_in_gregorian_month(parts.year, month):
        raise _error(CalendarErrorCode.INVALID_DATETIME)


def _check_lunar_syntax(parts: LunarDateParts) -> None:
    month, day = parts.month, parts.day
    if month is None or day is None or not (1 <= month <= 12 and 1 <= day <= 30):
        raise _error(CalendarErrorCode.INVALID_LUNAR_DATE)


def _check_time_syntax(clock: TimeInput) -> None:
    if isinstance(clock, MinuteTime):
        if not (0 <= clock.hour <= 23 and 0 <= clock.minute <= 59):
            raise _error(CalendarErrorCode.INVALID_DATETIME)
    elif isinstance(clock, ShichenTime):
        if not 0 <= clock.branch <= 11:
            raise _error(CalendarErrorCode.INVALID_DATETIME)
        if clock.zi_part is not None and clock.zi_part not in _ZI_PARTS:
            raise _error(CalendarErrorCode.INVALID_DATETIME)


def _parse_occurrence(value: str | None) -> Occurrence | None:
    if value is None:
        return None
    occurrence = _OCCURRENCES.get(value)
    if occurrence is None:
        raise _error(CalendarErrorCode.INVALID_DATETIME)
    return occurrence


def _civil_date(
    inp: BirthMomentInput, calendar: InputCalendar, tables: CalendarTables
) -> tuple[date, LunarDateInput | None]:
    """The civil (clock-day) date; year ranges, then the lunar month table (R-10)."""
    if calendar is InputCalendar.GREGORIAN:
        parts = inp.gregorian_date
        if parts is None or parts.month is None or parts.day is None:
            raise _error(CalendarErrorCode.INSUFFICIENT_INPUT)
        if parts.year not in GREGORIAN_YEARS:
            raise _error(CalendarErrorCode.YEAR_OUT_OF_RANGE)
        return date(parts.year, parts.month, parts.day), None
    lunar = inp.lunar_date
    if (
        lunar is None
        or lunar.month is None
        or lunar.day is None
        or lunar.is_leap_month is None
    ):
        raise _error(CalendarErrorCode.INSUFFICIENT_INPUT)
    original = LunarDateInput(lunar.year, lunar.month, lunar.is_leap_month, lunar.day)
    return _lunar_civil_date(original, tables), original


def _lunar_civil_date(lunar: LunarDateInput, tables: CalendarTables) -> date:
    """FR-012 stages after the month/day syntax (research R-10 point 1): (b) lunar
    year 1899–2100, (c) the month table has the (leap) month and day, (d) the civil
    date is within 1900-01-01 … 2100-12-31."""
    if lunar.year not in LUNAR_YEARS:
        raise _error(CalendarErrorCode.YEAR_OUT_OF_RANGE)
    civil = tables.lunar_calendar(lunar.year).to_gregorian(lunar)
    if not FIRST_CIVIL_DATE <= civil <= LAST_CIVIL_DATE:
        raise _error(CalendarErrorCode.YEAR_OUT_OF_RANGE)
    return civil


def _check_longitude(longitude: float | None) -> None:
    if longitude is not None and not (
        math.isfinite(longitude) and -180.0 <= longitude <= 180.0
    ):
        raise _error(CalendarErrorCode.LONGITUDE_INVALID)


def _validate_birth_moment(
    inp: BirthMomentInput, tables: CalendarTables
) -> _ValidBirthMoment:
    """Every check before time resolution, in the research R-10 priority order."""
    zone = load_zone(inp.timezone)
    settings = resolve_rule_settings(inp.settings)
    calendar = _input_calendar(inp.calendar)
    _require_complete_date(inp, calendar)
    _require_zi_part(inp.time)
    # Syntax stage: both date objects, month/day ranges, time fields, occurrence.
    if inp.gregorian_date is not None and inp.lunar_date is not None:
        raise _error(CalendarErrorCode.INVALID_DATETIME)
    if calendar is InputCalendar.GREGORIAN and inp.gregorian_date is not None:
        _check_gregorian_syntax(inp.gregorian_date)
    if calendar is InputCalendar.LUNAR and inp.lunar_date is not None:
        _check_lunar_syntax(inp.lunar_date)
    _check_time_syntax(inp.time)
    occurrence = _parse_occurrence(inp.occurrence)
    civil, original = _civil_date(inp, calendar, tables)
    _check_longitude(inp.longitude)
    if (
        isinstance(inp.time, MinuteTime)
        and settings.true_solar_time is TrueSolarTime.ON
        and inp.longitude is None
    ):
        raise _error(CalendarErrorCode.LONGITUDE_REQUIRED)
    return _ValidBirthMoment(
        zone=zone,
        settings=settings,
        calendar=calendar,
        civil_date=civil,
        original_lunar_input=original,
        occurrence=occurrence,
    )


# --- Gregorian ↔ lunar conversion input (research R-10 points 3–5; tasks T136) -------


def _conversion_has_local_table(timezone: object) -> bool:
    """R-10 point 3 for the conversion endpoints: `None` means no zone (valid); a
    blank or unknown name is `CAL_TIMEZONE_INVALID`. The zone only decides
    `LOCAL_LUNAR_TABLE_MAY_DIFFER`: the table is always UTC+8 (FR-014)."""
    if timezone is None:
        return False
    if not isinstance(timezone, str):
        raise TypeError("timezone must be a str or None")
    if not timezone.strip():
        raise _error(CalendarErrorCode.TIMEZONE_INVALID)
    return has_local_lunar_table(load_zone(timezone).key)


def _check_conversion_settings(
    settings: CalendarRuleSettingsInput | Mapping[str, object] | None,
) -> None:
    """Validated, then ignored (R-10 point 4): unknown names or values are
    `CAL_UNKNOWN_RULE_SETTING`, `lunar_table_basis` other than `utc_plus_8` included
    (US4 #8); the other, valid settings do not apply to a conversion."""
    resolve_rule_settings(settings)


def _check_lunar_input_types(lunar: object) -> LunarDateInput:
    """python-interface §4 point 8: `LunarDateInput` already rejects a `bool` year,
    month or day; `is_leap_month` must be a real `bool`."""
    if not isinstance(lunar, LunarDateInput):
        raise TypeError("expected a LunarDateInput")
    _require_bool(lunar.is_leap_month)
    return lunar


def _require_bool(value: object) -> None:
    if not isinstance(value, bool):
        raise TypeError("is_leap_month must be a bool")


def _check_lunar_syntax_input(lunar: LunarDateInput) -> None:
    """FR-012 stage (a): month 1–12 and day 1–30."""
    if not (1 <= lunar.month <= 12 and 1 <= lunar.day <= 30):
        raise _error(CalendarErrorCode.INVALID_LUNAR_DATE)


# --- Shared pipeline pieces (tasks T112, T126) --------------------------------------

_UTC_PLUS_8: Final = timedelta(hours=8)
#: HISTORICAL_TZ_DATA_BASIS (data-model §1.5): civil dates before 1970 outside Taipei.
_HISTORICAL_TZ_BEFORE: Final = date(1970, 1, 1)
_HISTORICAL_TZ_EXEMPT_ZONE: Final = "Asia/Taipei"
_SHICHEN_FIELDS: Final = ("shichen", "hour_pillar")
_LATE_ZI_DATE_FIELDS: Final = ("effective_date", "day_pillar", "lunar_date_effective")


def _unique[T](values: Iterable[T]) -> T | None:
    """The single distinct value, or `None` when there are several (or none)."""
    distinct = set(values)
    return next(iter(distinct)) if len(distinct) == 1 else None


def _by_setting(
    settings: CalendarRuleSettings, by_boundary: YearPillarByBoundary
) -> GanZhi | None:
    """The year pillar of the applied year boundary (FR-015)."""
    if settings.year_boundary is YearBoundary.LICHUN:
        return by_boundary.lichun
    return by_boundary.lunar_new_year


def _present(*flags: BoundaryFlag | None) -> tuple[BoundaryFlag, ...]:
    return tuple(flag for flag in flags if flag is not None)


@dataclass(frozen=True, slots=True, kw_only=True)
class _SolarState:
    """The solar-term / year / month sub-pipeline of one instant (FR-007–FR-009)."""

    interval: JieInterval
    lichun: SolarTerm
    after_lichun: bool
    lichun_pillar: GanZhi
    month_pillar: GanZhi

    def fields(self, year_pillar: GanZhi | None) -> dict[str, object]:
        """The `NEAR_JIE_TRANSITION` comparison snapshot (data-model §1.4)."""
        return {
            "jie_interval": self.interval,
            "is_after_lichun": self.after_lichun,
            "year_pillar": year_pillar,
            "year_pillar_by_boundary.lichun": self.lichun_pillar,
            "month_pillar": self.month_pillar,
        }


@dataclass(frozen=True, slots=True, kw_only=True)
class _DayState:
    """The shichen / day / hour / lunar sub-pipeline of one judgment time."""

    shichen: ShichenResult
    lunar_original: LunarDate
    lunar_effective: LunarDate
    lunar_new_year_pillar: GanZhi
    day_pillar: GanZhi
    hour_pillar: GanZhi

    def fields(self, year_pillar: GanZhi | None) -> dict[str, object]:
        """The `NEAR_SHICHEN_BOUNDARY` / `LATE_ZI_HOUR` comparison snapshot."""
        return {
            "shichen": self.shichen.code,
            "year_pillar": year_pillar,
            "year_pillar_by_boundary.lunar_new_year": self.lunar_new_year_pillar,
            "day_pillar": self.day_pillar,
            "hour_pillar": self.hour_pillar,
            "judgment_date": self.shichen.judgment_date,
            "effective_date": self.shichen.effective_date,
            "lunar_date_original": self.lunar_original,
            "lunar_date_effective": self.lunar_effective,
        }


def _hour_pillar(shichen: ShichenResult) -> GanZhi:
    """五鼠遁 from the day chosen by the late-zi settings (FR-018)."""
    return hour_ganzhi(day_ganzhi(shichen.hour_stem_basis_day).stem, shichen.branch)


def _historical_tz(valid: _ValidBirthMoment) -> Limitation | None:
    if (
        valid.civil_date < _HISTORICAL_TZ_BEFORE
        and valid.zone.key != _HISTORICAL_TZ_EXEMPT_ZONE
    ):
        return Limitation(
            code=LimitationCode.HISTORICAL_TZ_DATA_BASIS, affected_fields=("moment",)
        )
    return None


def _date_ambiguous_fields(
    settings: CalendarRuleSettings,
    *,
    judgment_date: date | None,
    effective_date: date | None,
    lunar_new_year_pillar: GanZhi | None,
) -> tuple[str, ...]:
    """The fields made null by the §2.14 date rule, in the data-model §1.5 order."""
    fields: list[str] = []
    if judgment_date is None:
        fields.append("judgment_date")
    if effective_date is None:
        fields.extend(("effective_date", "day_pillar"))
    if judgment_date is None:
        fields.append("lunar_date_original")
    if effective_date is None:
        fields.append("lunar_date_effective")
    if lunar_new_year_pillar is None:
        fields.append("year_pillar_by_boundary.lunar_new_year")
        if settings.year_boundary is YearBoundary.LUNAR_NEW_YEAR:
            fields.append("year_pillar")
    return tuple(fields)


def _transition_fields(
    settings: CalendarRuleSettings, term: SolarTerm
) -> tuple[str, ...]:
    """The fields the two candidate sets replace (TRANSITION_WITHIN_WINDOW)."""
    if term.code is not SolarTermCode.LICHUN:
        return ("jie_interval", "month_pillar")
    year = ("year_pillar",) if settings.year_boundary is YearBoundary.LICHUN else ()
    return (
        "jie_interval",
        "is_after_lichun",
        *year,
        "year_pillar_by_boundary.lichun",
        "month_pillar",
    )


def _ceil_to_minute(reading: datetime) -> datetime:
    floor = reading.replace(second=0, microsecond=0)
    return floor if floor == reading else floor + _ONE_MINUTE


def _window_instants(spans: Sequence[OffsetSpan]) -> tuple[MomentInstant, ...]:
    """Every whole-minute clock reading of a window with each of its instants (OD-01).

    In a span of constant offset `o` the reading of `t` is `t + o`, so the span holds
    the readings at second :00 from the first whole minute at or after `start + o`
    while `reading − o < end`. Each such instant round-trips (its offset is `o`), and
    every round-tripping reading of the window lies in some span: this is the set of
    readings of `[start, end)` under both folds. Skipped readings have no span and are
    not filled in; a repeated reading lies in two spans and is listed twice. Sorted by
    instant and deduplicated; `instant_utc` keeps the seconds of LMT offsets.
    """
    found: dict[datetime, MomentInstant] = {}
    for span in spans:
        offset = span.utc_offset
        reading = _ceil_to_minute((span.start_utc + offset).replace(tzinfo=None))
        while (instant := (reading - offset).replace(tzinfo=UTC)) < span.end_utc:
            found.setdefault(
                instant, MomentInstant(instant_utc=instant, clock_local=reading)
            )
            reading += _ONE_MINUTE
    return tuple(found[instant] for instant in sorted(found))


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

    def rule_manifest(self) -> RuleManifest:
        """The rule manifest of the default settings (`SolarTermsResponse.rule`)."""
        return self._rule_facts.manifest(DEFAULT_RULE_SETTINGS)

    def resolve_birth_moment(self, inp: BirthMomentInput) -> CalendarResult:
        """Birth-moment pipeline (data-model §3).

        Input errors follow the research R-10 priority, one at a time. Grade A
        (minute): shichen, four pillars, both year pillars, both lunar dates (User
        Story 2), the boundary flags (User Story 3) and true solar time (User Story
        5); grades B, C, D as windows with candidates, limitations and flags (User
        Story 3, tasks T126).
        """
        valid, resolved = self._resolve_moment(inp)
        if isinstance(resolved, LocalTimeResolution):
            return self._grade_a_result(inp, valid, resolved)
        return self._window_result(inp, valid, resolved)

    def _resolve_moment(
        self, inp: BirthMomentInput
    ) -> tuple[_ValidBirthMoment, LocalTimeResolution | tuple[OffsetSpan, ...]]:
        """Validation and time resolution: the one path of `resolve_birth_moment` and
        `moment_instants`, so both raise the same errors (R-10 order; OD-01).

        Grade A resolves the minute to one instant; grades B, C, D resolve the clock
        window to its instant set (`CAL_NONEXISTENT_LOCAL_TIME` when it is empty).
        """
        valid = _validate_birth_moment(inp, self._tables)
        clock = inp.time
        if not isinstance(clock, MinuteTime):
            window = clock_window(valid.civil_date, clock)
            return valid, resolve_clock_window(valid.zone, *window)
        local = datetime.combine(valid.civil_date, time(clock.hour, clock.minute))
        return valid, resolve_local_time(valid.zone, local, valid.occurrence)

    def moment_instants(self, inp: BirthMomentInput) -> tuple[MomentInstant, ...]:
        """Every real minute of an input, in absolute-time order (OD-01, R-02).

        Grade A: its one instant and clock reading (as `CalendarResult.moment`).
        Grades B, C, D: every whole-minute reading of the clock window with each of its
        instants (`_window_instants`). Same validation and errors as
        `resolve_birth_moment`.
        """
        _, resolved = self._resolve_moment(inp)
        if isinstance(resolved, LocalTimeResolution):
            reading = resolved.clock_local.replace(tzinfo=None)
            return (
                MomentInstant(instant_utc=resolved.instant_utc, clock_local=reading),
            )
        return _window_instants(resolved)

    def solar_terms(self, year: int) -> tuple[SolarTerm, ...]:
        """The 24 solar terms of Gregorian `year` (1900–2100), time-ordered (FR-006)."""
        return self._year_terms(_require_year(year, GREGORIAN_YEARS))

    def _year_terms(self, year: int) -> tuple[SolarTerm, ...]:
        """The 24 rounded terms of any year of the tables (1898–2101)."""
        instants = self._tables.solar_term_instants(year)
        return build_year_terms([term.instant_utc for term in instants])

    def _terms_around(self, instant: datetime) -> tuple[SolarTerm, ...]:
        """The terms spanning `instant`'s jie interval (from its UTC year's terms)."""
        year = instant.astimezone(UTC).year
        current = self._year_terms(year)
        terms = current
        if not is_at_or_after(instant, current[0]):  # before 小寒: 大雪 of year − 1
            terms = self._year_terms(year - 1) + terms
        if is_at_or_after(instant, current[-2]):  # from 大雪: 小寒 of year + 1
            terms = terms + self._year_terms(year + 1)
        return terms

    def jie_interval_at(self, instant_utc: datetime) -> JieInterval:
        """The jie interval `[start_jie, end_jie)` holding an aware instant (OD-01).

        Public (minute-rounded) jie times, compared with the instant's full seconds
        (`t >= T`). Supported range `[1898 小寒, 2101 大雪)`, the jie covered by the
        solar-term tables; a naive instant or one outside the range is a programming
        error (`ValueError`), not a `CalendarError`.
        """
        if instant_utc.utcoffset() is None:
            raise ValueError("jie_interval_at needs a timezone-aware instant")
        try:
            instant = instant_utc.astimezone(UTC)
        except OverflowError as error:
            raise ValueError(_JIE_RANGE_MESSAGE) from error
        first_year, last_year = SOLAR_TERM_YEARS.start, SOLAR_TERM_YEARS.stop - 1
        if not first_year <= instant.year <= last_year:
            raise ValueError(_JIE_RANGE_MESSAGE)
        if instant.year == first_year:
            first_xiaohan = self._year_terms(first_year)[0]
            if not is_at_or_after(instant, first_xiaohan):
                raise ValueError(_JIE_RANGE_MESSAGE)
        if instant.year == last_year:
            last_daxue = next(
                term
                for term in self._year_terms(last_year)
                if term.code is SolarTermCode.DAXUE
            )
            if is_at_or_after(instant, last_daxue):
                raise ValueError(_JIE_RANGE_MESSAGE)
        return jie_interval_at(self._terms_around(instant), instant)

    def _reference_lichun(self, instant: datetime) -> SolarTerm:
        """「該年立春」: the 立春 of `instant`'s UTC+8 year (owner, 2026-12-17).

        For inputs in 1900-01-01 … 2100-12-31 local time that year is 1899–2101, all
        inside the solar-term tables (1898–2101).
        """
        year_terms = self._year_terms(lichun_reference_year(instant))
        return next(term for term in year_terms if term.code is SolarTermCode.LICHUN)

    def _calendar_holding(self, civil: date) -> LunarCalendar:
        """A month table holding the civil date `civil` (UTC+8 table, FR-010).

        The table of lunar year Y spans 冬至(Y−1) … 冬至(Y+1), so it holds every date of
        Gregorian year Y. The only date past 2100-12-31 is 2101-01-01, the effective
        date of late zi on 2100-12-31 (spec Edge Cases); it lies in lunar year 2100,
        whose table holds it.
        """
        year = min(max(civil.year, LUNAR_YEARS.start), LUNAR_YEARS.stop - 1)
        return self._tables.lunar_calendar(year)

    def _lunar_date(self, civil: date) -> LunarDate:
        return self._calendar_holding(civil).to_lunar(civil)

    def _lunar_new_year_date(self, lunar_year: int) -> date:
        calendar = self._tables.lunar_calendar(lunar_year)
        return calendar.year_months(lunar_year)[0].start_date

    def _month_source(self, effective_date: date) -> LunarMonthSource:
        return self._calendar_holding(effective_date).month_of(effective_date).source

    def _solar_state(self, instant: datetime) -> _SolarState:
        """FR-015, FR-016: the 立春 year is 「該年立春」's year, minus one before it;
        the month stem always follows the 立春-year stem (五虎遁), whatever the
        boundary."""
        interval = jie_interval_at(self._terms_around(instant), instant)
        lichun = self._reference_lichun(instant)
        after_lichun = is_at_or_after(instant, lichun)
        lichun_year = lichun_reference_year(instant) - (0 if after_lichun else 1)
        lichun_pillar = year_ganzhi(lichun_year)
        return _SolarState(
            interval=interval,
            lichun=lichun,
            after_lichun=after_lichun,
            lichun_pillar=lichun_pillar,
            month_pillar=month_ganzhi(lichun_pillar.stem, interval.month_branch),
        )

    def _day_state(
        self,
        judgment_local: datetime,
        settings: CalendarRuleSettings,
        basis: JudgmentBasis,
    ) -> _DayState:
        """FR-010, FR-017, FR-018: the day pillar and the effective lunar date use the
        effective date; the hour stem uses the day chosen by the late-zi settings."""
        shichen = judge_shichen(judgment_local, basis=basis, settings=settings)
        lunar_effective = self._lunar_date(shichen.effective_date)
        return _DayState(
            shichen=shichen,
            lunar_original=self._lunar_date(shichen.judgment_date),
            lunar_effective=lunar_effective,
            lunar_new_year_pillar=year_ganzhi(lunar_effective.lunar_year),
            day_pillar=day_ganzhi(shichen.effective_date),
            hour_pillar=_hour_pillar(shichen),
        )

    def _grade_a_result(
        self,
        inp: BirthMomentInput,
        valid: _ValidBirthMoment,
        resolution: LocalTimeResolution,
    ) -> CalendarResult:
        settings = valid.settings
        instant = resolution.instant_utc
        lichun_boundary = settings.year_boundary is YearBoundary.LICHUN
        # FR-009, FR-026: the solar terms always use the absolute instant.
        solar = self._solar_state(instant)
        # FR-003, FR-024–FR-026: date, shichen and late zi are judged on local
        # standard time, or on the corrected time when true solar time is on.
        longitude = inp.longitude
        correction = (
            None
            if longitude is None
            else true_solar_time_applied(
                longitude=longitude,
                standard_offset=resolution.standard_offset,
                local_standard=resolution.local_standard,
                equation_of_time_seconds=self._tables.equation_of_time_seconds(instant),
            )
        )
        standard = resolution.local_standard
        corrected = None if correction is None else correction.corrected_local
        on = settings.true_solar_time is TrueSolarTime.ON
        # `other_local` is the judgment time under the flipped setting, for
        # TRUE_SOLAR_TIME_SENSITIVE; validation already required a longitude when on.
        other_local: datetime | None
        if on and correction is not None and corrected is not None:
            true_solar_time, basis = correction, JudgmentBasis.TRUE_SOLAR_TIME
            judgment_local, other_local = corrected, standard
        else:
            true_solar_time = true_solar_time_not_applied(longitude)
            basis = JudgmentBasis.LOCAL_STANDARD
            judgment_local, other_local = standard, corrected
        day = self._day_state(judgment_local, settings, basis)
        shichen = day.shichen
        by_boundary = YearPillarByBoundary(
            lichun=solar.lichun_pillar, lunar_new_year=day.lunar_new_year_pillar
        )
        rule = self._rule_facts.manifest(settings)
        window = rule.sensitivity_window_minutes

        def solar_fields(moment: datetime) -> dict[str, object]:
            state = self._solar_state(moment)
            year = state.lichun_pillar if lichun_boundary else day.lunar_new_year_pillar
            return state.fields(year)

        def day_fields_at(judgment_local: datetime) -> dict[str, object]:
            state = self._day_state(judgment_local, settings, basis)
            year = (
                solar.lichun_pillar if lichun_boundary else state.lunar_new_year_pillar
            )
            return state.fields(year)

        def day_fields_with(applied: CalendarRuleSettings) -> dict[str, object]:
            state = self._day_state(judgment_local, applied, basis)
            year = (
                solar.lichun_pillar if lichun_boundary else state.lunar_new_year_pillar
            )
            return state.fields(year)

        flags = _present(
            near_jie_transition(
                instant,
                solar.interval,
                window_minutes=window,
                solar_fields=solar_fields,
            ),
            near_shichen_boundary(
                judgment_local,
                instant,
                window_minutes=window,
                day_fields=day_fields_at,
            ),
            late_zi_hour(shichen, settings, day_fields=day_fields_with),
            year_boundary_differs(by_boundary),
            true_solar_time_sensitive(
                judgment_local, other_local, day_fields=day_fields_at
            ),
            dst_in_effect(MomentKind.INSTANT, in_dst=resolution.is_dst),
            leap_month(day.lunar_original, day.lunar_effective),
            local_lunar_table_may_differ(
                has_local_table=has_local_lunar_table(valid.zone.key),
                settings=settings,
            ),
        )
        historical = _historical_tz(valid)
        moment = NormalizedMoment(
            kind=MomentKind.INSTANT,
            clock_local=resolution.clock_local,
            instant_utc=instant,
            window_start_utc=None,
            window_end_utc=None,
            local_standard=resolution.local_standard,
            utc_offset=format_offset(resolution.utc_offset),
            standard_offset=format_offset(resolution.standard_offset),
            is_dst=resolution.is_dst,
            occurrence=resolution.occurrence,
            tzdb_version=self._rule_facts.tzdb_version,
        )
        return CalendarResult(
            input_calendar=valid.calendar,
            original_lunar_input=valid.original_lunar_input,
            data_quality_grade=DataQualityGrade.A,
            is_partial=False,
            undetermined_fields=(),
            moment=moment,
            true_solar_time=true_solar_time,
            shichen=shichen,
            jie_interval=solar.interval,
            is_after_lichun=solar.after_lichun,
            year_pillar=_by_setting(settings, by_boundary),
            year_pillar_by_boundary=by_boundary,
            month_pillar=solar.month_pillar,
            day_pillar=day.day_pillar,
            hour_pillar=day.hour_pillar,
            judgment_date=shichen.judgment_date,
            effective_date=shichen.effective_date,
            lunar_date_original=day.lunar_original,
            lunar_date_effective=day.lunar_effective,
            candidates=(),
            boundary_flags=flags,
            limitations=() if historical is None else (historical,),
            evidence=Evidence(
                lichun_instant_utc=solar.lichun.instant_utc,
                lunar_new_year_date=self._lunar_new_year_date(
                    day.lunar_effective.lunar_year
                ),
                late_zi_advanced=shichen.late_zi_advanced,
                lunar_month_source=self._month_source(shichen.effective_date),
            ),
            settings_applied=settings,
            rule=rule,
        )

    # --- Grades B, C, D: windows (User Story 3, tasks T126) ---------------------------

    def _solar_change_instants(
        self, start: datetime, end: datetime
    ) -> Iterator[datetime]:
        """Where the solar state can change: every jie and every UTC+8 new year (the
        reference 立春 of `is_after_lichun`, FR-009)."""
        for year in range(start.year, end.year + 1):
            for term in self._year_terms(year):
                if term.kind is SolarTermKind.JIE:
                    yield term.instant_utc
        first_year = (start + _UTC_PLUS_8).year
        for year in range(first_year, (end + _UTC_PLUS_8).year + 1):
            yield datetime(year, 1, 1, tzinfo=UTC) - _UTC_PLUS_8

    def _solar_pieces(
        self, spans: Sequence[OffsetSpan]
    ) -> tuple[tuple[OffsetSpan, _SolarState], ...]:
        """The window cut where the solar state changes, with the state of each piece.

        Pieces of the whole instant set only: gaps between spans are never sampled
        (plan R14).
        """
        start, end = spans[0].start_utc, spans[-1].end_utc
        cuts = sorted(
            {
                cut
                for cut in self._solar_change_instants(start, end)
                if start < cut < end
            }
        )
        pieces: list[tuple[OffsetSpan, _SolarState]] = []
        for span in spans:
            inner = [cut for cut in cuts if span.start_utc < cut < span.end_utc]
            bounds = [span.start_utc, *inner, span.end_utc]
            for lower, upper in itertools.pairwise(bounds):
                piece = replace(span, start_utc=lower, end_utc=upper)
                pieces.append((piece, self._solar_state(lower)))
        return tuple(pieces)

    def _lunar_new_year_pillar(self, effective_dates: Iterable[date]) -> GanZhi | None:
        lunar_year = _unique(
            self._lunar_date(day).lunar_year for day in effective_dates
        )
        return None if lunar_year is None else year_ganzhi(lunar_year)

    def _candidates(
        self,
        pieces: Sequence[tuple[OffsetSpan, _SolarState]],
        settings: CalendarRuleSettings,
        convention_day: date | None,
    ) -> tuple[tuple[CandidateSet, ...], SolarTerm]:
        """The two candidate sets of a window holding one jie (FR-022, §2.11)."""
        transition = max(
            (state.interval.start_jie for _, state in pieces),
            key=lambda term: term.instant_utc,
        )
        sides = (
            (
                CandidateCondition.BEFORE_TRANSITION,
                [p for p in pieces if p[0].start_utc < transition.instant_utc],
            ),
            (
                CandidateCondition.AFTER_TRANSITION,
                [p for p in pieces if p[0].start_utc >= transition.instant_utc],
            ),
        )
        candidates: list[CandidateSet] = []
        for condition, side in sides:
            side_dates = window_dates(
                [span for span, _ in side],
                settings=settings,
                convention_day=convention_day,
            )
            by_boundary = YearPillarByBoundary(
                lichun=_unique(state.lichun_pillar for _, state in side),
                lunar_new_year=self._lunar_new_year_pillar(side_dates.effective_dates),
            )
            candidates.append(
                CandidateSet(
                    condition=condition,
                    transition=SolarTermTransition(
                        term_code=transition.code, instant_utc=transition.instant_utc
                    ),
                    year_pillar=_by_setting(settings, by_boundary),
                    year_pillar_by_boundary=by_boundary,
                    month_pillar=side[0][1].month_pillar,
                )
            )
        return tuple(candidates), transition

    def _window_result(
        self,
        inp: BirthMomentInput,
        valid: _ValidBirthMoment,
        spans: tuple[OffsetSpan, ...],
    ) -> CalendarResult:
        """Grades B, C and D (FR-021, FR-022; data-model §2.3, §2.14; plan R12, R14).

        `spans` is the instant set of the clock window (`_resolve_moment`).
        """
        settings = valid.settings
        grade = grade_of(valid.calendar, inp.time)
        convention_day = None if grade is DataQualityGrade.B else valid.civil_date
        dates = window_dates(spans, settings=settings, convention_day=convention_day)

        # Solar terms, year and month, unique over the whole instant set.
        pieces = self._solar_pieces(spans)
        states = [state for _, state in pieces]
        interval = _unique(state.interval for state in states)
        candidates: tuple[CandidateSet, ...] = ()
        transition: SolarTerm | None = None
        if interval is None:
            candidates, transition = self._candidates(pieces, settings, convention_day)
        lichun = _unique(state.lichun for state in states)

        # Dates on local standard time (§2.14); a value only when unique.
        judgment_date = _unique(dates.judgment_dates)
        effective_date = _unique(dates.effective_dates)
        effective_lunar = [self._lunar_date(day) for day in dates.effective_dates]
        lunar_year = _unique(lunar.lunar_year for lunar in effective_lunar)
        lunar_month = _unique(
            (lunar.lunar_year, lunar.month, lunar.is_leap_month)
            for lunar in effective_lunar
        )
        lunar_original = (
            None if judgment_date is None else self._lunar_date(judgment_date)
        )
        lunar_effective = (
            None if effective_date is None else self._lunar_date(effective_date)
        )
        by_boundary = YearPillarByBoundary(
            lichun=_unique(state.lichun_pillar for state in states),
            lunar_new_year=None if lunar_year is None else year_ganzhi(lunar_year),
        )
        year_pillar = _by_setting(settings, by_boundary)

        # Grade B: the shichen when the standard-time window holds only one.
        shichen: ShichenResult | None = None
        if grade is DataQualityGrade.B and len(dates.shichen) == 1:
            judged = judge_shichen(
                dates.first_standard_local,
                basis=JudgmentBasis.LOCAL_STANDARD_WINDOW,
                settings=settings,
            )
            shichen = replace(judged, judgment_local=None)
        hour_pillar = None if shichen is None else _hour_pillar(shichen)
        day_pillar = None if effective_date is None else day_ganzhi(effective_date)
        month_pillar = _unique(state.month_pillar for state in states)
        after_lichun = _unique(state.after_lichun for state in states)

        values: dict[str, object] = {
            "shichen": shichen,
            "jie_interval": interval,
            "is_after_lichun": after_lichun,
            "year_pillar": year_pillar,
            "year_pillar_by_boundary.lichun": by_boundary.lichun,
            "year_pillar_by_boundary.lunar_new_year": by_boundary.lunar_new_year,
            "month_pillar": month_pillar,
            "day_pillar": day_pillar,
            "hour_pillar": hour_pillar,
            "judgment_date": judgment_date,
            "effective_date": effective_date,
            "lunar_date_original": lunar_original,
            "lunar_date_effective": lunar_effective,
        }
        undetermined = tuple(sorted(name for name, v in values.items() if v is None))

        true_solar_time = true_solar_time_not_applied(inp.longitude)
        limitations: list[Limitation | None] = []
        if grade is DataQualityGrade.B:
            limitations.append(
                Limitation(
                    code=LimitationCode.MINUTE_UNKNOWN,
                    affected_fields=("shichen.judgment_local",),
                )
            )
        else:
            limitations.append(
                Limitation(
                    code=LimitationCode.HOUR_UNKNOWN, affected_fields=_SHICHEN_FIELDS
                )
            )
        if dates.late_zi_advance_possible:
            limitations.append(
                Limitation(
                    code=LimitationCode.LATE_ZI_ADVANCE_POSSIBLE,
                    affected_fields=_LATE_ZI_DATE_FIELDS,
                )
            )
        if transition is not None:
            limitations.append(
                Limitation(
                    code=LimitationCode.TRANSITION_WITHIN_WINDOW,
                    affected_fields=_transition_fields(settings, transition),
                )
            )
        if settings.true_solar_time is TrueSolarTime.ON:
            # FR-022: grades B, C, D never apply true solar time (data-model §2.4).
            true_solar_time = true_solar_time_not_applied(
                inp.longitude, TrueSolarTimeNotAppliedReason.PRECISION_INSUFFICIENT
            )
            limitations.append(
                Limitation(
                    code=LimitationCode.TRUE_SOLAR_TIME_NOT_APPLIED,
                    affected_fields=("true_solar_time",),
                )
            )
        if grade is DataQualityGrade.B and shichen is None:
            limitations.append(
                Limitation(
                    code=LimitationCode.HOUR_AMBIGUOUS_UNDER_DST,
                    affected_fields=_SHICHEN_FIELDS,
                )
            )
        ambiguous = _date_ambiguous_fields(
            settings,
            judgment_date=judgment_date,
            effective_date=effective_date,
            lunar_new_year_pillar=by_boundary.lunar_new_year,
        )
        if ambiguous:
            limitations.append(
                Limitation(
                    code=LimitationCode.DATE_AMBIGUOUS_UNDER_DST,
                    affected_fields=ambiguous,
                )
            )
        limitations.append(_historical_tz(valid))

        def day_fields_with(applied: CalendarRuleSettings) -> dict[str, object]:
            state = self._day_state(
                dates.first_standard_local,
                applied,
                JudgmentBasis.LOCAL_STANDARD_WINDOW,
            )
            year = (
                by_boundary.lichun
                if applied.year_boundary is YearBoundary.LICHUN
                else state.lunar_new_year_pillar
            )
            return state.fields(year)

        # data-model §1.4, table for grades B/C/D: no NEAR_* and no true-solar flag.
        flags = _present(
            None
            if shichen is None
            else late_zi_hour(shichen, settings, day_fields=day_fields_with),
            None if candidates else year_boundary_differs(by_boundary),
            dst_in_effect(MomentKind.WINDOW, in_dst=any(s.is_dst for s in spans)),
            leap_month(lunar_original, lunar_effective),
            local_lunar_table_may_differ(
                has_local_table=has_local_lunar_table(valid.zone.key),
                settings=settings,
            ),
        )
        first = spans[0]
        moment = NormalizedMoment(
            kind=MomentKind.WINDOW,
            clock_local=None,
            instant_utc=None,
            window_start_utc=first.start_utc,
            window_end_utc=spans[-1].end_utc,
            local_standard=None,
            utc_offset=format_offset(first.utc_offset),
            standard_offset=format_offset(first.standard_offset),
            is_dst=first.is_dst,
            occurrence=None,
            tzdb_version=self._rule_facts.tzdb_version,
        )
        return CalendarResult(
            input_calendar=valid.calendar,
            original_lunar_input=valid.original_lunar_input,
            data_quality_grade=grade,
            is_partial=bool(undetermined),
            undetermined_fields=undetermined,
            moment=moment,
            true_solar_time=true_solar_time,
            shichen=shichen,
            jie_interval=interval,
            is_after_lichun=after_lichun,
            year_pillar=year_pillar,
            year_pillar_by_boundary=by_boundary,
            month_pillar=month_pillar,
            day_pillar=day_pillar,
            hour_pillar=hour_pillar,
            judgment_date=judgment_date,
            effective_date=effective_date,
            lunar_date_original=lunar_original,
            lunar_date_effective=lunar_effective,
            candidates=candidates,
            boundary_flags=flags,
            limitations=tuple(item for item in limitations if item is not None),
            evidence=Evidence(
                lichun_instant_utc=None if lichun is None else lichun.instant_utc,
                lunar_new_year_date=(
                    None
                    if lunar_year is None
                    else self._lunar_new_year_date(lunar_year)
                ),
                late_zi_advanced=_unique(dates.late_zi_advanced),
                lunar_month_source=(
                    None
                    if lunar_month is None
                    else self._month_source(min(dates.effective_dates))
                ),
            ),
            settings_applied=settings,
            rule=self._rule_facts.manifest(settings),
        )

    # --- Gregorian ↔ lunar conversion (User Story 4, tasks T136) ---------------------

    def gregorian_to_lunar(
        self,
        d: date | str,
        *,
        settings: CalendarRuleSettingsInput | Mapping[str, object] | None = None,
        timezone: str | None = None,
    ) -> LunarConversion:
        """The lunar date of a civil date on the UTC+8 table (FR-010, FR-011, FR-014).

        `d` is a `date` or a strict `YYYY-MM-DD` string (SPEC-008). Errors follow the
        research R-10 point 4 priority, one at a time: `CAL_TIMEZONE_INVALID` →
        `CAL_UNKNOWN_RULE_SETTING` → `CAL_INVALID_DATETIME` → `CAL_YEAR_OUT_OF_RANGE`.
        """
        has_local_table = _conversion_has_local_table(timezone)
        _check_conversion_settings(settings)
        civil = parse_conversion_date(d, years=GREGORIAN_YEARS)
        return self._conversion(civil, has_local_table=has_local_table)

    def lunar_to_gregorian(
        self,
        ld: LunarDateInput,
        *,
        settings: CalendarRuleSettingsInput | Mapping[str, object] | None = None,
        timezone: str | None = None,
    ) -> LunarConversion:
        """The civil date of a lunar date (FR-010–FR-012, FR-014); same result shape.

        Errors follow research R-10 point 4, one at a time: `CAL_TIMEZONE_INVALID` →
        `CAL_UNKNOWN_RULE_SETTING` → `CAL_INVALID_LUNAR_DATE` (month/day syntax) →
        `CAL_YEAR_OUT_OF_RANGE` (lunar year) → `CAL_INVALID_LUNAR_DATE` (month table) →
        `CAL_YEAR_OUT_OF_RANGE` (converted civil date).
        """
        lunar = _check_lunar_input_types(ld)
        has_local_table = _conversion_has_local_table(timezone)
        _check_conversion_settings(settings)
        _check_lunar_syntax_input(lunar)
        civil = _lunar_civil_date(lunar, self._tables)
        return self._conversion(civil, has_local_table=has_local_table)

    def lunar_year_info(self, lunar_year: int) -> LunarYearInfo:
        """正月初一, leap month and month lengths of lunar year 1899–2100 (FR-011)."""
        year = _require_year(lunar_year, LUNAR_YEARS)
        return self._year_info(year)

    def _year_info(self, lunar_year: int) -> LunarYearInfo:
        calendar = self._tables.lunar_calendar(lunar_year)
        return calendar.year_info(lunar_year, rule=self.rule_manifest())

    def _conversion(self, civil: date, *, has_local_table: bool) -> LunarConversion:
        """Both directions end here, from the civil date (data-model §2.9).

        Conversions apply no rule setting, so `rule` is the default-settings manifest
        and equals `lunar_year_info.rule`.
        """
        lunar = self._lunar_date(civil)
        return LunarConversion(
            gregorian_date=civil,
            lunar_date=lunar,
            lunar_year_info=self._year_info(lunar.lunar_year),
            boundary_flags=lunar_conversion_flags(
                lunar, has_local_table=has_local_table
            ),
            rule=self.rule_manifest(),
        )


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
