"""T232: the fixed ranges behind 「這題不用選」 never hide a question that matters.

FR-077, SC-026; research R-31; contracts/ui-easy-input.md §6.2. The page hides a
question only inside the ranges of `contracts/option-relevance.json`, which this test
reads. Inside them both settings must give the same four pillars:

- year boundary: both ends of the Gregorian and of the lunar range, in every supported
  year;
- late zi: the summer-time shift of every zone (001's own offsets) cannot move a clock
  reading of the range into 23:00-24:00 standard time; and real charts for one period of
  every shift that exists, the largest and the smallest among them, and for Taipei.

Counterexamples just outside the ranges prove that the comparison can tell a difference.
Synthetic inputs only (constitution VII).
"""

from __future__ import annotations

import functools
import importlib.resources
import json
from collections.abc import Iterator, Mapping
from datetime import UTC, date, datetime, time, timedelta
from pathlib import Path
from typing import Any, Final

import pytest

from hbof.bazi import BaziChartInput, BaziService, build_bazi_service
from hbof.bazi.domain.settings import fill_calendar_defaults
from hbof.calendar import (
    BirthMomentInput,
    CalendarService,
    GanZhi,
    GregorianDateParts,
    LunarDateParts,
    MinuteTime,
    ShichenTime,
)
from hbof.calendar.timezone import tzdb_rules
from hbof.calendar.timezone.resolver import load_zone, offset_periods

CONTRACT: Final = (
    Path(__file__).parents[3]
    / "specs"
    / "002-bazi-chart"
    / "contracts"
    / "option-relevance.json"
)
RELEVANCE: Final[Mapping[str, Any]] = json.loads(CONTRACT.read_text(encoding="utf-8"))
LATE_ZI: Final[Mapping[str, Any]] = RELEVANCE["late_zi_day"]
GREGORIAN_MONTHS: Final[Mapping[str, int]] = RELEVANCE["year_boundary"][
    "gregorian_months"
]
LUNAR_MONTHS: Final[Mapping[str, int]] = RELEVANCE["year_boundary"]["lunar_months"]

YEARS: Final = range(1900, 2101)
TAIPEI: Final = "Asia/Taipei"
CLOCK_FROM: Final = time.fromisoformat(LATE_ZI["clock_from"])
CLOCK_TO: Final = time.fromisoformat(LATE_ZI["clock_to"])
#: The double hours by branch (子 = 0), as the page names them.
BRANCHES: Final = (
    ("zi", "chou", "yin", "mao", "chen", "si")
    + ("wu", "wei", "shen", "you", "xu", "hai")
)  # fmt: skip
ZERO: Final = timedelta(0)
SUPPORTED_FROM: Final = datetime(1900, 1, 1, tzinfo=UTC)
SUPPORTED_TO: Final = datetime(2101, 1, 1, tzinfo=UTC)

type Setting = str
#: None: undetermined, e.g. the hour when summer time cuts a double hour in two.
type FourPillars = tuple[GanZhi | None, ...]

SETTING_VALUES: Final[Mapping[Setting, tuple[str, str]]] = {
    "late_zi_day": ("advance", "no_advance"),
    "year_boundary": ("lichun", "lunar_new_year"),
}


@pytest.fixture(scope="module")
def service(calendar_service: CalendarService) -> BaziService:
    return build_bazi_service(calendar_service)


def _pillars(
    service: BaziService,
    setting: Setting,
    value: str,
    on: date | LunarDateParts,
    clock: time | ShichenTime,
    timezone: str,
) -> FourPillars:
    is_lunar = isinstance(on, LunarDateParts)
    moment = BirthMomentInput(
        calendar="lunar" if is_lunar else "gregorian",
        lunar_date=on if is_lunar else None,
        gregorian_date=None
        if is_lunar
        else GregorianDateParts(on.year, on.month, on.day),
        time=clock
        if isinstance(clock, ShichenTime)
        else MinuteTime(hour=clock.hour, minute=clock.minute),
        timezone=timezone,
        settings=fill_calendar_defaults({"true_solar_time": "off", setting: value}),
    )
    chart = service.chart(BaziChartInput(moment=moment, gender="male")).chart
    assert chart is not None, "one chart: no solar term changes inside the hour"
    pillars = chart.pillars
    details = (pillars.year, pillars.month, pillars.day, pillars.hour)
    assert isinstance(clock, ShichenTime) or None not in details
    return tuple(detail and detail.ganzhi for detail in details)


def _is_same(
    service: BaziService,
    setting: Setting,
    on: date | LunarDateParts,
    clock: time | ShichenTime,
    timezone: str = TAIPEI,
) -> bool:
    first, second = (
        _pillars(service, setting, value, on, clock, timezone)
        for value in SETTING_VALUES[setting]
    )
    return first == second


# --- Year boundary -------------------------------------------------------------------


def _last_day_of_month(year: int, month: int) -> date:
    following = date(year + month // 12, month % 12 + 1, 1)
    return following - timedelta(days=1)


def test_year_boundary_gregorian_range_ends(service: BaziService) -> None:
    """The first and the last hour of the range, every year.

    01:00, because clocks skipped 00:00-01:00 on 1952-03-01 in Taipei.
    """
    differing = [
        on.isoformat()
        for year in YEARS
        for on, clock in (
            (date(year, GREGORIAN_MONTHS["from"], 1), time(1, 0)),
            (_last_day_of_month(year, GREGORIAN_MONTHS["to"]), time(23, 59)),
        )
        if not _is_same(service, "year_boundary", on, clock)
    ]
    assert differing == []


def test_year_boundary_lunar_range_ends(
    service: BaziService, calendar_service: CalendarService
) -> None:
    """The first day and the last day (of a leap month too, if there is one)."""
    differing: list[tuple[int, int, int]] = []
    for year in YEARS:
        last = [
            month
            for month in calendar_service.lunar_year_info(year).months
            if month.month == LUNAR_MONTHS["to"]
        ][-1]
        ends = (
            (LunarDateParts(year, LUNAR_MONTHS["from"], False, 1), time(1, 0)),
            (
                LunarDateParts(year, last.month, last.is_leap_month, last.days),
                time(23, 59),
            ),
        )
        differing += [
            (on.year, on.month or 0, on.day or 0)
            for on, clock in ends
            if not _is_same(service, "year_boundary", on, clock)
        ]
    assert differing == []


@pytest.mark.parametrize(
    "on",
    [
        # Lunar new year 2026 is 17 February, 立春 is 4 February.
        pytest.param(date(2026, 2, 12), id="gregorian"),
        pytest.param(LunarDateParts(2025, 12, False, 25), id="lunar"),
    ],
)
def test_year_boundary_matters_outside_the_range(
    service: BaziService, on: date | LunarDateParts
) -> None:
    assert not _is_same(service, "year_boundary", on, time(12, 0))


# --- Late zi hour --------------------------------------------------------------------


@functools.cache
def _shifts() -> Mapping[tuple[timedelta, timedelta], tuple[str, date]]:
    """`(shift applied by 001, SAVE in the tz database)` -> a zone and a day in it."""
    names = (
        importlib.resources.files("tzdata")
        .joinpath("zones")
        .read_text(encoding="utf-8")
        .split()
    )
    found: dict[tuple[timedelta, timedelta], tuple[str, date]] = {}
    for name in names:
        for start in _period_starts(name):
            (span, *_) = offset_periods(
                load_zone(name), start, start + timedelta(seconds=1)
            )
            shift = span.utc_offset - span.standard_offset
            assert span.is_dst is (shift > ZERO)
            _, save = tzdb_rules.rule_offsets(name, start)
            # Ten days in: every period that is kept here lasts for weeks.
            found.setdefault((shift, save), (name, (start + timedelta(days=10)).date()))
    assert len(names) > 500
    return found


def _period_starts(name: str) -> Iterator[datetime]:
    periods = tzdb_rules._periods(name)  # pyright: ignore[reportPrivateUsage]
    for period in periods:
        if period.start_utc < SUPPORTED_TO:
            yield max(period.start_utc, SUPPORTED_FROM)


def test_no_summer_time_shift_reaches_late_zi() -> None:
    """Standard time = clock - shift: 23:00-24:00 stays out of reach on both sides."""
    shifts = {shift for shift, _ in _shifts()}
    late_zi = timedelta(hours=23)
    clock_from = timedelta(hours=CLOCK_FROM.hour, minutes=CLOCK_FROM.minute)
    clock_to = timedelta(hours=CLOCK_TO.hour, minutes=CLOCK_TO.minute)
    assert clock_from - max(shifts) >= ZERO
    assert clock_to - min(shifts) < late_zi
    # Research R-31, so that an empty or a shortened list cannot pass.
    assert {shift // timedelta(minutes=1) for shift in shifts} == {
        0,
        20,
        30,
        60,
        90,
        120,
    }
    assert min(save for _, save in _shifts()) == timedelta(minutes=-60)


def test_late_zi_setting_changes_nothing_inside_the_range(service: BaziService) -> None:
    shichen = LATE_ZI["shichen"]
    clocks: tuple[time | ShichenTime, ...] = (
        CLOCK_FROM,
        CLOCK_TO,
        *(
            ShichenTime(branch=BRANCHES.index(name))
            for name in (shichen[0], shichen[-1])
        ),
    )
    # Taipei in summer time (1975-07-10) and in standard time; then every shift.
    days = [
        (TAIPEI, date(1975, 7, 10)),
        (TAIPEI, date(1988, 4, 25)),
        *_shifts().values(),
    ]
    differing = [
        (timezone, on.isoformat(), str(clock))
        for timezone, on in days
        for clock in clocks
        if not _is_same(service, "late_zi_day", on, clock, timezone)
    ]
    assert differing == []


def test_the_shichen_of_the_range_are_consecutive() -> None:
    """Charting the first and the last one is enough only if none lies outside them."""
    indices = [BRANCHES.index(name) for name in LATE_ZI["shichen"]]
    assert indices == list(range(indices[0], indices[-1] + 1))
    assert LATE_ZI["true_solar_time"] == "off"


def test_late_zi_setting_matters_after_midnight_in_summer_time(
    service: BaziService,
) -> None:
    """00:30 on the clock is 23:30 standard time of the day before."""
    assert not _is_same(service, "late_zi_day", date(1975, 7, 10), time(0, 30))
