"""HTTP schemas of the BaZi API and domain conversions (tasks T046; FR-001, FR-054).

One Pydantic model per `components/schemas` entry of
`specs/002-bazi-chart/contracts/openapi.json` so `app.openapi()` reproduces the
site contract without diffs (research R-12). Calendar schemas and serialization are
reused directly from `hbof.calendar.api.schemas` (the sole allowed cross-module API
import, research R-01).
"""

from __future__ import annotations

import datetime as dt
from collections.abc import Mapping
from decimal import Decimal
from enum import StrEnum
from typing import Annotated, Final, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, WithJsonSchema

from hbof.bazi.domain import models as domain
from hbof.bazi.domain.codes import (
    AgeNoteCode,
    AttributionKind,
    AuxiliaryPillarRule,
    BoundaryKind,
    ChildhoodGanzhiCode,
    ConditionSource,
    Confidence,
    CongLabel,
    CongType,
    DayunDirection,
    EventTargetKind,
    EventType,
    FuyinType,
    GateState,
    GejuCategory,
    GejuExceptionCode,
    GejuName,
    Gender,
    GrowthStage,
    HuaqiLabel,
    LabelCode,
    MainStatus,
    NayinCode,
    NoticeCode,
    PairingGrade,
    PartialBasis,
    PillarPosition,
    QiPosition,
    QiyunConversion,
    RelationType,
    ResultKind,
    RootStrength,
    SeasonalState,
    SegmentCondition,
    SegmentStatus,
    ShenshaBasis,
    ShenshaCode,
    ShenshaMethodVersion,
    ShenshaNoteCode,
    ShenshaSet,
    SourceGroup,
    StemTenGod,
    StrongRootKind,
    TenGod,
    TenGodGroup,
    TransformationStatus,
    UndeterminedReason,
    YinbiCondition,
    YinbiRootSource,
    YinYang,
)
from hbof.calendar.api.schemas import (
    BirthMomentRequest,
    CalendarResult,
    CalendarRuleSettingsInput,
    GanZhi,
    GregorianDateParts,
    InstantUtc,
    LocalDateTime,
    LunarDateParts,
    RuleManifest,
    ShichenResult,
    SolarTerm,
    SolarTermCode,
    TimeInput,
)
from hbof.shared.errors import UtcOffset

# Standalone contract enums declared in `components/schemas` without a direct `$ref`
# from `BaziChartResponse` (their values appear inline as `const` / subset `enum`).
STANDALONE_CONTRACT_ENUMS: Final[tuple[type[StrEnum], ...]] = (
    AgeNoteCode,
    TenGodGroup,
)

# --- Requests (research R-05, R-12) --------------------------------------------------

_REQUEST = ConfigDict(strict=True, extra="forbid")
_RESPONSE = ConfigDict(extra="forbid", allow_inf_nan=False)

# Single-value enums written as `enum` in the contract (Pydantic would emit `const`).
_AfterHourPillar = Annotated[
    Literal["after_hour_pillar"],
    WithJsonSchema({"type": "string", "enum": ["after_hour_pillar"]}),
]
_NatalIncluded = Annotated[
    Literal["natal_included"],
    WithJsonSchema({"type": "string", "enum": ["natal_included"]}),
]
_ZhongqiMonthChange = Annotated[
    Literal["zhongqi"],
    WithJsonSchema({"type": "string", "enum": ["zhongqi"]}),
]
_MonthPillarMethod = Annotated[
    Literal["month_pillar"],
    WithJsonSchema({"type": "string", "enum": ["month_pillar"]}),
]
_LichunBoundary = Annotated[
    Literal["lichun"],
    WithJsonSchema({"type": "string", "enum": ["lichun"]}),
]
_WholeMonth = Annotated[
    Literal["whole_month"],
    WithJsonSchema({"type": "string", "enum": ["whole_month"]}),
]
_XuLewuElapsed = Annotated[
    Literal["xu_lewu_elapsed"],
    WithJsonSchema({"type": "string", "enum": ["xu_lewu_elapsed"]}),
]
_BranchThreeHarmonyEnum = Annotated[
    Literal["BRANCH_THREE_HARMONY"],
    WithJsonSchema({"type": "string", "enum": ["BRANCH_THREE_HARMONY"]}),
]
_MonthMultiplier = Annotated[
    float,
    WithJsonSchema({"type": "number", "const": 1.5}),
]

_StemInt = Annotated[int, Field(ge=0, le=9)]
_BranchInt = Annotated[int, Field(ge=0, le=11)]
_ElementInt = Annotated[int, Field(ge=0, le=4)]
_NonNegNumber = Annotated[float, Field(ge=0)]
_StepInt = Annotated[int, Field(ge=1, le=10)]


class BaziRuleSettingsInput(BaseModel):
    """Partial BaZi settings; unknown keys pass through to domain validation (R-05)."""

    model_config = ConfigDict(strict=True, extra="allow")

    earth_growth: str | None = None
    yangren_method: str | None = None
    hidden_stem_order: str | None = None
    shensha_self_seat: str | None = None
    sanhe_shensha_basis: str | None = None
    wu_wei_combination: str | None = None
    qiyun_conversion: str | None = None
    qiyun_display: str | None = None
    shensha_set: str | None = None
    xuetang_method: str | None = None
    tongzi_sha: str | None = None
    xueren_method: str | None = None
    tiande_zhongyue: str | None = None
    xiaoyun: str | None = None
    fuyin_scope: str | None = None
    palace_month_change: str | None = None
    tai_yuan_method: str | None = None
    zodiac_year_boundary: str | None = None
    seasonal_earth_months: str | None = None
    month_commander_method: str | None = None


class BaziRuleSettings(BaseModel):
    """Resolved 20-field BaZi settings returned in `BaziMeta`."""

    model_config = _RESPONSE

    earth_growth: Literal["fire_earth", "water_earth"]
    yangren_method: Literal["lu_next", "diwang", "yang_stem_only"]
    hidden_stem_order: Literal["software", "book"]
    shensha_self_seat: Literal["exclude_with_flag", "include"]
    sanhe_shensha_basis: Literal["year_and_day", "year_only", "day_only"]
    wu_wei_combination: Literal["earth", "fire"]
    qiyun_conversion: Literal["minute", "shichen"]
    qiyun_display: Literal["exact_with_virtual_age", "with_whole_year_shorthand"]
    shensha_set: Literal["core", "extended"]
    xuetang_method: Literal["ziping", "whole_pillar", "nayin"]
    tongzi_sha: Literal["off", "on"]
    xueren_method: Literal["month_branch_common", "year_branch_xingxue"]
    tiande_zhongyue: Literal["swap_branch", "not_taken"]
    xiaoyun: _AfterHourPillar
    fuyin_scope: _NatalIncluded
    palace_month_change: _ZhongqiMonthChange
    tai_yuan_method: _MonthPillarMethod
    zodiac_year_boundary: _LichunBoundary
    seasonal_earth_months: _WholeMonth
    month_commander_method: _XuLewuElapsed

    @classmethod
    def from_domain(cls, value: domain.BaziRuleSettings) -> Self:
        return cls.model_validate(
            {
                "earth_growth": value.earth_growth.value,
                "yangren_method": value.yangren_method.value,
                "hidden_stem_order": value.hidden_stem_order.value,
                "shensha_self_seat": value.shensha_self_seat.value,
                "sanhe_shensha_basis": value.sanhe_shensha_basis.value,
                "wu_wei_combination": value.wu_wei_combination.value,
                "qiyun_conversion": value.qiyun_conversion.value,
                "qiyun_display": value.qiyun_display.value,
                "shensha_set": value.shensha_set.value,
                "xuetang_method": value.xuetang_method.value,
                "tongzi_sha": value.tongzi_sha.value,
                "xueren_method": value.xueren_method.value,
                "tiande_zhongyue": value.tiande_zhongyue.value,
                "xiaoyun": value.xiaoyun.value,
                "fuyin_scope": value.fuyin_scope.value,
                "palace_month_change": value.palace_month_change.value,
                "tai_yuan_method": value.tai_yuan_method.value,
                "zodiac_year_boundary": value.zodiac_year_boundary.value,
                "seasonal_earth_months": value.seasonal_earth_months.value,
                "month_commander_method": value.month_commander_method.value,
            }
        )


def bazi_settings_to_domain(
    settings: BaziRuleSettingsInput | None,
) -> Mapping[str, object] | None:
    if settings is None:
        return None
    return settings.model_dump()


class BaziChartRequest(BaseModel):
    """Request body for `POST /api/v1/bazi/chart` (FR-001, FR-050)."""

    model_config = _REQUEST

    calendar: str
    gregorian_date: GregorianDateParts | None = None
    lunar_date: LunarDateParts | None = None
    time: TimeInput
    timezone: str | None = None
    occurrence: str | None = None
    longitude: float | None = Field(default=None, allow_inf_nan=True)
    date_uncertain: bool = False
    gender: str | None = None
    calendar_settings: CalendarRuleSettingsInput | None = None
    bazi_settings: BaziRuleSettingsInput | None = None

    def to_domain(self) -> domain.BaziChartInput:
        moment_request = BirthMomentRequest(
            calendar=self.calendar,
            gregorian_date=self.gregorian_date,
            lunar_date=self.lunar_date,
            time=self.time,
            timezone=self.timezone,
            occurrence=self.occurrence,
            longitude=self.longitude,
            date_uncertain=self.date_uncertain,
            settings=self.calendar_settings,
        )
        return domain.BaziChartInput(
            moment=moment_request.to_domain(),
            gender=self.gender,
            bazi_settings=bazi_settings_to_domain(self.bazi_settings),
        )


# --- Response building blocks --------------------------------------------------------


def _num(value: Decimal | int | float) -> float:
    return float(value)


def _opt_num(value: Decimal | None) -> float | None:
    return None if value is None else float(value)


def _evidence_value(value: domain.EvidenceValue) -> float | str:
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, int):
        return float(value)
    return value


def _gate_value(value: domain.GateValue) -> float | str | bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, int):
        return float(value)
    return value


class BaziEvidence(BaseModel):
    model_config = _RESPONSE

    rule_code: str
    positions: list[PillarPosition]
    stems: list[_StemInt]
    branches: list[_BranchInt]
    values: dict[str, float | str]

    @classmethod
    def from_domain(cls, value: domain.BaziEvidence) -> Self:
        return cls(
            rule_code=value.rule_code,
            positions=list(value.positions),
            stems=list(value.stems),
            branches=list(value.branches),
            values={k: _evidence_value(v) for k, v in value.values.items()},
        )


class UndeterminedField(BaseModel):
    model_config = _RESPONSE

    path: str
    reason: UndeterminedReason
    upstream_code: (
        Literal[
            "HOUR_UNKNOWN",
            "MINUTE_UNKNOWN",
            "LATE_ZI_ADVANCE_POSSIBLE",
            "TRANSITION_WITHIN_WINDOW",
            "TRUE_SOLAR_TIME_NOT_APPLIED",
            "HOUR_AMBIGUOUS_UNDER_DST",
            "DATE_AMBIGUOUS_UNDER_DST",
            "HISTORICAL_TZ_DATA_BASIS",
        ]
        | None
    )

    @classmethod
    def from_domain(cls, value: domain.UndeterminedField) -> Self:
        return cls.model_validate(
            {
                "path": value.path,
                "reason": value.reason,
                "upstream_code": (
                    None if value.upstream_code is None else value.upstream_code.value
                ),
            }
        )


class BoundaryFlagExtension(BaseModel):
    model_config = _RESPONSE

    code: Literal[
        "NEAR_JIE_TRANSITION",
        "NEAR_SHICHEN_BOUNDARY",
        "LATE_ZI_HOUR",
        "YEAR_BOUNDARY_DIFFERS",
        "DST_IN_EFFECT",
        "TRUE_SOLAR_TIME_SENSITIVE",
        "LEAP_MONTH",
        "LOCAL_LUNAR_TABLE_MAY_DIFFER",
    ]
    bazi_affected_fields: list[str]

    @classmethod
    def from_domain(cls, value: domain.BoundaryFlagExtension) -> Self:
        return cls.model_validate(
            {
                "code": value.code.value,
                "bazi_affected_fields": list(value.bazi_affected_fields),
            }
        )


class PercentValue(BaseModel):
    model_config = _RESPONSE

    percent: float
    numerator: int
    denominator: int

    @classmethod
    def from_domain(cls, value: domain.PercentValue) -> Self:
        return cls(
            percent=_num(value.percent),
            numerator=value.numerator,
            denominator=value.denominator,
        )


class LocalDateTimeRange(BaseModel):
    model_config = _RESPONSE

    earliest: LocalDateTime
    latest: LocalDateTime
    is_unique: bool

    @classmethod
    def from_domain(cls, value: domain.LocalDateTimeRange) -> Self:
        return cls(
            earliest=LocalDateTime.of(value.earliest),
            latest=LocalDateTime.of(value.latest),
            is_unique=value.is_unique,
        )


class IntRange(BaseModel):
    model_config = _RESPONSE

    earliest: int
    latest: int
    is_unique: bool

    @classmethod
    def from_domain(cls, value: domain.IntRange) -> Self:
        return cls(
            earliest=value.earliest,
            latest=value.latest,
            is_unique=value.is_unique,
        )


class YMDH(BaseModel):
    model_config = _RESPONSE

    years: int
    months: int
    days: int
    hours: int

    @classmethod
    def from_domain(cls, value: domain.YMDH) -> Self:
        return cls(
            years=value.years,
            months=value.months,
            days=value.days,
            hours=value.hours,
        )


class YMD(BaseModel):
    model_config = _RESPONSE

    years: int
    months: int
    days: int

    @classmethod
    def from_domain(cls, value: domain.YMD) -> Self:
        return cls(years=value.years, months=value.months, days=value.days)


class YMDHRange(BaseModel):
    model_config = _RESPONSE

    earliest: YMDH
    latest: YMDH
    is_unique: bool

    @classmethod
    def from_domain(cls, value: domain.YMDHRange) -> Self:
        return cls(
            earliest=YMDH.from_domain(value.earliest),
            latest=YMDH.from_domain(value.latest),
            is_unique=value.is_unique,
        )


class YMDRange(BaseModel):
    model_config = _RESPONSE

    earliest: YMD
    latest: YMD
    is_unique: bool

    @classmethod
    def from_domain(cls, value: domain.YMDRange) -> Self:
        return cls(
            earliest=YMD.from_domain(value.earliest),
            latest=YMD.from_domain(value.latest),
            is_unique=value.is_unique,
        )


class RealAgeSpan(BaseModel):
    model_config = _RESPONSE

    start: YMDRange
    end: YMDRange

    @classmethod
    def from_domain(cls, value: domain.RealAgeSpan) -> Self:
        return cls(
            start=YMDRange.from_domain(value.start),
            end=YMDRange.from_domain(value.end),
        )


class IntegerSpan(BaseModel):
    model_config = _RESPONSE

    start: IntRange
    end: IntRange

    @classmethod
    def from_domain(cls, value: domain.IntegerSpan) -> Self:
        return cls(
            start=IntRange.from_domain(value.start),
            end=IntRange.from_domain(value.end),
        )


class StemAt(BaseModel):
    model_config = _RESPONSE

    stem: _StemInt
    position: PillarPosition

    @classmethod
    def from_domain(cls, value: domain.StemAt) -> Self:
        return cls(stem=value.stem, position=value.position)


class RootItem(BaseModel):
    model_config = _RESPONSE

    position: PillarPosition
    stem: _StemInt
    qi_position: QiPosition
    weight: _NonNegNumber
    strength: RootStrength

    @classmethod
    def from_domain(cls, value: domain.RootItem) -> Self:
        return cls(
            position=value.position,
            stem=value.stem,
            qi_position=value.qi_position,
            weight=_num(value.weight),
            strength=value.strength,
        )


class WeightItem(BaseModel):
    model_config = _RESPONSE

    position: PillarPosition
    stem: _StemInt
    qi_position: QiPosition
    weight: _NonNegNumber

    @classmethod
    def from_domain(cls, value: domain.WeightItem) -> Self:
        return cls(
            position=value.position,
            stem=value.stem,
            qi_position=value.qi_position,
            weight=_num(value.weight),
        )


class Member(BaseModel):
    model_config = _RESPONSE

    position: PillarPosition | None
    kind: Literal["stem", "branch"]
    value: int

    @classmethod
    def from_domain(cls, value: domain.Member) -> Self:
        return cls(position=value.position, kind=value.kind, value=value.value)


# --- Pillars & structure -------------------------------------------------------------


class HiddenStem(BaseModel):
    model_config = _RESPONSE

    stem: _StemInt
    element: _ElementInt
    qi_position: QiPosition
    weight: _NonNegNumber
    ten_god: TenGod | None
    rule_code: str

    @classmethod
    def from_domain(cls, value: domain.HiddenStem) -> Self:
        return cls(
            stem=value.stem,
            element=value.element,
            qi_position=value.qi_position,
            weight=_num(value.weight),
            ten_god=value.ten_god,
            rule_code=value.rule_code,
        )


class Nayin(BaseModel):
    model_config = _RESPONSE

    code: NayinCode
    element: _ElementInt

    @classmethod
    def from_domain(cls, value: domain.Nayin) -> Self:
        return cls(code=value.code, element=value.element)


class InVoid(BaseModel):
    model_config = _RESPONSE

    day_xun: bool | None
    year_xun: bool | None

    @classmethod
    def from_domain(cls, value: domain.InVoid) -> Self:
        return cls(day_xun=value.day_xun, year_xun=value.year_xun)


class PillarVoid(BaseModel):
    model_config = _RESPONSE

    xun_head_index: Annotated[int, Field(ge=0, le=59)]
    void_branches: Annotated[list[_BranchInt], Field(min_length=2, max_length=2)]

    @classmethod
    def from_domain(cls, value: domain.PillarVoid) -> Self:
        return cls(
            xun_head_index=value.xun_head_index,
            void_branches=list(value.void_branches),
        )


class PillarDetail(BaseModel):
    model_config = _RESPONSE

    position: PillarPosition
    ganzhi: GanZhi
    stem_element: _ElementInt
    branch_element: _ElementInt
    stem_yin_yang: YinYang
    branch_yin_yang: YinYang
    stem_ten_god: StemTenGod | None
    hidden_stems: list[HiddenStem]
    growth_stage: GrowthStage | None
    growth_stage_evidence: BaziEvidence | None
    own_growth_stage: GrowthStage
    nayin: Nayin
    in_void: InVoid
    pillar_void: PillarVoid

    @classmethod
    def from_domain(cls, value: domain.PillarDetail) -> Self:
        return cls(
            position=value.position,
            ganzhi=GanZhi.from_domain(value.ganzhi),
            stem_element=value.stem_element,
            branch_element=value.branch_element,
            stem_yin_yang=value.stem_yin_yang,
            branch_yin_yang=value.branch_yin_yang,
            stem_ten_god=value.stem_ten_god,
            hidden_stems=[HiddenStem.from_domain(h) for h in value.hidden_stems],
            growth_stage=value.growth_stage,
            growth_stage_evidence=(
                None
                if value.growth_stage_evidence is None
                else BaziEvidence.from_domain(value.growth_stage_evidence)
            ),
            own_growth_stage=value.own_growth_stage,
            nayin=Nayin.from_domain(value.nayin),
            in_void=InVoid.from_domain(value.in_void),
            pillar_void=PillarVoid.from_domain(value.pillar_void),
        )


def _pillar(value: domain.PillarDetail | None) -> PillarDetail | None:
    return None if value is None else PillarDetail.from_domain(value)


class Pillars(BaseModel):
    model_config = _RESPONSE

    year: PillarDetail | None
    month: PillarDetail | None
    day: PillarDetail | None
    hour: PillarDetail | None

    @classmethod
    def from_domain(cls, value: domain.Pillars) -> Self:
        return cls(
            year=_pillar(value.year),
            month=_pillar(value.month),
            day=_pillar(value.day),
            hour=_pillar(value.hour),
        )


class DayMaster(BaseModel):
    model_config = _RESPONSE

    stem: _StemInt
    element: _ElementInt
    yin_yang: YinYang
    evidence: BaziEvidence

    @classmethod
    def from_domain(cls, value: domain.DayMaster) -> Self:
        return cls(
            stem=value.stem,
            element=value.element,
            yin_yang=value.yin_yang,
            evidence=BaziEvidence.from_domain(value.evidence),
        )


class DayMasterRoots(BaseModel):
    model_config = _RESPONSE

    basis_positions: list[PillarPosition]
    roots: list[RootItem]
    evidence: BaziEvidence

    @classmethod
    def from_domain(cls, value: domain.DayMasterRoots) -> Self:
        return cls(
            basis_positions=list(value.basis_positions),
            roots=[RootItem.from_domain(r) for r in value.roots],
            evidence=BaziEvidence.from_domain(value.evidence),
        )


class TenGodStatus(BaseModel):
    model_config = _RESPONSE

    ten_god: TenGod
    weighted: _NonNegNumber
    count: Annotated[int, Field(ge=0)]
    is_transparent: bool
    transparent_positions: list[PillarPosition]
    roots: list[RootItem]
    is_floating: bool
    is_hidden_only: bool

    @classmethod
    def from_domain(cls, value: domain.TenGodStatus) -> Self:
        return cls(
            ten_god=value.ten_god,
            weighted=_num(value.weighted),
            count=value.count,
            is_transparent=value.is_transparent,
            transparent_positions=list(value.transparent_positions),
            roots=[RootItem.from_domain(r) for r in value.roots],
            is_floating=value.is_floating,
            is_hidden_only=value.is_hidden_only,
        )


class TenGodCounts(BaseModel):
    model_config = _RESPONSE

    basis_positions: list[PillarPosition]
    items: Annotated[list[TenGodStatus], Field(min_length=10, max_length=10)]
    evidence: BaziEvidence

    @classmethod
    def from_domain(cls, value: domain.TenGodCounts) -> Self:
        return cls(
            basis_positions=list(value.basis_positions),
            items=[TenGodStatus.from_domain(item) for item in value.items],
            evidence=BaziEvidence.from_domain(value.evidence),
        )


class ElementScore(BaseModel):
    model_config = _RESPONSE

    element: _ElementInt
    score: float
    percent: float
    numerator: int
    denominator: int

    @classmethod
    def from_domain(cls, value: domain.ElementScore) -> Self:
        return cls(
            element=value.element,
            score=_num(value.score),
            percent=_num(value.percent),
            numerator=value.numerator,
            denominator=value.denominator,
        )


class FiveElementDistribution(BaseModel):
    model_config = _RESPONSE

    label_code: Literal["QUANTITATIVE_AID"]
    basis_positions: list[PillarPosition]
    elements: Annotated[list[ElementScore], Field(min_length=5, max_length=5)]
    total: float
    month_multiplier: _MonthMultiplier
    evidence: BaziEvidence

    @classmethod
    def from_domain(cls, value: domain.FiveElementDistribution) -> Self:
        return cls(
            label_code="QUANTITATIVE_AID",
            basis_positions=list(value.basis_positions),
            elements=[ElementScore.from_domain(e) for e in value.elements],
            total=_num(value.total),
            month_multiplier=_num(value.month_multiplier),
            evidence=BaziEvidence.from_domain(value.evidence),
        )


class XunVoid(BaseModel):
    model_config = _RESPONSE

    xun_head_index: Annotated[int, Field(ge=0, le=59)]
    void_branches: Annotated[list[_BranchInt], Field(min_length=2, max_length=2)]
    hit_positions: list[PillarPosition]

    @classmethod
    def from_domain(cls, value: domain.XunVoid) -> Self:
        return cls(
            xun_head_index=value.xun_head_index,
            void_branches=list(value.void_branches),
            hit_positions=list(value.hit_positions),
        )


class VoidResult(BaseModel):
    model_config = _RESPONSE

    day_xun: XunVoid | None
    year_xun: XunVoid | None

    @classmethod
    def from_domain(cls, value: domain.VoidResult) -> Self:
        return cls(
            day_xun=(
                None if value.day_xun is None else XunVoid.from_domain(value.day_xun)
            ),
            year_xun=(
                None if value.year_xun is None else XunVoid.from_domain(value.year_xun)
            ),
        )


# --- Relations, Fuyin & Shensha ------------------------------------------------------

_PillarPair = Annotated[list[PillarPosition], Field(min_length=2, max_length=2)]


class Relation(BaseModel):
    model_config = _RESPONSE

    type: RelationType
    members: list[Member]
    is_adjacent: bool
    adjacency_pairs: list[_PillarPair]
    transform_element_candidate: _ElementInt | None
    transformation_status: TransformationStatus | None
    virtual_branch: _BranchInt | None
    rule_code: str

    @classmethod
    def from_domain(cls, value: domain.Relation) -> Self:
        return cls(
            type=value.type,
            members=[Member.from_domain(m) for m in value.members],
            is_adjacent=value.is_adjacent,
            adjacency_pairs=[list(pair) for pair in value.adjacency_pairs],
            transform_element_candidate=value.transform_element_candidate,
            transformation_status=value.transformation_status,
            virtual_branch=value.virtual_branch,
            rule_code=value.rule_code,
        )


class RelationsResult(BaseModel):
    model_config = _RESPONSE

    basis_positions: list[PillarPosition]
    items: list[Relation]

    @classmethod
    def from_domain(cls, value: domain.RelationsResult) -> Self:
        return cls(
            basis_positions=list(value.basis_positions),
            items=[Relation.from_domain(item) for item in value.items],
        )


class FuyinMark(BaseModel):
    model_config = _RESPONSE

    type: FuyinType
    positions: _PillarPair
    rule_code: str

    @classmethod
    def from_domain(cls, value: domain.FuyinMark) -> Self:
        return cls(
            type=value.type,
            positions=list(value.positions),
            rule_code=value.rule_code,
        )


class ShenshaTarget(BaseModel):
    model_config = _RESPONSE

    stems: list[_StemInt]
    branches: list[_BranchInt]
    ganzhi_indices: list[int]

    @classmethod
    def from_domain(cls, value: domain.ShenshaTarget) -> Self:
        return cls(
            stems=list(value.stems),
            branches=list(value.branches),
            ganzhi_indices=list(value.ganzhi_indices),
        )


class ShenshaGround(BaseModel):
    model_config = _RESPONSE

    basis: ShenshaBasis
    target: ShenshaTarget

    @classmethod
    def from_domain(cls, value: domain.ShenshaGround) -> Self:
        return cls(
            basis=value.basis,
            target=ShenshaTarget.from_domain(value.target),
        )


class ShenshaHit(BaseModel):
    model_config = _RESPONSE

    code: ShenshaCode
    set: ShenshaSet
    basis: ShenshaBasis
    basis_position: PillarPosition | None
    source_groups: list[SourceGroup]
    year_day_both: bool
    method_version: ShenshaMethodVersion | None
    target: ShenshaTarget
    position: PillarPosition
    grounds: list[ShenshaGround]
    is_self_seat: bool
    is_day_stem_hit: bool
    note_codes: list[ShenshaNoteCode]
    rule_code: str

    @classmethod
    def from_domain(cls, value: domain.ShenshaHit) -> Self:
        return cls(
            code=value.code,
            set=value.set,
            basis=value.basis,
            basis_position=value.basis_position,
            source_groups=list(value.source_groups),
            year_day_both=value.year_day_both,
            method_version=value.method_version,
            target=ShenshaTarget.from_domain(value.target),
            position=value.position,
            grounds=[ShenshaGround.from_domain(g) for g in value.grounds],
            is_self_seat=value.is_self_seat,
            is_day_stem_hit=value.is_day_stem_hit,
            note_codes=list(value.note_codes),
            rule_code=value.rule_code,
        )


class SelfSeatFlag(BaseModel):
    model_config = _RESPONSE

    code: ShenshaCode
    set: ShenshaSet
    basis_position: PillarPosition
    source_group: SourceGroup | None
    method_version: ShenshaMethodVersion | None
    rule_code: str

    @classmethod
    def from_domain(cls, value: domain.SelfSeatFlag) -> Self:
        return cls(
            code=value.code,
            set=value.set,
            basis_position=value.basis_position,
            source_group=value.source_group,
            method_version=value.method_version,
            rule_code=value.rule_code,
        )


class ShenshaResult(BaseModel):
    model_config = _RESPONSE

    set: ShenshaSet
    basis_positions: list[PillarPosition]
    undetermined_positions: list[PillarPosition]
    hits: list[ShenshaHit]
    self_seat_flags: list[SelfSeatFlag]
    label_code: Literal["TRADITIONAL_TERM"]

    @classmethod
    def from_domain(cls, value: domain.ShenshaResult) -> Self:
        return cls(
            set=value.set,
            basis_positions=list(value.basis_positions),
            undetermined_positions=list(value.undetermined_positions),
            hits=[ShenshaHit.from_domain(h) for h in value.hits],
            self_seat_flags=[
                SelfSeatFlag.from_domain(f) for f in value.self_seat_flags
            ],
            label_code="TRADITIONAL_TERM",
        )


# --- Geju, Cong & Huaqi --------------------------------------------------------------


class MonthOrderBasis(BaseModel):
    model_config = _RESPONSE

    month_branch: _BranchInt
    hidden_stem: _StemInt | None
    qi_position: QiPosition | None
    transparent_positions: list[PillarPosition]
    ten_god: TenGod | None
    lu_ren_jie_position: Literal["lu", "ren", "jie"] | None

    @classmethod
    def from_domain(cls, value: domain.MonthOrderBasis) -> Self:
        return cls(
            month_branch=value.month_branch,
            hidden_stem=value.hidden_stem,
            qi_position=value.qi_position,
            transparent_positions=list(value.transparent_positions),
            ten_god=value.ten_god,
            lu_ren_jie_position=value.lu_ren_jie_position,
        )


class MonthOrderGeju(BaseModel):
    model_config = _RESPONSE

    kind: Literal["named", "zaqi"]
    names: Annotated[list[GejuName], Field(min_length=1, max_length=2)]
    category: GejuCategory | None
    basis: MonthOrderBasis | None
    exception_codes: list[GejuExceptionCode]
    rule_code: str

    @classmethod
    def from_domain(cls, value: domain.MonthOrderGeju) -> Self:
        return cls(
            kind=value.kind,
            names=list(value.names),
            category=value.category,
            basis=(
                None
                if value.basis is None
                else MonthOrderBasis.from_domain(value.basis)
            ),
            exception_codes=list(value.exception_codes),
            rule_code=value.rule_code,
        )


class ZaqiGround(BaseModel):
    model_config = _RESPONSE

    kind: Literal["transparent", "meeting"]
    positions: list[PillarPosition]
    meeting_type: Literal["BRANCH_THREE_HARMONY", "BRANCH_THREE_MEETING"] | None
    meeting_branches: list[_BranchInt]

    @classmethod
    def from_domain(cls, value: domain.ZaqiGround) -> Self:
        return cls.model_validate(
            {
                "kind": value.kind,
                "positions": list(value.positions),
                "meeting_type": (
                    None if value.meeting_type is None else value.meeting_type.value
                ),
                "meeting_branches": list(value.meeting_branches),
            }
        )


class ZaqiCandidate(BaseModel):
    model_config = _RESPONSE

    hidden_stem: _StemInt
    qi_position: QiPosition
    ten_god: TenGod
    geju_name: GejuName | None
    material_undefined_name: bool
    grounds: list[ZaqiGround]
    is_provisional: bool
    confidence: Confidence

    @classmethod
    def from_domain(cls, value: domain.ZaqiCandidate) -> Self:
        return cls(
            hidden_stem=value.hidden_stem,
            qi_position=value.qi_position,
            ten_god=value.ten_god,
            geju_name=value.geju_name,
            material_undefined_name=value.material_undefined_name,
            grounds=[ZaqiGround.from_domain(g) for g in value.grounds],
            is_provisional=value.is_provisional,
            confidence=value.confidence,
        )


class GateResult(BaseModel):
    model_config = _RESPONSE

    state: GateState
    values: dict[str, float | str | bool]
    note_codes: list[str]

    @classmethod
    def from_domain(cls, value: domain.GateResult) -> Self:
        return cls(
            state=value.state,
            values={k: _gate_value(v) for k, v in value.values.items()},
            note_codes=list(value.note_codes),
        )


class CongGates(BaseModel):
    model_config = _RESPONSE

    a: GateResult
    b: GateResult
    c: GateResult
    d: GateResult
    e: GateResult
    f: GateResult
    g: GateResult

    @classmethod
    def from_domain(cls, value: domain.CongGates) -> Self:
        return cls(
            a=GateResult.from_domain(value.a),
            b=GateResult.from_domain(value.b),
            c=GateResult.from_domain(value.c),
            d=GateResult.from_domain(value.d),
            e=GateResult.from_domain(value.e),
            f=GateResult.from_domain(value.f),
            g=GateResult.from_domain(value.g),
        )


class HuaqiGates(BaseModel):
    model_config = ConfigDict(
        extra="forbid", allow_inf_nan=False, populate_by_name=True
    )

    g1: GateResult = Field(alias="1")
    g2: GateResult = Field(alias="2")
    g3: GateResult = Field(alias="3")
    g4: GateResult = Field(alias="4")
    g5a: GateResult = Field(alias="5a")
    g5b: GateResult = Field(alias="5b")
    g6: GateResult = Field(alias="6")
    g7: GateResult = Field(alias="7")

    @classmethod
    def from_domain(cls, value: domain.HuaqiGates) -> Self:
        return cls.model_validate(
            {
                "1": GateResult.from_domain(value.g1),
                "2": GateResult.from_domain(value.g2),
                "3": GateResult.from_domain(value.g3),
                "4": GateResult.from_domain(value.g4),
                "5a": GateResult.from_domain(value.g5a),
                "5b": GateResult.from_domain(value.g5b),
                "6": GateResult.from_domain(value.g6),
                "7": GateResult.from_domain(value.g7),
            }
        )


class ParallelFollower(BaseModel):
    model_config = _RESPONSE

    element: _ElementInt
    cong_type: CongType
    e: float
    percent: float

    @classmethod
    def from_domain(cls, value: domain.ParallelFollower) -> Self:
        return cls(
            element=value.element,
            cong_type=value.cong_type,
            e=_num(value.e),
            percent=_num(value.percent),
        )


class FValue(BaseModel):
    model_config = _RESPONSE

    value: _NonNegNumber
    items: list[WeightItem]

    @classmethod
    def from_domain(cls, value: domain.FValue) -> Self:
        return cls(
            value=_num(value.value),
            items=[WeightItem.from_domain(i) for i in value.items],
        )


class EValue(BaseModel):
    model_config = _RESPONSE

    element: _ElementInt
    value: _NonNegNumber
    stem_count: int
    hidden_weight: _NonNegNumber

    @classmethod
    def from_domain(cls, value: domain.EValue) -> Self:
        return cls(
            element=value.element,
            value=_num(value.value),
            stem_count=value.stem_count,
            hidden_weight=_num(value.hidden_weight),
        )


class YinbiRoot(BaseModel):
    model_config = _RESPONSE

    element: _ElementInt
    ten_god_group: Literal["same", "resource"]
    stems: list[StemAt]
    root_weight: _NonNegNumber
    root_items: list[WeightItem]

    @classmethod
    def from_domain(cls, value: domain.YinbiRoot) -> Self:
        return cls(
            element=value.element,
            ten_god_group=value.ten_god_group,
            stems=[StemAt.from_domain(s) for s in value.stems],
            root_weight=_num(value.root_weight),
            root_items=[WeightItem.from_domain(i) for i in value.root_items],
        )


class EffectiveYinbiRoots(BaseModel):
    model_config = _RESPONSE

    source: YinbiRootSource
    roots: list[YinbiRoot]

    @classmethod
    def from_domain(cls, value: domain.EffectiveYinbiRoots) -> Self:
        return cls(
            source=value.source,
            roots=[YinbiRoot.from_domain(r) for r in value.roots],
        )


class ConditionSubItem(BaseModel):
    model_config = _RESPONSE

    code: YinbiCondition
    state: GateState

    @classmethod
    def from_domain(cls, value: domain.ConditionSubItem) -> Self:
        return cls(code=value.code, state=value.state)


class YinbiConditionResult(BaseModel):
    model_config = _RESPONSE

    code: YinbiCondition
    state: GateState
    value: float | None
    threshold: float | None
    source: ConditionSource
    sub_items: list[ConditionSubItem]

    @classmethod
    def from_domain(cls, value: domain.YinbiConditionResult) -> Self:
        return cls(
            code=value.code,
            state=value.state,
            value=_opt_num(value.value),
            threshold=_opt_num(value.threshold),
            source=value.source,
            sub_items=[ConditionSubItem.from_domain(s) for s in value.sub_items],
        )


class CombinationStem(BaseModel):
    model_config = _RESPONSE

    stem: _StemInt
    position: PillarPosition
    is_yinbi: bool

    @classmethod
    def from_domain(cls, value: domain.CombinationStem) -> Self:
        return cls(
            stem=value.stem,
            position=value.position,
            is_yinbi=value.is_yinbi,
        )


class StrongRoot(BaseModel):
    model_config = _RESPONSE

    position: PillarPosition
    branch: _BranchInt
    kind: StrongRootKind

    @classmethod
    def from_domain(cls, value: domain.StrongRoot) -> Self:
        return cls(position=value.position, branch=value.branch, kind=value.kind)


class YinbiCombinationValidation(BaseModel):
    model_config = _RESPONSE

    stems: Annotated[list[CombinationStem], Field(min_length=2, max_length=2)]
    hua_element: _ElementInt
    conditions: Annotated[list[YinbiConditionResult], Field(min_length=8, max_length=8)]
    yinbi_stem_strong_roots: list[StrongRoot]
    counterpart_root_state: Literal["not_checked"]
    hua_root_weight: _NonNegNumber
    hua_e: _NonNegNumber
    pairing_grade: PairingGrade
    rule_code: str

    @classmethod
    def from_domain(cls, value: domain.YinbiCombinationValidation) -> Self:
        return cls(
            stems=[CombinationStem.from_domain(s) for s in value.stems],
            hua_element=value.hua_element,
            conditions=[YinbiConditionResult.from_domain(c) for c in value.conditions],
            yinbi_stem_strong_roots=[
                StrongRoot.from_domain(r) for r in value.yinbi_stem_strong_roots
            ],
            counterpart_root_state="not_checked",
            hua_root_weight=_num(value.hua_root_weight),
            hua_e=_num(value.hua_e),
            pairing_grade=value.pairing_grade,
            rule_code=value.rule_code,
        )


class FormedJu(BaseModel):
    model_config = _RESPONSE

    type: Literal["BRANCH_THREE_HARMONY", "BRANCH_THREE_MEETING"]
    branches: Annotated[list[_BranchInt], Field(min_length=3, max_length=3)]
    positions: list[PillarPosition]
    element: _ElementInt
    is_complete: bool
    is_formed_10_3: bool

    @classmethod
    def from_domain(cls, value: domain.FormedJu) -> Self:
        return cls.model_validate(
            {
                "type": value.type.value,
                "branches": list(value.branches),
                "positions": list(value.positions),
                "element": value.element,
                "is_complete": value.is_complete,
                "is_formed_10_3": value.is_formed_10_3,
            }
        )


class CongEvidenceValues(BaseModel):
    model_config = _RESPONSE

    f: FValue
    e: Annotated[list[EValue], Field(min_length=5, max_length=5)]
    followed_percent: PercentValue
    support_percent: PercentValue
    is_followed_max: bool
    raw_yinbi_roots: list[YinbiRoot]
    after_combination_yinbi_roots: list[YinbiRoot] | None
    effective_yinbi_roots: EffectiveYinbiRoots
    yinbi_validations: list[YinbiCombinationValidation]
    sanhe_sanhui: list[FormedJu]

    @classmethod
    def from_domain(cls, value: domain.CongEvidenceValues) -> Self:
        return cls(
            f=FValue.from_domain(value.f),
            e=[EValue.from_domain(item) for item in value.e],
            followed_percent=PercentValue.from_domain(value.followed_percent),
            support_percent=PercentValue.from_domain(value.support_percent),
            is_followed_max=value.is_followed_max,
            raw_yinbi_roots=[YinbiRoot.from_domain(r) for r in value.raw_yinbi_roots],
            after_combination_yinbi_roots=(
                None
                if value.after_combination_yinbi_roots is None
                else [
                    YinbiRoot.from_domain(r)
                    for r in value.after_combination_yinbi_roots
                ]
            ),
            effective_yinbi_roots=EffectiveYinbiRoots.from_domain(
                value.effective_yinbi_roots
            ),
            yinbi_validations=[
                YinbiCombinationValidation.from_domain(v)
                for v in value.yinbi_validations
            ],
            sanhe_sanhui=[FormedJu.from_domain(j) for j in value.sanhe_sanhui],
        )


class RegularAlternative(BaseModel):
    model_config = _RESPONSE

    names: list[GejuName]
    zaqi: bool

    @classmethod
    def from_domain(cls, value: domain.RegularAlternative) -> Self:
        return cls(names=list(value.names), zaqi=value.zaqi)


class CongEvaluation(BaseModel):
    model_config = _RESPONSE

    cong_type: CongType
    followed_element: _ElementInt
    label: CongLabel
    main_status: MainStatus
    rank: Annotated[int, Field(ge=1, le=3)]
    parallel_followers: list[ParallelFollower]
    evidence_values: CongEvidenceValues
    gates: CongGates
    is_yin_stem_following_trend: bool | None
    regular_alternative: RegularAlternative
    is_partial: bool
    label_ceiling_applied: bool
    label_codes: list[LabelCode]

    @classmethod
    def from_domain(cls, value: domain.CongEvaluation) -> Self:
        return cls(
            cong_type=value.cong_type,
            followed_element=value.followed_element,
            label=value.label,
            main_status=value.main_status,
            rank=value.rank,
            parallel_followers=[
                ParallelFollower.from_domain(p) for p in value.parallel_followers
            ],
            evidence_values=CongEvidenceValues.from_domain(value.evidence_values),
            gates=CongGates.from_domain(value.gates),
            is_yin_stem_following_trend=value.is_yin_stem_following_trend,
            regular_alternative=RegularAlternative.from_domain(
                value.regular_alternative
            ),
            is_partial=value.is_partial,
            label_ceiling_applied=value.label_ceiling_applied,
            label_codes=list(value.label_codes),
        )


class HuaqiValues(BaseModel):
    model_config = _RESPONSE

    hua_root_weight: _NonNegNumber
    dm_same_element_weight: _NonNegNumber
    hua_e: _NonNegNumber

    @classmethod
    def from_domain(cls, value: domain.HuaqiValues) -> Self:
        return cls(
            hua_root_weight=_num(value.hua_root_weight),
            dm_same_element_weight=_num(value.dm_same_element_weight),
            hua_e=_num(value.hua_e),
        )


class HuaqiEvaluation(BaseModel):
    model_config = _RESPONSE

    day_stem: _StemInt
    partner: StemAt
    hua_element: _ElementInt
    label: HuaqiLabel
    gates: HuaqiGates
    values: HuaqiValues
    regular_alternative: RegularAlternative
    is_partial: bool
    label_ceiling_applied: bool
    label_codes: list[LabelCode]

    @classmethod
    def from_domain(cls, value: domain.HuaqiEvaluation) -> Self:
        return cls(
            day_stem=value.day_stem,
            partner=StemAt.from_domain(value.partner),
            hua_element=value.hua_element,
            label=value.label,
            gates=HuaqiGates.from_domain(value.gates),
            values=HuaqiValues.from_domain(value.values),
            regular_alternative=RegularAlternative.from_domain(
                value.regular_alternative
            ),
            is_partial=value.is_partial,
            label_ceiling_applied=value.label_ceiling_applied,
            label_codes=list(value.label_codes),
        )


class GejuResult(BaseModel):
    model_config = _RESPONSE

    month_order: MonthOrderGeju
    zaqi_candidates: list[ZaqiCandidate]
    cong_evaluations: list[CongEvaluation]
    huaqi_evaluations: list[HuaqiEvaluation]
    label_codes: list[LabelCode]

    @classmethod
    def from_domain(cls, value: domain.GejuResult) -> Self:
        return cls(
            month_order=MonthOrderGeju.from_domain(value.month_order),
            zaqi_candidates=[
                ZaqiCandidate.from_domain(c) for c in value.zaqi_candidates
            ],
            cong_evaluations=[
                CongEvaluation.from_domain(c) for c in value.cong_evaluations
            ],
            huaqi_evaluations=[
                HuaqiEvaluation.from_domain(h) for h in value.huaqi_evaluations
            ],
            label_codes=list(value.label_codes),
        )


# --- Dayun & Liunian -----------------------------------------------------------------


class EventTarget(BaseModel):
    model_config = _RESPONSE

    kind: EventTargetKind
    position: PillarPosition | None
    step: _StepInt | None

    @classmethod
    def from_domain(cls, value: domain.EventTarget) -> Self:
        return cls(kind=value.kind, position=value.position, step=value.step)


class ChartEvent(BaseModel):
    model_config = _RESPONSE

    type: EventType
    members: list[Member]
    target: EventTarget
    upgrade_to: _BranchThreeHarmonyEnum | None
    rule_code: str

    @classmethod
    def from_domain(cls, value: domain.ChartEvent) -> Self:
        return cls.model_validate(
            {
                "type": value.type,
                "members": [Member.from_domain(m) for m in value.members],
                "target": EventTarget.from_domain(value.target),
                "upgrade_to": (
                    None if value.upgrade_to is None else value.upgrade_to.value
                ),
                "rule_code": value.rule_code,
            }
        )


class VirtualAge(BaseModel):
    model_config = _RESPONSE

    earliest: int
    latest: int
    is_unique: bool
    note_code: Literal["VIRTUAL_AGE_BY_GREGORIAN_YEAR"]

    @classmethod
    def from_domain(cls, value: domain.VirtualAge) -> Self:
        return cls(
            earliest=value.earliest,
            latest=value.latest,
            is_unique=value.is_unique,
            note_code="VIRTUAL_AGE_BY_GREGORIAN_YEAR",
        )


class ShorthandLabel(BaseModel):
    model_config = _RESPONSE

    years: IntRange
    note_code: Literal["WHOLE_YEAR_SHORTHAND"]

    @classmethod
    def from_domain(cls, value: domain.ShorthandLabel) -> Self:
        return cls(
            years=IntRange.from_domain(value.years),
            note_code="WHOLE_YEAR_SHORTHAND",
        )


class QiyunDetail(BaseModel):
    model_config = _RESPONSE

    jie_code: SolarTermCode
    jie_instant_utc: InstantUtc
    seconds_diff: IntRange
    minutes_diff: IntRange
    conversion: QiyunConversion
    interval: YMDHRange
    first_jiaoyun: LocalDateTimeRange
    age_label: YMDRange
    virtual_age: VirtualAge
    shorthand_label: ShorthandLabel | None
    evidence: BaziEvidence

    @classmethod
    def from_domain(cls, value: domain.QiyunDetail) -> Self:
        return cls(
            jie_code=SolarTermCode(value.jie_code.value),
            jie_instant_utc=InstantUtc.of(value.jie_instant_utc),
            seconds_diff=IntRange.from_domain(value.seconds_diff),
            minutes_diff=IntRange.from_domain(value.minutes_diff),
            conversion=value.conversion,
            interval=YMDHRange.from_domain(value.interval),
            first_jiaoyun=LocalDateTimeRange.from_domain(value.first_jiaoyun),
            age_label=YMDRange.from_domain(value.age_label),
            virtual_age=VirtualAge.from_domain(value.virtual_age),
            shorthand_label=(
                None
                if value.shorthand_label is None
                else ShorthandLabel.from_domain(value.shorthand_label)
            ),
            evidence=BaziEvidence.from_domain(value.evidence),
        )


class DirectionBasis(BaseModel):
    model_config = _RESPONSE

    year_stem: _StemInt
    year_stem_yin_yang: YinYang
    gender: Gender
    year_boundary: str

    @classmethod
    def from_domain(cls, value: domain.DirectionBasis) -> Self:
        return cls(
            year_stem=value.year_stem,
            year_stem_yin_yang=value.year_stem_yin_yang,
            gender=value.gender,
            year_boundary=value.year_boundary.value,
        )


class ChildhoodRow(BaseModel):
    model_config = _RESPONSE

    ganzhi_code: ChildhoodGanzhiCode
    real_age: RealAgeSpan
    virtual_age_range: IntegerSpan
    year_range: IntegerSpan
    start_date: dt.date
    end: LocalDateTimeRange

    @classmethod
    def from_domain(cls, value: domain.ChildhoodRow) -> Self:
        return cls(
            ganzhi_code=value.ganzhi_code,
            real_age=RealAgeSpan.from_domain(value.real_age),
            virtual_age_range=IntegerSpan.from_domain(value.virtual_age_range),
            year_range=IntegerSpan.from_domain(value.year_range),
            start_date=value.start_date,
            end=LocalDateTimeRange.from_domain(value.end),
        )


class DayunStep(BaseModel):
    model_config = _RESPONSE

    step: _StepInt
    ganzhi: GanZhi
    stem_ten_god: TenGod | None
    hidden_stems: list[HiddenStem]
    real_age: RealAgeSpan
    virtual_age_range: IntegerSpan
    year_range: IntegerSpan
    jiaoyun: LocalDateTimeRange
    events: list[ChartEvent]

    @classmethod
    def from_domain(cls, value: domain.DayunStep) -> Self:
        return cls(
            step=value.step,
            ganzhi=GanZhi.from_domain(value.ganzhi),
            stem_ten_god=value.stem_ten_god,
            hidden_stems=[HiddenStem.from_domain(h) for h in value.hidden_stems],
            real_age=RealAgeSpan.from_domain(value.real_age),
            virtual_age_range=IntegerSpan.from_domain(value.virtual_age_range),
            year_range=IntegerSpan.from_domain(value.year_range),
            jiaoyun=LocalDateTimeRange.from_domain(value.jiaoyun),
            events=[ChartEvent.from_domain(e) for e in value.events],
        )


class DayunTimeline(BaseModel):
    model_config = _RESPONSE

    direction: DayunDirection
    direction_basis: DirectionBasis
    qiyun: QiyunDetail
    childhood: ChildhoodRow
    steps: Annotated[list[DayunStep], Field(min_length=10, max_length=10)]
    end_boundary: LocalDateTimeRange

    @classmethod
    def from_domain(cls, value: domain.DayunTimeline) -> Self:
        return cls(
            direction=value.direction,
            direction_basis=DirectionBasis.from_domain(value.direction_basis),
            qiyun=QiyunDetail.from_domain(value.qiyun),
            childhood=ChildhoodRow.from_domain(value.childhood),
            steps=[DayunStep.from_domain(s) for s in value.steps],
            end_boundary=LocalDateTimeRange.from_domain(value.end_boundary),
        )


class Attribution(BaseModel):
    model_config = _RESPONSE

    kind: AttributionKind
    step: _StepInt | None

    @classmethod
    def from_domain(cls, value: domain.Attribution) -> Self:
        return cls(kind=value.kind, step=value.step)


class SegmentAttribution(BaseModel):
    model_config = _RESPONSE

    condition: SegmentCondition | None
    attribution: Attribution
    dayun_events: list[ChartEvent]

    @classmethod
    def from_domain(cls, value: domain.SegmentAttribution) -> Self:
        return cls(
            condition=value.condition,
            attribution=Attribution.from_domain(value.attribution),
            dayun_events=[ChartEvent.from_domain(e) for e in value.dayun_events],
        )


class SegmentBoundary(BaseModel):
    model_config = _RESPONSE

    kind: BoundaryKind
    step: _StepInt | None

    @classmethod
    def from_domain(cls, value: domain.SegmentBoundary) -> Self:
        return cls(kind=value.kind, step=value.step)


class LiunianSegment(BaseModel):
    model_config = _RESPONSE

    start: LocalDateTime
    end: LocalDateTime
    status: SegmentStatus
    boundary: SegmentBoundary | None
    undetermined_reason: UndeterminedReason | None
    attributions: Annotated[list[SegmentAttribution], Field(min_length=1, max_length=2)]

    @classmethod
    def from_domain(cls, value: domain.LiunianSegment) -> Self:
        return cls(
            start=LocalDateTime.of(value.start),
            end=LocalDateTime.of(value.end),
            status=value.status,
            boundary=(
                None
                if value.boundary is None
                else SegmentBoundary.from_domain(value.boundary)
            ),
            undetermined_reason=value.undetermined_reason,
            attributions=[
                SegmentAttribution.from_domain(a) for a in value.attributions
            ],
        )


class LiunianEntry(BaseModel):
    model_config = _RESPONSE

    year: int
    ganzhi: GanZhi
    stem_ten_god: TenGod | None
    hidden_stem_ten_gods: list[HiddenStem]
    virtual_age: int
    is_change_year: bool
    segments: list[LiunianSegment]
    natal_events: list[ChartEvent]

    @classmethod
    def from_domain(cls, value: domain.LiunianEntry) -> Self:
        return cls(
            year=value.year,
            ganzhi=GanZhi.from_domain(value.ganzhi),
            stem_ten_god=value.stem_ten_god,
            hidden_stem_ten_gods=[
                HiddenStem.from_domain(h) for h in value.hidden_stem_ten_gods
            ],
            virtual_age=value.virtual_age,
            is_change_year=value.is_change_year,
            segments=[LiunianSegment.from_domain(s) for s in value.segments],
            natal_events=[ChartEvent.from_domain(e) for e in value.natal_events],
        )


# --- Top-level chart, candidate, meta & response -------------------------------------


class ChartCandidateTransition(BaseModel):
    """The 001 `SolarTermTransition` fields plus the local clock time (CODE-001)."""

    model_config = _RESPONSE

    term_code: SolarTermCode
    instant_utc: InstantUtc
    clock_local: str
    utc_offset: UtcOffset

    @classmethod
    def from_domain(cls, value: domain.TransitionInstant) -> Self:
        clock = value.clock_local
        return cls(
            term_code=SolarTermCode(value.term_code.value),
            instant_utc=InstantUtc.of(value.instant_utc),
            clock_local=clock.isoformat(timespec="seconds"),
            utc_offset=UtcOffset(f"{clock:%:z}"),
        )


class AuxiliaryPillar(BaseModel):
    model_config = _RESPONSE

    ganzhi: GanZhi
    nayin: Nayin
    rule_code: AuxiliaryPillarRule

    @classmethod
    def from_domain(cls, value: domain.AuxiliaryPillar) -> Self:
        return cls(
            ganzhi=GanZhi.from_domain(value.ganzhi),
            nayin=Nayin.from_domain(value.nayin),
            rule_code=value.rule_code,
        )


class ShenGong(BaseModel):
    model_config = _RESPONSE

    modern: AuxiliaryPillar
    classical: AuxiliaryPillar

    @classmethod
    def from_domain(cls, value: domain.ShenGong) -> Self:
        return cls(
            modern=AuxiliaryPillar.from_domain(value.modern),
            classical=AuxiliaryPillar.from_domain(value.classical),
        )


class PalaceBasis(BaseModel):
    model_config = _RESPONSE

    palace_month_branch: _BranchInt
    is_after_zhongqi: bool
    zhongqi: SolarTerm
    zhongqi_distance_minutes: Annotated[int, Field(ge=0)] | None
    is_near_zhongqi: bool
    year_stem: _StemInt
    hour_branch: _BranchInt

    @classmethod
    def from_domain(cls, value: domain.PalaceBasis) -> Self:
        return cls(
            palace_month_branch=value.palace_month_branch,
            is_after_zhongqi=value.is_after_zhongqi,
            zhongqi=SolarTerm.from_domain(value.zhongqi),
            zhongqi_distance_minutes=value.zhongqi_distance_minutes,
            is_near_zhongqi=value.is_near_zhongqi,
            year_stem=value.year_stem,
            hour_branch=value.hour_branch,
        )


class Palaces(BaseModel):
    model_config = _RESPONSE

    ming_gong: AuxiliaryPillar
    shen_gong: ShenGong
    basis: PalaceBasis

    @classmethod
    def from_domain(cls, value: domain.Palaces) -> Self:
        return cls(
            ming_gong=AuxiliaryPillar.from_domain(value.ming_gong),
            shen_gong=ShenGong.from_domain(value.shen_gong),
            basis=PalaceBasis.from_domain(value.basis),
        )


class PalaceCandidates(BaseModel):
    model_config = _RESPONSE

    transition: ChartCandidateTransition
    before_transition: Palaces
    after_transition: Palaces

    @classmethod
    def from_domain(cls, value: domain.PalaceCandidates) -> Self:
        return cls(
            transition=ChartCandidateTransition.from_domain(value.transition),
            before_transition=Palaces.from_domain(value.before_transition),
            after_transition=Palaces.from_domain(value.after_transition),
        )


class AuxiliaryPillars(BaseModel):
    model_config = _RESPONSE

    tai_yuan: AuxiliaryPillar | None
    tai_xi: AuxiliaryPillar | None
    palaces: Palaces | None
    palace_candidates: PalaceCandidates | None

    @classmethod
    def from_domain(cls, value: domain.AuxiliaryPillars) -> Self:
        return cls(
            tai_yuan=(
                None
                if value.tai_yuan is None
                else AuxiliaryPillar.from_domain(value.tai_yuan)
            ),
            tai_xi=(
                None
                if value.tai_xi is None
                else AuxiliaryPillar.from_domain(value.tai_xi)
            ),
            palaces=(
                None if value.palaces is None else Palaces.from_domain(value.palaces)
            ),
            palace_candidates=(
                None
                if value.palace_candidates is None
                else PalaceCandidates.from_domain(value.palace_candidates)
            ),
        )


class SeasonalStates(BaseModel):
    model_config = _RESPONSE

    month_element: _ElementInt
    states: Annotated[list[SeasonalState], Field(min_length=5, max_length=5)]
    rule_code: str

    @classmethod
    def from_domain(cls, value: domain.SeasonalStates) -> Self:
        return cls(
            month_element=value.month_element,
            states=list(value.states),
            rule_code=value.rule_code,
        )


class CommanderSegment(BaseModel):
    model_config = _RESPONSE

    stems: Annotated[list[_StemInt], Field(min_length=1, max_length=2)]
    days: Annotated[int, Field(ge=1, le=30)]

    @classmethod
    def from_domain(cls, value: domain.CommanderSegment) -> Self:
        return cls(stems=list(value.stems), days=value.days)


class MonthCommander(BaseModel):
    model_config = _RESPONSE

    jie: SolarTerm
    segments: Annotated[list[CommanderSegment], Field(min_length=2, max_length=3)]
    current: Annotated[
        list[Annotated[int, Field(ge=0, le=2)]], Field(min_length=1, max_length=2)
    ]
    elapsed_days: Annotated[int, Field(ge=0)] | None
    rule_code: str

    @classmethod
    def from_domain(cls, value: domain.MonthCommander) -> Self:
        return cls(
            jie=SolarTerm.from_domain(value.jie),
            segments=[CommanderSegment.from_domain(s) for s in value.segments],
            current=list(value.current),
            elapsed_days=value.elapsed_days,
            rule_code=value.rule_code,
        )


class XiaoyunYear(BaseModel):
    model_config = _RESPONSE

    year: int
    virtual_age: Annotated[int, Field(ge=1)]
    ganzhi: GanZhi
    stem_ten_god: TenGod

    @classmethod
    def from_domain(cls, value: domain.XiaoyunYear) -> Self:
        return cls(
            year=value.year,
            virtual_age=value.virtual_age,
            ganzhi=GanZhi.from_domain(value.ganzhi),
            stem_ten_god=value.stem_ten_god,
        )


class BaziChart(BaseModel):
    model_config = _RESPONSE

    data_quality_grade: Literal["A", "B", "C", "D"]
    is_partial: bool
    partial_basis: list[PartialBasis]
    pillars: Pillars
    day_master: DayMaster | None
    day_master_roots: DayMasterRoots | None
    ten_god_counts: TenGodCounts | None
    five_element_distribution: FiveElementDistribution
    void: VoidResult | None
    relations: RelationsResult
    fuyin_marks: list[FuyinMark]
    shensha: ShenshaResult
    geju: GejuResult | None
    dayun: DayunTimeline | None
    liunian: list[LiunianEntry] | None
    auxiliary_pillars: AuxiliaryPillars
    zodiac_branch: _BranchInt | None
    sun_signs: Annotated[
        list[Annotated[int, Field(ge=0, le=11)]], Field(min_length=1, max_length=2)
    ]
    seasonal_states: SeasonalStates | None
    month_commander: MonthCommander | None
    xiaoyun: Annotated[list[XiaoyunYear], Field(min_length=1)] | None
    boundary_flag_extensions: list[BoundaryFlagExtension]
    undetermined_fields: list[UndeterminedField]

    @classmethod
    def from_domain(cls, value: domain.BaziChart) -> Self:
        return cls.model_validate(
            {
                "data_quality_grade": value.data_quality_grade.value,
                "is_partial": value.is_partial,
                "partial_basis": list(value.partial_basis),
                "pillars": Pillars.from_domain(value.pillars),
                "day_master": (
                    None
                    if value.day_master is None
                    else DayMaster.from_domain(value.day_master)
                ),
                "day_master_roots": (
                    None
                    if value.day_master_roots is None
                    else DayMasterRoots.from_domain(value.day_master_roots)
                ),
                "ten_god_counts": (
                    None
                    if value.ten_god_counts is None
                    else TenGodCounts.from_domain(value.ten_god_counts)
                ),
                "five_element_distribution": FiveElementDistribution.from_domain(
                    value.five_element_distribution
                ),
                "void": (
                    None if value.void is None else VoidResult.from_domain(value.void)
                ),
                "relations": RelationsResult.from_domain(value.relations),
                "fuyin_marks": [FuyinMark.from_domain(m) for m in value.fuyin_marks],
                "shensha": ShenshaResult.from_domain(value.shensha),
                "geju": (
                    None if value.geju is None else GejuResult.from_domain(value.geju)
                ),
                "dayun": (
                    None
                    if value.dayun is None
                    else DayunTimeline.from_domain(value.dayun)
                ),
                "liunian": (
                    None
                    if value.liunian is None
                    else [LiunianEntry.from_domain(e) for e in value.liunian]
                ),
                "auxiliary_pillars": AuxiliaryPillars.from_domain(
                    value.auxiliary_pillars
                ),
                "zodiac_branch": value.zodiac_branch,
                "sun_signs": list(value.sun_signs),
                "seasonal_states": (
                    None
                    if value.seasonal_states is None
                    else SeasonalStates.from_domain(value.seasonal_states)
                ),
                "month_commander": (
                    None
                    if value.month_commander is None
                    else MonthCommander.from_domain(value.month_commander)
                ),
                "xiaoyun": (
                    None
                    if value.xiaoyun is None
                    else [XiaoyunYear.from_domain(x) for x in value.xiaoyun]
                ),
                "boundary_flag_extensions": [
                    BoundaryFlagExtension.from_domain(b)
                    for b in value.boundary_flag_extensions
                ],
                "undetermined_fields": [
                    UndeterminedField.from_domain(u) for u in value.undetermined_fields
                ],
            }
        )


class ChartCandidate(BaseModel):
    model_config = _RESPONSE

    condition: Literal["before_transition", "after_transition"]
    transition: ChartCandidateTransition
    chart: BaziChart

    @classmethod
    def from_domain(cls, value: domain.ChartCandidate) -> Self:
        return cls.model_validate(
            {
                "condition": value.condition,
                "transition": ChartCandidateTransition.from_domain(value.transition),
                "chart": BaziChart.from_domain(value.chart),
            }
        )


class BaziMeta(BaseModel):
    model_config = _RESPONSE

    settings_applied: BaziRuleSettings
    bazi_rule_version: str
    bazi_version_summary_code: str
    material_version: str
    calendar_rule: RuleManifest
    notice_codes: Annotated[list[NoticeCode], Field(min_length=1)]
    gender: Gender

    @classmethod
    def from_domain(cls, value: domain.BaziMeta) -> Self:
        return cls(
            settings_applied=BaziRuleSettings.from_domain(value.settings_applied),
            bazi_rule_version=value.bazi_rule_version,
            bazi_version_summary_code=value.bazi_version_summary_code,
            material_version=value.material_version,
            calendar_rule=RuleManifest.from_domain(value.calendar_rule),
            notice_codes=list(value.notice_codes),
            gender=value.gender,
        )


class TrueSolarTimeComparison(BaseModel):
    model_config = _RESPONSE

    uncorrected: ShichenResult
    corrected: ShichenResult

    @classmethod
    def from_domain(cls, value: domain.TrueSolarTimeComparison) -> Self:
        return cls(
            uncorrected=ShichenResult.from_domain(value.uncorrected),
            corrected=ShichenResult.from_domain(value.corrected),
        )


class BaziChartResponse(BaseModel):
    model_config = _RESPONSE

    result_kind: ResultKind
    calendar: CalendarResult
    meta: BaziMeta
    chart: BaziChart | None
    candidates: (
        Annotated[list[ChartCandidate], Field(min_length=2, max_length=2)] | None
    )
    window_end_utc_offset: UtcOffset | None
    true_solar_time_comparison: TrueSolarTimeComparison | None

    @classmethod
    def from_domain(cls, value: domain.BaziChartResult) -> Self:
        return cls(
            result_kind=ResultKind(value.result_kind),
            calendar=CalendarResult.from_domain(value.calendar),
            meta=BaziMeta.from_domain(value.meta),
            chart=(None if value.chart is None else BaziChart.from_domain(value.chart)),
            candidates=(
                None
                if value.candidates is None
                else [ChartCandidate.from_domain(c) for c in value.candidates]
            ),
            window_end_utc_offset=(
                None
                if value.window_end_utc_offset is None
                else UtcOffset(value.window_end_utc_offset)
            ),
            true_solar_time_comparison=(
                None
                if value.true_solar_time_comparison is None
                else TrueSolarTimeComparison.from_domain(
                    value.true_solar_time_comparison
                )
            ),
        )


def serialize_bazi_chart_result(result: domain.BaziChartResult) -> bytes:
    """Serialize a domain `BaziChartResult` into deterministic UTF-8 JSON bytes."""
    return (
        BaziChartResponse.from_domain(result)
        .model_dump_json(by_alias=True)
        .encode("utf-8")
    )
