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
import math
import threading
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from pathlib import Path
from typing import Final, Protocol
from zoneinfo import ZoneInfo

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
    DataQualityGrade,
    Evidence,
    GregorianDateParts,
    InputCalendar,
    JudgmentBasis,
    LunarConversion,
    LunarDate,
    LunarDateInput,
    LunarDateParts,
    LunarYearInfo,
    MinuteTime,
    MomentKind,
    NormalizedMoment,
    Occurrence,
    RuleManifest,
    ShichenTime,
    SolarTerm,
    SolarTermCode,
    TimeInput,
    TrueSolarTime,
    TrueSolarTimeCorrection,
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
from hbof.calendar.timezone.resolver import (
    LocalTimeResolution,
    format_offset,
    load_zone,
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


# --- Birth-moment input validation (research R-10; tasks T099) ----------------------

_OCCURRENCES: Final = {member.value: member for member in Occurrence}
_ZI_PARTS: Final = frozenset(member.value for member in ZiPart)
_THIRTY_DAY_MONTHS: Final = frozenset({4, 6, 9, 11})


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


def _days_in_month(year: int, month: int) -> int:
    """Proleptic Gregorian month length, valid for any year (no `datetime.date`)."""
    if month == 2:
        leap = year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)
        return 29 if leap else 28
    return 30 if month in _THIRTY_DAY_MONTHS else 31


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
    if not 1 <= day <= _days_in_month(parts.year, month):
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
    if lunar.year not in LUNAR_YEARS:
        raise _error(CalendarErrorCode.YEAR_OUT_OF_RANGE)
    original = LunarDateInput(lunar.year, lunar.month, lunar.is_leap_month, lunar.day)
    civil = tables.lunar_calendar(lunar.year).to_gregorian(original)
    if not FIRST_CIVIL_DATE <= civil <= LAST_CIVIL_DATE:
        raise _error(CalendarErrorCode.YEAR_OUT_OF_RANGE)
    return civil, original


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


def _true_solar_time_off(longitude: float | None) -> TrueSolarTimeCorrection:
    """data-model §2.4 "not applied": only the given longitude is kept."""
    return TrueSolarTimeCorrection(
        applied=False,
        not_applied_reason=None,
        longitude=None if longitude is None else float(longitude),
        longitude_correction_seconds=None,
        equation_of_time_seconds=None,
        total_correction_seconds=None,
        longitude_correction_minutes=None,
        equation_of_time_minutes=None,
        total_correction_minutes=None,
        corrected_local=None,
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

    def rule_manifest(self) -> RuleManifest:
        """The rule manifest of the default settings (`SolarTermsResponse.rule`)."""
        return self._rule_facts.manifest(DEFAULT_RULE_SETTINGS)

    def resolve_birth_moment(self, inp: BirthMomentInput) -> CalendarResult:
        """User Story 1 pipeline (tasks T099); User Stories 2, 3, 5 extend it.

        Input errors follow the research R-10 priority, one at a time. Implemented so
        far: grade A (Gregorian or lunar date + minute) with true solar time off, with
        the shichen, four pillars, both year pillars and both lunar dates of User Story
        2 (tasks T112); the flags, limitations and candidates of User Story 3 are still
        empty.
        """
        valid = _validate_birth_moment(inp, self._tables)
        if not isinstance(inp.time, MinuteTime):
            raise NotImplementedError("grades B, C and D arrive with User Story 3")
        if valid.settings.true_solar_time is TrueSolarTime.ON:
            raise NotImplementedError("true solar time arrives with User Story 5")
        local = datetime.combine(valid.civil_date, time(inp.time.hour, inp.time.minute))
        resolution = resolve_local_time(valid.zone, local, valid.occurrence)
        return self._grade_a_result(inp, valid, resolution)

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

    def _evidence(
        self,
        effective_date: date,
        lunar_year: int,
        lichun: SolarTerm,
        *,
        late_zi_advanced: bool,
    ) -> Evidence:
        """`lunar_year` is the lunar year of `effective_date` (FR-028)."""
        calendar = self._calendar_holding(effective_date)
        first_month = self._tables.lunar_calendar(lunar_year).year_months(lunar_year)[0]
        return Evidence(
            lichun_instant_utc=lichun.instant_utc,
            lunar_new_year_date=first_month.start_date,
            late_zi_advanced=late_zi_advanced,
            lunar_month_source=calendar.month_of(effective_date).source,
        )

    def _grade_a_result(
        self,
        inp: BirthMomentInput,
        valid: _ValidBirthMoment,
        resolution: LocalTimeResolution,
    ) -> CalendarResult:
        settings = valid.settings
        instant = resolution.instant_utc
        terms = self._terms_around(instant)
        interval = jie_interval_at(terms, instant)
        lichun = self._reference_lichun(instant)
        after_lichun = is_at_or_after(instant, lichun)
        # FR-019: the shichen is judged on local standard time (true solar time: US5).
        shichen = judge_shichen(
            resolution.local_standard,
            basis=JudgmentBasis.LOCAL_STANDARD,
            settings=settings,
        )
        # FR-015, FR-016: the 立春 year is 「該年立春」's year, minus one before it; the
        # month stem always follows the 立春-year stem (五虎遁), whatever the boundary.
        lichun_year = lichun_reference_year(instant) - (0 if after_lichun else 1)
        lichun_pillar = year_ganzhi(lichun_year)
        # FR-010, FR-017, FR-018: the day pillar and the effective lunar date use the
        # effective date; the hour stem uses the day chosen by the late-zi settings.
        lunar_original = self._lunar_date(shichen.judgment_date)
        lunar_effective = self._lunar_date(shichen.effective_date)
        by_boundary = YearPillarByBoundary(
            lichun=lichun_pillar,
            lunar_new_year=year_ganzhi(lunar_effective.lunar_year),
        )
        hour_stem_day = day_ganzhi(shichen.hour_stem_basis_day)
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
            true_solar_time=_true_solar_time_off(inp.longitude),
            shichen=shichen,
            jie_interval=interval,
            is_after_lichun=after_lichun,
            year_pillar=(
                by_boundary.lichun
                if settings.year_boundary is YearBoundary.LICHUN
                else by_boundary.lunar_new_year
            ),
            year_pillar_by_boundary=by_boundary,
            month_pillar=month_ganzhi(lichun_pillar.stem, interval.month_branch),
            day_pillar=day_ganzhi(shichen.effective_date),
            hour_pillar=hour_ganzhi(hour_stem_day.stem, shichen.branch),
            judgment_date=shichen.judgment_date,
            effective_date=shichen.effective_date,
            lunar_date_original=lunar_original,
            lunar_date_effective=lunar_effective,
            candidates=(),
            boundary_flags=(),
            limitations=(),
            evidence=self._evidence(
                shichen.effective_date,
                lunar_effective.lunar_year,
                lichun,
                late_zi_advanced=shichen.late_zi_advanced,
            ),
            settings_applied=settings,
            rule=self._rule_facts.manifest(settings),
        )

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
