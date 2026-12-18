"""T104: shichen intervals, late / early zi and the effective date (US2).

FR-018, FR-019, SC-005 (shichen part); data-model §1.2, §2.8; research R-08;
li-fa-he-xin.md §2.6, §11.3; spec Clarifications 2026-12-13.

- 13 intervals `[start, end)` over the judgment time (late zi `[23:00, 24:00)`, early zi
  `[00:00, 01:00)`, 丑 `[01:00, 03:00)` … 亥 `[21:00, 23:00)`); every minute of a day is
  checked against the literal table, and each boundary one minute either side.
- The six §11.3 times 22:59, 23:00, 23:59, 00:00, 00:59, 01:00.
- A judgment time with seconds (10:59:40 → 巳, R-08).
- Early / late zi markers, and the late-zi matrix of data-model §2.8: which day the day
  pillar uses (`effective_date`) and which day the hour stem uses.

Expected values are literal tables, never produced by the code under test.
"""

from __future__ import annotations

from datetime import UTC, date, datetime, time, timedelta
from typing import Final

import pytest

from hbof.calendar import (
    CalendarRuleSettings,
    LateZiDay,
    LateZiHourStemBasis,
    LunarTableBasis,
    ShichenCode,
    TrueSolarTime,
    YearBoundary,
)
from hbof.calendar.domain.models import JudgmentBasis, ZiPart
from hbof.calendar.domain.shichen import judge_shichen, shichen_of

DAY: Final = date(2024, 6, 18)
NEXT_DAY: Final = date(2024, 6, 19)
MINUTE: Final = timedelta(minutes=1)

#: data-model §1.2: the shichen of each clock hour (literal).
HOUR_TO_SHICHEN: Final = {
    0: ShichenCode.EARLY_ZI,
    1: ShichenCode.CHOU,
    2: ShichenCode.CHOU,
    3: ShichenCode.YIN,
    4: ShichenCode.YIN,
    5: ShichenCode.MAO,
    6: ShichenCode.MAO,
    7: ShichenCode.CHEN,
    8: ShichenCode.CHEN,
    9: ShichenCode.SI,
    10: ShichenCode.SI,
    11: ShichenCode.WU,
    12: ShichenCode.WU,
    13: ShichenCode.WEI,
    14: ShichenCode.WEI,
    15: ShichenCode.SHEN,
    16: ShichenCode.SHEN,
    17: ShichenCode.YOU,
    18: ShichenCode.YOU,
    19: ShichenCode.XU,
    20: ShichenCode.XU,
    21: ShichenCode.HAI,
    22: ShichenCode.HAI,
    23: ShichenCode.LATE_ZI,
}
#: data-model §1.2: branch of each code (子 = 0).
BRANCH: Final = {
    ShichenCode.LATE_ZI: 0,
    ShichenCode.EARLY_ZI: 0,
    ShichenCode.CHOU: 1,
    ShichenCode.YIN: 2,
    ShichenCode.MAO: 3,
    ShichenCode.CHEN: 4,
    ShichenCode.SI: 5,
    ShichenCode.WU: 6,
    ShichenCode.WEI: 7,
    ShichenCode.SHEN: 8,
    ShichenCode.YOU: 9,
    ShichenCode.XU: 10,
    ShichenCode.HAI: 11,
}
#: The 13 boundaries (data-model §1.2) and the shichen before / from each one.
BOUNDARIES: Final = [
    (0, ShichenCode.LATE_ZI, ShichenCode.EARLY_ZI),
    (1, ShichenCode.EARLY_ZI, ShichenCode.CHOU),
    (3, ShichenCode.CHOU, ShichenCode.YIN),
    (5, ShichenCode.YIN, ShichenCode.MAO),
    (7, ShichenCode.MAO, ShichenCode.CHEN),
    (9, ShichenCode.CHEN, ShichenCode.SI),
    (11, ShichenCode.SI, ShichenCode.WU),
    (13, ShichenCode.WU, ShichenCode.WEI),
    (15, ShichenCode.WEI, ShichenCode.SHEN),
    (17, ShichenCode.SHEN, ShichenCode.YOU),
    (19, ShichenCode.YOU, ShichenCode.XU),
    (21, ShichenCode.XU, ShichenCode.HAI),
    (23, ShichenCode.HAI, ShichenCode.LATE_ZI),
]


def settings(
    late_zi_day: LateZiDay = LateZiDay.ADVANCE,
    basis: LateZiHourStemBasis = LateZiHourStemBasis.FOLLOW_DAY_PILLAR,
) -> CalendarRuleSettings:
    return CalendarRuleSettings(
        year_boundary=YearBoundary.LICHUN,
        late_zi_day=late_zi_day,
        late_zi_hour_stem_basis=basis,
        true_solar_time=TrueSolarTime.OFF,
        lunar_table_basis=LunarTableBasis.UTC_PLUS_8,
    )


DEFAULT: Final = settings()


def at(day: date, hour: int, minute: int, second: int = 0) -> datetime:
    return datetime.combine(day, time(hour, minute, second))


# --- Intervals ------------------------------------------------------------------------


def test_every_minute_of_a_day_falls_in_its_literal_interval() -> None:
    moment = at(DAY, 0, 0)
    for _ in range(24 * 60):
        assert shichen_of(moment) is HOUR_TO_SHICHEN[moment.hour], moment
        moment += MINUTE


def test_each_code_covers_its_literal_interval() -> None:
    for code in ShichenCode:
        hours = [hour for hour, owner in HOUR_TO_SHICHEN.items() if owner is code]
        assert hours == list(range(code.start_hour, code.end_hour))
        assert code.branch == BRANCH[code]


@pytest.mark.parametrize(("hour", "before", "after"), BOUNDARIES)
def test_each_boundary_one_minute_either_side(
    hour: int, before: ShichenCode, after: ShichenCode
) -> None:
    boundary = at(NEXT_DAY, hour, 0)
    assert shichen_of(boundary - MINUTE) is before
    assert shichen_of(boundary) is after  # [start, end): the boundary minute is new
    assert shichen_of(boundary + MINUTE) is after


@pytest.mark.parametrize(
    ("moment", "code"),
    [
        (at(DAY, 10, 59, 40), ShichenCode.SI),  # R-08: seconds do not round up
        (at(DAY, 10, 59, 59), ShichenCode.SI),
        (at(DAY, 11, 0, 0), ShichenCode.WU),
        (at(DAY, 22, 59, 59), ShichenCode.HAI),
        (at(DAY, 23, 59, 59), ShichenCode.LATE_ZI),
        (at(DAY, 0, 59, 59), ShichenCode.EARLY_ZI),
        (datetime.combine(DAY, time(10, 59, 59, 999_999)), ShichenCode.SI),
    ],
)
def test_judgment_time_with_seconds(moment: datetime, code: ShichenCode) -> None:
    assert shichen_of(moment) is code


def test_aware_judgment_time_is_rejected() -> None:
    with pytest.raises(ValueError, match="naive"):
        shichen_of(datetime(2024, 6, 18, 12, 0, tzinfo=UTC))
    with pytest.raises(ValueError, match="naive"):
        judge_shichen(
            datetime(2024, 6, 18, 12, 0, tzinfo=UTC),
            basis=JudgmentBasis.LOCAL_STANDARD,
            settings=DEFAULT,
        )


# --- li-fa-he-xin.md §11.3 (default settings) -----------------------------------------


@pytest.mark.parametrize(
    ("moment", "code", "zi_part", "advanced", "effective"),
    [
        (at(DAY, 22, 59), ShichenCode.HAI, None, False, DAY),
        (at(DAY, 23, 0), ShichenCode.LATE_ZI, ZiPart.LATE, True, NEXT_DAY),
        (at(DAY, 23, 59), ShichenCode.LATE_ZI, ZiPart.LATE, True, NEXT_DAY),
        (at(NEXT_DAY, 0, 0), ShichenCode.EARLY_ZI, ZiPart.EARLY, False, NEXT_DAY),
        (at(NEXT_DAY, 0, 59), ShichenCode.EARLY_ZI, ZiPart.EARLY, False, NEXT_DAY),
        (at(NEXT_DAY, 1, 0), ShichenCode.CHOU, None, False, NEXT_DAY),
    ],
)
def test_section_11_3_six_times(
    moment: datetime,
    code: ShichenCode,
    zi_part: ZiPart | None,
    advanced: bool,
    effective: date,
) -> None:
    result = judge_shichen(moment, basis=JudgmentBasis.LOCAL_STANDARD, settings=DEFAULT)
    assert result.code is code
    assert result.branch == BRANCH[code]
    assert result.zi_part is zi_part
    assert result.judgment_basis is JudgmentBasis.LOCAL_STANDARD
    assert result.judgment_local == moment
    assert result.judgment_date == moment.date()
    assert result.late_zi_advanced is advanced
    assert result.effective_date == effective
    # Default `follow_day_pillar`: the hour stem follows the day-pillar day.
    assert result.hour_stem_basis_day == effective


@pytest.mark.parametrize("hour", range(24))
def test_zi_part_marks_only_the_two_zi_hours(hour: int) -> None:
    result = judge_shichen(
        at(DAY, hour, 30), basis=JudgmentBasis.LOCAL_STANDARD, settings=DEFAULT
    )
    expected = {0: ZiPart.EARLY, 23: ZiPart.LATE}.get(hour)
    assert result.zi_part is expected


# --- Late-zi matrix (data-model §2.8, FR-019) -----------------------------------------

#: (late_zi_day, basis) -> (advanced, effective date, hour-stem day) for 23:30 on DAY.
LATE_ZI_MATRIX: Final = [
    (
        LateZiDay.ADVANCE,
        LateZiHourStemBasis.FOLLOW_DAY_PILLAR,
        True,
        NEXT_DAY,
        NEXT_DAY,
    ),
    (LateZiDay.ADVANCE, LateZiHourStemBasis.NEXT_DAY, True, NEXT_DAY, NEXT_DAY),
    (LateZiDay.ADVANCE, LateZiHourStemBasis.ORIGINAL_DAY, True, NEXT_DAY, DAY),
    (LateZiDay.NO_ADVANCE, LateZiHourStemBasis.FOLLOW_DAY_PILLAR, False, DAY, DAY),
    (LateZiDay.NO_ADVANCE, LateZiHourStemBasis.NEXT_DAY, False, DAY, NEXT_DAY),
    (LateZiDay.NO_ADVANCE, LateZiHourStemBasis.ORIGINAL_DAY, False, DAY, DAY),
]


@pytest.mark.parametrize(
    ("late_zi_day", "basis", "advanced", "effective", "stem_day"), LATE_ZI_MATRIX
)
def test_late_zi_matrix(
    late_zi_day: LateZiDay,
    basis: LateZiHourStemBasis,
    advanced: bool,
    effective: date,
    stem_day: date,
) -> None:
    result = judge_shichen(
        at(DAY, 23, 30),
        basis=JudgmentBasis.LOCAL_STANDARD,
        settings=settings(late_zi_day, basis),
    )
    assert result.code is ShichenCode.LATE_ZI
    assert result.zi_part is ZiPart.LATE
    assert result.judgment_date == DAY
    assert result.late_zi_advanced is advanced
    assert result.effective_date == effective
    assert result.hour_stem_basis_day == stem_day


@pytest.mark.parametrize(("late_zi_day", "basis"), [row[:2] for row in LATE_ZI_MATRIX])
@pytest.mark.parametrize("hour", [0, 1, 12, 22])
def test_other_shichen_ignore_the_late_zi_settings(
    late_zi_day: LateZiDay, basis: LateZiHourStemBasis, hour: int
) -> None:
    # data-model §2.8: outside late zi the hour-stem day is the effective date, which
    # is the judgment date (an early-zi birth never moves to another day).
    result = judge_shichen(
        at(NEXT_DAY, hour, 30),
        basis=JudgmentBasis.LOCAL_STANDARD,
        settings=settings(late_zi_day, basis),
    )
    assert result.late_zi_advanced is False
    assert result.judgment_date == NEXT_DAY
    assert result.effective_date == NEXT_DAY
    assert result.hour_stem_basis_day == NEXT_DAY


def test_late_zi_on_the_last_supported_day_moves_into_the_buffer_year() -> None:
    # spec Assumptions: an effective date of 2101-01-01 after advancing is legal.
    result = judge_shichen(
        at(date(2100, 12, 31), 23, 30),
        basis=JudgmentBasis.LOCAL_STANDARD,
        settings=DEFAULT,
    )
    assert result.effective_date == date(2101, 1, 1)
    assert result.hour_stem_basis_day == date(2101, 1, 1)


def test_judgment_basis_is_recorded() -> None:
    result = judge_shichen(
        at(DAY, 10, 59, 40), basis=JudgmentBasis.TRUE_SOLAR_TIME, settings=DEFAULT
    )
    assert result.code is ShichenCode.SI
    assert result.judgment_basis is JudgmentBasis.TRUE_SOLAR_TIME
    assert result.judgment_local == at(DAY, 10, 59, 40)
