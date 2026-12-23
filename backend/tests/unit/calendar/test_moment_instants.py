"""T017: `CalendarService.moment_instants(inp)` (OD-01).

Feature 002 FR-039; research R-02, R-07; Feature 002 contracts/python-interface.md §7.3;
001 contracts/python-interface.md §3「OD-01 擴充」; 001 data-model §2.3.

Every real minute of an input, in absolute-time order: grade A exactly one; grades B,
C, D every whole-minute clock reading of the 001 `clock_window` `[start, end)` mapped
to each of its real instants (skipped readings left out, repeated readings twice),
`instant_utc` with its seconds, `clock_local` naive with second 0. Limits: B 240,
early / late zi 120 each, C and D 2,880. Errors: the same validation as
`resolve_birth_moment`.

Expected values are literals derived by hand from the IANA tz database source
(`northamerica`, `australasia`, `asia` files), never from `zoneinfo` or the system:

- `Asia/Taipei` 2024: CST +08:00 all year, no DST.
- `America/New_York` (Rule US 2007 max): DST starts Sun Mar 10 2024 at 02:00 EST
  (−05:00) = 07:00Z, clocks to 03:00 EDT (−04:00): readings 02:00–02:59 are skipped,
  the day has 23 h = 1,380 minutes, 05:00Z … 03:59Z next day. DST ends Sun Nov 3 2024
  at 02:00 EDT = 06:00Z, clocks back to 01:00 EST: readings 01:00–01:59 occur twice
  (05:00Z–05:59Z, then 06:00Z–06:59Z), the day has 25 h = 1,500 minutes, 04:00Z …
  04:59Z next day. 2024-12-31 is EST: late zi 23:00–23:59 = 2025-01-01T04:00Z–04:59Z.
- `Australia/Lord_Howe` (Rule LH 2008 max, Oct Sun>=1 2:00, save 0:30): Sun Oct 6
  2024 at 02:00 LHST (+10:30) = 2024-10-05T15:30Z, clocks to 02:30 (+11:00): readings
  02:00–02:29 are skipped, 1,410 minutes, 2024-10-05T13:30Z … 2024-10-06T12:59Z.
- `Pacific/Apia`: 2011-12-29 24:00 (−10:00, DST) jumps to 2011-12-31 00:00 (+14:00):
  the whole of 2011-12-30 is skipped (details −10:00 / +14:00 / 1,440 minutes, as in
  001 T115).
- `Asia/Kolkata`: `5:21:10 - MMT 1906 Jan 1` (Madras time), so 1900-01-15 07:30 is
  07:30:00 − 5:21:10 = 02:08:50Z; every reading of that day carries 50 seconds in UTC.
- Grade D: lunar 2024 正月初一 is 2024-02-10 (CWA `cwa_lunar_2022_2050.csv`, row
  `2024,1,false,2024-02-10`).
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable, Sequence
from datetime import UTC, date, datetime, timedelta
from typing import Final

import pytest

from hbof.calendar import (
    BirthMomentInput,
    CalendarError,
    CalendarService,
    GregorianDateParts,
    LunarDateParts,
    MinuteTime,
    MomentInstant,
    ShichenTime,
    UnknownTime,
)
from tests.unit.calendar.partial_support import (
    lunar_unknown_input,
    minute_input,
    shichen_input,
    synthetic_service,
    unknown_input,
)

MINUTE: Final = timedelta(minutes=1)
LIMIT_B: Final = 240
LIMIT_ZI: Final = 120
LIMIT_DAY: Final = 2880


@pytest.fixture(scope="module")
def service() -> CalendarService:
    return synthetic_service()


def at(text: str) -> datetime:
    """`YYYY-MM-DDTHH:MM[:SS]` as an aware UTC instant."""
    return datetime.fromisoformat(text).replace(tzinfo=UTC)


def local(text: str) -> datetime:
    """`YYYY-MM-DDTHH:MM` as a naive clock reading."""
    return datetime.fromisoformat(text)


def assert_well_formed(instants: Sequence[MomentInstant], limit: int) -> None:
    assert isinstance(instants, tuple)
    assert 1 <= len(instants) <= limit
    for item in instants:
        assert isinstance(item, MomentInstant)
        assert item.instant_utc.utcoffset() == timedelta(0)
        assert item.clock_local.tzinfo is None
        assert (item.clock_local.second, item.clock_local.microsecond) == (0, 0)
    times = [item.instant_utc for item in instants]
    assert times == sorted(set(times))  # strictly increasing: sorted, no duplicates


def assert_minutes_from(
    instants: Sequence[MomentInstant], first: datetime, count: int
) -> None:
    assert [item.instant_utc for item in instants] == [
        first + k * MINUTE for k in range(count)
    ]


# --- Grade A ----------------------------------------------------------------------


def test_grade_a_is_one_instant_equal_to_the_result(service: CalendarService) -> None:
    inp = minute_input("2024-02-10", 23, 30)
    instants = service.moment_instants(inp)
    assert_well_formed(instants, 1)
    assert instants == (
        MomentInstant(
            instant_utc=at("2024-02-10T15:30"), clock_local=local("2024-02-10T23:30")
        ),
    )
    moment = service.resolve_birth_moment(inp).moment
    assert moment.instant_utc is not None and moment.clock_local is not None
    assert instants[0].instant_utc == moment.instant_utc
    assert instants[0].clock_local == moment.clock_local.replace(tzinfo=None)


def test_grade_a_keeps_lmt_seconds(service: CalendarService) -> None:
    inp = minute_input("1900-01-15", 7, 30, zone="Asia/Kolkata")
    instants = service.moment_instants(inp)
    assert instants == (
        MomentInstant(
            instant_utc=at("1900-01-15T02:08:50"), clock_local=local("1900-01-15T07:30")
        ),
    )
    moment = service.resolve_birth_moment(inp).moment
    assert instants[0].instant_utc == moment.instant_utc
    assert moment.clock_local is not None
    assert instants[0].clock_local == moment.clock_local.replace(tzinfo=None)


@pytest.mark.parametrize(
    ("occurrence", "expected"),
    [("first", "2024-11-03T05:30"), ("second", "2024-11-03T06:30")],
)
def test_grade_a_repeated_reading_follows_the_occurrence(
    service: CalendarService, occurrence: str, expected: str
) -> None:
    inp = minute_input(
        "2024-11-03", 1, 30, zone="America/New_York", occurrence=occurrence
    )
    instants = service.moment_instants(inp)
    assert instants == (
        MomentInstant(instant_utc=at(expected), clock_local=local("2024-11-03T01:30")),
    )
    assert (
        instants[0].instant_utc == service.resolve_birth_moment(inp).moment.instant_utc
    )


def test_grade_a_ignores_true_solar_time(service: CalendarService) -> None:
    # The clock reading's instant, not the corrected time (the result's instant too).
    inp = minute_input(
        "2024-02-10", 23, 30, settings={"true_solar_time": "on"}, longitude=121.5
    )
    instants = service.moment_instants(inp)
    assert instants == (
        MomentInstant(
            instant_utc=at("2024-02-10T15:30"), clock_local=local("2024-02-10T23:30")
        ),
    )
    assert (
        instants[0].instant_utc == service.resolve_birth_moment(inp).moment.instant_utc
    )


# --- Grade B ----------------------------------------------------------------------


@pytest.mark.parametrize("branch", range(1, 12))
def test_grade_b_ordinary_shichen_has_120_minutes(
    service: CalendarService, branch: int
) -> None:
    # Taipei +08:00: reading [2b−1, 2b+1) h on 2024-02-10 starts at (2b−1) h − 8 h UTC.
    instants = service.moment_instants(shichen_input("2024-02-10", branch))
    assert_well_formed(instants, LIMIT_B)
    first = at("2024-02-09T16:00") + timedelta(hours=2 * branch - 1)
    assert_minutes_from(instants, first, 120)
    clock_start = local("2024-02-10T00:00") + timedelta(hours=2 * branch - 1)
    assert [item.clock_local for item in instants] == [
        clock_start + k * MINUTE for k in range(120)
    ]


def test_grade_b_early_zi_has_60_minutes(service: CalendarService) -> None:
    instants = service.moment_instants(shichen_input("2024-02-10", 0, "early"))
    assert_well_formed(instants, LIMIT_ZI)
    assert_minutes_from(instants, at("2024-02-09T16:00"), 60)
    assert instants[0].clock_local == local("2024-02-10T00:00")
    assert instants[-1].clock_local == local("2024-02-10T00:59")


def test_grade_b_late_zi_has_60_minutes(service: CalendarService) -> None:
    instants = service.moment_instants(shichen_input("2024-02-10", 0, "late"))
    assert_well_formed(instants, LIMIT_ZI)
    assert_minutes_from(instants, at("2024-02-10T15:00"), 60)
    assert instants[0].clock_local == local("2024-02-10T23:00")
    assert instants[-1].clock_local == local("2024-02-10T23:59")


def test_grade_b_keeps_lmt_seconds(service: CalendarService) -> None:
    # 辰 [07:00, 09:00) at +05:21:10: 01:38:50Z … 03:37:50Z, never truncated.
    instants = service.moment_instants(
        shichen_input("1900-01-15", 4, zone="Asia/Kolkata")
    )
    assert_well_formed(instants, LIMIT_B)
    assert_minutes_from(instants, at("1900-01-15T01:38:50"), 120)
    assert all(item.instant_utc.second == 50 for item in instants)
    assert instants[0].clock_local == local("1900-01-15T07:00")
    assert instants[-1].clock_local == local("1900-01-15T08:59")


def test_grade_b_across_the_fall_back_keeps_both_occurrences(
    service: CalendarService,
) -> None:
    # 丑 [01:00, 03:00) on 2024-11-03: 01:xx EDT, 01:xx EST, 02:xx EST = 180 instants.
    instants = service.moment_instants(
        shichen_input("2024-11-03", 1, zone="America/New_York")
    )
    assert_well_formed(instants, LIMIT_B)
    assert_minutes_from(instants, at("2024-11-03T05:00"), 180)
    readings = Counter(item.clock_local for item in instants)
    assert readings[local("2024-11-03T01:30")] == 2
    assert readings[local("2024-11-03T02:30")] == 1
    assert len(readings) == 120
    repeated = [
        item for item in instants if item.clock_local == local("2024-11-03T01:30")
    ]
    assert [item.instant_utc for item in repeated] == [
        at("2024-11-03T05:30"),
        at("2024-11-03T06:30"),
    ]


def test_grade_b_across_the_spring_gap_skips_the_missing_readings(
    service: CalendarService,
) -> None:
    # 丑 [01:00, 03:00) on 2024-03-10: only 01:00–01:59 EST (06:00Z–06:59Z) exist.
    instants = service.moment_instants(
        shichen_input("2024-03-10", 1, zone="America/New_York")
    )
    assert_well_formed(instants, LIMIT_B)
    assert_minutes_from(instants, at("2024-03-10T06:00"), 60)
    assert instants[-1].clock_local == local("2024-03-10T01:59")


def test_grade_b_across_the_lord_howe_half_hour_gap(service: CalendarService) -> None:
    # 丑 [01:00, 03:00): 01:00–01:59 at +10:30 (14:30Z–15:29Z), 02:30–02:59 at +11:00.
    instants = service.moment_instants(
        shichen_input("2024-10-06", 1, zone="Australia/Lord_Howe")
    )
    assert_well_formed(instants, LIMIT_B)
    assert_minutes_from(instants, at("2024-10-05T14:30"), 90)
    readings = [item.clock_local for item in instants]
    assert local("2024-10-06T02:00") not in readings
    assert local("2024-10-06T02:29") not in readings
    assert readings[60] == local("2024-10-06T02:30")


def test_late_zi_window_across_new_year(service: CalendarService) -> None:
    # 2024-12-31 23:00–23:59 EST = 2025-01-01T04:00Z–04:59Z.
    instants = service.moment_instants(
        shichen_input("2024-12-31", 0, "late", zone="America/New_York")
    )
    assert_well_formed(instants, LIMIT_ZI)
    assert_minutes_from(instants, at("2025-01-01T04:00"), 60)
    assert instants[0].clock_local == local("2024-12-31T23:00")
    assert instants[-1].clock_local == local("2024-12-31T23:59")


def test_grade_c_on_new_years_eve(service: CalendarService) -> None:
    instants = service.moment_instants(
        unknown_input("2024-12-31", zone="America/New_York")
    )
    assert_well_formed(instants, LIMIT_DAY)
    assert_minutes_from(instants, at("2024-12-31T05:00"), 1440)
    assert instants[-1].instant_utc == at("2025-01-01T04:59")
    assert instants[-1].clock_local == local("2024-12-31T23:59")


# --- Grades C and D ---------------------------------------------------------------


def test_grade_c_ordinary_day_has_1440_minutes(service: CalendarService) -> None:
    instants = service.moment_instants(unknown_input("2024-02-10"))
    assert_well_formed(instants, LIMIT_DAY)
    assert_minutes_from(instants, at("2024-02-09T16:00"), 1440)
    assert [item.clock_local for item in instants] == [
        local("2024-02-10T00:00") + k * MINUTE for k in range(1440)
    ]


def test_grade_d_ordinary_day_has_1440_minutes(
    calendar_service: CalendarService,
) -> None:
    # Real month table: lunar 2024 正月初一 = 2024-02-10 (CWA fixture).
    instants = calendar_service.moment_instants(lunar_unknown_input(2024, 1, 1))
    assert_well_formed(instants, LIMIT_DAY)
    assert_minutes_from(instants, at("2024-02-09T16:00"), 1440)
    assert instants[0].clock_local == local("2024-02-10T00:00")
    assert instants[-1].clock_local == local("2024-02-10T23:59")


def test_spring_forward_day_has_1380_minutes(service: CalendarService) -> None:
    instants = service.moment_instants(
        unknown_input("2024-03-10", zone="America/New_York")
    )
    assert_well_formed(instants, LIMIT_DAY)
    assert_minutes_from(instants, at("2024-03-10T05:00"), 1380)
    readings = {item.clock_local for item in instants}
    assert len(readings) == 1380
    for minute in range(60):  # 02:00–02:59 never exist and are not filled in
        assert local("2024-03-10T02:00") + minute * MINUTE not in readings
    assert local("2024-03-10T01:59") in readings
    assert local("2024-03-10T03:00") in readings
    by_reading = {item.clock_local: item.instant_utc for item in instants}
    assert by_reading[local("2024-03-10T01:59")] == at("2024-03-10T06:59")
    assert by_reading[local("2024-03-10T03:00")] == at("2024-03-10T07:00")


def test_fall_back_day_has_1500_minutes(service: CalendarService) -> None:
    instants = service.moment_instants(
        unknown_input("2024-11-03", zone="America/New_York")
    )
    assert_well_formed(instants, LIMIT_DAY)
    assert_minutes_from(instants, at("2024-11-03T04:00"), 1500)
    readings = Counter(item.clock_local for item in instants)
    assert len(readings) == 1440
    twice = sorted(reading for reading, count in readings.items() if count == 2)
    assert twice == [local("2024-11-03T01:00") + k * MINUTE for k in range(60)]
    assert set(readings.values()) == {1, 2}
    assert instants[-1].clock_local == local("2024-11-03T23:59")
    assert instants[-1].instant_utc == at("2024-11-04T04:59")


def test_lord_howe_half_hour_gap_day_has_1410_minutes(service: CalendarService) -> None:
    instants = service.moment_instants(
        unknown_input("2024-10-06", zone="Australia/Lord_Howe")
    )
    assert_well_formed(instants, LIMIT_DAY)
    assert_minutes_from(instants, at("2024-10-05T13:30"), 1410)
    readings = {item.clock_local for item in instants}
    for minute in range(30):  # 02:00–02:29 skipped
        assert local("2024-10-06T02:00") + minute * MINUTE not in readings
    by_reading = {item.clock_local: item.instant_utc for item in instants}
    assert by_reading[local("2024-10-06T01:59")] == at("2024-10-05T15:29")
    assert by_reading[local("2024-10-06T02:30")] == at("2024-10-05T15:30")
    assert by_reading[local("2024-10-06T23:59")] == at("2024-10-06T12:59")


def test_grade_c_keeps_lmt_seconds(service: CalendarService) -> None:
    instants = service.moment_instants(unknown_input("1900-01-15", zone="Asia/Kolkata"))
    assert_well_formed(instants, LIMIT_DAY)
    assert_minutes_from(instants, at("1900-01-14T18:38:50"), 1440)


def test_instants_lie_in_the_result_window(service: CalendarService) -> None:
    # Consistency with the 001 window of the same input (no new expected values).
    for inp in (
        unknown_input("2024-11-03", zone="America/New_York"),
        shichen_input("1900-01-15", 4, zone="Asia/Kolkata"),
        unknown_input("2024-10-06", zone="Australia/Lord_Howe"),
    ):
        moment = service.resolve_birth_moment(inp).moment
        assert moment.window_start_utc is not None and moment.window_end_utc is not None
        instants = service.moment_instants(inp)
        assert instants[0].instant_utc == moment.window_start_utc
        assert all(
            moment.window_start_utc <= item.instant_utc < moment.window_end_utc
            for item in instants
        )


# --- Empty windows and invalid input: the same errors as resolve_birth_moment -----


def _error(call: Callable[[], object]) -> CalendarError:
    with pytest.raises(CalendarError) as caught:
        call()
    return caught.value


@pytest.mark.parametrize(
    "inp",
    [
        unknown_input("2011-12-30", zone="Pacific/Apia"),
        shichen_input("2011-12-30", 6, zone="Pacific/Apia"),
        shichen_input("2011-12-30", 0, "late", zone="Pacific/Apia"),
    ],
    ids=["grade-c", "grade-b", "late-zi"],
)
def test_fully_skipped_window_is_nonexistent(
    service: CalendarService, inp: BirthMomentInput
) -> None:
    error = _error(lambda: service.moment_instants(inp))
    assert error.code.value == "CAL_NONEXISTENT_LOCAL_TIME"
    expected = _error(lambda: service.resolve_birth_moment(inp))
    assert (error.code, dict(error.details)) == (expected.code, dict(expected.details))


def test_fully_skipped_day_details(service: CalendarService) -> None:
    error = _error(
        lambda: service.moment_instants(
            unknown_input("2011-12-30", zone="Pacific/Apia")
        )
    )
    assert dict(error.details) == {
        "offset_before": "-10:00",
        "offset_after": "+14:00",
        "gap_minutes": 1440,
    }


def _gregorian(
    time: MinuteTime | ShichenTime | UnknownTime, **fields: object
) -> BirthMomentInput:
    values: dict[str, object] = {
        "calendar": "gregorian",
        "gregorian_date": GregorianDateParts(2024, 2, 10),
        "time": time,
        "timezone": "Asia/Taipei",
    }
    values.update(fields)
    return BirthMomentInput(**values)  # type: ignore[arg-type]


INVALID: Final = (
    (
        "timezone-missing",
        _gregorian(UnknownTime(), timezone=None),
        "CAL_TIMEZONE_MISSING",
    ),
    (
        "timezone-blank",
        _gregorian(MinuteTime(hour=1, minute=0), timezone=" "),
        "CAL_TIMEZONE_MISSING",
    ),
    (
        "timezone-invalid",
        _gregorian(UnknownTime(), timezone="Mars/Base"),
        "CAL_TIMEZONE_INVALID",
    ),
    (
        "date-invalid",
        _gregorian(UnknownTime(), gregorian_date=GregorianDateParts(2024, 2, 30)),
        "CAL_INVALID_DATETIME",
    ),
    ("hour-invalid", _gregorian(MinuteTime(hour=24, minute=0)), "CAL_INVALID_DATETIME"),
    ("branch-invalid", _gregorian(ShichenTime(branch=12)), "CAL_INVALID_DATETIME"),
    (
        "zi-part-invalid",
        _gregorian(ShichenTime(branch=0, zi_part="noon")),
        "CAL_INVALID_DATETIME",
    ),
    (
        "occurrence-invalid",
        _gregorian(UnknownTime(), occurrence="third"),
        "CAL_INVALID_DATETIME",
    ),
    (
        "calendar-invalid",
        _gregorian(UnknownTime(), calendar="julian"),
        "CAL_INVALID_DATETIME",
    ),
    (
        "year-out-of-range",
        _gregorian(
            ShichenTime(branch=3), gregorian_date=GregorianDateParts(1899, 12, 31)
        ),
        "CAL_YEAR_OUT_OF_RANGE",
    ),
    (
        "year-after-range",
        _gregorian(
            MinuteTime(hour=0, minute=0), gregorian_date=GregorianDateParts(2101, 1, 1)
        ),
        "CAL_YEAR_OUT_OF_RANGE",
    ),
    ("zi-unspecified", _gregorian(ShichenTime(branch=0)), "CAL_ZI_HOUR_UNSPECIFIED"),
    (
        "date-uncertain",
        _gregorian(UnknownTime(), date_uncertain=True),
        "CAL_INSUFFICIENT_INPUT",
    ),
    (
        "month-missing",
        _gregorian(UnknownTime(), gregorian_date=GregorianDateParts(2024, None, None)),
        "CAL_INSUFFICIENT_INPUT",
    ),
    (
        "unknown-setting",
        _gregorian(UnknownTime(), settings={"school": "x"}),
        "CAL_UNKNOWN_RULE_SETTING",
    ),
    (
        "longitude-invalid",
        _gregorian(UnknownTime(), longitude=200.0),
        "CAL_LONGITUDE_INVALID",
    ),
    (
        "longitude-required",
        _gregorian(MinuteTime(hour=1, minute=0), settings={"true_solar_time": "on"}),
        "CAL_LONGITUDE_REQUIRED",
    ),
    (
        "lunar-invalid",
        BirthMomentInput(
            calendar="lunar",
            lunar_date=LunarDateParts(2024, 13, False, 1),
            time=UnknownTime(),
            timezone="Asia/Taipei",
        ),
        "CAL_INVALID_LUNAR_DATE",
    ),
    (
        "ambiguous",
        _gregorian(
            MinuteTime(hour=1, minute=30),
            gregorian_date=GregorianDateParts(2024, 11, 3),
            timezone="America/New_York",
        ),
        "CAL_AMBIGUOUS_LOCAL_TIME",
    ),
    (
        "nonexistent",
        _gregorian(
            MinuteTime(hour=2, minute=30),
            gregorian_date=GregorianDateParts(2024, 3, 10),
            timezone="America/New_York",
        ),
        "CAL_NONEXISTENT_LOCAL_TIME",
    ),
)


@pytest.mark.parametrize(
    ("inp", "code"),
    [(inp, code) for _, inp, code in INVALID],
    ids=[n for n, _, _ in INVALID],
)
def test_invalid_input_raises_the_same_error_as_resolve_birth_moment(
    service: CalendarService, inp: BirthMomentInput, code: str
) -> None:
    error = _error(lambda: service.moment_instants(inp))
    assert error.code.value == code
    expected = _error(lambda: service.resolve_birth_moment(inp))
    assert expected.code.value == code
    assert dict(error.details) == dict(expected.details)


def test_valid_date_object_is_still_required(service: CalendarService) -> None:
    # Grade C needs a complete date: a bare year is not enough (INSUFFICIENT_INPUT).
    inp = BirthMomentInput(
        calendar="gregorian",
        gregorian_date=GregorianDateParts(2024, 2, None),
        time=UnknownTime(),
        timezone="Asia/Taipei",
    )
    assert (
        _error(lambda: service.moment_instants(inp)).code.value
        == "CAL_INSUFFICIENT_INPUT"
    )


def test_no_input_date_is_echoed_in_errors(service: CalendarService) -> None:
    error = _error(
        lambda: service.moment_instants(
            unknown_input("2011-12-30", zone="Pacific/Apia")
        )
    )
    assert "2011" not in str(error)
    assert "Apia" not in str(error)


def test_result_is_deterministic(service: CalendarService) -> None:
    inp = unknown_input("2024-11-03", zone="America/New_York")
    assert service.moment_instants(inp) == service.moment_instants(inp)


def test_civil_date_of_each_reading_is_the_input_date(service: CalendarService) -> None:
    instants = service.moment_instants(
        unknown_input("2024-11-03", zone="America/New_York")
    )
    assert {item.clock_local.date() for item in instants} == {date(2024, 11, 3)}
