"""T119: lunar birth input takes the Gregorian path (FR-005; US4 #6; S-3).

data-model §2.1 (lunar date = the clock day's lunar date, before any late-zi advance;
OD-09), §2.2 (lunar + shichen = grade B), §3; research R-10 (staged lunar checks).

Runs on the real service. The Gregorian date of each lunar input is taken from the
independent .NET month table fixture (`lunar_month_starts_dotnet.csv`, T047): month
start + (day − 1) — never from the service under test.
"""

from __future__ import annotations

import dataclasses
from datetime import date, timedelta

import pytest

from hbof.calendar import (
    BirthMomentInput,
    CalendarError,
    CalendarErrorCode,
    CalendarResult,
    CalendarService,
    DataQualityGrade,
    GregorianDateParts,
    LunarDateParts,
    MinuteTime,
    ShichenTime,
    UnknownTime,
)
from hbof.calendar.domain.models import InputCalendar
from tests.reference._fixtures import lunar_months

type Time = MinuteTime | ShichenTime | UnknownTime


def _dotnet_date(year: int, month: int, leap: bool, day: int) -> date:
    rows = {row.key: row for row in lunar_months("lunar_month_starts_dotnet.csv")}
    return rows[(year, month, leap)].start_date + timedelta(days=day - 1)


def _lunar(year: int, month: int, leap: bool, day: int, time: Time) -> BirthMomentInput:
    return BirthMomentInput(
        calendar="lunar",
        lunar_date=LunarDateParts(year, month, leap, day),
        time=time,
        timezone="Asia/Taipei",
    )


def _gregorian(civil: date, time: Time) -> BirthMomentInput:
    return BirthMomentInput(
        calendar="gregorian",
        gregorian_date=GregorianDateParts(civil.year, civil.month, civil.day),
        time=time,
        timezone="Asia/Taipei",
    )


def _without_input_fields(result: CalendarResult) -> CalendarResult:
    return dataclasses.replace(
        result, input_calendar=InputCalendar.GREGORIAN, original_lunar_input=None
    )


@pytest.mark.parametrize(
    ("lunar", "time"),
    [
        ((2024, 1, False, 1), MinuteTime(hour=12, minute=0)),
        ((2025, 6, True, 15), MinuteTime(hour=8, minute=45)),
        ((1979, 6, True, 23), MinuteTime(hour=7, minute=30)),  # DST day
    ],
    ids=["new-year", "leap-month", "dst"],
)
def test_lunar_minute_input_equals_the_gregorian_result(
    calendar_service: CalendarService,
    lunar: tuple[int, int, bool, int],
    time: MinuteTime,
) -> None:
    civil = _dotnet_date(*lunar)
    from_lunar = calendar_service.resolve_birth_moment(_lunar(*lunar, time))
    from_gregorian = calendar_service.resolve_birth_moment(_gregorian(civil, time))
    assert from_lunar.input_calendar is InputCalendar.LUNAR
    original = from_lunar.original_lunar_input
    assert original is not None
    assert (
        original.year,
        original.month,
        original.is_leap_month,
        original.day,
    ) == lunar
    assert from_gregorian.original_lunar_input is None
    assert _without_input_fields(from_lunar) == from_gregorian


def test_lunar_with_shichen_is_grade_b(calendar_service: CalendarService) -> None:
    lunar = (2024, 1, False, 1)
    time = ShichenTime(branch=4)
    from_lunar = calendar_service.resolve_birth_moment(_lunar(*lunar, time))
    assert from_lunar.data_quality_grade is DataQualityGrade.B
    from_gregorian = calendar_service.resolve_birth_moment(
        _gregorian(_dotnet_date(*lunar), time)
    )
    assert _without_input_fields(from_lunar) == from_gregorian


def test_lunar_late_zi_is_the_clock_day(calendar_service: CalendarService) -> None:
    """正月初一 23:30 is the civil day 2024-02-10; late zi then advances to 02-11."""
    lunar = (2024, 1, False, 1)
    assert _dotnet_date(*lunar) == date(2024, 2, 10)
    result = calendar_service.resolve_birth_moment(
        _lunar(*lunar, MinuteTime(hour=23, minute=30))
    )
    assert result.judgment_date == date(2024, 2, 10)
    assert result.effective_date == date(2024, 2, 11)


@pytest.mark.parametrize(
    "lunar",
    [(2024, 6, True, 1), (2024, 1, False, 30), (2023, 2, True, 30)],
    ids=["no-such-leap-month", "day-30-of-29-day-month", "day-30-of-29-day-leap"],
)
def test_nonexistent_lunar_date(
    calendar_service: CalendarService, lunar: tuple[int, int, bool, int]
) -> None:
    """.NET table: 2024 has no leap month; 2024-1 and 2023 閏二 have 29 days."""
    rows = {row.key: row for row in lunar_months("lunar_month_starts_dotnet.csv")}
    assert (2024, 6, True) not in rows
    assert rows[(2024, 1, False)].days == 29
    assert rows[(2023, 2, True)].days == 29
    with pytest.raises(CalendarError) as caught:
        calendar_service.resolve_birth_moment(_lunar(*lunar, UnknownTime()))
    assert caught.value.code is CalendarErrorCode.INVALID_LUNAR_DATE


def test_lunar_date_converted_beyond_2100_is_out_of_range(
    calendar_service: CalendarService,
) -> None:
    """.NET table: 2100 十二月初一 = 2100-12-31, so 十二月初二 = 2101-01-01."""
    assert _dotnet_date(2100, 12, False, 1) == date(2100, 12, 31)
    last = calendar_service.resolve_birth_moment(
        _lunar(2100, 12, False, 1, UnknownTime())
    )
    assert last.effective_date == date(2100, 12, 31)
    with pytest.raises(CalendarError) as caught:
        calendar_service.resolve_birth_moment(_lunar(2100, 12, False, 2, UnknownTime()))
    assert caught.value.code is CalendarErrorCode.YEAR_OUT_OF_RANGE
