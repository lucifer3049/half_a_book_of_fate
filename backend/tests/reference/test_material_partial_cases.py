"""T120: partial results on the real service (US3 #1–#6; plan R12, R14).

Expected values:

- Cases collected in `sexagenary_cases.csv` (T049a, cross-checked with the material by
  T049b) are read from that fixture: §8.1 阿哲 (`lifa_s8_1_azhe`), §8.2 立春 day
  (`lifa_s8_2_1600` / `_1700`), US3 #3 (`us3_3_*`) and US3 #5 (`us3_5_*`).
- Other values are literals with their derivation (never the system under test):
  lunar dates from the .NET month table (`lunar_month_starts_dotnet.csv`: 1979 閏六月
  初一 = 1979-07-24, 1979 八月初一 = 1979-09-21, 1945 八月初一 = 1945-09-06, 2010
  十月初一 = 2010-11-06, 2024 正月初一 = 2024-02-10; 寿星 agrees, T051), checked
  against the fixture in the tests; year pillars `(year − 4) mod 60`; month pillars by
  五虎遁 from the 立春-year stem; 1979 立秋 1979-08-08 (`solar_terms.csv`); 2010 立冬
  2010-11-07T12:42:30Z (寿星, rounding-ambiguous: minute ∈ {T_low, T_high}).
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Final

import pytest

from hbof.calendar import (
    BirthMomentInput,
    BoundaryFlagCode,
    CalendarError,
    CalendarErrorCode,
    CalendarResult,
    CalendarService,
    DataQualityGrade,
    GanZhi,
    LimitationCode,
    LunarDate,
    LunarDateParts,
    SolarTermCode,
    UnknownTime,
)
from hbof.calendar.domain.models import CandidateCondition
from tests.reference._fixtures import (
    ganzhi_index,
    lunar_months,
    sexagenary_cases,
    solar_terms,
)
from tests.unit.calendar.partial_support import (
    NO_ADVANCE,
    flag,
    limitation,
    limitation_codes,
    minute_input,
    shichen_input,
    unknown_input,
)

CASES: Final = sexagenary_cases()
DATE_AMBIGUOUS: Final = LimitationCode.DATE_AMBIGUOUS_UNDER_DST
LEAP: Final = BoundaryFlagCode.LEAP_MONTH


def _gz(label: str) -> GanZhi:
    return GanZhi.from_index(ganzhi_index(label))


def _case_gz(case_id: str, column: str) -> GanZhi:
    return _gz(CASES[case_id][column])


def _lunar(value: LunarDate | None) -> tuple[int, int, bool, int] | None:
    if value is None:
        return None
    return (value.lunar_year, value.month, value.is_leap_month, value.day)


def _fixture_lunar(text: str) -> tuple[int, int, bool, int]:
    """`sexagenary_cases.csv` lunar date `YYYY-MM-DD` (never a leap month there)."""
    year, month, day = (int(part) for part in text.split("-"))
    return (year, month, False, day)


def _dotnet_start(year: int, month: int, leap: bool = False) -> date:
    rows = {row.key: row for row in lunar_months("lunar_month_starts_dotnet.csv")}
    return rows[(year, month, leap)].start_date


def _shichen_of(case_id: str) -> tuple[str, int]:
    """Date and shichen branch of a `us3_3_*` row (`…T07:00+08:00` → 辰)."""
    local = datetime.fromisoformat(CASES[case_id]["local_datetime"])
    return local.date().isoformat(), {7: 4, 8: 4}[local.hour]


def test_dotnet_month_starts_used_below() -> None:
    assert _dotnet_start(1979, 6, leap=True) == date(1979, 7, 24)
    assert _dotnet_start(1979, 8) == date(1979, 9, 21)
    assert _dotnet_start(1945, 8) == date(1945, 9, 6)
    assert _dotnet_start(2010, 10) == date(2010, 11, 6)
    assert _dotnet_start(2024, 1) == date(2024, 2, 10)
    assert _dotnet_start(2025, 6, leap=True) == date(2025, 7, 25)


# --- US3 #1 (§8.1 阿哲) --------------------


def test_us3_1_azhe(calendar_service: CalendarService) -> None:
    case = CASES["lifa_s8_1_azhe"]
    result = calendar_service.resolve_birth_moment(unknown_input("1996-06-18"))
    assert result.data_quality_grade is DataQualityGrade.C
    assert result.year_pillar == _gz(case["year_pillar_lichun"])
    assert result.month_pillar == _gz(case["month_pillar"])
    assert result.day_pillar == _gz(case["day_pillar"])
    assert _lunar(result.lunar_date_original) == _fixture_lunar(case["lunar_date"])
    assert result.hour_pillar is None
    assert result.shichen is None
    assert {"hour_pillar", "shichen"} <= set(result.undetermined_fields)
    assert LimitationCode.LATE_ZI_ADVANCE_POSSIBLE in limitation_codes(result)
    assert result.candidates == ()


# --- US3 #2 (§8.2 立春 day) --------------------


def test_us3_2_lichun_day_candidates(calendar_service: CalendarService) -> None:
    before_case, after_case = CASES["lifa_s8_2_1600"], CASES["lifa_s8_2_1700"]
    result = calendar_service.resolve_birth_moment(unknown_input("2024-02-04"))
    assert len(result.candidates) == 2
    before, after = result.candidates
    assert before.condition is CandidateCondition.BEFORE_TRANSITION
    assert after.condition is CandidateCondition.AFTER_TRANSITION
    assert (before.year_pillar, before.month_pillar) == (
        _gz(before_case["year_pillar_lichun"]),
        _gz(before_case["month_pillar"]),
    )
    assert (after.year_pillar, after.month_pillar) == (
        _gz(after_case["year_pillar_lichun"]),
        _gz(after_case["month_pillar"]),
    )
    for candidate in result.candidates:
        assert candidate.transition.term_code is SolarTermCode.LICHUN
        assert candidate.transition.instant_utc == datetime.fromisoformat(
            "2024-02-04T08:27:00+00:00"
        )  # 素材 §8.2 (台灣 16:27)
    assert result.year_pillar is None
    assert result.month_pillar is None
    assert LimitationCode.TRANSITION_WITHIN_WINDOW in limitation_codes(result)


# --- US3 #3 (grade B, 辰) --------------------


def test_us3_3_jie_inside_the_shichen(calendar_service: CalendarService) -> None:
    start, end = CASES["us3_3_jie_in_chen@start"], CASES["us3_3_jie_in_chen@end"]
    day, branch = _shichen_of("us3_3_jie_in_chen@start")
    result = calendar_service.resolve_birth_moment(shichen_input(day, branch))
    assert result.data_quality_grade is DataQualityGrade.B
    before, after = result.candidates
    assert (before.year_pillar, before.month_pillar) == (
        _gz(start["year_pillar_lichun"]),
        _gz(start["month_pillar"]),
    )
    assert (after.year_pillar, after.month_pillar) == (
        _gz(end["year_pillar_lichun"]),
        _gz(end["month_pillar"]),
    )
    assert before.transition.term_code is SolarTermCode.HANLU
    assert result.day_pillar == _gz(start["day_pillar"])
    assert result.hour_pillar == _gz(start["hour_pillar"])


def test_us3_3_no_jie_inside_the_shichen(calendar_service: CalendarService) -> None:
    case = CASES["us3_3_no_jie_chen@start"]
    day, branch = _shichen_of("us3_3_no_jie_chen@start")
    result = calendar_service.resolve_birth_moment(shichen_input(day, branch))
    assert result.data_quality_grade is DataQualityGrade.B
    assert result.candidates == ()
    assert result.year_pillar == _gz(case["year_pillar_lichun"])
    assert result.month_pillar == _gz(case["month_pillar"])
    assert result.day_pillar == _gz(case["day_pillar"])
    assert result.hour_pillar == _gz(case["hour_pillar"])
    assert CASES["us3_3_no_jie_chen@end"]["month_pillar"] == case["month_pillar"]


# --- US3 #4 ---------------------------------------------------------------------------


def test_us3_4_unspecified_zi_is_an_error(calendar_service: CalendarService) -> None:
    with pytest.raises(CalendarError) as caught:
        calendar_service.resolve_birth_moment(shichen_input("2024-06-18", 0))
    assert caught.value.code is CalendarErrorCode.ZI_HOUR_UNSPECIFIED


# --- US3 #5 (grade D on a jie day) ----------------------------------------------------


def test_us3_5_grade_d_jie_day(calendar_service: CalendarService) -> None:
    start, end = CASES["us3_5_jie_day@start"], CASES["us3_5_jie_day@end"]
    year, month, _, day = _fixture_lunar(start["lunar_date"])
    result = calendar_service.resolve_birth_moment(
        BirthMomentInput(
            calendar="lunar",
            lunar_date=LunarDateParts(year, month, False, day),
            time=UnknownTime(),
            timezone="Asia/Taipei",
        )
    )
    assert result.data_quality_grade is DataQualityGrade.D
    before, after = result.candidates
    assert before.month_pillar == _gz(start["month_pillar"])
    assert after.month_pillar == _gz(end["month_pillar"])
    assert before.year_pillar == after.year_pillar == _gz(start["year_pillar_lichun"])
    assert result.year_pillar == _gz(start["year_pillar_lichun"])
    assert before.transition.term_code is SolarTermCode.JINGZHE


# --- US3 #6 (flags on real data) ------------------------------------------------------


def test_us3_6_flags_on_real_data(calendar_service: CalendarService) -> None:
    near_lichun = calendar_service.resolve_birth_moment(
        minute_input("2024-02-04", 16, 30)
    )
    near = flag(near_lichun, BoundaryFlagCode.NEAR_JIE_TRANSITION)
    assert near is not None
    assert near.distance_minutes == 3
    assert near.affected_fields == (
        "jie_interval",
        "is_after_lichun",
        "year_pillar",
        "year_pillar_by_boundary.lichun",
        "month_pillar",
    )

    dst = calendar_service.resolve_birth_moment(minute_input("1979-08-15", 7, 30))
    dst_flag = flag(dst, BoundaryFlagCode.DST_IN_EFFECT)
    assert dst_flag is not None
    assert dst_flag.affected_fields == ("moment.local_standard",)

    # 除夕 2024-02-09 23:30: advance → 02-10 (甲辰年正月初一); no_advance → 癸卯年.
    eve = calendar_service.resolve_birth_moment(
        minute_input("2024-02-09", 23, 30, settings={"year_boundary": "lunar_new_year"})
    )
    late = flag(eve, BoundaryFlagCode.LATE_ZI_HOUR)
    assert late is not None
    assert late.affected_fields == (
        "year_pillar",
        "year_pillar_by_boundary.lunar_new_year",
        "day_pillar",
        "hour_pillar",
        "effective_date",
        "lunar_date_effective",
    )

    # US2 #6 reverse case: 2024-02-05 立春界甲辰, 農曆年界癸卯.
    differs = calendar_service.resolve_birth_moment(minute_input("2024-02-05", 12, 0))
    year_flag = flag(differs, BoundaryFlagCode.YEAR_BOUNDARY_DIFFERS)
    assert year_flag is not None
    assert year_flag.affected_fields == ("year_pillar",)

    # 2025 閏六月 (2025-07-25 … 08-22): 2025-08-01 is a leap-month date.
    leap = calendar_service.resolve_birth_moment(minute_input("2025-08-01", 12, 0))
    leap_flag = flag(leap, LEAP)
    assert leap_flag is not None
    assert leap_flag.affected_fields == ("lunar_date_original", "lunar_date_effective")


# --- DST-period dates and window representation on the real tables --------------------


def test_1979_08_15_grade_c_real_fields(calendar_service: CalendarService) -> None:
    advance = calendar_service.resolve_birth_moment(unknown_input("1979-08-15"))
    assert advance.year_pillar == _gz("己未")
    assert advance.month_pillar == _gz("壬申")
    assert _lunar(advance.lunar_date_effective) == (1979, 6, True, 23)
    leap = flag(advance, LEAP)
    assert leap is not None
    assert leap.affected_fields == ("lunar_date_effective",)

    no_advance = calendar_service.resolve_birth_moment(
        unknown_input("1979-08-15", settings=NO_ADVANCE)
    )
    assert no_advance.lunar_date_original is None
    assert no_advance.lunar_date_effective is None
    assert flag(no_advance, LEAP) is None
    assert no_advance.year_pillar_by_boundary.lunar_new_year == _gz("己未")


def test_1979_08_15_grade_b_clock_early_zi_lunar_dates(
    calendar_service: CalendarService,
) -> None:
    result = calendar_service.resolve_birth_moment(
        shichen_input("1979-08-15", 0, "early")
    )
    assert _lunar(result.lunar_date_original) == (1979, 6, True, 22)
    assert _lunar(result.lunar_date_effective) == (1979, 6, True, 23)
    leap = flag(result, LEAP)
    assert leap is not None
    assert leap.affected_fields == ("lunar_date_original", "lunar_date_effective")


def test_1979_09_30_grade_b_late_zi_original_lunar_date(
    calendar_service: CalendarService,
) -> None:
    result = calendar_service.resolve_birth_moment(
        shichen_input("1979-09-30", 0, "late")
    )
    assert _lunar(result.lunar_date_original) == (1979, 8, False, 10)


def test_1945_09_21_grade_c_lunar_date(calendar_service: CalendarService) -> None:
    result = calendar_service.resolve_birth_moment(unknown_input("1945-09-21"))
    assert _lunar(result.lunar_date_original) == (1945, 8, False, 16)
    assert _lunar(result.lunar_date_effective) == (1945, 8, False, 16)
    assert result.day_pillar == _gz("癸巳")


def test_st_johns_2010_11_06_grade_c(calendar_service: CalendarService) -> None:
    result = calendar_service.resolve_birth_moment(
        unknown_input("2010-11-06", zone="America/St_Johns")
    )
    assert _lunar(result.lunar_date_effective) == (2010, 10, False, 1)
    assert result.year_pillar == _gz("庚寅")
    assert result.month_pillar == _gz("丙戌")
    assert result.candidates == ()


def test_st_johns_2010_11_07_grade_c_holds_lidong(
    calendar_service: CalendarService,
) -> None:
    row = next(r for r in solar_terms() if (r.year, r.term_code) == (2010, "lidong"))
    assert row.rounding_ambiguous is True
    result = calendar_service.resolve_birth_moment(
        unknown_input("2010-11-07", zone="America/St_Johns")
    )
    assert LimitationCode.TRANSITION_WITHIN_WINDOW in limitation_codes(result)
    before, after = result.candidates
    assert (before.month_pillar, after.month_pillar) == (_gz("丙戌"), _gz("丁亥"))
    assert before.year_pillar == after.year_pillar == _gz("庚寅")
    for candidate in result.candidates:
        assert candidate.transition.term_code is SolarTermCode.LIDONG
        assert candidate.transition.instant_utc in {row.t_low, row.t_high}
    assert _lunar(result.lunar_date_effective) == (2010, 10, False, 2)


def test_sydney_dst_across_the_lunar_new_year(
    calendar_service: CalendarService,
) -> None:
    result: CalendarResult = calendar_service.resolve_birth_moment(
        unknown_input("2024-02-10", zone="Australia/Sydney", settings=NO_ADVANCE)
    )
    assert result.year_pillar_by_boundary.lunar_new_year is None
    assert result.evidence.lunar_month_source is None
    assert result.evidence.lunar_new_year_date is None
    ambiguous = limitation(result, DATE_AMBIGUOUS)
    assert ambiguous is not None
    assert ambiguous.affected_fields == (
        "judgment_date",
        "effective_date",
        "day_pillar",
        "lunar_date_original",
        "lunar_date_effective",
        "year_pillar_by_boundary.lunar_new_year",
    )
