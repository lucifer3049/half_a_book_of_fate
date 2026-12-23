"""T105: four pillars, both year boundaries and lunar dates on the service (US2).

FR-010, FR-015–FR-020, FR-027, FR-028; data-model §2.7, §2.8, §2.12, §2.14; research
R-07; spec Clarifications 2026-12-13 (late-zi hour stem basis, lunar lookup by the
effective local date).

The service runs on the synthetic events provider (`fakes.py`), so these tests need no
ephemeris and check the *rules and the wiring*:

- the `late_zi_day` × `late_zi_hour_stem_basis` matrix of data-model §2.8 (day-pillar
  day and hour-stem day, FR-019);
- the month stem always comes from the 立春-boundary year stem, even with
  `year_boundary = lunar_new_year` (FR-016);
- both year pillars are listed (FR-015), the top-level one follows the setting;
- original and effective lunar dates are looked up by the local judgment / effective
  date in the UTC+8 table (FR-010, FR-019), including 除夕 late zi;
- `settings_applied` and `rule.version_summary_code` (FR-027);
- the five `evidence` fields (FR-028, data-model §2.12);
- no 藏干, 十神, 納音, 長生, 大運 or 紫微 fields (FR-020).

Expected values: literal pillars (五虎遁, 五鼠遁, day anchor; ba-zi material §6) and,
for synthetic lunar dates and 立春 instants, an independent full-range construction
from the same synthetic events (`build_lunar_months` + `LunarCalendar`, verified in
tasks T053–T059) — never the service under test.
"""

from __future__ import annotations

import dataclasses
from collections.abc import Iterator, Mapping
from datetime import UTC, date, datetime, time, timedelta
from typing import Any, Final

import pytest

from hbof.calendar import (
    BirthMomentInput,
    CalendarResult,
    CalendarRuleSettings,
    CalendarRuleSettingsInput,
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
from hbof.calendar.application.service import CalendarTables, RuleFacts
from hbof.calendar.domain.lunar_builder import PrincipalTermInstant, build_lunar_months
from hbof.calendar.domain.lunar_calendar import LunarCalendar
from hbof.calendar.domain.models import (
    DayPillarAnchor,
    JudgmentBasis,
    LunarMonthSource,
    ZiPart,
)
from tests.unit.calendar.fakes import (
    SyntheticEventsProvider,
    synthetic_new_moons,
    synthetic_solar_terms,
)

STEMS: Final = "甲乙丙丁戊己庚辛壬癸"
BRANCHES: Final = "子丑寅卯辰巳午未申酉戌亥"
SIXTY: Final = (
    "甲子 乙丑 丙寅 丁卯 戊辰 己巳 庚午 辛未 壬申 癸酉 "
    "甲戌 乙亥 丙子 丁丑 戊寅 己卯 庚辰 辛巳 壬午 癸未 "
    "甲申 乙酉 丙戌 丁亥 戊子 己丑 庚寅 辛卯 壬辰 癸巳 "
    "甲午 乙未 丙申 丁酉 戊戌 己亥 庚子 辛丑 壬寅 癸卯 "
    "甲辰 乙巳 丙午 丁未 戊申 己酉 庚戌 辛亥 壬子 癸丑 "
    "甲寅 乙卯 丙辰 丁巳 戊午 己未 庚申 辛酉 壬戌 癸亥"
).split()

DAY: Final = date(2024, 6, 18)  # 癸丑 day (sexagenary_cases.csv us2_4_2259)
NEXT_DAY: Final = date(2024, 6, 19)  # 甲寅 day (sexagenary_cases.csv us2_4_0000)


def local(year: int, month: int, day: int, hour: int, minute: int) -> datetime:
    """A naive local clock reading (the input's wall-clock time)."""
    return datetime.combine(date(year, month, day), time(hour, minute))


def gz(label: str) -> GanZhi:
    return GanZhi(
        stem=STEMS.index(label[0]),
        branch=BRANCHES.index(label[1]),
        index=SIXTY.index(label),
    )


def year_gz(year: int) -> GanZhi:
    """ba-zi material §6.3: (year − 4) mod 60."""
    return gz(SIXTY[(year - 4) % 60])


# --- Synthetic service and its independent reference ----------------------------------


@pytest.fixture(scope="module")
def service() -> CalendarService:
    return CalendarService(
        tables=CalendarTables(SyntheticEventsProvider()),
        rule_facts=RuleFacts(
            tzdb_version="2026f",
            ephemeris_sha256="0" * 64,
            astronomy_engine="synthetic",
            lunar_override_table_version="test.0",
        ),
    )


@pytest.fixture(scope="module")
def reference_calendar() -> LunarCalendar:
    """The whole synthetic range in one table, built without the service."""
    terms = [
        PrincipalTermInstant(longitude_deg=t.longitude_deg, instant_utc=t.instant_utc)
        for year in range(2018, 2031)
        for t in synthetic_solar_terms(year)
        if t.longitude_deg % 30 == 0
    ]
    first, last = terms[11].instant_utc, terms[-1].instant_utc  # 冬至 2018, 冬至 2030
    moons = synthetic_new_moons(first - timedelta(days=40), last + timedelta(days=40))
    return LunarCalendar(
        build_lunar_months(new_moons_utc=moons, principal_terms=terms[11:])
    )


def synthetic_lichun_minute(year: int) -> datetime:
    """The synthetic 立春 of `year`, rounded half-up to the minute (R-08)."""
    exact = synthetic_solar_terms(year)[2].instant_utc
    assert exact.utcoffset() == timedelta(0)
    return (exact + timedelta(seconds=30)).replace(second=0, microsecond=0)


def resolve(
    service: CalendarService,
    clock: datetime,
    timezone: str = "Asia/Taipei",
    settings: CalendarRuleSettingsInput | Mapping[str, object] | None = None,
) -> CalendarResult:
    return service.resolve_birth_moment(
        BirthMomentInput(
            calendar="gregorian",
            gregorian_date=GregorianDateParts(clock.year, clock.month, clock.day),
            time=MinuteTime(hour=clock.hour, minute=clock.minute),
            timezone=timezone,
            settings=settings,
        )
    )


def shichen_of(result: CalendarResult) -> ShichenResult:
    assert result.shichen is not None, "shichen missing"
    return result.shichen


def pillars(result: CalendarResult) -> tuple[GanZhi, GanZhi, GanZhi, GanZhi]:
    year, month = result.year_pillar, result.month_pillar
    day, hour = result.day_pillar, result.hour_pillar
    assert year is not None, "year pillar missing"
    assert month is not None, "month pillar missing"
    assert day is not None, "day pillar missing"
    assert hour is not None, "hour pillar missing"
    return year, month, day, hour


def lunar_dates(result: CalendarResult) -> tuple[LunarDate, LunarDate]:
    original, effective = result.lunar_date_original, result.lunar_date_effective
    assert original is not None, "original lunar date missing"
    assert effective is not None, "effective lunar date missing"
    return original, effective


# --- Late-zi matrix (data-model §2.8, FR-019) -----------------------------------------

#: 2024-06-18 23:30 Asia/Taipei: (late_zi_day, basis) -> (day pillar, hour pillar,
#: effective date, hour-stem day). 癸丑 day → 五鼠遁 戊癸 → 壬子; 甲寅 day → 甲子.
MATRIX: Final = [
    ("advance", "follow_day_pillar", "甲寅", "甲子", NEXT_DAY, NEXT_DAY),
    ("advance", "next_day", "甲寅", "甲子", NEXT_DAY, NEXT_DAY),
    ("advance", "original_day", "甲寅", "壬子", NEXT_DAY, DAY),
    ("no_advance", "follow_day_pillar", "癸丑", "壬子", DAY, DAY),
    ("no_advance", "next_day", "癸丑", "甲子", DAY, NEXT_DAY),
    ("no_advance", "original_day", "癸丑", "壬子", DAY, DAY),
]


@pytest.mark.parametrize(
    ("late_zi_day", "basis", "day", "hour", "effective", "stem_day"), MATRIX
)
def test_late_zi_matrix(
    service: CalendarService,
    reference_calendar: LunarCalendar,
    late_zi_day: str,
    basis: str,
    day: str,
    hour: str,
    effective: date,
    stem_day: date,
) -> None:
    result = resolve(
        service,
        local(2024, 6, 18, 23, 30),
        settings={"late_zi_day": late_zi_day, "late_zi_hour_stem_basis": basis},
    )
    shichen = shichen_of(result)
    assert shichen.code is ShichenCode.LATE_ZI
    assert shichen.branch == 0
    assert shichen.zi_part is ZiPart.LATE
    assert shichen.judgment_basis is JudgmentBasis.LOCAL_STANDARD
    assert shichen.judgment_local == local(2024, 6, 18, 23, 30)
    assert shichen.judgment_date == DAY
    assert shichen.late_zi_advanced is (late_zi_day == "advance")
    assert shichen.effective_date == effective
    assert shichen.hour_stem_basis_day == stem_day

    _, month_pillar, day_pillar, hour_pillar = pillars(result)
    assert day_pillar == gz(day)
    assert hour_pillar == gz(hour)
    assert month_pillar == gz("庚午")  # 甲辰 year, 午 month (芒種 … 小暑)
    assert result.judgment_date == DAY
    assert result.effective_date == effective
    assert result.evidence.late_zi_advanced is (late_zi_day == "advance")

    original, effective_lunar = lunar_dates(result)
    assert original == reference_calendar.to_lunar(DAY)
    assert effective_lunar == reference_calendar.to_lunar(effective)


@pytest.mark.parametrize(("late_zi_day", "basis"), [row[:2] for row in MATRIX])
def test_settings_do_not_touch_other_shichen(
    service: CalendarService, late_zi_day: str, basis: str
) -> None:
    result = resolve(
        service,
        local(2024, 6, 18, 12, 0),
        settings={"late_zi_day": late_zi_day, "late_zi_hour_stem_basis": basis},
    )
    shichen = shichen_of(result)
    assert shichen.code is ShichenCode.WU
    assert shichen.zi_part is None
    assert shichen.late_zi_advanced is False
    assert shichen.effective_date == DAY
    assert shichen.hour_stem_basis_day == DAY
    _, _, day_pillar, hour_pillar = pillars(result)
    assert day_pillar == gz("癸丑")
    assert hour_pillar == gz("戊午")  # 五鼠遁: 戊癸 day → 壬子 … 戊午


def test_early_zi_uses_its_own_day(service: CalendarService) -> None:
    result = resolve(service, local(2024, 6, 19, 0, 30))
    shichen = shichen_of(result)
    assert shichen.code is ShichenCode.EARLY_ZI
    assert shichen.zi_part is ZiPart.EARLY
    assert shichen.effective_date == NEXT_DAY
    _, _, day_pillar, hour_pillar = pillars(result)
    assert day_pillar == gz("甲寅")
    assert hour_pillar == gz("甲子")


# --- Year boundaries and month stem (FR-015, FR-016) ----------------------------------


@pytest.mark.parametrize("boundary", ["lichun", "lunar_new_year"])
def test_month_stem_follows_the_lichun_year_after_lunar_new_year(
    service: CalendarService, reference_calendar: LunarCalendar, boundary: str
) -> None:
    # 2023-02-01 12:00 Taipei: after the synthetic 2023 正月初一, before the synthetic
    # 2023 立春 (02-03 05:33Z): lichun year 2022 (壬寅), 丑 month → 五虎遁 丁壬 → 癸丑.
    civil = date(2023, 2, 1)
    lunar_year = reference_calendar.to_lunar(civil).lunar_year
    assert lunar_year == 2023  # the case is meaningful only if the two years differ
    result = resolve(
        service, local(2023, 2, 1, 12, 0), settings={"year_boundary": boundary}
    )
    year_pillar, month_pillar, _, _ = pillars(result)
    assert result.is_after_lichun is False
    assert month_pillar == gz("癸丑")
    assert result.year_pillar_by_boundary.lichun == gz("壬寅")
    assert result.year_pillar_by_boundary.lunar_new_year == year_gz(lunar_year)
    expected_top = gz("壬寅") if boundary == "lichun" else year_gz(lunar_year)
    assert year_pillar == expected_top
    assert result.settings_applied.year_boundary is YearBoundary(boundary)


@pytest.mark.parametrize("boundary", ["lichun", "lunar_new_year"])
def test_month_stem_follows_the_lichun_year_before_lunar_new_year(
    service: CalendarService, reference_calendar: LunarCalendar, boundary: str
) -> None:
    # 2024-02-07 12:00 Taipei: after the synthetic 2024 立春 (02-03 11:22Z), before the
    # synthetic 2024 正月初一 (02-10): lichun year 甲辰, lunar year 癸卯, 寅 month →
    # 五虎遁 甲己 → 丙寅 (never 甲寅 from the lunar year stem 癸).
    lunar_year = reference_calendar.to_lunar(date(2024, 2, 7)).lunar_year
    assert lunar_year == 2023
    result = resolve(
        service, local(2024, 2, 7, 12, 0), settings={"year_boundary": boundary}
    )
    year_pillar, month_pillar, _, _ = pillars(result)
    assert result.is_after_lichun is True
    assert month_pillar == gz("丙寅")
    assert result.year_pillar_by_boundary.lichun == gz("甲辰")
    assert result.year_pillar_by_boundary.lunar_new_year == gz("癸卯")
    assert year_pillar == (gz("甲辰") if boundary == "lichun" else gz("癸卯"))


def test_both_year_pillars_do_not_depend_on_the_setting(
    service: CalendarService,
) -> None:
    clock = local(2024, 2, 7, 12, 0)
    lichun = resolve(service, clock, settings={"year_boundary": "lichun"})
    lunar = resolve(service, clock, settings={"year_boundary": "lunar_new_year"})
    assert lichun.year_pillar_by_boundary == lunar.year_pillar_by_boundary
    assert lichun.month_pillar == lunar.month_pillar
    assert lichun.day_pillar == lunar.day_pillar
    assert lichun.hour_pillar == lunar.hour_pillar
    assert lichun.year_pillar != lunar.year_pillar


# --- 除夕 late zi: lunar year boundary moves with the effective date (FR-015) ---------


@pytest.mark.parametrize(
    ("late_zi_day", "effective", "lunar_year"),
    [("advance", date(2024, 2, 10), 2024), ("no_advance", date(2024, 2, 9), 2023)],
)
def test_chuxi_late_zi_lunar_year(
    service: CalendarService,
    reference_calendar: LunarCalendar,
    late_zi_day: str,
    effective: date,
    lunar_year: int,
) -> None:
    new_year = reference_calendar.year_months(2024)[0].start_date
    assert new_year == date(2024, 2, 10)  # the synthetic 2024 正月初一
    result = resolve(
        service,
        local(2024, 2, 9, 23, 30),
        settings={"late_zi_day": late_zi_day, "year_boundary": "lunar_new_year"},
    )
    original, effective_lunar = lunar_dates(result)
    assert original == reference_calendar.to_lunar(date(2024, 2, 9))
    assert original.lunar_year == 2023
    assert effective_lunar == reference_calendar.to_lunar(effective)
    assert effective_lunar.lunar_year == lunar_year
    assert result.year_pillar_by_boundary.lunar_new_year == year_gz(lunar_year)
    assert result.year_pillar == year_gz(lunar_year)
    assert result.year_pillar_by_boundary.lichun == gz("甲辰")
    expected_new_year = reference_calendar.year_months(lunar_year)[0].start_date
    assert result.evidence.lunar_new_year_date == expected_new_year


# --- Lunar dates by the local date (FR-010, FR-019) -----------------------------------


def test_lunar_dates_follow_the_local_date_not_taipei(
    service: CalendarService, reference_calendar: LunarCalendar
) -> None:
    # 2024-06-18 22:00 New York (EDT, standard 21:00) is 2024-06-19 10:00 in Taipei.
    result = resolve(service, local(2024, 6, 18, 22, 0), "America/New_York")
    original, effective = lunar_dates(result)
    assert original == reference_calendar.to_lunar(DAY)
    assert effective == original
    assert original != reference_calendar.to_lunar(NEXT_DAY)
    assert shichen_of(result).code is ShichenCode.HAI  # standard 21:00
    _, _, day_pillar, _ = pillars(result)
    assert day_pillar == gz("癸丑")


def test_shichen_uses_local_standard_time_under_dst(
    service: CalendarService, reference_calendar: LunarCalendar
) -> None:
    # 2024-06-19 00:30 New York (EDT) is standard 2024-06-18 23:30: late zi of 06-18.
    result = resolve(service, local(2024, 6, 19, 0, 30), "America/New_York")
    shichen = shichen_of(result)
    assert shichen.code is ShichenCode.LATE_ZI
    assert shichen.judgment_local == local(2024, 6, 18, 23, 30)
    assert shichen.judgment_date == DAY
    assert shichen.effective_date == NEXT_DAY
    original, effective = lunar_dates(result)
    assert original == reference_calendar.to_lunar(DAY)
    assert effective == reference_calendar.to_lunar(NEXT_DAY)


def test_no_late_zi_means_equal_original_and_effective(
    service: CalendarService,
) -> None:
    result = resolve(service, local(2024, 6, 18, 12, 0))
    original, effective = lunar_dates(result)
    assert original == effective
    assert result.judgment_date == result.effective_date == DAY
    assert original.table_basis is LunarTableBasis.UTC_PLUS_8


# --- settings_applied and the rule manifest (FR-027) ----------------------------------


def test_defaults_are_applied_and_listed(service: CalendarService) -> None:
    result = resolve(service, local(2024, 6, 18, 12, 0))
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
    assert result.rule.calendar_rule_version == "1.0.1"


def test_explicit_settings_are_applied_and_listed(service: CalendarService) -> None:
    result = resolve(
        service,
        local(2024, 6, 18, 23, 30),
        settings=CalendarRuleSettingsInput(
            year_boundary="lunar_new_year",
            late_zi_day="no_advance",
            late_zi_hour_stem_basis="next_day",
        ),
    )
    assert result.settings_applied == CalendarRuleSettings(
        year_boundary=YearBoundary.LUNAR_NEW_YEAR,
        late_zi_day=LateZiDay.NO_ADVANCE,
        late_zi_hour_stem_basis=LateZiHourStemBasis.NEXT_DAY,
        true_solar_time=TrueSolarTime.OFF,
        lunar_table_basis=LunarTableBasis.UTC_PLUS_8,
    )
    assert (
        result.rule.version_summary_code
        == "1.0.1|YB:LUNAR_NEW_YEAR|LZ:NO_ADVANCE|LZS:NEXT_DAY|TST:OFF|LT:UTC8"
    )
    _, _, day_pillar, hour_pillar = pillars(result)
    assert day_pillar == gz("癸丑")
    assert hour_pillar == gz("甲子")


# --- Evidence (FR-028, data-model §2.12) ----------------------------------------------


@pytest.mark.parametrize(
    ("clock", "advanced", "effective"),
    [
        (local(2024, 6, 18, 12, 0), False, DAY),
        (local(2024, 6, 18, 23, 30), True, NEXT_DAY),
    ],
)
def test_evidence_fields(
    service: CalendarService,
    reference_calendar: LunarCalendar,
    clock: datetime,
    advanced: bool,
    effective: date,
) -> None:
    result = resolve(service, clock)
    evidence = result.evidence
    assert [field.name for field in dataclasses.fields(evidence)] == [
        "lichun_instant_utc",
        "lunar_new_year_date",
        "late_zi_advanced",
        "lunar_month_source",
        "day_pillar_anchor",
    ]
    assert evidence.lichun_instant_utc == synthetic_lichun_minute(2024)
    lunar_year = reference_calendar.to_lunar(effective).lunar_year
    new_year = reference_calendar.year_months(lunar_year)[0].start_date
    assert evidence.lunar_new_year_date == new_year
    assert evidence.late_zi_advanced is advanced
    assert evidence.lunar_month_source is LunarMonthSource.ASTRONOMICAL
    assert evidence.day_pillar_anchor == DayPillarAnchor()
    assert evidence.day_pillar_anchor.date == date(1949, 10, 1)
    assert evidence.day_pillar_anchor.index == 0
    assert result.is_after_lichun is True
    assert synthetic_lichun_minute(2024) == datetime(2024, 2, 3, 11, 22, tzinfo=UTC)


# --- FR-020: no derived BaZi or Zi Wei fields -----------------------------------------

#: data-model §2.14, in order.
CALENDAR_RESULT_FIELDS: Final = [
    "input_calendar",
    "original_lunar_input",
    "data_quality_grade",
    "is_partial",
    "undetermined_fields",
    "moment",
    "true_solar_time",
    "shichen",
    "jie_interval",
    "is_after_lichun",
    "year_pillar",
    "year_pillar_by_boundary",
    "month_pillar",
    "day_pillar",
    "hour_pillar",
    "judgment_date",
    "effective_date",
    "lunar_date_original",
    "lunar_date_effective",
    "candidates",
    "boundary_flags",
    "limitations",
    "evidence",
    "settings_applied",
    "rule",
]
#: data-model §2.8, in order.
SHICHEN_RESULT_FIELDS: Final = [
    "code",
    "branch",
    "zi_part",
    "judgment_basis",
    "judgment_local",
    "judgment_date",
    "late_zi_advanced",
    "effective_date",
    "hour_stem_basis_day",
]
#: Fragments of 藏干, 十神, 納音, 十二長生, 大運 / 小運 and 紫微 field names (FR-020).
FORBIDDEN_FRAGMENTS: Final = (
    "hidden",
    "canggan",
    "cang_gan",
    "ten_god",
    "shishen",
    "shi_shen",
    "nayin",
    "na_yin",
    "changsheng",
    "chang_sheng",
    "life_stage",
    "twelve",
    "luck",
    "dayun",
    "da_yun",
    "decade",
    "ziwei",
    "zi_wei",
    "palace",
    "main_star",
    "sihua",
    "si_hua",
)


def _keys(value: Any) -> Iterator[str]:
    if isinstance(value, Mapping):
        mapping: Mapping[Any, Any] = value
        for key, item in mapping.items():
            yield str(key)
            yield from _keys(item)
    elif isinstance(value, list | tuple):
        sequence: list[Any] | tuple[Any, ...] = value
        for item in sequence:
            yield from _keys(item)


def test_result_has_exactly_the_calendar_fields(service: CalendarService) -> None:
    result = resolve(service, local(2024, 6, 18, 23, 30))
    names = [field.name for field in dataclasses.fields(result)]
    assert names == CALENDAR_RESULT_FIELDS
    shichen = shichen_of(result)
    assert [field.name for field in dataclasses.fields(shichen)] == (
        SHICHEN_RESULT_FIELDS
    )
    assert [field.name for field in dataclasses.fields(GanZhi)] == [
        "stem",
        "branch",
        "index",
    ]
    keys = set(_keys(dataclasses.asdict(result)))
    offending = sorted(
        key for key in keys for fragment in FORBIDDEN_FRAGMENTS if fragment in key
    )
    assert offending == []
