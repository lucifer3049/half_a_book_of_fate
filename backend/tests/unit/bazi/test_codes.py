"""BaZi domain enum codes vs OpenAPI contract & data-model §1 (tasks T035).

Every StrEnum in `hbof.bazi.domain.codes` (plus `BaziErrorCode` in
`hbof.bazi.domain.errors`) must match the corresponding enum in
`specs/002-bazi-chart/contracts/openapi.json` and data-model §1.1–§1.19, and contain
only language-neutral ASCII identifiers.
"""

from __future__ import annotations

import json
import re
from enum import StrEnum
from pathlib import Path
from typing import Any

import pytest

from hbof.bazi.domain.codes import (
    AgeNoteCode,
    AttributionKind,
    AuxiliaryPillarRule,
    BoundaryKind,
    ChildhoodGanzhiCode,
    ConditionSource,
    Confidence,
    CongGate,
    CongLabel,
    CongType,
    DayunDirection,
    EarthGrowth,
    EventTargetKind,
    EventType,
    FuyinScope,
    FuyinType,
    GateState,
    GejuCategory,
    GejuExceptionCode,
    GejuName,
    Gender,
    GrowthStage,
    HiddenStemOrder,
    HuaqiGate,
    HuaqiLabel,
    LabelCode,
    MainStatus,
    MonthCommanderMethod,
    NayinCode,
    NoticeCode,
    PairingGrade,
    PalaceMonthChange,
    PartialBasis,
    PillarPosition,
    QiPosition,
    QiyunConversion,
    QiyunDisplay,
    RelationType,
    ResultKind,
    RootStrength,
    SanheShenshaBasis,
    SeasonalEarthMonths,
    SeasonalState,
    SegmentCondition,
    SegmentStatus,
    ShenshaBasis,
    ShenshaCode,
    ShenshaMethodVersion,
    ShenshaNoteCode,
    ShenshaSelfSeat,
    ShenshaSet,
    SourceGroup,
    StemTenGod,
    StrongRootKind,
    TaiYuanMethod,
    TenGod,
    TenGodGroup,
    TiandeZhongyue,
    TongziSha,
    TransformationStatus,
    UndeterminedReason,
    WuWeiCombination,
    Xiaoyun,
    XuerenMethod,
    XuetangMethod,
    YangrenMethod,
    YinbiCondition,
    YinbiRootSource,
    YinYang,
    ZodiacYearBoundary,
)
from hbof.bazi.domain.errors import BaziErrorCode

CONTRACT_PATH = (
    Path(__file__).resolve().parents[4]
    / "specs"
    / "002-bazi-chart"
    / "contracts"
    / "openapi.json"
)
# Language-neutral identifiers (data-model §0: lowercase snake_case or UPPER_SNAKE,
# plus gate keys like 1..7, 5a, 5b, a..g).
NEUTRAL_CODE_RE = re.compile(r"^[A-Za-z0-9_]+$")

# Direct schema-level enums in 002 contracts/openapi.json.
SCHEMA_ENUMS: tuple[tuple[type[StrEnum], str], ...] = (
    (PillarPosition, "PillarPosition"),
    (YinYang, "YinYang"),
    (Gender, "Gender"),
    (TenGod, "TenGod"),
    (StemTenGod, "StemTenGod"),
    (TenGodGroup, "TenGodGroup"),
    (QiPosition, "QiPosition"),
    (GrowthStage, "GrowthStage"),
    (NayinCode, "NayinCode"),
    (RelationType, "RelationType"),
    (TransformationStatus, "TransformationStatus"),
    (FuyinType, "FuyinType"),
    (ShenshaCode, "ShenshaCode"),
    (ShenshaSet, "ShenshaSet"),
    (ShenshaBasis, "ShenshaBasis"),
    (SourceGroup, "SourceGroup"),
    (ShenshaMethodVersion, "ShenshaMethodVersion"),
    (ShenshaNoteCode, "ShenshaNoteCode"),
    (GejuName, "GejuName"),
    (GejuCategory, "GejuCategory"),
    (GejuExceptionCode, "GejuExceptionCode"),
    (CongType, "CongType"),
    (CongLabel, "CongLabel"),
    (HuaqiLabel, "HuaqiLabel"),
    (GateState, "GateState"),
    (MainStatus, "MainStatus"),
    (YinbiCondition, "YinbiCondition"),
    (PairingGrade, "PairingGrade"),
    (ConditionSource, "ConditionSource"),
    (YinbiRootSource, "YinbiRootSource"),
    (StrongRootKind, "StrongRootKind"),
    (RootStrength, "RootStrength"),
    (DayunDirection, "DayunDirection"),
    (QiyunConversion, "QiyunConversion"),
    (AttributionKind, "AttributionKind"),
    (SegmentStatus, "SegmentStatus"),
    (SegmentCondition, "SegmentCondition"),
    (BoundaryKind, "BoundaryKind"),
    (EventType, "EventType"),
    (EventTargetKind, "EventTargetKind"),
    (UndeterminedReason, "UndeterminedReason"),
    (AuxiliaryPillarRule, "AuxiliaryPillarRule"),
    (SeasonalState, "SeasonalState"),
    (PartialBasis, "PartialBasis"),
    (NoticeCode, "NoticeCode"),
    (LabelCode, "LabelCode"),
    (AgeNoteCode, "AgeNoteCode"),
    (ChildhoodGanzhiCode, "ChildhoodGanzhiCode"),
    (Confidence, "Confidence"),
    (ResultKind, "ResultKind"),
)

# Property-level setting enums on BaziRuleSettings (data-model §1.18).
SETTING_ENUMS: tuple[tuple[type[StrEnum], str], ...] = (
    (EarthGrowth, "earth_growth"),
    (YangrenMethod, "yangren_method"),
    (HiddenStemOrder, "hidden_stem_order"),
    (ShenshaSelfSeat, "shensha_self_seat"),
    (SanheShenshaBasis, "sanhe_shensha_basis"),
    (WuWeiCombination, "wu_wei_combination"),
    (QiyunConversion, "qiyun_conversion"),
    (QiyunDisplay, "qiyun_display"),
    (ShenshaSet, "shensha_set"),
    (XuetangMethod, "xuetang_method"),
    (TongziSha, "tongzi_sha"),
    (XuerenMethod, "xueren_method"),
    (TiandeZhongyue, "tiande_zhongyue"),
    (Xiaoyun, "xiaoyun"),
    (FuyinScope, "fuyin_scope"),
    (PalaceMonthChange, "palace_month_change"),
    (TaiYuanMethod, "tai_yuan_method"),
    (ZodiacYearBoundary, "zodiac_year_boundary"),
    (SeasonalEarthMonths, "seasonal_earth_months"),
    (MonthCommanderMethod, "month_commander_method"),
)


def _contract_schemas() -> dict[str, Any]:
    document: dict[str, Any] = json.loads(CONTRACT_PATH.read_text(encoding="utf-8"))
    schemas: dict[str, Any] = document["components"]["schemas"]
    return schemas


@pytest.mark.parametrize(("enum_type", "schema_name"), SCHEMA_ENUMS)
def test_schema_enum_matches_openapi(
    enum_type: type[StrEnum], schema_name: str
) -> None:
    expected: list[str] = _contract_schemas()[schema_name]["enum"]
    actual = [member.value for member in enum_type]
    assert actual == expected
    assert all(NEUTRAL_CODE_RE.fullmatch(value) for value in actual)


@pytest.mark.parametrize(("enum_type", "prop_name"), SETTING_ENUMS)
def test_setting_enum_matches_openapi(enum_type: type[StrEnum], prop_name: str) -> None:
    expected: list[str] = _contract_schemas()["BaziRuleSettings"]["properties"][
        prop_name
    ]["enum"]
    actual = [member.value for member in enum_type]
    assert actual == expected
    assert all(NEUTRAL_CODE_RE.fullmatch(value) for value in actual)


def test_cong_gates_match_openapi_and_data_model() -> None:
    expected: list[str] = _contract_schemas()["CongGates"]["required"]
    actual = [member.value for member in CongGate]
    assert actual == ["a", "b", "c", "d", "e", "f", "g"]
    assert actual == expected


def test_huaqi_gates_match_openapi_and_data_model() -> None:
    expected: list[str] = _contract_schemas()["HuaqiGates"]["required"]
    actual = [member.value for member in HuaqiGate]
    assert actual == ["1", "2", "3", "4", "5a", "5b", "6", "7"]
    assert actual == expected


def test_bazi_error_codes_match_openapi_and_data_model() -> None:
    contract_codes: list[str] = _contract_schemas()["ErrorCode"]["enum"]
    expected = [code for code in contract_codes if code.startswith("BAZI_")]
    actual = [member.value for member in BaziErrorCode]
    assert actual == [
        "BAZI_GENDER_REQUIRED",
        "BAZI_GENDER_INVALID",
        "BAZI_UNKNOWN_RULE_SETTING",
        "BAZI_RATE_LIMITED",
    ]
    assert actual == expected
    assert all(re.fullmatch(r"^[A-Z0-9_]+$", value) for value in actual)


def test_all_002_new_enum_schemas_are_covered() -> None:
    schemas = _contract_schemas()
    cal_contract = json.loads(
        (
            CONTRACT_PATH.parents[2]
            / "001-calendar-foundation"
            / "contracts"
            / "openapi.json"
        ).read_text(encoding="utf-8")
    )
    cal_names = set(cal_contract["components"]["schemas"])
    new_enum_schemas = {
        name
        for name, body in schemas.items()
        if name not in cal_names and "enum" in body
    }
    covered = {schema_name for _, schema_name in SCHEMA_ENUMS}
    assert covered == new_enum_schemas
