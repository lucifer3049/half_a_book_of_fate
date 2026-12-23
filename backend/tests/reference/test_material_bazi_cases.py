"""T106: material BaZi cases on the real service (US2; SC-003, SC-006).

FR-010, FR-015–FR-019, FR-027; ba-zi-kai-fa-zi-liao-gui-ge-shu.md §19 (v2.1.1);
li-fa-he-xin.md §8.2, §8.3, §8.5, §11.1, §11.3; spec US2 #1–#4, #6, #7, Edge Cases,
Clarifications 2026-12-14; research R-13.

Expected values:

- Every case of `sexagenary_cases.csv` (T049a, 寿星 via `lunar_python`, cross-checked
  with the material by T049b) is checked against that fixture: both year pillars, the
  month, day and hour pillars, the lunar date of the civil date (`lunar_date_original`)
  and the lunar date after late-zi handling (`lunar_date_effective`). The fixture's
  `year_pillar_lunar_new_year` is the lunar year of the *civil* date; the system's is
  that of the *effective* date (FR-015). They are the same lunar year for every case
  except 除夕, which the fixture marks `not_covered` (R-13 寿星語意 3).
- `not_covered` cells (R-13 寿星語意 2 and 3) are literal values with their derivation
  (`NOT_COVERED_LITERALS`), never produced by the system; the rules behind them are
  unit-tested in T105.
- Lunar new-year and 立春 dates for the two-立春 / no-立春 lunar years come from the
  .NET month table (T047) and the 寿星 solar-term fixture (T043).
"""

from __future__ import annotations

import warnings
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from typing import Final

import pytest

from hbof.calendar import (
    BirthMomentInput,
    CalendarResult,
    CalendarRuleSettings,
    CalendarService,
    GanZhi,
    GregorianDateParts,
    LateZiDay,
    LateZiHourStemBasis,
    LunarDate,
    LunarTableBasis,
    MinuteTime,
    ShichenCode,
    ShichenResult,
    TrueSolarTime,
    YearBoundary,
)
from hbof.calendar.domain.models import ZiPart
from tests.reference._fixtures import (
    NOT_COVERED,
    ganzhi_index,
    lunar_months,
    sexagenary_cases,
    solar_terms,
)

pytestmark = pytest.mark.reference

TAIPEI: Final = "Asia/Taipei"
PILLAR_COLUMNS: Final = (
    "year_pillar_lichun",
    "year_pillar_lunar_new_year",
    "month_pillar",
    "day_pillar",
    "hour_pillar",
)
LUNAR_COLUMNS: Final = ("lunar_date", "effective_lunar_date")


class MaterialCaseReport(UserWarning):
    """SC-003 summary written to the test report (T114)."""


def local(year: int, month: int, day: int, hour: int, minute: int) -> datetime:
    """A naive local clock reading (the input's wall-clock time)."""
    return datetime.combine(date(year, month, day), time(hour, minute))


def gz(label: str) -> GanZhi:
    return GanZhi.from_index(ganzhi_index(label))


@dataclass(frozen=True, slots=True)
class Lunar:
    """An expected lunar date: year, month, leap flag, day."""

    year: int
    month: int
    leap: bool
    day: int


def parse_lunar(text: str) -> Lunar:
    """`YYYY-MM-DD`, or `YYYY-LMM-DD` for a leap month (fixture `columns`)."""
    year, month, day = text.split("-")
    leap = month.startswith("L")
    return Lunar(int(year), int(month.removeprefix("L")), leap, int(day))


def as_lunar(value: LunarDate | None) -> Lunar:
    assert value is not None, "lunar date missing"
    assert value.table_basis is LunarTableBasis.UTC_PLUS_8
    assert value.year_ganzhi == GanZhi.from_index((value.lunar_year - 4) % 60)
    return Lunar(value.lunar_year, value.month, value.is_leap_month, value.day)


#: `not_covered` cells of the fixture (provenance `not_covered`), as literals.
NOT_COVERED_LITERALS: Final[dict[tuple[str, str], str | Lunar]] = {
    # US2 #3 (spec): no_advance + follow_day_pillar → the hour stem uses the civil day
    # 2024-02-10 (甲辰, fixture day pillar); 五鼠遁 甲己 → 甲子 (material §6.6).
    ("us2_3_no_advance", "hour_pillar"): "甲子",
    # 除夕 2024-02-09 23:30, advance: effective date 2024-02-10 = 甲辰年正月初一 (.NET
    # table: lunar 2024 month 1 starts 2024-02-10; fixture bazi_s19_c2 civil 02-10).
    ("edge_chuxi_2024_02_09_2330", "year_pillar_lunar_new_year"): "甲辰",
    ("edge_chuxi_2024_02_09_2330", "effective_lunar_date"): Lunar(2024, 1, False, 1),
    # §19 case 3, 2024-02-10 23:30 advance: effective 2024-02-11 = 正月初二 (month 1
    # starts 2024-02-10, 29 days, .NET table).
    ("bazi_s19_c3", "effective_lunar_date"): Lunar(2024, 1, False, 2),
    # §11.3 23:00 / 23:59 on 2024-06-18, advance: effective 2024-06-19, whose civil
    # lunar date is 2024-05-14 (fixture us2_4_0000).
    ("us2_4_2300", "effective_lunar_date"): Lunar(2024, 5, False, 14),
    ("us2_4_2359", "effective_lunar_date"): Lunar(2024, 5, False, 14),
    # 2100-12-31 23:30 advance: effective 2101-01-01; lunar 2100 month 12 starts
    # 2100-12-31 (29 days, .NET table; fixture civil date 2100-12-01) → 十二月初二.
    ("edge_2100_12_31_2330", "effective_lunar_date"): Lunar(2100, 12, False, 2),
}


def _settings(row: dict[str, str]) -> dict[str, str]:
    pairs = (item.split("=") for item in row["settings"].split(";") if item)
    return {key: value for key, value in pairs}


def _clock(row: dict[str, str]) -> datetime:
    """The UTC+8 civil input of a timed case (`YYYY-MM-DDTHH:MM+08:00`)."""
    moment = datetime.fromisoformat(row["local_datetime"])
    assert moment.utcoffset() == timedelta(hours=8)
    return moment.replace(tzinfo=None)


def resolve(
    service: CalendarService,
    clock: datetime,
    settings: dict[str, str] | None = None,
) -> CalendarResult:
    return service.resolve_birth_moment(
        BirthMomentInput(
            calendar="gregorian",
            gregorian_date=GregorianDateParts(clock.year, clock.month, clock.day),
            time=MinuteTime(hour=clock.hour, minute=clock.minute),
            timezone=TAIPEI,
            settings=settings,
        )
    )


def _pillar(result: CalendarResult, column: str) -> GanZhi | None:
    return {
        "year_pillar_lichun": result.year_pillar_by_boundary.lichun,
        "year_pillar_lunar_new_year": result.year_pillar_by_boundary.lunar_new_year,
        "month_pillar": result.month_pillar,
        "day_pillar": result.day_pillar,
        "hour_pillar": result.hour_pillar,
    }[column]


def shichen_of(result: CalendarResult) -> ShichenResult:
    assert result.shichen is not None, "shichen missing"
    return result.shichen


TIMED_CASES: Final = sorted(
    case_id
    for case_id, row in sexagenary_cases().items()
    if "T" in row["local_datetime"]
)


def test_not_covered_literals_match_the_fixture() -> None:
    cells = {
        (case_id, column)
        for case_id, row in sexagenary_cases().items()
        for column, value in row.items()
        if value == NOT_COVERED
    }
    assert cells == set(NOT_COVERED_LITERALS)


@pytest.mark.parametrize("case_id", TIMED_CASES)
def test_fixture_case(calendar_service: CalendarService, case_id: str) -> None:
    row = sexagenary_cases()[case_id]
    result = resolve(calendar_service, _clock(row), _settings(row))
    # The fixture's input is UTC+8 civil time; Asia/Taipei is UTC+8 standard here.
    assert result.moment.utc_offset == "+08:00"
    assert result.moment.is_dst is False
    failures: list[str] = []
    for column in PILLAR_COLUMNS:
        cell = row[column]
        if not cell:
            continue  # the fixture has no value (window candidates: no day / hour)
        literal = NOT_COVERED_LITERALS.get((case_id, column))
        expected = gz(literal if isinstance(literal, str) else cell)
        actual = _pillar(result, column)
        if actual != expected:
            failures.append(f"{case_id}.{column}: expected {expected}, got {actual}")
    lunar_values = {
        "lunar_date": result.lunar_date_original,
        "effective_lunar_date": result.lunar_date_effective,
    }
    for column in LUNAR_COLUMNS:
        cell = row[column]
        if not cell:
            continue
        literal = NOT_COVERED_LITERALS.get((case_id, column))
        expected_lunar = literal if isinstance(literal, Lunar) else parse_lunar(cell)
        actual_lunar = as_lunar(lunar_values[column])
        if actual_lunar != expected_lunar:
            failures.append(
                f"{case_id}.{column}: expected {expected_lunar}, got {actual_lunar}"
            )
    assert failures == [], "\n".join(failures)


def test_not_covered_derivations_agree_with_the_reference_tables() -> None:
    """The literal derivations above, re-checked against independent fixtures."""
    starts = {
        row.key: (row.start_date, row.days)
        for row in lunar_months("lunar_month_starts_dotnet.csv")
    }
    assert starts[(2024, 1, False)] == (date(2024, 2, 10), 29)
    assert starts[(2100, 12, False)] == (date(2100, 12, 31), 29)
    cases = sexagenary_cases()
    assert cases["bazi_s19_c2"]["lunar_date"] == "2024-01-01"
    assert cases["us2_4_0000"]["lunar_date"] == "2024-05-14"
    assert cases["edge_2100_12_31_2330"]["lunar_date"] == "2100-12-01"
    assert cases["us2_3_no_advance"]["day_pillar"] == "甲辰"


# --- SC-003: material §19 cases 1–6 (Asia/Taipei, default settings) -------------------

SECTION_19: Final = [f"bazi_s19_c{number}" for number in range(1, 7)]


def test_sc003_section_19_four_pillars(calendar_service: CalendarService) -> None:
    lines: list[str] = []
    failures: list[str] = []
    for case_id in SECTION_19:
        row = sexagenary_cases()[case_id]
        result = resolve(calendar_service, _clock(row))
        assert result.settings_applied.year_boundary is YearBoundary.LICHUN
        expected = [
            gz(row[c])
            for c in ("year_pillar_lichun", "month_pillar", "day_pillar", "hour_pillar")
        ]
        actual = [
            result.year_pillar,
            result.month_pillar,
            result.day_pillar,
            result.hour_pillar,
        ]
        ok = actual == expected
        lines.append(f"{case_id} {row['local_datetime']}: {'ok' if ok else 'FAIL'}")
        if not ok:
            failures.append(f"{case_id}: expected {expected}, got {actual}")
    warnings.warn(
        MaterialCaseReport(
            f"SC-003 §19 cases 1–6: {len(SECTION_19) - len(failures)}/"
            f"{len(SECTION_19)} match ({'; '.join(lines)})"
        ),
        stacklevel=1,
    )
    assert failures == [], "\n".join(failures)


def test_sc003_case_4_is_the_corrected_value(calendar_service: CalendarService) -> None:
    # Material v2.1.1 erratum (spec Clarifications 2026-12-15): 2024-02-03 12:00 →
    # 癸卯 乙丑 丁酉 丙午 (42), never 戊午.
    result = resolve(calendar_service, local(2024, 2, 3, 12, 0))
    assert result.hour_pillar == gz("丙午")
    assert result.hour_pillar is not None and result.hour_pillar.index == 42


# --- US2 #2, #3, #4 -------------------------------------------------------------------


@pytest.mark.parametrize(
    ("clock", "label", "index"),
    [
        (local(1949, 10, 1, 12, 0), "甲子", 0),
        (local(2000, 1, 1, 12, 0), "戊午", 54),
    ],
)
def test_us2_2_day_pillar_anchors(
    calendar_service: CalendarService, clock: datetime, label: str, index: int
) -> None:
    result = resolve(calendar_service, clock)
    assert result.day_pillar == gz(label)
    assert result.day_pillar is not None and result.day_pillar.index == index


def test_us2_3_late_zi_without_advancing(calendar_service: CalendarService) -> None:
    clock = local(2024, 2, 10, 23, 30)
    result = resolve(calendar_service, clock, {"late_zi_day": "no_advance"})
    shichen = shichen_of(result)
    assert shichen.code is ShichenCode.LATE_ZI
    assert shichen.branch == 0
    assert shichen.zi_part is ZiPart.LATE
    assert shichen.late_zi_advanced is False
    assert result.evidence.late_zi_advanced is False
    assert result.day_pillar == gz("甲辰")
    assert result.hour_pillar == gz("甲子")  # literal (see NOT_COVERED_LITERALS)
    next_day = resolve(
        calendar_service,
        clock,
        {"late_zi_day": "no_advance", "late_zi_hour_stem_basis": "next_day"},
    )
    assert next_day.day_pillar == gz("甲辰")
    assert next_day.hour_pillar == gz("丙子")


@pytest.mark.parametrize(
    ("case_id", "code", "zi_part", "effective"),
    [
        ("us2_4_2259", ShichenCode.HAI, None, date(2024, 6, 18)),
        ("us2_4_2300", ShichenCode.LATE_ZI, ZiPart.LATE, date(2024, 6, 19)),
        ("us2_4_2359", ShichenCode.LATE_ZI, ZiPart.LATE, date(2024, 6, 19)),
        ("us2_4_0000", ShichenCode.EARLY_ZI, ZiPart.EARLY, date(2024, 6, 19)),
        ("us2_4_0059", ShichenCode.EARLY_ZI, ZiPart.EARLY, date(2024, 6, 19)),
        ("us2_4_0100", ShichenCode.CHOU, None, date(2024, 6, 19)),
    ],
)
def test_us2_4_six_times(
    calendar_service: CalendarService,
    case_id: str,
    code: ShichenCode,
    zi_part: ZiPart | None,
    effective: date,
) -> None:
    row = sexagenary_cases()[case_id]
    clock = _clock(row)
    result = resolve(calendar_service, clock)
    shichen = shichen_of(result)
    assert shichen.code is code
    assert shichen.zi_part is zi_part
    assert shichen.judgment_date == clock.date()
    assert shichen.effective_date == effective
    assert result.effective_date == effective
    assert result.day_pillar == gz(row["day_pillar"])
    assert result.hour_pillar == gz(row["hour_pillar"])


# --- US2 #6: both year boundaries (li-fa-he-xin.md §8.3; Clarifications 2026-12-14) ---


@pytest.mark.parametrize("boundary", ["lichun", "lunar_new_year"])
def test_us2_6_lunar_new_year_before_lichun(
    calendar_service: CalendarService, boundary: str
) -> None:
    row = sexagenary_cases()["lifa_s8_3"]  # 2025-01-30 12:00
    result = resolve(calendar_service, _clock(row), {"year_boundary": boundary})
    assert result.year_pillar_by_boundary.lichun == gz("甲辰")
    assert result.year_pillar_by_boundary.lunar_new_year == gz("乙巳")
    assert result.month_pillar == gz("丁丑")
    assert result.settings_applied.year_boundary is YearBoundary(boundary)
    assert result.year_pillar == (gz("甲辰") if boundary == "lichun" else gz("乙巳"))


@pytest.mark.parametrize("boundary", ["lichun", "lunar_new_year"])
def test_us2_6_lunar_new_year_after_lichun(
    calendar_service: CalendarService, boundary: str
) -> None:
    row = sexagenary_cases()["us2_6_lny_after_lichun"]  # 2024-02-05 12:00
    result = resolve(calendar_service, _clock(row), {"year_boundary": boundary})
    assert result.year_pillar_by_boundary.lichun == gz("甲辰")
    assert result.year_pillar_by_boundary.lichun.index == 40
    assert result.year_pillar_by_boundary.lunar_new_year == gz("癸卯")
    assert result.year_pillar_by_boundary.lunar_new_year.index == 39
    assert result.month_pillar == gz("丙寅")
    assert result.month_pillar is not None and result.month_pillar.index == 2
    # 癸卯年十二月廿六 (spec Clarifications 2026-12-14; fixture lunar_date 2023-12-26).
    assert as_lunar(result.lunar_date_original) == Lunar(2023, 12, False, 26)
    assert result.settings_applied.year_boundary is YearBoundary(boundary)
    assert result.year_pillar == (gz("甲辰") if boundary == "lichun" else gz("癸卯"))


# --- US2 #7: defaults applied and listed ----------------------------------------------


def test_us2_7_defaults(calendar_service: CalendarService) -> None:
    result = resolve(calendar_service, local(1990, 5, 15, 10, 30))
    assert result.settings_applied == CalendarRuleSettings(
        year_boundary=YearBoundary.LICHUN,
        late_zi_day=LateZiDay.ADVANCE,
        late_zi_hour_stem_basis=LateZiHourStemBasis.FOLLOW_DAY_PILLAR,
        true_solar_time=TrueSolarTime.OFF,
        lunar_table_basis=LunarTableBasis.UTC_PLUS_8,
    )
    assert (
        result.rule.version_summary_code
        == "1.0.1|YB:LICHUN|LZ:ADVANCE|LZS:FOLLOW_DAY_PILLAR|TST:OFF|LT:UTC8"
    )


# --- li-fa-he-xin.md §8.5: 23:30 under both day rules ---------------------------------


@pytest.mark.parametrize(
    ("late_zi_day", "day", "hour", "effective"),
    [
        # 進日派: the next day's day pillar (fixture us2_4_0000: 甲寅), hour 子 (甲子).
        ("advance", "甲寅", "甲子", date(2024, 6, 19)),
        # 不進日派: the same day (fixture us2_4_2259: 癸丑), hour 子; follow_day_pillar
        # takes the 癸 day: 五鼠遁 戊癸 → 壬子 (literal, material §6.6).
        ("no_advance", "癸丑", "壬子", date(2024, 6, 18)),
    ],
)
def test_section_8_5_late_zi(
    calendar_service: CalendarService,
    late_zi_day: str,
    day: str,
    hour: str,
    effective: date,
) -> None:
    result = resolve(
        calendar_service, local(2024, 6, 18, 23, 30), {"late_zi_day": late_zi_day}
    )
    shichen = shichen_of(result)
    assert shichen.branch == 0
    assert shichen.zi_part is ZiPart.LATE
    assert shichen.late_zi_advanced is (late_zi_day == "advance")
    assert result.day_pillar == gz(day)
    assert result.hour_pillar == gz(hour)
    assert result.effective_date == effective


# --- 除夕 late zi (spec Edge Cases) ---------------------------------------------------


def test_chuxi_late_zi_advances_into_the_new_lunar_year(
    calendar_service: CalendarService,
) -> None:
    row = sexagenary_cases()["edge_chuxi_2024_02_09_2330"]
    result = resolve(calendar_service, _clock(row))
    assert result.judgment_date == date(2024, 2, 9)
    assert result.effective_date == date(2024, 2, 10)
    assert shichen_of(result).late_zi_advanced is True
    assert as_lunar(result.lunar_date_original) == Lunar(2023, 12, False, 30)
    assert as_lunar(result.lunar_date_effective) == Lunar(2024, 1, False, 1)
    assert result.year_pillar_by_boundary.lunar_new_year == gz("甲辰")
    assert result.year_pillar_by_boundary.lichun == gz("甲辰")
    assert result.evidence.lunar_new_year_date == date(2024, 2, 10)
    assert result.day_pillar == gz(row["day_pillar"])
    assert result.hour_pillar == gz(row["hour_pillar"])


# --- li-fa-he-xin.md §11.1: lunar years with two 立春 and with none -------------------


def _new_year(lunar_year: int) -> date:
    rows = lunar_months("lunar_month_starts_dotnet.csv")
    return next(r.start_date for r in rows if r.key == (lunar_year, 1, False))


def _lichun_bounds(year: int) -> tuple[datetime, datetime]:
    """Last minute before / first minute after the reference 立春 (R-08 policy)."""
    row = next(r for r in solar_terms() if r.key == (year, "lichun"))
    assert row.t_low is not None and row.t_high is not None
    minute = timedelta(minutes=1)
    if row.rounding_ambiguous:
        return row.t_low - minute, row.t_high + minute
    assert row.rounded_minute_utc is not None
    return row.rounded_minute_utc - minute, row.rounded_minute_utc + minute


def _taipei(instant: datetime) -> datetime:
    return (instant + timedelta(hours=8)).replace(tzinfo=None)


def test_lunar_year_with_two_lichun_switches_by_lichun_only(
    calendar_service: CalendarService,
) -> None:
    # 癸卯 lunar year 2023-01-22 … 2024-02-09 holds 立春 2023 and 立春 2024.
    first, last = _new_year(2023), _new_year(2024) - timedelta(days=1)
    assert (first, last) == (date(2023, 1, 22), date(2024, 2, 9))
    expectations: list[tuple[datetime, str]] = []
    for year, before, after in ((2023, "壬寅", "癸卯"), (2024, "癸卯", "甲辰")):
        last_before, first_after = _lichun_bounds(year)
        assert first <= _taipei(last_before).date() <= last
        assert first <= _taipei(first_after).date() <= last
        expectations += [(_taipei(last_before), before), (_taipei(first_after), after)]
    for clock, label in expectations:
        result = resolve(calendar_service, clock)
        assert result.year_pillar == gz(label), clock
        assert result.year_pillar_by_boundary.lichun == gz(label), clock
        assert result.year_pillar_by_boundary.lunar_new_year == gz("癸卯"), clock


def test_lunar_year_without_lichun_keeps_one_year_pillar(
    calendar_service: CalendarService,
) -> None:
    # 甲辰 lunar year 2024-02-10 … 2025-01-28: 立春 2024 is before it, 立春 2025 after.
    first, last = _new_year(2024), _new_year(2025) - timedelta(days=1)
    assert (first, last) == (date(2024, 2, 10), date(2025, 1, 28))
    assert _taipei(_lichun_bounds(2024)[1]).date() < first
    assert _taipei(_lichun_bounds(2025)[0]).date() > last
    clocks = [
        datetime.combine(first, datetime.min.time()),
        local(2024, 8, 1, 12, 0),
        datetime.combine(last, datetime.min.time()).replace(hour=22, minute=59),
    ]
    for clock in clocks:
        result = resolve(calendar_service, clock)
        assert result.year_pillar == gz("甲辰"), clock
        assert result.year_pillar_by_boundary.lunar_new_year == gz("甲辰"), clock


# --- Range ends (spec Edge Cases) -----------------------------------------------------


def test_range_start_is_before_the_1900_lichun(
    calendar_service: CalendarService,
) -> None:
    result = resolve(calendar_service, local(1900, 1, 1, 0, 0))
    assert result.year_pillar == gz("己亥")
    assert result.year_pillar is not None and result.year_pillar.index == 35
    assert result.is_after_lichun is False


def test_range_end_late_zi_moves_into_the_2101_buffer(
    calendar_service: CalendarService,
) -> None:
    row = sexagenary_cases()["edge_2100_12_31_2330"]
    result = resolve(calendar_service, _clock(row))
    assert result.moment.instant_utc == datetime(2100, 12, 31, 15, 30, tzinfo=UTC)
    assert result.judgment_date == date(2100, 12, 31)
    assert result.effective_date == date(2101, 1, 1)
    assert shichen_of(result).late_zi_advanced is True
    assert result.day_pillar == gz(row["day_pillar"])
    assert as_lunar(result.lunar_date_effective) == Lunar(2100, 12, False, 2)
