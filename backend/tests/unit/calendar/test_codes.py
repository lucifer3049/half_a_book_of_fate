"""Code tables and GanZhi invariants (tasks T021; data-model §0, §1, §2.7; SPEC-010).

Every expected value below is a literal table transcribed from data-model §1.1 / §1.2
(which cite `專案素材/li-fa-he-xin.md` §2.3, §2.6, §3.1) or from the OpenAPI contract;
none of them is produced by the code under test.
"""

from __future__ import annotations

import json
from enum import StrEnum
from pathlib import Path
from typing import Any

import pytest

from hbof.calendar.domain.models import (
    BirthMomentInput,
    BoundaryFlagCode,
    CandidateCondition,
    DataQualityGrade,
    GanZhi,
    GregorianDateParts,
    InputCalendar,
    JudgmentBasis,
    LateZiDay,
    LateZiHourStemBasis,
    LimitationCode,
    LunarDateInput,
    LunarDateParts,
    LunarMonthSource,
    LunarTableBasis,
    MinuteTime,
    MomentKind,
    Occurrence,
    ShichenCode,
    ShichenTime,
    SolarTermCode,
    SolarTermKind,
    TrueSolarTime,
    TrueSolarTimeNotAppliedReason,
    UnknownTime,
    YearBoundary,
    ZiPart,
)

CONTRACT_PATH = (
    Path(__file__).resolve().parents[4]
    / "specs"
    / "001-calendar-foundation"
    / "contracts"
    / "openapi.json"
)

# data-model §1.1: (code, ecliptic longitude, kind, month branch a jie starts or None).
SOLAR_TERMS: tuple[tuple[str, int, str, int | None], ...] = (
    ("xiaohan", 285, "jie", 1),
    ("dahan", 300, "zhongqi", None),
    ("lichun", 315, "jie", 2),
    ("yushui", 330, "zhongqi", None),
    ("jingzhe", 345, "jie", 3),
    ("chunfen", 0, "zhongqi", None),
    ("qingming", 15, "jie", 4),
    ("guyu", 30, "zhongqi", None),
    ("lixia", 45, "jie", 5),
    ("xiaoman", 60, "zhongqi", None),
    ("mangzhong", 75, "jie", 6),
    ("xiazhi", 90, "zhongqi", None),
    ("xiaoshu", 105, "jie", 7),
    ("dashu", 120, "zhongqi", None),
    ("liqiu", 135, "jie", 8),
    ("chushu", 150, "zhongqi", None),
    ("bailu", 165, "jie", 9),
    ("qiufen", 180, "zhongqi", None),
    ("hanlu", 195, "jie", 10),
    ("shuangjiang", 210, "zhongqi", None),
    ("lidong", 225, "jie", 11),
    ("xiaoxue", 240, "zhongqi", None),
    ("daxue", 255, "jie", 0),
    ("dongzhi", 270, "zhongqi", None),
)

# data-model §1.2: (code, branch, start hour, end hour); intervals are [start, end).
SHICHEN: tuple[tuple[str, int, int, int], ...] = (
    ("late_zi", 0, 23, 24),
    ("early_zi", 0, 0, 1),
    ("chou", 1, 1, 3),
    ("yin", 2, 3, 5),
    ("mao", 3, 5, 7),
    ("chen", 4, 7, 9),
    ("si", 5, 9, 11),
    ("wu", 6, 11, 13),
    ("wei", 7, 13, 15),
    ("shen", 8, 15, 17),
    ("you", 9, 17, 19),
    ("xu", 10, 19, 21),
    ("hai", 11, 21, 23),
)

# data-model §2.7 / §0: (index, stem, branch); spot checks with their usual names.
GANZHI_SAMPLES: tuple[tuple[int, int, int], ...] = (
    (0, 0, 0),  # 甲子
    (1, 1, 1),  # 乙丑
    (2, 2, 2),  # 丙寅
    (10, 0, 10),  # 甲戌
    (12, 2, 0),  # 丙子
    (40, 0, 4),  # 甲辰 (2024 after lichun)
    (41, 1, 5),  # 乙巳
    (50, 0, 2),  # 甲寅
    (54, 4, 6),  # 戊午 (2000-01-01 day pillar)
    (59, 9, 11),  # 癸亥
)

# openapi.json enums, transcribed literally (order as in the contract).
BOUNDARY_FLAG_CODES = (
    "NEAR_JIE_TRANSITION",
    "NEAR_SHICHEN_BOUNDARY",
    "LATE_ZI_HOUR",
    "YEAR_BOUNDARY_DIFFERS",
    "DST_IN_EFFECT",
    "TRUE_SOLAR_TIME_SENSITIVE",
    "LEAP_MONTH",
    "LOCAL_LUNAR_TABLE_MAY_DIFFER",
)
LIMITATION_CODES = (
    "HOUR_UNKNOWN",
    "MINUTE_UNKNOWN",
    "LATE_ZI_ADVANCE_POSSIBLE",
    "TRANSITION_WITHIN_WINDOW",
    "TRUE_SOLAR_TIME_NOT_APPLIED",
    "HOUR_AMBIGUOUS_UNDER_DST",
    "DATE_AMBIGUOUS_UNDER_DST",
    "HISTORICAL_TZ_DATA_BASIS",
)


def _contract_schemas() -> dict[str, Any]:
    with CONTRACT_PATH.open(encoding="utf-8") as handle:
        document: dict[str, Any] = json.load(handle)
    schemas: dict[str, Any] = document["components"]["schemas"]
    return schemas


def _contract_enum(schema: str, prop: str | None) -> list[str]:
    node = _contract_schemas()[schema]
    if prop is not None:
        node = node["properties"][prop]
        if "enum" not in node:
            # Nullable enums are written as anyOf: [{enum}, {null}].
            node = next(branch for branch in node["anyOf"] if "enum" in branch)
    values: list[str] = node["enum"]
    return values


# --- SolarTermCode (data-model §1.1) -------------------------------------------------


def test_solar_term_codes_in_chronological_order() -> None:
    assert [code.value for code in SolarTermCode] == [row[0] for row in SOLAR_TERMS]


@pytest.mark.parametrize(("value", "longitude", "kind", "month_branch"), SOLAR_TERMS)
def test_solar_term_code_table(
    value: str, longitude: int, kind: str, month_branch: int | None
) -> None:
    code = SolarTermCode(value)
    assert code.longitude_deg == longitude
    assert code.kind == SolarTermKind(kind)
    assert code.month_branch == month_branch


def test_twelve_jie_start_each_month_branch_once() -> None:
    jie = [code for code in SolarTermCode if code.kind is SolarTermKind.JIE]
    assert len(jie) == 12
    assert sorted(
        code.month_branch for code in jie if code.month_branch is not None
    ) == list(range(12))


# --- ShichenCode (data-model §1.2) ---------------------------------------------------


def test_shichen_codes_in_table_order() -> None:
    assert [code.value for code in ShichenCode] == [row[0] for row in SHICHEN]


@pytest.mark.parametrize(("value", "branch", "start_hour", "end_hour"), SHICHEN)
def test_shichen_code_table(
    value: str, branch: int, start_hour: int, end_hour: int
) -> None:
    code = ShichenCode(value)
    assert code.branch == branch
    assert code.start_hour == start_hour
    assert code.end_hour == end_hour


def test_shichen_intervals_partition_the_day() -> None:
    covered = sorted(
        hour for code in ShichenCode for hour in range(code.start_hour, code.end_hour)
    )
    assert covered == list(range(24))


# --- GanZhi (data-model §0, §2.7) ----------------------------------------------------


@pytest.mark.parametrize(("index", "stem", "branch"), GANZHI_SAMPLES)
def test_ganzhi_from_index_samples(index: int, stem: int, branch: int) -> None:
    assert GanZhi.from_index(index) == GanZhi(stem=stem, branch=branch, index=index)


def test_ganzhi_invariant_holds_for_all_sixty() -> None:
    pillars = [GanZhi.from_index(index) for index in range(60)]
    for index, pillar in enumerate(pillars):
        assert pillar.index == index
        assert pillar.index % 10 == pillar.stem
        assert pillar.index % 12 == pillar.branch
    assert len({(pillar.stem, pillar.branch) for pillar in pillars}) == 60


@pytest.mark.parametrize(
    ("stem", "branch", "index"),
    [
        (0, 1, 0),  # branch disagrees with index
        (1, 0, 0),  # stem disagrees with index
        (0, 0, 60),  # index out of range
        (10, 0, 0),  # stem out of range
        (0, 12, 0),  # branch out of range
        (-1, -1, -1),
    ],
)
def test_ganzhi_rejects_inconsistent_or_out_of_range(
    stem: int, branch: int, index: int
) -> None:
    with pytest.raises(ValueError):
        GanZhi(stem=stem, branch=branch, index=index)


@pytest.mark.parametrize("index", [-1, 60, 61])
def test_ganzhi_from_index_rejects_out_of_range(index: int) -> None:
    with pytest.raises(ValueError):
        GanZhi.from_index(index)


def test_ganzhi_rejects_bool() -> None:
    with pytest.raises(TypeError):
        GanZhi.from_index(True)
    with pytest.raises(TypeError):
        GanZhi(stem=False, branch=0, index=0)


# --- Enum values match the OpenAPI contract -----------------------------------------


def test_boundary_flag_codes_match_literal_and_contract() -> None:
    assert tuple(code.value for code in BoundaryFlagCode) == BOUNDARY_FLAG_CODES
    assert list(BOUNDARY_FLAG_CODES) == _contract_enum("BoundaryFlag", "code")


def test_limitation_codes_match_literal_and_contract() -> None:
    assert tuple(code.value for code in LimitationCode) == LIMITATION_CODES
    assert list(LIMITATION_CODES) == _contract_enum("Limitation", "code")


@pytest.mark.parametrize(
    ("enum_type", "schema", "prop"),
    [
        (SolarTermCode, "SolarTermCode", None),
        (SolarTermKind, "SolarTerm", "kind"),
        (ShichenCode, "ShichenResult", "code"),
        (ZiPart, "ShichenResult", "zi_part"),
        (JudgmentBasis, "ShichenResult", "judgment_basis"),
        (YearBoundary, "CalendarRuleSettings", "year_boundary"),
        (LateZiDay, "CalendarRuleSettings", "late_zi_day"),
        (LateZiHourStemBasis, "CalendarRuleSettings", "late_zi_hour_stem_basis"),
        (TrueSolarTime, "CalendarRuleSettings", "true_solar_time"),
        (LunarTableBasis, "CalendarRuleSettings", "lunar_table_basis"),
        (MomentKind, "NormalizedMoment", "kind"),
        (Occurrence, "Occurrence", None),
        (InputCalendar, "CalendarResult", "input_calendar"),
        (DataQualityGrade, "CalendarResult", "data_quality_grade"),
        (LunarMonthSource, "LunarMonth", "source"),
        (CandidateCondition, "CandidateSet", "condition"),
        (
            TrueSolarTimeNotAppliedReason,
            "TrueSolarTimeCorrection",
            "not_applied_reason",
        ),
    ],
)
def test_domain_enums_match_contract(
    enum_type: type[StrEnum], schema: str, prop: str | None
) -> None:
    assert [member.value for member in enum_type] == _contract_enum(schema, prop)


# --- Input models reject bool as int/float (SPEC-010; python-interface §4.8) ---------


def test_input_models_accept_plain_numbers() -> None:
    assert GregorianDateParts(2024, 2, 10).year == 2024
    assert GregorianDateParts(2024).month is None
    assert LunarDateParts(2024, 1, False, 1).is_leap_month is False
    assert LunarDateInput(2024, 1, False, 1).day == 1
    assert MinuteTime(hour=23, minute=30).minute == 30
    assert ShichenTime(branch=0, zi_part="late").zi_part == "late"
    inp = BirthMomentInput(
        calendar="gregorian",
        gregorian_date=GregorianDateParts(2024, 2, 10),
        time=UnknownTime(),
        timezone="Asia/Taipei",
        longitude=121.5,
    )
    assert inp.lunar_date is None
    assert inp.occurrence is None
    assert inp.settings is None
    assert inp.date_uncertain is False


@pytest.mark.parametrize(
    "build",
    [
        lambda: GregorianDateParts(True, 2, 10),
        lambda: GregorianDateParts(2024, True, 10),
        lambda: GregorianDateParts(2024, 2, False),
        lambda: LunarDateParts(True, 1, False, 1),
        lambda: LunarDateParts(2024, True, False, 1),
        lambda: LunarDateParts(2024, 1, False, True),
        lambda: LunarDateInput(2024, True, False, 1),
        lambda: LunarDateInput(True, 1, False, 1),
        lambda: MinuteTime(hour=True, minute=0),
        lambda: MinuteTime(hour=0, minute=False),
        lambda: ShichenTime(branch=True),
        lambda: BirthMomentInput(
            calendar="gregorian", time=UnknownTime(), longitude=True
        ),
    ],
)
def test_input_models_reject_bool_numbers(build: Any) -> None:
    with pytest.raises(TypeError):
        build()
