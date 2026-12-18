"""T115: data-quality grades, windows and the standard-time date rule (US3).

FR-004, FR-021, FR-022; data-model §2.1–§2.3, §2.14; plan R2, R7, R9, R12, R14;
research R-10, R-11; spec Assumptions「窗口的對外表示」.

The service runs on the synthetic events provider (`fakes.py`) and the packaged
tzdata. Every expected value is a literal:

- Windows (UTC) are the tzdb transitions verified in research R-11 with `zoneinfo`
  (tzdata 2025c, re-confirmed with the locked 2026f in T010): `Asia/Taipei` 1979 DST
  from UTC 1979-06-30 16:00 to 1979-09-30 15:00 (total +09:00, `dst() = 1h`, standard
  +08:00); `Asia/Taipei` +09:00 → +08:00 at UTC 1945-09-20 16:00 (both `dst() = 0`);
  `America/St_Johns` DST end at UTC 2010-11-07 02:31 (−02:30 → −03:30);
  `Pacific/Apia` 2011-12-30 skipped (−10:00 → +14:00); `Australia/Sydney` AEDT +11:00
  (`dst = +1h`, standard +10:00) in February; `Europe/Dublin` winter `dst = −1h`.
- Day pillars: `(date − 1949-10-01).days mod 60` (FR-017): 1979-07-01 → 5 己巳;
  1979-08-14 → 49 癸丑; 1979-08-15 → 50 甲寅; 1979-09-29 → 35 己亥; 1979-09-30 → 36
  庚子; 1945-09-21 → 29 癸巳; 2010-11-05 → 55 己未; 2010-11-06 → 56 庚申; 2010-11-07
  → 57 辛酉; 1996-06-18 → 22 丙戌.
- Hour pillars by 五鼠遁 (data-model §2.7): 甲 day → 子 hour 甲子 (0), 亥 hour
  乙亥 (11); 癸 day → 子 hour 壬子 (48). Cross-checked (not the system under test)
  with 寿星 `lunar_python` 1.5.0 `EightChar` as recorded in tasks T115.
- Lunar fields that need the real month table (閏六月, 1979 leap) are asserted by T120;
  here only the synthetic month table is used, through an independent construction
  (`reference_synthetic_calendar`), when a lunar value is asserted at all.
"""

from __future__ import annotations

import dataclasses
from datetime import date, datetime, timedelta
from typing import Final

import pytest

from hbof.calendar import (
    BirthMomentInput,
    CalendarError,
    CalendarErrorCode,
    CalendarResult,
    CalendarService,
    DataQualityGrade,
    GregorianDateParts,
    LimitationCode,
    LunarDateParts,
    MinuteTime,
    ShichenCode,
    ShichenTime,
    UnknownTime,
)
from hbof.calendar.domain.data_quality import OffsetSpan, window_spans
from hbof.calendar.domain.models import JudgmentBasis, MomentKind, ZiPart
from hbof.calendar.timezone.resolver import load_zone, resolve_clock_window
from tests.unit.calendar.partial_support import (
    NO_ADVANCE,
    gz,
    limitation,
    limitation_codes,
    lunar_unknown_input,
    minute_input,
    reference_synthetic_calendar,
    shichen_input,
    synthetic_service,
    unknown_input,
    utc,
)

DATE_AMBIGUOUS: Final = LimitationCode.DATE_AMBIGUOUS_UNDER_DST
FIVE_DATE_FIELDS: Final = (
    "judgment_date",
    "effective_date",
    "day_pillar",
    "lunar_date_original",
    "lunar_date_effective",
)


@pytest.fixture(scope="module")
def service() -> CalendarService:
    return synthetic_service()


def midnight(day: str) -> datetime:
    """A naive clock reading at 00:00 of `day`."""
    return datetime.combine(date.fromisoformat(day), datetime.min.time())


def _error(service: CalendarService, inp: BirthMomentInput) -> CalendarError:
    with pytest.raises(CalendarError) as caught:
        service.resolve_birth_moment(inp)
    return caught.value


def _window(result: CalendarResult) -> tuple[datetime | None, datetime | None]:
    return result.moment.window_start_utc, result.moment.window_end_utc


def _union(spans: tuple[OffsetSpan, ...]) -> list[tuple[datetime, datetime]]:
    """The instant set as merged half-open intervals (offsets dropped)."""
    merged: list[tuple[datetime, datetime]] = []
    for span in spans:
        if merged and merged[-1][1] == span.start_utc:
            merged[-1] = (merged[-1][0], span.end_utc)
        else:
            merged.append((span.start_utc, span.end_utc))
    return merged


# --- Grades (FR-021, data-model §2.2) -------------------------------------------------


def test_grades_a_to_d(service: CalendarService) -> None:
    day = "2024-06-18"
    assert (
        service.resolve_birth_moment(minute_input(day, 10, 0)).data_quality_grade
        is DataQualityGrade.A
    )
    assert (
        service.resolve_birth_moment(shichen_input(day, 4)).data_quality_grade
        is DataQualityGrade.B
    )
    assert (
        service.resolve_birth_moment(unknown_input(day)).data_quality_grade
        is DataQualityGrade.C
    )
    # Grade D: lunar date + unknown time. The synthetic month table (independent
    # construction) gives the lunar date of 2024-06-18.
    lunar = reference_synthetic_calendar(2024, 2024).to_lunar(date(2024, 6, 18))
    grade_d = service.resolve_birth_moment(
        BirthMomentInput(
            calendar="lunar",
            lunar_date=LunarDateParts(
                lunar.lunar_year, lunar.month, lunar.is_leap_month, lunar.day
            ),
            time=UnknownTime(),
            timezone="Asia/Taipei",
        )
    )
    assert grade_d.data_quality_grade is DataQualityGrade.D
    grade_b_lunar = service.resolve_birth_moment(
        BirthMomentInput(
            calendar="lunar",
            lunar_date=LunarDateParts(
                lunar.lunar_year, lunar.month, lunar.is_leap_month, lunar.day
            ),
            time=ShichenTime(branch=4),
            timezone="Asia/Taipei",
        )
    )
    assert grade_b_lunar.data_quality_grade is DataQualityGrade.B


@pytest.mark.parametrize(
    "parts",
    [
        GregorianDateParts(1996),
        GregorianDateParts(1996, 6),
        GregorianDateParts(1996, None, 18),
    ],
    ids=["year-only", "no-day", "no-month"],
)
@pytest.mark.parametrize(
    "time", [MinuteTime(hour=10, minute=0), ShichenTime(branch=4), UnknownTime()]
)
def test_grade_e_gregorian_is_insufficient(
    service: CalendarService,
    parts: GregorianDateParts,
    time: MinuteTime | ShichenTime | UnknownTime,
) -> None:
    error = _error(
        service,
        BirthMomentInput(
            calendar="gregorian",
            gregorian_date=parts,
            time=time,
            timezone="Asia/Taipei",
        ),
    )
    assert error.code is CalendarErrorCode.INSUFFICIENT_INPUT


@pytest.mark.parametrize(
    "parts",
    [
        LunarDateParts(1996),
        LunarDateParts(1996, 5, False, None),
        LunarDateParts(1996, 5, None, 3),
        LunarDateParts(1996, None, False, 3),
    ],
    ids=["year-only", "no-day", "no-leap-flag", "no-month"],
)
def test_grade_e_lunar_is_insufficient(
    service: CalendarService, parts: LunarDateParts
) -> None:
    error = _error(
        service,
        BirthMomentInput(
            calendar="lunar", lunar_date=parts, time=UnknownTime(), timezone="UTC"
        ),
    )
    assert error.code is CalendarErrorCode.INSUFFICIENT_INPUT


@pytest.mark.parametrize("calendar", ["gregorian", "lunar"])
def test_grade_f_date_uncertain_is_insufficient(
    service: CalendarService, calendar: str
) -> None:
    error = _error(
        service,
        BirthMomentInput(
            calendar=calendar,
            gregorian_date=GregorianDateParts(1996, 6, 18)
            if calendar == "gregorian"
            else None,
            lunar_date=LunarDateParts(1996, 5, False, 3)
            if calendar == "lunar"
            else None,
            time=UnknownTime(),
            timezone="Asia/Taipei",
            date_uncertain=True,
        ),
    )
    assert error.code is CalendarErrorCode.INSUFFICIENT_INPUT


# --- zi_part and occurrence (plan R9, SPEC-R2-002) ------------------------------------


def test_zi_without_part_is_rejected(service: CalendarService) -> None:
    error = _error(service, shichen_input("2024-06-18", 0))
    assert error.code is CalendarErrorCode.ZI_HOUR_UNSPECIFIED


def test_zi_part_on_other_branches_is_ignored(service: CalendarService) -> None:
    with_part = service.resolve_birth_moment(shichen_input("2024-06-18", 4, "late"))
    without = service.resolve_birth_moment(shichen_input("2024-06-18", 4))
    assert with_part == without
    assert with_part.shichen is not None
    assert with_part.shichen.code is ShichenCode.CHEN


def test_illegal_zi_part_is_invalid_even_when_not_applicable(
    service: CalendarService,
) -> None:
    error = _error(service, shichen_input("2024-06-18", 4, "middle"))
    assert error.code is CalendarErrorCode.INVALID_DATETIME
    assert error.details == {}


@pytest.mark.parametrize(
    "inp",
    [
        shichen_input("2024-06-18", 4, occurrence="second"),
        unknown_input("2024-06-18", occurrence="first"),
        unknown_input("1979-09-30", occurrence="second"),
    ],
    ids=["grade-b", "grade-c", "grade-c-repeated-hour"],
)
def test_legal_occurrence_is_ignored_for_windows(
    service: CalendarService, inp: BirthMomentInput
) -> None:
    result = service.resolve_birth_moment(inp)
    assert result.moment.occurrence is None
    plain = dataclasses.replace(inp, occurrence=None)
    assert result == service.resolve_birth_moment(plain)


@pytest.mark.parametrize(
    "inp",
    [
        shichen_input("2024-06-18", 4, occurrence="third"),
        unknown_input("2024-06-18", occurrence="third"),
    ],
    ids=["grade-b", "grade-c"],
)
def test_illegal_occurrence_is_invalid_for_windows(
    service: CalendarService, inp: BirthMomentInput
) -> None:
    error = _error(service, inp)
    assert error.code is CalendarErrorCode.INVALID_DATETIME
    assert error.details == {}


# --- Window shape (plan R7, data-model §2.3) ------------------------------------------


def test_grade_b_window_is_the_clock_shichen_as_instants(
    service: CalendarService,
) -> None:
    result = service.resolve_birth_moment(shichen_input("2024-06-18", 4))  # 辰 07–09
    moment = result.moment
    assert moment.kind is MomentKind.WINDOW
    assert _window(result) == (utc("2024-06-17T23:00"), utc("2024-06-18T01:00"))
    assert moment.clock_local is None
    assert moment.instant_utc is None
    assert moment.local_standard is None
    assert (moment.utc_offset, moment.standard_offset, moment.is_dst) == (
        "+08:00",
        "+08:00",
        False,
    )
    assert moment.occurrence is None
    assert result.shichen is not None
    assert result.shichen.judgment_basis is JudgmentBasis.LOCAL_STANDARD_WINDOW
    assert result.shichen.judgment_local is None


def test_grade_c_window_is_the_civil_day_as_instants(service: CalendarService) -> None:
    result = service.resolve_birth_moment(unknown_input("2024-06-18"))
    assert result.moment.kind is MomentKind.WINDOW
    assert _window(result) == (utc("2024-06-17T16:00"), utc("2024-06-18T16:00"))
    assert result.moment.clock_local is None
    assert result.moment.instant_utc is None
    assert result.moment.local_standard is None
    assert result.shichen is None
    assert result.hour_pillar is None


def test_s2_grade_b_shichen_spanning_two_under_dst(service: CalendarService) -> None:
    """1979-08-15 辰 (clock 07:00–09:00, +09:00) → standard 06:00–08:00: 卯 + 辰."""
    result = service.resolve_birth_moment(shichen_input("1979-08-15", 4))
    assert result.shichen is None
    assert result.hour_pillar is None
    assert LimitationCode.HOUR_AMBIGUOUS_UNDER_DST in limitation_codes(result)
    assert result.day_pillar == gz("甲寅")
    assert result.judgment_date == date(1979, 8, 15)


# --- Windows across DST switches (plan R2, research R-11) -----------------------------


def test_dst_start_day_grade_c_is_23_hours(service: CalendarService) -> None:
    result = service.resolve_birth_moment(unknown_input("1979-07-01"))
    assert _window(result) == (utc("1979-06-30T16:00"), utc("1979-07-01T15:00"))
    assert (result.moment.utc_offset, result.moment.standard_offset) == (
        "+09:00",
        "+08:00",
    )
    assert result.moment.is_dst is True
    assert result.day_pillar == gz("己巳")
    assert result.month_pillar is not None
    assert result.year_pillar is not None
    assert result.judgment_date == result.effective_date == date(1979, 7, 1)
    assert LimitationCode.HOUR_UNKNOWN in limitation_codes(result)
    assert DATE_AMBIGUOUS not in limitation_codes(result)


def test_dst_end_day_grade_c_is_25_hours(service: CalendarService) -> None:
    result = service.resolve_birth_moment(unknown_input("1979-09-30"))
    assert _window(result) == (utc("1979-09-29T15:00"), utc("1979-09-30T16:00"))
    assert result.moment.is_dst is True


def test_dst_end_late_zi_grade_b_spans_hai_and_late_zi(
    service: CalendarService,
) -> None:
    result = service.resolve_birth_moment(shichen_input("1979-09-30", 0, "late"))
    assert _window(result) == (utc("1979-09-30T14:00"), utc("1979-09-30T16:00"))
    assert result.shichen is None
    assert result.hour_pillar is None
    assert LimitationCode.HOUR_AMBIGUOUS_UNDER_DST in limitation_codes(result)


def test_dst_start_early_zi_grade_b_is_empty(service: CalendarService) -> None:
    error = _error(service, shichen_input("1979-07-01", 0, "early"))
    assert error.code is CalendarErrorCode.NONEXISTENT_LOCAL_TIME
    assert error.details == {
        "offset_before": "+08:00",
        "offset_after": "+09:00",
        "gap_minutes": 60,
    }


def test_apia_skipped_day_grade_c_is_empty(service: CalendarService) -> None:
    error = _error(service, unknown_input("2011-12-30", zone="Pacific/Apia"))
    assert error.code is CalendarErrorCode.NONEXISTENT_LOCAL_TIME
    assert error.details == {
        "offset_before": "-10:00",
        "offset_after": "+14:00",
        "gap_minutes": 1440,
    }


def test_grade_a_on_the_same_switches_still_errors(service: CalendarService) -> None:
    skipped = _error(service, minute_input("1979-07-01", 0, 30))
    assert skipped.code is CalendarErrorCode.NONEXISTENT_LOCAL_TIME
    repeated = _error(service, minute_input("1979-09-30", 23, 30))
    assert repeated.code is CalendarErrorCode.AMBIGUOUS_LOCAL_TIME


# --- DST-period dates judged on standard time (plan R12; data-model §2.14) ------------


def test_a_grade_c_advance_during_dst(service: CalendarService) -> None:
    result = service.resolve_birth_moment(unknown_input("1979-08-15"))
    assert _window(result) == (utc("1979-08-14T15:00"), utc("1979-08-15T15:00"))
    assert (
        result.moment.utc_offset,
        result.moment.standard_offset,
        result.moment.is_dst,
    ) == ("+09:00", "+08:00", True)
    assert result.effective_date == date(1979, 8, 15)
    assert result.day_pillar == gz("甲寅")
    assert result.judgment_date is None
    assert result.lunar_date_original is None
    assert result.lunar_date_effective is not None
    ambiguous = limitation(result, DATE_AMBIGUOUS)
    assert ambiguous is not None
    assert ambiguous.affected_fields == ("judgment_date", "lunar_date_original")
    assert LimitationCode.HOUR_UNKNOWN in limitation_codes(result)
    assert {"judgment_date", "lunar_date_original", "hour_pillar", "shichen"} <= set(
        result.undetermined_fields
    )
    assert result.evidence.late_zi_advanced is None


def test_b_grade_c_no_advance_during_dst(service: CalendarService) -> None:
    result = service.resolve_birth_moment(
        unknown_input("1979-08-15", settings=NO_ADVANCE)
    )
    for name in FIVE_DATE_FIELDS:
        assert getattr(result, name) is None, name
    ambiguous = limitation(result, DATE_AMBIGUOUS)
    assert ambiguous is not None
    assert ambiguous.affected_fields == FIVE_DATE_FIELDS
    assert set(FIVE_DATE_FIELDS) <= set(result.undetermined_fields)
    assert result.is_partial is True
    assert result.evidence.late_zi_advanced is False


def test_c_grade_b_clock_early_zi_is_previous_late_zi(
    service: CalendarService,
) -> None:
    advance = service.resolve_birth_moment(shichen_input("1979-08-15", 0, "early"))
    assert _window(advance) == (utc("1979-08-14T15:00"), utc("1979-08-14T16:00"))
    shichen = advance.shichen
    assert shichen is not None
    assert shichen.code is ShichenCode.LATE_ZI
    assert shichen.zi_part is ZiPart.LATE
    assert shichen.judgment_basis is JudgmentBasis.LOCAL_STANDARD_WINDOW
    assert shichen.judgment_date == date(1979, 8, 14)
    assert LimitationCode.HOUR_AMBIGUOUS_UNDER_DST not in limitation_codes(advance)
    assert shichen.late_zi_advanced is True
    assert advance.effective_date == date(1979, 8, 15)
    assert advance.day_pillar == gz("甲寅")
    assert advance.hour_pillar == gz("甲子")

    no_advance = service.resolve_birth_moment(
        shichen_input("1979-08-15", 0, "early", settings=NO_ADVANCE)
    )
    assert no_advance.shichen is not None
    assert no_advance.shichen.late_zi_advanced is False
    assert no_advance.effective_date == date(1979, 8, 14)
    assert no_advance.day_pillar == gz("癸丑")
    assert no_advance.hour_pillar == gz("壬子")


def test_d_grade_b_clock_late_zi_is_hai(service: CalendarService) -> None:
    results = [
        service.resolve_birth_moment(
            shichen_input("1979-08-15", 0, "late", settings=settings)
        )
        for settings in (None, NO_ADVANCE)
    ]
    for result in results:
        assert _window(result) == (utc("1979-08-15T14:00"), utc("1979-08-15T15:00"))
        shichen = result.shichen
        assert shichen is not None
        assert shichen.code is ShichenCode.HAI
        assert shichen.branch == 11
        assert shichen.zi_part is None
        assert shichen.judgment_basis is JudgmentBasis.LOCAL_STANDARD_WINDOW
        assert result.judgment_date == result.effective_date == date(1979, 8, 15)
        assert result.day_pillar == gz("甲寅")
        assert result.hour_pillar == gz("乙亥")


def test_e_dst_end_late_zi_grade_b_dates(service: CalendarService) -> None:
    advance = service.resolve_birth_moment(shichen_input("1979-09-30", 0, "late"))
    assert advance.judgment_date == date(1979, 9, 30)
    assert advance.effective_date is None
    assert advance.day_pillar is None
    assert advance.lunar_date_effective is None
    assert advance.lunar_date_original is not None
    ambiguous = limitation(advance, DATE_AMBIGUOUS)
    assert ambiguous is not None
    assert ambiguous.affected_fields == (
        "effective_date",
        "day_pillar",
        "lunar_date_effective",
    )
    assert advance.evidence.late_zi_advanced is None

    no_advance = service.resolve_birth_moment(
        shichen_input("1979-09-30", 0, "late", settings=NO_ADVANCE)
    )
    assert no_advance.effective_date == date(1979, 9, 30)
    assert no_advance.day_pillar == gz("庚子")
    assert no_advance.evidence.late_zi_advanced is False
    assert DATE_AMBIGUOUS not in limitation_codes(no_advance)


def test_f_dst_end_and_start_days_grade_c(service: CalendarService) -> None:
    end_advance = service.resolve_birth_moment(unknown_input("1979-09-30"))
    assert end_advance.effective_date == date(1979, 9, 30)
    assert end_advance.day_pillar == gz("庚子")
    assert end_advance.judgment_date is None
    assert end_advance.evidence.late_zi_advanced is None

    end_no_advance = service.resolve_birth_moment(
        unknown_input("1979-09-30", settings=NO_ADVANCE)
    )
    assert end_no_advance.day_pillar is None
    assert end_no_advance.effective_date is None

    for settings in (None, NO_ADVANCE):
        start = service.resolve_birth_moment(
            unknown_input("1979-07-01", settings=settings)
        )
        assert start.judgment_date == start.effective_date == date(1979, 7, 1)
        assert start.day_pillar == gz("己巳")
        assert DATE_AMBIGUOUS not in limitation_codes(start)


def test_h_sydney_dst_across_lunar_new_year(service: CalendarService) -> None:
    """Standard window 2024-02-09 23:00 … 02-10 22:59 (AEDT +11:00, standard +10:00).

    In the synthetic month table (independent construction) 2024-02-09 is the last
    day of lunar 2023 and 2024-02-10 is 正月初一 of 2024, like the real table (T120).
    """
    reference = reference_synthetic_calendar(2023, 2024)
    assert reference.to_lunar(date(2024, 2, 9)).lunar_year == 2023
    assert reference.to_lunar(date(2024, 2, 10)).lunar_year == 2024
    assert reference.to_lunar(date(2024, 2, 10)).month == 1

    result = service.resolve_birth_moment(
        unknown_input("2024-02-10", zone="Australia/Sydney", settings=NO_ADVANCE)
    )
    assert _window(result) == (utc("2024-02-09T13:00"), utc("2024-02-10T13:00"))
    assert (
        result.moment.utc_offset,
        result.moment.standard_offset,
        result.moment.is_dst,
    ) == ("+11:00", "+10:00", True)
    assert result.effective_date is None
    assert result.day_pillar is None
    assert result.lunar_date_original is None
    assert result.lunar_date_effective is None
    assert result.year_pillar_by_boundary.lunar_new_year is None
    assert result.evidence.lunar_month_source is None
    assert result.evidence.lunar_new_year_date is None
    assert DATE_AMBIGUOUS in limitation_codes(result)

    lunar_boundary = service.resolve_birth_moment(
        unknown_input(
            "2024-02-10",
            zone="Australia/Sydney",
            settings={"late_zi_day": "no_advance", "year_boundary": "lunar_new_year"},
        )
    )
    assert lunar_boundary.year_pillar is None


def test_h_negative_dst_dublin_winter_is_standard_time(
    service: CalendarService,
) -> None:
    result = service.resolve_birth_moment(
        unknown_input("2024-01-15", zone="Europe/Dublin")
    )
    assert result.moment.is_dst is False
    assert result.moment.standard_offset == "+00:00"
    assert result.judgment_date == result.effective_date == date(2024, 1, 15)
    assert DATE_AMBIGUOUS not in limitation_codes(result)


# --- External representation and the full instant set (plan R14) ----------------------


def test_offset_change_1945_window_is_25_hours(service: CalendarService) -> None:
    result = service.resolve_birth_moment(unknown_input("1945-09-21"))
    assert _window(result) == (utc("1945-09-20T15:00"), utc("1945-09-21T16:00"))
    assert (
        result.moment.utc_offset,
        result.moment.standard_offset,
        result.moment.is_dst,
    ) == ("+09:00", "+09:00", False)
    assert result.judgment_date == result.effective_date == date(1945, 9, 21)
    assert result.day_pillar == gz("癸巳")


def test_st_johns_instant_sets_are_not_their_bounds() -> None:
    zone = load_zone("America/St_Johns")
    nov6 = resolve_clock_window(zone, midnight("2010-11-06"), midnight("2010-11-07"))
    assert _union(nov6) == [
        (utc("2010-11-06T02:30"), utc("2010-11-07T02:30")),
        (utc("2010-11-07T02:31"), utc("2010-11-07T03:30")),
    ]
    nov7 = resolve_clock_window(zone, midnight("2010-11-07"), midnight("2010-11-08"))
    assert _union(nov7) == [
        (utc("2010-11-07T02:30"), utc("2010-11-07T02:31")),
        (utc("2010-11-07T03:30"), utc("2010-11-08T03:30")),
    ]
    first = nov6[0]
    assert (first.utc_offset, first.standard_offset, first.is_dst) == (
        timedelta(hours=-2, minutes=-30),
        timedelta(hours=-3, minutes=-30),
        True,
    )


def test_window_spans_clip_each_offset_period() -> None:
    """Pure set computation: clock readings in [L0, L1) per offset period."""
    plus9 = timedelta(hours=9)
    plus8 = timedelta(hours=8)
    periods = (
        OffsetSpan(
            start_utc=utc("1945-09-19T00:00"),
            end_utc=utc("1945-09-20T16:00"),
            utc_offset=plus9,
            standard_offset=plus9,
            is_dst=False,
        ),
        OffsetSpan(
            start_utc=utc("1945-09-20T16:00"),
            end_utc=utc("1945-09-23T00:00"),
            utc_offset=plus8,
            standard_offset=plus8,
            is_dst=False,
        ),
    )
    spans = window_spans(midnight("1945-09-21"), midnight("1945-09-22"), periods)
    assert [(s.start_utc, s.end_utc, s.utc_offset) for s in spans] == [
        (utc("1945-09-20T15:00"), utc("1945-09-20T16:00"), plus9),
        (utc("1945-09-20T16:00"), utc("1945-09-21T16:00"), plus8),
    ]


@pytest.mark.parametrize(
    ("day", "settings", "effective", "pillar"),
    [
        ("2010-11-06", None, date(2010, 11, 6), "庚申"),
        ("2010-11-06", NO_ADVANCE, None, None),
        ("2010-11-07", None, date(2010, 11, 7), "辛酉"),
        ("2010-11-07", NO_ADVANCE, None, None),
    ],
)
def test_st_johns_dates_use_the_full_set(
    service: CalendarService,
    day: str,
    settings: dict[str, object] | None,
    effective: date | None,
    pillar: str | None,
) -> None:
    result = service.resolve_birth_moment(
        unknown_input(day, zone="America/St_Johns", settings=settings)
    )
    bounds = {
        "2010-11-06": (utc("2010-11-06T02:30"), utc("2010-11-07T03:30")),
        "2010-11-07": (utc("2010-11-07T02:30"), utc("2010-11-08T03:30")),
    }
    assert _window(result) == bounds[day]
    assert (
        result.moment.utc_offset,
        result.moment.standard_offset,
        result.moment.is_dst,
    ) == ("-02:30", "-03:30", True)
    assert result.judgment_date is None
    assert result.effective_date == effective
    assert result.day_pillar == (None if pillar is None else gz(pillar))


@pytest.mark.parametrize("settings", [None, NO_ADVANCE], ids=["advance", "no_advance"])
def test_g_grade_d_leap_month_equals_the_gregorian_day(
    calendar_service: CalendarService, settings: dict[str, object] | None
) -> None:
    """(g) 農曆 1979 閏六月廿三 → 1979-08-15 (.NET table: 閏六月初一 = 1979-07-24).

    The synthetic table has no 1979 閏六月, so this case runs on the real service. Apart
    from `input_calendar`, `original_lunar_input` and the grade itself (D for a lunar
    date with unknown time, C for a Gregorian one; data-model §2.2), the result equals
    the Gregorian (a) / (b) result.
    """
    lunar = calendar_service.resolve_birth_moment(
        lunar_unknown_input(1979, 6, 23, leap=True, settings=settings)
    )
    gregorian = calendar_service.resolve_birth_moment(
        unknown_input("1979-08-15", settings=settings)
    )
    assert lunar.data_quality_grade is DataQualityGrade.D
    assert gregorian.data_quality_grade is DataQualityGrade.C
    assert lunar.original_lunar_input is not None
    assert (
        lunar.original_lunar_input.year,
        lunar.original_lunar_input.month,
        lunar.original_lunar_input.is_leap_month,
        lunar.original_lunar_input.day,
    ) == (1979, 6, True, 23)
    normalized = dataclasses.replace(
        lunar,
        input_calendar=gregorian.input_calendar,
        original_lunar_input=None,
        data_quality_grade=DataQualityGrade.C,
    )
    assert normalized == gregorian
