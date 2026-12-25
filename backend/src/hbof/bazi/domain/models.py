"""Immutable BaZi domain models (tasks T045; FR-043, FR-044; data-model §2).

All domain types are `@dataclass(frozen=True, slots=True)`. Fractional scores and
weights are represented with `decimal.Decimal` (never `float`); percentages pair
`Decimal` with exact integer numerator and denominator (research R-03,
python-interface §4). Calendar types are reused from the public `hbof.calendar` API.
"""

from __future__ import annotations

import datetime as dt
from collections.abc import Mapping
from dataclasses import dataclass
from decimal import Decimal
from typing import Literal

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
from hbof.calendar import (
    BirthMomentInput,
    BoundaryFlagCode,
    CalendarResult,
    DataQualityGrade,
    GanZhi,
    LimitationCode,
    RuleManifest,
    ShichenResult,
    SolarTerm,
    SolarTermCode,
    YearBoundary,
)

# --- Input & settings (data-model §2.1, §2.2; python-interface §3.1) -----------------


@dataclass(frozen=True, slots=True)
class BaziChartInput:
    """Sensitive personal input: never stored or logged (FR-001, FR-051)."""

    moment: BirthMomentInput
    gender: str | None
    bazi_settings: Mapping[str, object] | None = None


@dataclass(frozen=True, slots=True)
class BaziRuleSettings:
    """Resolved 20-field BaZi school settings (13 switchable + 7 fixed; FR-040)."""

    earth_growth: EarthGrowth
    yangren_method: YangrenMethod
    hidden_stem_order: HiddenStemOrder
    shensha_self_seat: ShenshaSelfSeat
    sanhe_shensha_basis: SanheShenshaBasis
    wu_wei_combination: WuWeiCombination
    qiyun_conversion: QiyunConversion
    qiyun_display: QiyunDisplay
    shensha_set: ShenshaSet
    xuetang_method: XuetangMethod
    tongzi_sha: TongziSha
    xueren_method: XuerenMethod
    tiande_zhongyue: TiandeZhongyue
    xiaoyun: Xiaoyun
    fuyin_scope: FuyinScope
    palace_month_change: PalaceMonthChange
    tai_yuan_method: TaiYuanMethod
    zodiac_year_boundary: ZodiacYearBoundary
    seasonal_earth_months: SeasonalEarthMonths
    month_commander_method: MonthCommanderMethod


# --- Shared value types (data-model §0, §2.21, §2.25–§2.27) --------------------------


type EvidenceValue = Decimal | int | str
type GateValue = Decimal | int | str | bool


@dataclass(frozen=True, slots=True)
class BaziEvidence:
    """Structured traceable evidence attached to derived conclusions (FR-044)."""

    rule_code: str
    positions: tuple[PillarPosition, ...]
    stems: tuple[int, ...]
    branches: tuple[int, ...]
    values: Mapping[str, EvidenceValue]


@dataclass(frozen=True, slots=True)
class UndeterminedField:
    """An undetermined field path (JSON Pointer relative to `BaziChart`) + reason."""

    path: str
    reason: UndeterminedReason
    upstream_code: LimitationCode | None


@dataclass(frozen=True, slots=True)
class BoundaryFlagExtension:
    """BaZi-layer affected field pointers extending a 001 `BoundaryFlag` (FR-005)."""

    code: BoundaryFlagCode
    bazi_affected_fields: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class PercentValue:
    """Rounded percentage (1 decimal, half-up) paired with exact integer fraction."""

    percent: Decimal
    numerator: int
    denominator: int


# Alias matching python-interface §4 point 3.
Percent = PercentValue


@dataclass(frozen=True, slots=True)
class LocalDateTimeRange:
    earliest: dt.datetime
    latest: dt.datetime
    is_unique: bool


@dataclass(frozen=True, slots=True)
class IntRange:
    earliest: int
    latest: int
    is_unique: bool


@dataclass(frozen=True, slots=True)
class YMDH:
    years: int
    months: int
    days: int
    hours: int


@dataclass(frozen=True, slots=True)
class YMD:
    years: int
    months: int
    days: int


@dataclass(frozen=True, slots=True)
class YMDHRange:
    earliest: YMDH
    latest: YMDH
    is_unique: bool


@dataclass(frozen=True, slots=True)
class YMDRange:
    earliest: YMD
    latest: YMD
    is_unique: bool


@dataclass(frozen=True, slots=True)
class RealAgeSpan:
    start: YMDRange
    end: YMDRange


@dataclass(frozen=True, slots=True)
class IntegerSpan:
    start: IntRange
    end: IntRange


@dataclass(frozen=True, slots=True)
class StemAt:
    stem: int
    position: PillarPosition


@dataclass(frozen=True, slots=True)
class RootItem:
    position: PillarPosition
    stem: int
    qi_position: QiPosition
    weight: Decimal
    strength: RootStrength


@dataclass(frozen=True, slots=True)
class WeightItem:
    position: PillarPosition
    stem: int
    qi_position: QiPosition
    weight: Decimal


@dataclass(frozen=True, slots=True)
class Member:
    position: PillarPosition | None
    kind: Literal["stem", "branch"]
    value: int


# --- Pillars & Day Master (data-model §2.6–§2.12) ------------------------------------


@dataclass(frozen=True, slots=True)
class HiddenStem:
    stem: int
    element: int
    qi_position: QiPosition
    weight: Decimal
    ten_god: TenGod | None
    rule_code: str


@dataclass(frozen=True, slots=True)
class Nayin:
    code: NayinCode
    element: int


@dataclass(frozen=True, slots=True)
class InVoid:
    day_xun: bool | None
    year_xun: bool | None


@dataclass(frozen=True, slots=True)
class PillarVoid:
    """Void of the xun of the pillar's own ganzhi (FR-085)."""

    xun_head_index: int
    void_branches: tuple[int, int]


@dataclass(frozen=True, slots=True)
class PillarDetail:
    position: PillarPosition
    ganzhi: GanZhi
    stem_element: int
    branch_element: int
    stem_yin_yang: YinYang
    branch_yin_yang: YinYang
    stem_ten_god: StemTenGod | None
    hidden_stems: tuple[HiddenStem, ...]
    growth_stage: GrowthStage | None
    growth_stage_evidence: BaziEvidence | None
    own_growth_stage: GrowthStage
    nayin: Nayin
    in_void: InVoid
    pillar_void: PillarVoid


@dataclass(frozen=True, slots=True)
class Pillars:
    year: PillarDetail | None
    month: PillarDetail | None
    day: PillarDetail | None
    hour: PillarDetail | None


@dataclass(frozen=True, slots=True)
class DayMaster:
    stem: int
    element: int
    yin_yang: YinYang
    evidence: BaziEvidence


@dataclass(frozen=True, slots=True)
class DayMasterRoots:
    basis_positions: tuple[PillarPosition, ...]
    roots: tuple[RootItem, ...]
    evidence: BaziEvidence


@dataclass(frozen=True, slots=True)
class TenGodStatus:
    ten_god: TenGod
    weighted: Decimal
    count: int
    is_transparent: bool
    transparent_positions: tuple[PillarPosition, ...]
    roots: tuple[RootItem, ...]
    is_floating: bool
    is_hidden_only: bool


@dataclass(frozen=True, slots=True)
class TenGodCounts:
    basis_positions: tuple[PillarPosition, ...]
    items: tuple[TenGodStatus, ...]
    evidence: BaziEvidence


@dataclass(frozen=True, slots=True)
class ElementScore:
    element: int
    score: Decimal
    percent: Decimal
    numerator: int
    denominator: int


@dataclass(frozen=True, slots=True)
class FiveElementDistribution:
    label_code: Literal[LabelCode.QUANTITATIVE_AID]
    basis_positions: tuple[PillarPosition, ...]
    elements: tuple[ElementScore, ...]
    total: Decimal
    month_multiplier: Decimal
    evidence: BaziEvidence


@dataclass(frozen=True, slots=True)
class XunVoid:
    xun_head_index: int
    void_branches: tuple[int, int]
    hit_positions: tuple[PillarPosition, ...]


@dataclass(frozen=True, slots=True)
class VoidResult:
    day_xun: XunVoid | None
    year_xun: XunVoid | None


# --- Relations, Fuyin & Shensha (data-model §2.13–§2.15) -----------------------------


@dataclass(frozen=True, slots=True)
class Relation:
    type: RelationType
    members: tuple[Member, ...]
    is_adjacent: bool
    adjacency_pairs: tuple[tuple[PillarPosition, PillarPosition], ...]
    transform_element_candidate: int | None
    transformation_status: TransformationStatus | None
    virtual_branch: int | None
    rule_code: str


@dataclass(frozen=True, slots=True)
class RelationsResult:
    basis_positions: tuple[PillarPosition, ...]
    items: tuple[Relation, ...]


@dataclass(frozen=True, slots=True)
class FuyinMark:
    type: FuyinType
    positions: tuple[PillarPosition, PillarPosition]
    rule_code: str


@dataclass(frozen=True, slots=True)
class ShenshaTarget:
    stems: tuple[int, ...]
    branches: tuple[int, ...]
    ganzhi_indices: tuple[int, ...]


@dataclass(frozen=True, slots=True)
class ShenshaGround:
    basis: ShenshaBasis
    target: ShenshaTarget


@dataclass(frozen=True, slots=True)
class ShenshaHit:
    code: ShenshaCode
    set: ShenshaSet
    basis: ShenshaBasis
    basis_position: PillarPosition | None
    source_groups: tuple[SourceGroup, ...]
    year_day_both: bool
    method_version: ShenshaMethodVersion | None
    target: ShenshaTarget
    position: PillarPosition
    grounds: tuple[ShenshaGround, ...]
    is_self_seat: bool
    is_day_stem_hit: bool
    note_codes: tuple[ShenshaNoteCode, ...]
    rule_code: str


@dataclass(frozen=True, slots=True)
class SelfSeatFlag:
    code: ShenshaCode
    set: ShenshaSet
    basis_position: PillarPosition
    source_group: SourceGroup | None
    method_version: ShenshaMethodVersion | None
    rule_code: str


@dataclass(frozen=True, slots=True)
class ShenshaResult:
    set: ShenshaSet
    basis_positions: tuple[PillarPosition, ...]
    undetermined_positions: tuple[PillarPosition, ...]
    hits: tuple[ShenshaHit, ...]
    self_seat_flags: tuple[SelfSeatFlag, ...]
    label_code: Literal[LabelCode.TRADITIONAL_TERM]


# --- Geju, Cong & Huaqi (data-model §2.16–§2.20) -------------------------------------


@dataclass(frozen=True, slots=True)
class MonthOrderBasis:
    month_branch: int
    hidden_stem: int | None
    qi_position: QiPosition | None
    transparent_positions: tuple[PillarPosition, ...]
    ten_god: TenGod | None
    lu_ren_jie_position: Literal["lu", "ren", "jie"] | None


@dataclass(frozen=True, slots=True)
class MonthOrderGeju:
    kind: Literal["named", "zaqi"]
    names: tuple[GejuName, ...]
    category: GejuCategory | None
    basis: MonthOrderBasis | None
    exception_codes: tuple[GejuExceptionCode, ...]
    rule_code: str


@dataclass(frozen=True, slots=True)
class ZaqiGround:
    kind: Literal["transparent", "meeting"]
    positions: tuple[PillarPosition, ...]
    meeting_type: (
        Literal[RelationType.BRANCH_THREE_HARMONY, RelationType.BRANCH_THREE_MEETING]
        | None
    )
    meeting_branches: tuple[int, ...]


@dataclass(frozen=True, slots=True)
class ZaqiCandidate:
    hidden_stem: int
    qi_position: QiPosition
    ten_god: TenGod
    geju_name: GejuName | None
    material_undefined_name: bool
    grounds: tuple[ZaqiGround, ...]
    is_provisional: bool
    confidence: Confidence


@dataclass(frozen=True, slots=True)
class GateResult:
    state: GateState
    values: Mapping[str, GateValue]
    note_codes: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class CongGates:
    a: GateResult
    b: GateResult
    c: GateResult
    d: GateResult
    e: GateResult
    f: GateResult
    g: GateResult


@dataclass(frozen=True, slots=True)
class HuaqiGates:
    g1: GateResult
    g2: GateResult
    g3: GateResult
    g4: GateResult
    g5a: GateResult
    g5b: GateResult
    g6: GateResult
    g7: GateResult


@dataclass(frozen=True, slots=True)
class ParallelFollower:
    element: int
    cong_type: CongType
    e: Decimal
    percent: Decimal


@dataclass(frozen=True, slots=True)
class FValue:
    value: Decimal
    items: tuple[WeightItem, ...]


@dataclass(frozen=True, slots=True)
class EValue:
    element: int
    value: Decimal
    stem_count: int
    hidden_weight: Decimal


@dataclass(frozen=True, slots=True)
class YinbiRoot:
    element: int
    ten_god_group: Literal["same", "resource"]
    stems: tuple[StemAt, ...]
    root_weight: Decimal
    root_items: tuple[WeightItem, ...]


@dataclass(frozen=True, slots=True)
class EffectiveYinbiRoots:
    source: YinbiRootSource
    roots: tuple[YinbiRoot, ...]


@dataclass(frozen=True, slots=True)
class ConditionSubItem:
    code: YinbiCondition
    state: GateState


@dataclass(frozen=True, slots=True)
class YinbiConditionResult:
    code: YinbiCondition
    state: GateState
    value: Decimal | None
    threshold: Decimal | None
    source: ConditionSource
    sub_items: tuple[ConditionSubItem, ...]


@dataclass(frozen=True, slots=True)
class CombinationStem:
    stem: int
    position: PillarPosition
    is_yinbi: bool


@dataclass(frozen=True, slots=True)
class StrongRoot:
    position: PillarPosition
    branch: int
    kind: StrongRootKind


@dataclass(frozen=True, slots=True)
class YinbiCombinationValidation:
    stems: tuple[CombinationStem, CombinationStem]
    hua_element: int
    conditions: tuple[YinbiConditionResult, ...]
    yinbi_stem_strong_roots: tuple[StrongRoot, ...]
    counterpart_root_state: Literal[GateState.NOT_CHECKED]
    hua_root_weight: Decimal
    hua_e: Decimal
    pairing_grade: PairingGrade
    rule_code: str


@dataclass(frozen=True, slots=True)
class FormedJu:
    type: Literal[RelationType.BRANCH_THREE_HARMONY, RelationType.BRANCH_THREE_MEETING]
    branches: tuple[int, int, int]
    positions: tuple[PillarPosition, ...]
    element: int
    is_complete: bool
    is_formed_10_3: bool


@dataclass(frozen=True, slots=True)
class CongEvidenceValues:
    f: FValue
    e: tuple[EValue, ...]
    followed_percent: PercentValue
    support_percent: PercentValue
    is_followed_max: bool
    raw_yinbi_roots: tuple[YinbiRoot, ...]
    after_combination_yinbi_roots: tuple[YinbiRoot, ...] | None
    effective_yinbi_roots: EffectiveYinbiRoots
    yinbi_validations: tuple[YinbiCombinationValidation, ...]
    sanhe_sanhui: tuple[FormedJu, ...]


@dataclass(frozen=True, slots=True)
class RegularAlternative:
    names: tuple[GejuName, ...]
    zaqi: bool


@dataclass(frozen=True, slots=True)
class CongEvaluation:
    cong_type: CongType
    followed_element: int
    label: CongLabel
    main_status: MainStatus
    rank: int
    parallel_followers: tuple[ParallelFollower, ...]
    evidence_values: CongEvidenceValues
    gates: CongGates
    is_yin_stem_following_trend: bool | None
    regular_alternative: RegularAlternative
    is_partial: bool
    label_ceiling_applied: bool
    label_codes: tuple[LabelCode, ...]


@dataclass(frozen=True, slots=True)
class HuaqiValues:
    hua_root_weight: Decimal
    dm_same_element_weight: Decimal
    hua_e: Decimal


@dataclass(frozen=True, slots=True)
class HuaqiEvaluation:
    day_stem: int
    partner: StemAt
    hua_element: int
    label: HuaqiLabel
    gates: HuaqiGates
    values: HuaqiValues
    regular_alternative: RegularAlternative
    is_partial: bool
    label_ceiling_applied: bool
    label_codes: tuple[LabelCode, ...]


@dataclass(frozen=True, slots=True)
class GejuResult:
    month_order: MonthOrderGeju
    zaqi_candidates: tuple[ZaqiCandidate, ...]
    cong_evaluations: tuple[CongEvaluation, ...]
    huaqi_evaluations: tuple[HuaqiEvaluation, ...]
    label_codes: tuple[LabelCode, ...]


# --- Dayun & Liunian (data-model §2.21–§2.23) ----------------------------------------


@dataclass(frozen=True, slots=True)
class EventTarget:
    kind: EventTargetKind
    position: PillarPosition | None
    step: int | None


@dataclass(frozen=True, slots=True)
class ChartEvent:
    type: EventType
    members: tuple[Member, ...]
    target: EventTarget
    upgrade_to: Literal[RelationType.BRANCH_THREE_HARMONY] | None
    rule_code: str


@dataclass(frozen=True, slots=True)
class VirtualAge:
    earliest: int
    latest: int
    is_unique: bool
    note_code: Literal[AgeNoteCode.VIRTUAL_AGE_BY_GREGORIAN_YEAR]


@dataclass(frozen=True, slots=True)
class ShorthandLabel:
    years: IntRange
    note_code: Literal[AgeNoteCode.WHOLE_YEAR_SHORTHAND]


@dataclass(frozen=True, slots=True)
class QiyunDetail:
    jie_code: SolarTermCode
    jie_instant_utc: dt.datetime
    seconds_diff: IntRange
    minutes_diff: IntRange
    conversion: QiyunConversion
    interval: YMDHRange
    first_jiaoyun: LocalDateTimeRange
    age_label: YMDRange
    virtual_age: VirtualAge
    shorthand_label: ShorthandLabel | None
    evidence: BaziEvidence


@dataclass(frozen=True, slots=True)
class DirectionBasis:
    year_stem: int
    year_stem_yin_yang: YinYang
    gender: Gender
    year_boundary: YearBoundary


@dataclass(frozen=True, slots=True)
class ChildhoodRow:
    ganzhi_code: ChildhoodGanzhiCode
    real_age: RealAgeSpan
    virtual_age_range: IntegerSpan
    year_range: IntegerSpan
    start_date: dt.date
    end: LocalDateTimeRange


@dataclass(frozen=True, slots=True)
class DayunStep:
    step: int
    ganzhi: GanZhi
    stem_ten_god: TenGod | None
    hidden_stems: tuple[HiddenStem, ...]
    real_age: RealAgeSpan
    virtual_age_range: IntegerSpan
    year_range: IntegerSpan
    jiaoyun: LocalDateTimeRange
    events: tuple[ChartEvent, ...]


@dataclass(frozen=True, slots=True)
class DayunTimeline:
    direction: DayunDirection
    direction_basis: DirectionBasis
    qiyun: QiyunDetail
    childhood: ChildhoodRow
    steps: tuple[DayunStep, ...]
    end_boundary: LocalDateTimeRange


@dataclass(frozen=True, slots=True)
class Attribution:
    kind: AttributionKind
    step: int | None


@dataclass(frozen=True, slots=True)
class SegmentAttribution:
    condition: SegmentCondition | None
    attribution: Attribution
    dayun_events: tuple[ChartEvent, ...]


@dataclass(frozen=True, slots=True)
class SegmentBoundary:
    kind: BoundaryKind
    step: int | None


@dataclass(frozen=True, slots=True)
class LiunianSegment:
    start: dt.datetime
    end: dt.datetime
    status: SegmentStatus
    boundary: SegmentBoundary | None
    undetermined_reason: UndeterminedReason | None
    attributions: tuple[SegmentAttribution, ...]


@dataclass(frozen=True, slots=True)
class LiunianEntry:
    year: int
    ganzhi: GanZhi
    stem_ten_god: TenGod | None
    hidden_stem_ten_gods: tuple[HiddenStem, ...]
    virtual_age: int
    is_change_year: bool
    segments: tuple[LiunianSegment, ...]
    natal_events: tuple[ChartEvent, ...]


@dataclass(frozen=True, slots=True)
class TransitionInstant:
    """Diverging solar term code, UTC instant and local clock time (CODE-001).

    `clock_local` is the same instant as local clocks read it, with the UTC offset in
    effect at that instant attached.
    """

    term_code: SolarTermCode
    instant_utc: dt.datetime
    clock_local: dt.datetime


# --- Auxiliary pillars: Tai Yuan, Tai Xi, Ming Gong, Shen Gong (data-model §2.30) ----


@dataclass(frozen=True, slots=True)
class AuxiliaryPillar:
    ganzhi: GanZhi
    nayin: Nayin
    rule_code: AuxiliaryPillarRule


@dataclass(frozen=True, slots=True)
class ShenGong:
    """Both schools of the Shen Gong, neither preferred (FR-071)."""

    modern: AuxiliaryPillar
    classical: AuxiliaryPillar


@dataclass(frozen=True, slots=True)
class PalaceBasis:
    """What the palaces were placed by; `palace_month_branch` is not the month pillar's.

    The distance is known, and nearness judged, only for an exact birth time.
    """

    palace_month_branch: int
    is_after_zhongqi: bool
    zhongqi: SolarTerm
    zhongqi_distance_minutes: int | None
    is_near_zhongqi: bool
    year_stem: int
    hour_branch: int


@dataclass(frozen=True, slots=True)
class Palaces:
    ming_gong: AuxiliaryPillar
    shen_gong: ShenGong
    basis: PalaceBasis


@dataclass(frozen=True, slots=True)
class PalaceCandidates:
    """The palaces on both sides of a zhongqi inside the birth window (FR-073)."""

    transition: TransitionInstant
    before_transition: Palaces
    after_transition: Palaces


@dataclass(frozen=True, slots=True)
class AuxiliaryPillars:
    """Outputs only: no other field of the chart may be derived from them (FR-072)."""

    tai_yuan: AuxiliaryPillar | None
    tai_xi: AuxiliaryPillar | None
    palaces: Palaces | None
    palace_candidates: PalaceCandidates | None


# --- Seasonal states, month commander, Xiaoyun (data-model §2.34, §2.35) -------------


@dataclass(frozen=True, slots=True)
class SeasonalStates:
    """States of wood, fire, earth, metal and water, in that order (FR-080)."""

    month_element: int
    states: tuple[SeasonalState, ...]
    rule_code: str


@dataclass(frozen=True, slots=True)
class CommanderSegment:
    stems: tuple[int, ...]
    days: int


@dataclass(frozen=True, slots=True)
class MonthCommander:
    """The hidden stem in command; `current` indexes `segments` (FR-081).

    Two indices when the birth window crosses a boundary. The whole days since `jie`
    are known only for an exact birth time.
    """

    jie: SolarTerm
    segments: tuple[CommanderSegment, ...]
    current: tuple[int, ...]
    elapsed_days: int | None
    rule_code: str


@dataclass(frozen=True, slots=True)
class XiaoyunYear:
    year: int
    virtual_age: int
    ganzhi: GanZhi
    stem_ten_god: TenGod


# --- Top-level chart, candidate, meta & response (data-model §2.3–§2.5, §2.24) -------


@dataclass(frozen=True, slots=True)
class BaziMeta:
    settings_applied: BaziRuleSettings
    bazi_rule_version: str
    bazi_version_summary_code: str
    material_version: str
    calendar_rule: RuleManifest
    notice_codes: tuple[NoticeCode, ...]
    gender: Gender


@dataclass(frozen=True, slots=True)
class BaziChart:
    data_quality_grade: DataQualityGrade
    is_partial: bool
    partial_basis: tuple[PartialBasis, ...]
    pillars: Pillars
    day_master: DayMaster | None
    day_master_roots: DayMasterRoots | None
    ten_god_counts: TenGodCounts | None
    five_element_distribution: FiveElementDistribution
    void: VoidResult | None
    relations: RelationsResult
    fuyin_marks: tuple[FuyinMark, ...]
    shensha: ShenshaResult
    geju: GejuResult | None
    dayun: DayunTimeline | None
    liunian: tuple[LiunianEntry, ...] | None
    auxiliary_pillars: AuxiliaryPillars
    # Round 18: outputs only, no other field may be derived from them (FR-084).
    zodiac_branch: int | None
    sun_signs: tuple[int, ...]
    seasonal_states: SeasonalStates | None
    month_commander: MonthCommander | None
    xiaoyun: tuple[XiaoyunYear, ...] | None
    boundary_flag_extensions: tuple[BoundaryFlagExtension, ...]
    undetermined_fields: tuple[UndeterminedField, ...]


@dataclass(frozen=True, slots=True)
class ChartCandidate:
    condition: Literal["before_transition", "after_transition"]
    transition: TransitionInstant
    chart: BaziChart


@dataclass(frozen=True, slots=True)
class TrueSolarTimeComparison:
    """The 001 shichen without and with the true-solar-time correction (§2.31).

    The sides keep their meaning whichever of the two the chart itself uses.
    """

    uncorrected: ShichenResult
    corrected: ShichenResult


@dataclass(frozen=True, slots=True)
class BaziChartResult:
    result_kind: Literal["chart", "candidates"]
    calendar: CalendarResult
    meta: BaziMeta
    chart: BaziChart | None
    candidates: tuple[ChartCandidate, ChartCandidate] | None
    # `±HH:MM[:SS]` at the last real minute of the birth window; None for an exact time.
    window_end_utc_offset: str | None
    true_solar_time_comparison: TrueSolarTimeComparison | None
