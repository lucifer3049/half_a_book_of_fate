"""T100: whole-chart invariants of US1 #4, #5 (FR-041, FR-048).

- US1 #4: changing only the gender changes only the Dayun direction (and its
  direction evidence), the Dayun sequence, Qiyun and Jiaoyun, the Xiaoyun, and the
  Liunian attribution (segments, change-year flag); every other field of the chart —
  pillars, per-pillar fields, whole-chart structure, Geju, boundary-flag extensions —
  and the calendar result are field-for-field identical. Gender takes part in nothing
  else: `meta` differs only in `gender`.
- Liunian (FR-028, FR-029, FR-034, FR-048): each chart lists every year from the
  Lichun year of birth through the end year of its own 10th Dayun step, ascending,
  without gaps or duplicates. The end year follows Qiyun, so the two genders may list
  a different number of years (no equal-length assumption). Every year listed in
  both charts is identical apart from `segments` and `is_change_year`. §18.1 is pinned
  with literals: male 1990–2097 (108 years), female 1990–2093 (104 years).
- The Liunian checks are themselves mutation-tested: dropping, duplicating, swapping
  or editing a year must make them fail.
- US1 #5: the result lists the complete applied settings (five calendar settings and
  all 20 BaZi settings, defaults included, never null), the BaZi and calendar rule
  versions, the version summary code, material version `2.10.0` and the fixed
  `TRADITIONAL_CULTURE_REFERENCE` notice.

Synthetic inputs only; charts go through `BaziService.chart()`.
"""

from __future__ import annotations

import dataclasses
from typing import Final

import pytest

from hbof.bazi.application.service import BaziService, build_bazi_service
from hbof.bazi.domain.codes import DayunDirection, Gender
from hbof.bazi.domain.models import (
    BaziChartInput,
    BaziChartResult,
    BaziRuleSettings,
    DayunTimeline,
    LiunianEntry,
)
from hbof.calendar import (
    BirthMomentInput,
    CalendarService,
    GregorianDateParts,
    MinuteTime,
)

MOMENTS: Final = {
    # Material §18.1 (庚 yang year: male forward, female backward).
    "demo": BirthMomentInput(
        calendar="gregorian",
        gregorian_date=GregorianDateParts(1990, 5, 15),
        time=MinuteTime(hour=10, minute=30),
        timezone="Asia/Taipei",
    ),
    # Synthetic 癸卯 yin year before the 2024 立春 (male backward, female forward).
    "yin-year": BirthMomentInput(
        calendar="gregorian",
        gregorian_date=GregorianDateParts(2024, 2, 3),
        time=MinuteTime(hour=12, minute=0),
        timezone="Asia/Taipei",
    ),
}
# Lichun year of birth (FR-034), literal: 1990-05-15 is after the 1990 立春
# (1990-02-04); 2024-02-03 12:00 Asia/Taipei is before the 2024 立春
# (2024-02-04 16:27 Asia/Taipei), so it belongs to the 癸卯 year 2023.
LICHUN_YEAR: Final = {"demo": 1990, "yin-year": 2023}
# §18.1 Liunian ranges, hand-derived from the spec US3 Jiaoyun literals
# (`DEMO_QIYUN_MALE` 1997-08-26, `DEMO_QIYUN_FEMALE` 1993-06-25 / 06-24 in
# `tests/reference/bazi_material_cases.py`): step 10 starts 90 years after step 1
# and ends 10 years later — male 1997 + 90 = 2087 → 2097, female 1993 + 90 = 2083
# → 2093; both start at the Lichun year 1990.
DEMO_LIUNIAN: Final = {"male": (1990, 2097, 108), "female": (1990, 2093, 104)}
BAZI_SETTINGS: Final = {
    "default": None,
    "extended": {"shensha_set": "extended", "xiaoyun": "after_hour_pillar"},
}


@pytest.fixture(scope="module")
def service(calendar_service: CalendarService) -> BaziService:
    return build_bazi_service(calendar_service)


def _chart(
    service: BaziService,
    moment: BirthMomentInput,
    gender: str,
    settings: dict[str, object] | None,
) -> BaziChartResult:
    result = service.chart(
        BaziChartInput(moment=moment, gender=gender, bazi_settings=settings)
    )
    assert result.result_kind == "chart"
    assert result.chart is not None
    return result


@pytest.mark.parametrize("settings_name", BAZI_SETTINGS)
@pytest.mark.parametrize("moment_name", MOMENTS)
def test_gender_changes_only_dayun_and_liunian_attribution(
    service: BaziService, moment_name: str, settings_name: str
) -> None:
    moment = MOMENTS[moment_name]
    settings = BAZI_SETTINGS[settings_name]
    male = _chart(service, moment, "male", settings)
    female = _chart(service, moment, "female", settings)
    assert male.chart is not None and female.chart is not None

    # Calendar result and every section outside the direction are identical.
    assert male.calendar == female.calendar
    assert (
        dataclasses.replace(
            female.chart,
            dayun=male.chart.dayun,
            liunian=male.chart.liunian,
            xiaoyun=male.chart.xiaoyun,
        )
        == male.chart
    )
    # Meta differs only in the gender.
    assert dataclasses.replace(female.meta, gender=Gender.MALE) == male.meta
    assert female.meta.gender is Gender.FEMALE

    # Xiaoyun (FR-082): both start one step from the hour pillar, in opposite order.
    if male.chart.xiaoyun is not None and female.chart.xiaoyun is not None:
        first = {male.chart.xiaoyun[0].ganzhi, female.chart.xiaoyun[0].ganzhi}
        assert len(first) == 2

    # Dayun: direction flips; the evidence keeps every non-gender input.
    male_dayun, female_dayun = male.chart.dayun, female.chart.dayun
    assert male_dayun is not None and female_dayun is not None
    assert {male_dayun.direction, female_dayun.direction} == {
        DayunDirection.FORWARD,
        DayunDirection.BACKWARD,
    }
    assert (
        dataclasses.replace(female_dayun.direction_basis, gender=Gender.MALE)
        == male_dayun.direction_basis
    )
    assert [s.ganzhi for s in male_dayun.steps] != [
        s.ganzhi for s in female_dayun.steps
    ]

    # Liunian: each chart covers its own range; shared years differ only in the
    # Dayun attribution.
    assert male.chart.liunian is not None and female.chart.liunian is not None
    lichun_year = LICHUN_YEAR[moment_name]
    check_liunian_range(male.chart.liunian, male_dayun, lichun_year)
    check_liunian_range(female.chart.liunian, female_dayun, lichun_year)
    check_shared_years(male.chart.liunian, female.chart.liunian)


def step_10_end_year(dayun: DayunTimeline) -> int:
    assert len(dayun.steps) == 10
    end = dayun.steps[9].year_range.end
    assert end.is_unique
    assert end.earliest == end.latest
    return end.latest


def check_liunian_range(
    liunian: tuple[LiunianEntry, ...], dayun: DayunTimeline, lichun_year: int
) -> None:
    """FR-034: Lichun year of birth through the 10th step's end year, inclusive."""
    years = [entry.year for entry in liunian]
    # One comparison covers first and last year, order, gaps and duplicates.
    assert years == list(range(lichun_year, step_10_end_year(dayun) + 1))


def check_shared_years(
    male: tuple[LiunianEntry, ...], female: tuple[LiunianEntry, ...]
) -> None:
    """Every year listed by both genders is equal apart from the Dayun attribution."""
    female_by_year = {entry.year: entry for entry in female}
    shared = [entry for entry in male if entry.year in female_by_year]
    assert len(shared) == min(len(male), len(female))
    for entry in shared:
        other = female_by_year[entry.year]
        assert (
            dataclasses.replace(
                other,
                segments=entry.segments,
                is_change_year=entry.is_change_year,
            )
            == entry
        )


@pytest.mark.parametrize("gender", DEMO_LIUNIAN)
def test_demo_liunian_ranges_are_literal(service: BaziService, gender: str) -> None:
    result = _chart(service, MOMENTS["demo"], gender, None)
    assert result.chart is not None
    assert result.chart.liunian is not None
    first, last, count = DEMO_LIUNIAN[gender]
    years = [entry.year for entry in result.chart.liunian]
    assert (years[0], years[-1], len(years)) == (first, last, count)
    assert years == list(range(first, last + 1))


def _drop_last(entries: list[LiunianEntry]) -> list[LiunianEntry]:
    return entries[:-1]


def _drop_first(entries: list[LiunianEntry]) -> list[LiunianEntry]:
    return entries[1:]


def _drop_middle(entries: list[LiunianEntry]) -> list[LiunianEntry]:
    return entries[:50] + entries[51:]


def _repeat_year(entries: list[LiunianEntry]) -> list[LiunianEntry]:
    return entries[:50] + [entries[49]] + entries[50:-1]


def _swap_years(entries: list[LiunianEntry]) -> list[LiunianEntry]:
    return entries[:50] + [entries[51], entries[50]] + entries[52:]


def _append_year(entries: list[LiunianEntry]) -> list[LiunianEntry]:
    return [*entries, dataclasses.replace(entries[-1], year=entries[-1].year + 1)]


RANGE_MUTATIONS: Final = {
    "drop-last": _drop_last,
    "drop-first": _drop_first,
    "drop-middle": _drop_middle,
    "repeat-year": _repeat_year,
    "swap-years": _swap_years,
    "append-year": _append_year,
}


@pytest.mark.parametrize("mutation", RANGE_MUTATIONS)
@pytest.mark.parametrize("gender", ["male", "female"])
def test_liunian_range_check_catches_mutations(
    service: BaziService, gender: str, mutation: str
) -> None:
    """Mutation check: the unmodified result passes, every mutant fails."""
    result = _chart(service, MOMENTS["demo"], gender, None)
    assert result.chart is not None
    assert result.chart.liunian is not None and result.chart.dayun is not None
    liunian, dayun = result.chart.liunian, result.chart.dayun
    check_liunian_range(liunian, dayun, LICHUN_YEAR["demo"])
    mutant = tuple(RANGE_MUTATIONS[mutation](list(liunian)))
    assert mutant != liunian
    with pytest.raises(AssertionError):
        check_liunian_range(mutant, dayun, LICHUN_YEAR["demo"])
    # The literal §18.1 range catches the same mutants independently.
    first, last, count = DEMO_LIUNIAN[gender]
    years = [entry.year for entry in mutant]
    assert (years[0], years[-1], len(years), years) != (
        first,
        last,
        count,
        list(range(first, last + 1)),
    )


@pytest.mark.parametrize(
    "field",
    ["ganzhi", "stem_ten_god", "hidden_stem_ten_gods", "virtual_age", "natal_events"],
)
def test_shared_year_check_catches_field_changes(
    service: BaziService, field: str
) -> None:
    """Mutation check: any non-attribution field change in a shared year fails."""
    male = _chart(service, MOMENTS["demo"], "male", None).chart
    female = _chart(service, MOMENTS["demo"], "female", None).chart
    assert male is not None and female is not None
    assert male.liunian is not None and female.liunian is not None
    check_shared_years(male.liunian, female.liunian)
    donor = male.liunian[1]
    target = female.liunian[40]
    assert getattr(donor, field) != getattr(target, field)
    edited = dataclasses.replace(target, **{field: getattr(donor, field)})
    mutant = (*female.liunian[:40], edited, *female.liunian[41:])
    with pytest.raises(AssertionError):
        check_shared_years(male.liunian, mutant)
    # A shared year dropped from one side is caught by the range check instead.
    assert female.dayun is not None
    with pytest.raises(AssertionError):
        check_liunian_range(
            female.liunian[:50] + female.liunian[51:], female.dayun, LICHUN_YEAR["demo"]
        )


@pytest.mark.parametrize("settings_name", BAZI_SETTINGS)
def test_settings_applied_versions_and_notice_are_complete(
    service: BaziService, settings_name: str
) -> None:
    result = _chart(service, MOMENTS["demo"], "female", BAZI_SETTINGS[settings_name])
    applied = result.meta.settings_applied
    names = {field.name for field in dataclasses.fields(BaziRuleSettings)}
    assert len(names) == 20
    assert all(getattr(applied, name) is not None for name in names)
    for name, value in (BAZI_SETTINGS[settings_name] or {}).items():
        assert getattr(applied, name).value == value
    assert result.meta.bazi_rule_version == "1.5.0"
    assert len(result.meta.bazi_version_summary_code) == 64
    assert result.meta.material_version == "2.10.0"
    assert [code.value for code in result.meta.notice_codes] == [
        "TRADITIONAL_CULTURE_REFERENCE"
    ]
    assert result.meta.calendar_rule == result.calendar.rule
    calendar_settings = result.calendar.settings_applied
    # Five calendar settings, BaZi defaults filled in explicitly (FR-003).
    assert (
        calendar_settings.year_boundary.value,
        calendar_settings.late_zi_day.value,
        calendar_settings.late_zi_hour_stem_basis.value,
        calendar_settings.true_solar_time.value,
        calendar_settings.lunar_table_basis.value,
    ) == ("lichun", "advance", "follow_day_pillar", "off", "utc_plus_8")
