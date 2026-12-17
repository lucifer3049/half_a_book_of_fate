"""T130: every day 1900-01-01 … 2100-12-31 against the reference lunar tables (SC-002).

FR-010, FR-011, FR-013; research R-06, R-13; spec FR-013 (2026-12-15).

Expected values come only from the independent month-start fixtures, expanded day by
day — never from the code under test:

- from 1901-02-19 on, the .NET `ChineseLunisolarCalendar` table (T047, primary);
- before 1901-02-19, the 寿星 table (`lunar_python`, T048), the primary reference for
  the range the .NET table does not cover;
- the CWA 2022–2050 official table (T046) is a MUST-PASS sample.

The tests run on the real service (the session `calendar_service` fixture), one test per
Gregorian or lunar year, so a failure names its year. Each failure message is the full
difference list of that year — date, system value and every reference value — which
T138 collects into `lunar-override-review.md`. Differences inside OD-03 (1899–1928)
and OD-04 (2097-08) are aligned only by approved override rows (T140, T141).
"""

from __future__ import annotations

import functools
from collections.abc import Iterator
from datetime import date, timedelta

import pytest

from hbof.calendar import CalendarService, LunarDate, LunarDateInput
from tests.reference._fixtures import LunarMonthRow, lunar_months

pytestmark = pytest.mark.reference

FIRST_DAY = date(1900, 1, 1)
LAST_DAY = date(2100, 12, 31)
DOTNET_FIRST = date(1901, 2, 19)
GREGORIAN_YEARS = range(1900, 2101)
LUNAR_YEARS = range(1899, 2101)

DOTNET = "lunar_month_starts_dotnet.csv"
SHOUXING = "lunar_month_starts_shouxing.csv"
CWA = "cwa_lunar_2022_2050.csv"

#: (lunar_year, month, is_leap_month, day)
type LunarKey = tuple[int, int, bool, int]


def _key(lunar: LunarDate) -> LunarKey:
    return (lunar.lunar_year, lunar.month, lunar.is_leap_month, lunar.day)


def _days_of(row: LunarMonthRow, days: int) -> Iterator[tuple[date, LunarKey]]:
    for offset in range(days):
        day = row.start_date + timedelta(days=offset)
        yield day, (row.lunar_year, row.month, row.is_leap, offset + 1)


@functools.cache
def _expanded(name: str) -> dict[date, LunarKey]:
    """Every day of every month of a reference table whose length is known."""
    expanded: dict[date, LunarKey] = {}
    for row in lunar_months(name):
        if row.days is not None:
            expanded.update(_days_of(row, row.days))
    return expanded


@functools.cache
def _primary() -> dict[date, LunarKey]:
    """寿星 before 1901-02-19, .NET from then on; exactly the supported days."""
    shouxing, dotnet = _expanded(SHOUXING), _expanded(DOTNET)
    primary: dict[date, LunarKey] = {}
    day = FIRST_DAY
    while day <= LAST_DAY:
        primary[day] = shouxing[day] if day < DOTNET_FIRST else dotnet[day]
        day += timedelta(days=1)
    return primary


def _days_in_year(year: int) -> Iterator[date]:
    day = date(year, 1, 1)
    while day.year == year:
        yield day
        day += timedelta(days=1)


def _reference_values(day: date) -> str:
    values = {
        "dotnet": _expanded(DOTNET).get(day),
        "shouxing": _expanded(SHOUXING).get(day),
        "cwa": _expanded(CWA).get(day),
    }
    return ", ".join(f"{name}={value}" for name, value in values.items())


def test_primary_reference_covers_every_supported_day() -> None:
    days = _primary()
    assert min(days) == FIRST_DAY
    assert max(days) == LAST_DAY
    assert len(days) == (LAST_DAY - FIRST_DAY).days + 1


@pytest.mark.parametrize("year", GREGORIAN_YEARS)
def test_daily_lunar_date_matches_the_reference(
    calendar_service: CalendarService, year: int
) -> None:
    primary = _primary()
    differences: list[str] = []
    for day in _days_in_year(year):
        conversion = calendar_service.gregorian_to_lunar(day)
        assert conversion.gregorian_date == day
        actual = _key(conversion.lunar_date)
        if actual != primary[day]:
            differences.append(
                f"{day.isoformat()}: system={actual}, {_reference_values(day)}"
            )
    assert differences == [], (
        f"{len(differences)} day(s) of {year} differ from the reference:\n"
        + "\n".join(differences)
    )


@pytest.mark.parametrize("year", GREGORIAN_YEARS)
def test_every_day_round_trips(calendar_service: CalendarService, year: int) -> None:
    failures: list[str] = []
    for day in _days_in_year(year):
        lunar = calendar_service.gregorian_to_lunar(day).lunar_date
        back = calendar_service.lunar_to_gregorian(
            LunarDateInput(
                lunar.lunar_year, lunar.month, lunar.is_leap_month, lunar.day
            )
        )
        if back.gregorian_date != day or back.lunar_date != lunar:
            failures.append(
                f"{day.isoformat()}: {_key(lunar)} -> {back.gregorian_date.isoformat()}"
                f" {_key(back.lunar_date)}"
            )
    assert failures == [], "\n".join(failures)


@functools.cache
def _rows_by_year(name: str) -> dict[int, list[LunarMonthRow]]:
    by_year: dict[int, list[LunarMonthRow]] = {}
    for row in lunar_months(name):
        by_year.setdefault(row.lunar_year, []).append(row)
    return by_year


def _reference_year(lunar_year: int) -> list[LunarMonthRow]:
    """The months of a lunar year: .NET when it has the whole year, else 寿星."""
    for name in (DOTNET, SHOUXING):
        rows = _rows_by_year(name).get(lunar_year, [])
        if rows and rows[0].month == 1 and not rows[0].is_leap:
            return rows
    raise AssertionError(f"no reference table holds lunar year {lunar_year}")


@pytest.mark.parametrize("lunar_year", LUNAR_YEARS)
def test_lunar_year_info_matches_the_reference(
    calendar_service: CalendarService, lunar_year: int
) -> None:
    """FR-011: 正月初一, the leap month and every month's length."""
    expected = _reference_year(lunar_year)
    info = calendar_service.lunar_year_info(lunar_year)
    actual = [
        (month.month, month.is_leap_month, month.start_date, month.days)
        for month in info.months
    ]
    assert actual == [
        (row.month, row.is_leap, row.start_date, row.days) for row in expected
    ]
    assert info.lunar_year == lunar_year
    assert info.first_day_date == expected[0].start_date
    leaps = [row.month for row in expected if row.is_leap]
    assert info.leap_month == (leaps[0] if leaps else None)


def test_cwa_2022_2050_official_sample_must_pass(
    calendar_service: CalendarService,
) -> None:
    """CWA 國農曆對照 2022–2050: every listed month start, leap flag and day."""
    rows = lunar_months(CWA)
    assert len(rows) == 359
    differences: list[str] = []
    for row in rows:
        days = row.days if row.days is not None else 1
        for day, expected in _days_of(row, days):
            if FIRST_DAY <= day <= LAST_DAY:
                actual = _key(calendar_service.gregorian_to_lunar(day).lunar_date)
                if actual != expected:
                    differences.append(
                        f"{day.isoformat()}: system={actual}, cwa={expected}"
                    )
    assert differences == [], "\n".join(differences)
