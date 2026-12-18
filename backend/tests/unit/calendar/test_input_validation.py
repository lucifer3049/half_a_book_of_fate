"""T090: birth-moment input validation and the R-10 error priority (real service).

FR-001, FR-004, FR-012, FR-021, FR-031, FR-032; research R-10 (SPEC-010, plan R3-10,
R8, R13); python-interface §4 point 8.

Priority (one error at a time): CAL_TIMEZONE_MISSING → CAL_TIMEZONE_INVALID →
CAL_UNKNOWN_RULE_SETTING → (invalid `calendar`) CAL_INVALID_DATETIME →
CAL_INSUFFICIENT_INPUT → CAL_ZI_HOUR_UNSPECIFIED → syntax stage
(CAL_INVALID_LUNAR_DATE / CAL_INVALID_DATETIME) → CAL_YEAR_OUT_OF_RANGE (input year) →
CAL_INVALID_LUNAR_DATE (month table) → CAL_YEAR_OUT_OF_RANGE (converted date) →
CAL_LONGITUDE_INVALID → CAL_LONGITUDE_REQUIRED → CAL_NONEXISTENT_LOCAL_TIME /
CAL_AMBIGUOUS_LOCAL_TIME.

Lunar month-table facts (lunar 1899-11 has 29 days and starts 1899-12-03; lunar 2100-12
starts 2100-12-31) come from the independent `lunar_month_starts_shouxing.csv` and
`lunar_month_starts_dotnet.csv` fixtures, not from the code under test.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Mapping
from datetime import date, datetime, time

import pytest

from hbof.calendar import (
    BirthMomentInput,
    CalendarError,
    CalendarErrorCode,
    CalendarService,
    GregorianDateParts,
    LunarDateParts,
    MinuteTime,
    ShichenTime,
)
from hbof.calendar.domain.models import TimeInput

C = CalendarErrorCode


def local(
    year: int, month: int, day: int, hour: int = 0, minute: int = 0, second: int = 0
) -> datetime:
    """A naive local date-time (a clock reading, or a local standard time)."""
    return datetime.combine(date(year, month, day), time(hour, minute, second))


def _gregorian(
    year: int = 2024,
    month: int | None = 5,
    day: int | None = 1,
    *,
    hour: int = 12,
    minute: int = 0,
    time: TimeInput | None = None,
    timezone: str | None = "Asia/Taipei",
    **overrides: object,
) -> BirthMomentInput:
    fields: dict[str, object] = {
        "calendar": "gregorian",
        "gregorian_date": GregorianDateParts(year, month, day),
        "time": time if time is not None else MinuteTime(hour=hour, minute=minute),
        "timezone": timezone,
    }
    fields.update(overrides)
    return BirthMomentInput(**fields)


def _lunar(
    year: int,
    month: int | None,
    is_leap_month: bool | None,
    day: int | None,
    **overrides: object,
) -> BirthMomentInput:
    fields: dict[str, object] = {
        "calendar": "lunar",
        "lunar_date": LunarDateParts(year, month, is_leap_month, day),
        "time": MinuteTime(hour=12, minute=0),
        "timezone": "Asia/Taipei",
    }
    fields.update(overrides)
    return BirthMomentInput(**fields)


def _error(service: CalendarService, inp: BirthMomentInput) -> CalendarError:
    with pytest.raises(CalendarError) as caught:
        service.resolve_birth_moment(inp)
    return caught.value


def _code(service: CalendarService, inp: BirthMomentInput) -> CalendarErrorCode:
    return _error(service, inp).code


# --- Time zone (FR-001; R-10 point 3) -------------------------------------------------


@pytest.mark.parametrize("timezone", [None, "", "   ", "\t"])
def test_missing_timezone(
    calendar_service: CalendarService, timezone: str | None
) -> None:
    assert _code(calendar_service, _gregorian(timezone=timezone)) is C.TIMEZONE_MISSING


def test_invalid_timezone(calendar_service: CalendarService) -> None:
    error = _error(calendar_service, _gregorian(timezone="Mars/Olympus"))
    assert error.code is C.TIMEZONE_INVALID
    assert dict(error.details) == {}
    assert "Mars" not in str(error)


def test_missing_timezone_comes_first(calendar_service: CalendarService) -> None:
    inp = _gregorian(2023, 2, 30, timezone=None, calendar="julian", settings={"x": "y"})
    assert _code(calendar_service, inp) is C.TIMEZONE_MISSING


def test_invalid_timezone_beats_unknown_setting(
    calendar_service: CalendarService,
) -> None:
    inp = _gregorian(timezone="Mars/Olympus", settings={"unknown_key": "x"})
    assert _code(calendar_service, inp) is C.TIMEZONE_INVALID


def test_unknown_setting_beats_invalid_calendar(
    calendar_service: CalendarService,
) -> None:
    inp = _gregorian(calendar="julian", settings={"true_solar_time": "maybe"})
    assert _code(calendar_service, inp) is C.UNKNOWN_RULE_SETTING


# --- `calendar` and date objects (R-10 point 2) ---------------------------------------


@pytest.mark.parametrize("calendar", ["julian", "Gregorian", "", " gregorian"])
def test_invalid_calendar_value(
    calendar_service: CalendarService, calendar: str
) -> None:
    error = _error(calendar_service, _gregorian(calendar=calendar))
    assert error.code is C.INVALID_DATETIME
    assert dict(error.details) == {}


def test_invalid_calendar_beats_insufficient_input(
    calendar_service: CalendarService,
) -> None:
    inp = _gregorian(calendar="julian", gregorian_date=None)
    assert _code(calendar_service, inp) is C.INVALID_DATETIME


def test_missing_gregorian_date_object(calendar_service: CalendarService) -> None:
    inp = _gregorian(gregorian_date=None)
    assert _code(calendar_service, inp) is C.INSUFFICIENT_INPUT


def test_missing_lunar_date_object(calendar_service: CalendarService) -> None:
    inp = _lunar(2024, 1, False, 1, lunar_date=None)
    assert _code(calendar_service, inp) is C.INSUFFICIENT_INPUT


def test_gregorian_calendar_with_only_a_lunar_date(
    calendar_service: CalendarService,
) -> None:
    inp = _gregorian(gregorian_date=None, lunar_date=LunarDateParts(2024, 1, False, 1))
    assert _code(calendar_service, inp) is C.INSUFFICIENT_INPUT


@pytest.mark.parametrize("calendar", ["gregorian", "lunar"])
def test_both_date_objects(calendar_service: CalendarService, calendar: str) -> None:
    inp = _gregorian(calendar=calendar, lunar_date=LunarDateParts(2024, 1, False, 1))
    assert _code(calendar_service, inp) is C.INVALID_DATETIME


# --- Grades E / F (data-model §2.2) and the zi hour ----------------------------------


@pytest.mark.parametrize(("month", "day"), [(None, None), (5, None), (None, 1)])
def test_incomplete_gregorian_date(
    calendar_service: CalendarService, month: int | None, day: int | None
) -> None:
    assert _code(calendar_service, _gregorian(2024, month, day)) is C.INSUFFICIENT_INPUT


@pytest.mark.parametrize(
    ("month", "is_leap", "day"),
    [(None, False, 1), (1, None, 1), (1, False, None), (None, None, None)],
)
def test_incomplete_lunar_date(
    calendar_service: CalendarService,
    month: int | None,
    is_leap: bool | None,
    day: int | None,
) -> None:
    assert _code(calendar_service, _lunar(2024, month, is_leap, day)) is (
        C.INSUFFICIENT_INPUT
    )


def test_uncertain_date(calendar_service: CalendarService) -> None:
    inp = _gregorian(date_uncertain=True)
    assert _code(calendar_service, inp) is C.INSUFFICIENT_INPUT


def test_insufficient_input_beats_the_syntax_stage(
    calendar_service: CalendarService,
) -> None:
    inp = _gregorian(2023, 2, 30, hour=24, date_uncertain=True)
    assert _code(calendar_service, inp) is C.INSUFFICIENT_INPUT


def test_zi_hour_without_part(calendar_service: CalendarService) -> None:
    inp = _gregorian(time=ShichenTime(branch=0))
    assert _code(calendar_service, inp) is C.ZI_HOUR_UNSPECIFIED


def test_zi_hour_beats_the_syntax_stage(calendar_service: CalendarService) -> None:
    inp = _gregorian(2023, 2, 30, time=ShichenTime(branch=0), occurrence="third")
    assert _code(calendar_service, inp) is C.ZI_HOUR_UNSPECIFIED


# --- Syntax stage: Gregorian dates and times (R-10 point 1) --------------------------


@pytest.mark.parametrize(
    ("year", "month", "day"),
    [
        (2023, 2, 30),
        (1900, 2, 29),
        (2100, 2, 29),
        (2023, 4, 31),
        (2023, 13, 1),
        (2023, 0, 1),
        (2023, 1, 0),
        (2023, 1, -1),
        (1800, 2, 30),
        (0, 2, 30),
        (10000, 2, 30),
        (1900, 2, 30),
    ],
)
def test_impossible_gregorian_dates(
    calendar_service: CalendarService, year: int, month: int, day: int
) -> None:
    error = _error(calendar_service, _gregorian(year, month, day))
    assert error.code is C.INVALID_DATETIME
    assert dict(error.details) == {}


@pytest.mark.parametrize(
    ("hour", "minute"), [(24, 0), (12, 60), (-1, 0), (12, -1), (25, 99)]
)
def test_impossible_clock_times(
    calendar_service: CalendarService, hour: int, minute: int
) -> None:
    error = _error(calendar_service, _gregorian(hour=hour, minute=minute))
    assert error.code is C.INVALID_DATETIME


@pytest.mark.parametrize("branch", [-1, 12])
def test_impossible_shichen_branch(
    calendar_service: CalendarService, branch: int
) -> None:
    inp = _gregorian(time=ShichenTime(branch=branch, zi_part="early"))
    assert _code(calendar_service, inp) is C.INVALID_DATETIME


@pytest.mark.parametrize("zi_part", ["middle", "EARLY", ""])
def test_invalid_zi_part_even_when_not_applicable(
    calendar_service: CalendarService, zi_part: str
) -> None:
    inp = _gregorian(time=ShichenTime(branch=3, zi_part=zi_part))
    assert _code(calendar_service, inp) is C.INVALID_DATETIME


@pytest.mark.parametrize(
    ("year", "month", "day"), [(0, 5, 1), (10000, 5, 1), (0, 2, 29), (-5, 5, 1)]
)
def test_extreme_gregorian_years_with_valid_month_day(
    calendar_service: CalendarService, year: int, month: int, day: int
) -> None:
    # Checked before `datetime.date`, which cannot represent these years.
    assert _code(calendar_service, _gregorian(year, month, day)) is C.YEAR_OUT_OF_RANGE


def test_syntax_stage_beats_year_range(calendar_service: CalendarService) -> None:
    assert _code(calendar_service, _gregorian(1800, 2, 30)) is C.INVALID_DATETIME


# --- Supported range (FR-031): 1900-01-01 … 2100-12-31 -------------------------------


@pytest.mark.parametrize(
    ("year", "month", "day"), [(1899, 12, 31), (2101, 1, 1), (1500, 6, 15)]
)
def test_gregorian_dates_outside_the_range(
    calendar_service: CalendarService, year: int, month: int, day: int
) -> None:
    error = _error(calendar_service, _gregorian(year, month, day, timezone="UTC"))
    assert error.code is C.YEAR_OUT_OF_RANGE
    assert dict(error.details) == {}


def test_first_supported_minute_is_valid(calendar_service: CalendarService) -> None:
    result = calendar_service.resolve_birth_moment(
        _gregorian(1900, 1, 1, hour=0, minute=0)
    )
    assert result.moment.local_standard == local(1900, 1, 1, 0, 0)


def test_last_supported_minute_is_valid(calendar_service: CalendarService) -> None:
    result = calendar_service.resolve_birth_moment(
        _gregorian(2100, 12, 31, hour=23, minute=59, timezone="America/New_York")
    )
    assert result.moment.local_standard == local(2100, 12, 31, 23, 59)


@pytest.mark.parametrize("year", [1899, 2101, 0, -1, 10_000])
def test_solar_terms_outside_the_range(
    calendar_service: CalendarService, year: int
) -> None:
    with pytest.raises(CalendarError) as caught:
        calendar_service.solar_terms(year)
    assert caught.value.code is C.YEAR_OUT_OF_RANGE


@pytest.mark.parametrize("year", [1900, 2100])
def test_solar_terms_at_the_range_ends(
    calendar_service: CalendarService, year: int
) -> None:
    assert len(calendar_service.solar_terms(year)) == 24


# --- Lunar input staging (R-10 point 1: a → b → c → d) -------------------------------


def test_lunar_syntactically_valid_but_out_of_range_year(
    calendar_service: CalendarService,
) -> None:
    assert _code(calendar_service, _lunar(1500, 6, True, 15)) is C.YEAR_OUT_OF_RANGE


@pytest.mark.parametrize(
    ("year", "month", "is_leap", "day"),
    [
        (1500, 13, False, 15),
        (1500, 6, False, 31),
        (2024, 0, False, 1),
        (2024, 1, False, 0),
        (2024, 1, False, 31),
    ],
)
def test_lunar_syntax_errors_come_before_the_year_range(
    calendar_service: CalendarService, year: int, month: int, is_leap: bool, day: int
) -> None:
    error = _error(calendar_service, _lunar(year, month, is_leap, day))
    assert error.code is C.INVALID_LUNAR_DATE
    assert dict(error.details) == {}


@pytest.mark.parametrize("year", [1898, 2101])
def test_lunar_years_outside_1899_2100(
    calendar_service: CalendarService, year: int
) -> None:
    assert _code(calendar_service, _lunar(year, 6, False, 1)) is C.YEAR_OUT_OF_RANGE


def test_lunar_month_table_existence(calendar_service: CalendarService) -> None:
    # Lunar 1899-11 has 29 days (shouxing fixture); 2024 has no leap 1st month.
    assert _code(calendar_service, _lunar(1899, 11, False, 30)) is C.INVALID_LUNAR_DATE
    assert _code(calendar_service, _lunar(2024, 1, True, 1)) is C.INVALID_LUNAR_DATE


@pytest.mark.parametrize(
    ("year", "month", "day"),
    [
        (1899, 11, 29),  # 1899-12-03 + 28 days = 1899-12-31
        (1899, 1, 1),  # 1899-02-10
        (2100, 12, 2),  # 2100-12-31 + 1 day = 2101-01-01
    ],
)
def test_converted_lunar_date_outside_the_gregorian_range(
    calendar_service: CalendarService, year: int, month: int, day: int
) -> None:
    assert _code(calendar_service, _lunar(year, month, False, day)) is (
        C.YEAR_OUT_OF_RANGE
    )


# --- Bool guards (python-interface §4 point 8; SPEC-010) -----------------------------


@pytest.mark.parametrize(
    "build",
    [
        lambda: GregorianDateParts(True, 5, 1),
        lambda: GregorianDateParts(2024, True, 1),
        lambda: GregorianDateParts(2024, 5, False),
        lambda: LunarDateParts(True, 5, False, 1),
        lambda: LunarDateParts(2024, True, False, 1),
        lambda: LunarDateParts(2024, 5, False, True),
        lambda: MinuteTime(hour=True, minute=0),
        lambda: MinuteTime(hour=12, minute=False),
        lambda: ShichenTime(branch=True),
        lambda: _gregorian(longitude=True),
        lambda: _gregorian(longitude=False),
    ],
)
def test_bool_is_rejected_where_a_number_is_expected(
    build: Callable[[], object],
) -> None:
    with pytest.raises(TypeError):
        build()


@pytest.mark.parametrize("year", [True, False])
def test_bool_year_for_solar_terms(
    calendar_service: CalendarService, year: bool
) -> None:
    with pytest.raises(TypeError):
        calendar_service.solar_terms(year)


# --- occurrence (FR-004, FR-031; SPEC-R2-002) ----------------------------------------


@pytest.mark.parametrize("occurrence", ["third", "FIRST", "", "second "])
def test_invalid_occurrence_on_a_non_repeated_time(
    calendar_service: CalendarService, occurrence: str
) -> None:
    inp = _gregorian(1979, 8, 15, hour=7, minute=30, occurrence=occurrence)
    error = _error(calendar_service, inp)
    assert error.code is C.INVALID_DATETIME
    assert dict(error.details) == {}
    assert "third" not in str(error)


def test_valid_but_inapplicable_occurrence_is_ignored(
    calendar_service: CalendarService,
) -> None:
    inp = _gregorian(1979, 8, 15, hour=7, minute=30, occurrence="first")
    assert calendar_service.resolve_birth_moment(inp).moment.occurrence is None


def test_invalid_occurrence_beats_the_year_range(
    calendar_service: CalendarService,
) -> None:
    inp = _gregorian(1800, 5, 1, occurrence="third")
    assert _code(calendar_service, inp) is C.INVALID_DATETIME


# --- Longitude (FR-024; R-10 point 5) -------------------------------------------------


@pytest.mark.parametrize(
    "longitude", [200.0, -180.5, 180.0001, math.nan, math.inf, -math.inf]
)
def test_invalid_longitude(calendar_service: CalendarService, longitude: float) -> None:
    error = _error(calendar_service, _gregorian(longitude=longitude))
    assert error.code is C.LONGITUDE_INVALID
    assert dict(error.details) == {}


@pytest.mark.parametrize("longitude", [-180.0, 0.0, 121.6, 180, 180.0])
def test_valid_longitude_with_tst_off_is_kept(
    calendar_service: CalendarService, longitude: float
) -> None:
    result = calendar_service.resolve_birth_moment(_gregorian(longitude=longitude))
    assert result.true_solar_time.applied is False
    assert result.true_solar_time.longitude == longitude


def test_year_range_beats_longitude(calendar_service: CalendarService) -> None:
    inp = _gregorian(1899, 12, 31, longitude=200.0)
    assert _code(calendar_service, inp) is C.YEAR_OUT_OF_RANGE


# --- Multiple errors (SPEC-008, plan R8) ----------------------------------------------

TST_ON: Mapping[str, object] = {"true_solar_time": "on"}


def test_missing_longitude_beats_the_nonexistent_time(
    calendar_service: CalendarService,
) -> None:
    inp = _gregorian(1979, 7, 1, hour=0, minute=30, settings=TST_ON)
    assert _code(calendar_service, inp) is C.LONGITUDE_REQUIRED


def test_invalid_longitude_beats_the_nonexistent_time(
    calendar_service: CalendarService,
) -> None:
    inp = _gregorian(1979, 7, 1, hour=0, minute=30, settings=TST_ON, longitude=200.0)
    assert _code(calendar_service, inp) is C.LONGITUDE_INVALID


def test_nonexistent_and_ambiguous_times(calendar_service: CalendarService) -> None:
    gap = _error(calendar_service, _gregorian(1979, 7, 1, hour=0, minute=30))
    assert gap.code is C.NONEXISTENT_LOCAL_TIME
    assert dict(gap.details) == {
        "offset_before": "+08:00",
        "offset_after": "+09:00",
        "gap_minutes": 60,
    }
    repeated = _error(calendar_service, _gregorian(1979, 9, 30, hour=23, minute=30))
    assert repeated.code is C.AMBIGUOUS_LOCAL_TIME
    assert set(repeated.details) == {"candidates"}


# --- No input value in any error (FR-032) ---------------------------------------------


@pytest.mark.parametrize(
    "inp",
    [
        pytest.param(_gregorian(timezone="Mars/Olympus"), id="tz-invalid"),
        pytest.param(_gregorian(1979, 7, 1, hour=0, minute=30), id="nonexistent"),
        pytest.param(_gregorian(1979, 9, 30, hour=23, minute=30), id="ambiguous"),
        pytest.param(_gregorian(1987, 2, 30, hour=4, minute=32), id="invalid-date"),
        pytest.param(_gregorian(1987, 6, 5, longitude=223.4567), id="longitude"),
        pytest.param(_gregorian(1987, 6, 5, calendar="greg-1987"), id="calendar"),
    ],
)
def test_errors_never_carry_input_values(
    calendar_service: CalendarService, inp: BirthMomentInput
) -> None:
    error = _error(calendar_service, inp)
    rendered = f"{error!s} {error!r} {dict(error.details)!r} {error.args!r}"
    for value in (
        "Mars",
        "1979",
        "1987",
        "07-01",
        "09-30",
        "00:30",
        "23:30",
        "04:32",
        "223.4567",
        "greg",
    ):
        assert value not in rendered
