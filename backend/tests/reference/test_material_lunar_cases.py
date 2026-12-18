"""T131: User Story 4 acceptance and material lunar cases on the real service.

US4 #1, #3, #4, #5; `li-fa-he-xin.md` §8.4, §11.2; research R-06 (OD-03, OD-04).

Expected values are spec / material literals (US4 #1: 2025-08-01 is in 閏六月, about
07-25 … 08-22; US4 #4: 2057-09 初一 = 09-29, 2089-09 初一 = 09-04, 2097-08 初一 =
08-07; R-06: the almanac month starts 1914-11-17, 1916-02-03, 1920-11-10) or are read
from the independent .NET month table (`lunar_month_starts_dotnet.csv`, T047) — never
produced by the code under test.

The OD-04 case 2097-08-07 and the three R-06 historical month starts hold only once the
approved override rows are in `lunar_authority_overrides.csv` (tasks T140, T141); their
month is then reported with `source = authority_override` (FR-011).
"""

from __future__ import annotations

import functools
from datetime import date, timedelta

import pytest

from hbof.calendar import (
    CalendarError,
    CalendarErrorCode,
    CalendarService,
    LunarConversion,
    LunarDateInput,
    LunarMonth,
)
from hbof.calendar.domain.models import LunarMonthSource
from tests.reference._fixtures import LunarMonthRow, lunar_months

pytestmark = pytest.mark.reference

type LunarKey = tuple[int, int, bool, int]


@functools.cache
def _dotnet() -> dict[tuple[int, int, bool], LunarMonthRow]:
    return {row.key: row for row in lunar_months("lunar_month_starts_dotnet.csv")}


def _dotnet_month_starting(start: date) -> LunarMonthRow:
    (row,) = [row for row in _dotnet().values() if row.start_date == start]
    return row


def _key(conversion: LunarConversion) -> LunarKey:
    lunar = conversion.lunar_date
    return (lunar.lunar_year, lunar.month, lunar.is_leap_month, lunar.day)


def _month_record(conversion: LunarConversion) -> LunarMonth:
    lunar = conversion.lunar_date
    (record,) = [
        month
        for month in conversion.lunar_year_info.months
        if (month.month, month.is_leap_month) == (lunar.month, lunar.is_leap_month)
    ]
    return record


# --- US4 #1, §8.4, §11.2: 2025 閏六月 -------------------------------------------------


def test_us4_1_2025_08_01_is_in_the_leap_sixth_month(
    calendar_service: CalendarService,
) -> None:
    conversion = calendar_service.gregorian_to_lunar(date(2025, 8, 1))
    # 閏六月初一 = 2025-07-25 (spec US4 #1; .NET table), so 08-01 is 閏六月初八.
    assert _key(conversion) == (2025, 6, True, 8)
    assert conversion.lunar_year_info.leap_month == 6


@pytest.mark.parametrize(
    ("day", "lunar_day"), [(date(2025, 8, 8), 15), (date(2025, 8, 9), 16)]
)
def test_material_8_4_leap_month_15th_and_16th(
    calendar_service: CalendarService, day: date, lunar_day: int
) -> None:
    """§8.4, §11.2: the raw lunar date and `is_leap_month`; the 紫微 birth-month split
    (十五 → 六月, 十六 → 七月) is not this feature's (FR-020)."""
    conversion = calendar_service.gregorian_to_lunar(day)
    assert _key(conversion) == (2025, 6, True, lunar_day)
    back = calendar_service.lunar_to_gregorian(LunarDateInput(2025, 6, True, lunar_day))
    assert back.gregorian_date == day


def test_2025_leap_sixth_month_spans_07_25_to_08_22(
    calendar_service: CalendarService,
) -> None:
    assert _key(calendar_service.gregorian_to_lunar(date(2025, 7, 25))) == (
        2025,
        6,
        True,
        1,
    )
    assert _key(calendar_service.gregorian_to_lunar(date(2025, 8, 22)))[:3] == (
        2025,
        6,
        True,
    )
    assert _key(calendar_service.gregorian_to_lunar(date(2025, 8, 23))) == (
        2025,
        7,
        False,
        1,
    )


# --- US4 #3: month ends of long (30) and short (29) months ---------------------------

_MONTH_END_YEARS = (1979, 2024, 2025, 2033)


def _month_end_cases() -> list[tuple[LunarMonthRow, LunarMonthRow]]:
    rows = sorted(_dotnet().values(), key=lambda row: row.start_date)
    return [
        (row, following)
        for row, following in zip(rows, rows[1:], strict=False)
        if row.lunar_year in _MONTH_END_YEARS
    ]


@pytest.mark.parametrize(
    ("row", "following"),
    _month_end_cases(),
    ids=lambda row: f"{row.lunar_year}-{'L' if row.is_leap else ''}{row.month}",
)
def test_us4_3_month_end_days(
    calendar_service: CalendarService, row: LunarMonthRow, following: LunarMonthRow
) -> None:
    assert row.days in (29, 30)
    last = row.start_date + timedelta(days=row.days - 1)
    conversion = calendar_service.gregorian_to_lunar(last)
    assert _key(conversion) == (row.lunar_year, row.month, row.is_leap, row.days)
    assert _month_record(conversion).days == row.days
    after = calendar_service.gregorian_to_lunar(last + timedelta(days=1))
    assert _key(after) == (following.lunar_year, following.month, following.is_leap, 1)


def test_us4_3_covers_both_month_lengths() -> None:
    assert {row.days for row, _ in _month_end_cases()} == {29, 30}


# --- US4 #4: new moons near midnight (HKO's flagged months; research R-06) -----------


@pytest.mark.parametrize("first_day", [date(2057, 9, 29), date(2089, 9, 4)], ids=str)
def test_us4_4_near_midnight_first_days(
    calendar_service: CalendarService, first_day: date
) -> None:
    row = _dotnet_month_starting(first_day)
    conversion = calendar_service.gregorian_to_lunar(first_day)
    assert _key(conversion) == (row.lunar_year, row.month, row.is_leap, 1)
    assert _key(calendar_service.gregorian_to_lunar(first_day - timedelta(days=1)))[
        3
    ] in (29, 30)
    assert _month_record(conversion).source is LunarMonthSource.ASTRONOMICAL


def test_us4_4_2097_08_07_is_the_first_day_by_override(
    calendar_service: CalendarService,
) -> None:
    """OD-04: the system's new moon is 2097-08-08 00:01:49 (UTC+8); the authority
    table (.NET, 寿星) says 08-07, aligned by an approved override row (T141)."""
    first_day = date(2097, 8, 7)
    row = _dotnet_month_starting(first_day)
    conversion = calendar_service.gregorian_to_lunar(first_day)
    assert _key(conversion) == (row.lunar_year, row.month, row.is_leap, 1)
    assert _month_record(conversion).source is LunarMonthSource.AUTHORITY_OVERRIDE


# --- R-06: almanac month starts before 1929 (OD-03) ----------------------------------


@pytest.mark.parametrize(
    "first_day", [date(1914, 11, 17), date(1916, 2, 3), date(1920, 11, 10)], ids=str
)
def test_r06_historical_month_starts_by_override(
    calendar_service: CalendarService, first_day: date
) -> None:
    row = _dotnet_month_starting(first_day)
    conversion = calendar_service.gregorian_to_lunar(first_day)
    assert _key(conversion) == (row.lunar_year, row.month, row.is_leap, 1)
    assert _month_record(conversion).source is LunarMonthSource.AUTHORITY_OVERRIDE
    back = calendar_service.lunar_to_gregorian(
        LunarDateInput(row.lunar_year, row.month, row.is_leap, 1)
    )
    assert back.gregorian_date == first_day


# --- 2033 閏十一月 (research R-06, "2033 problem") ----------------------------------


def test_2033_has_a_leap_eleventh_month(calendar_service: CalendarService) -> None:
    assert _key(calendar_service.gregorian_to_lunar(date(2033, 11, 22))) == (
        2033,
        11,
        False,
        1,
    )
    assert _key(calendar_service.gregorian_to_lunar(date(2033, 12, 22))) == (
        2033,
        11,
        True,
        1,
    )
    assert calendar_service.lunar_year_info(2033).leap_month == 11


# --- US4 #5: lunar dates that do not exist (FR-012) ----------------------------------


def _short_month_2025() -> LunarMonthRow:
    return next(
        row for row in _dotnet().values() if row.lunar_year == 2025 and row.days == 29
    )


def _nonexistent_cases() -> list[LunarDateInput]:
    short = _short_month_2025()
    return [
        LunarDateInput(2025, 5, True, 1),  # 2025 leaps the sixth month, not the fifth
        LunarDateInput(2024, 6, True, 1),  # 2024 has no leap month
        LunarDateInput(2025, short.month, short.is_leap, 30),  # 29-day month
        LunarDateInput(2025, 13, False, 1),
        LunarDateInput(2025, 0, False, 1),
        LunarDateInput(2025, 1, False, 31),
        LunarDateInput(2025, 1, False, 0),
    ]


@pytest.mark.parametrize("lunar", _nonexistent_cases())
def test_us4_5_nonexistent_lunar_date(
    calendar_service: CalendarService, lunar: LunarDateInput
) -> None:
    with pytest.raises(CalendarError) as caught:
        calendar_service.lunar_to_gregorian(lunar)
    assert caught.value.code is CalendarErrorCode.INVALID_LUNAR_DATE
