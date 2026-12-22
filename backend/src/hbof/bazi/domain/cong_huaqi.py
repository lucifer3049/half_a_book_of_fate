"""Cong-ge and Huaqi candidate evaluation (T104–T106; FR-027; research R-11).

Six pure steps that pass only immutable evidence objects to each other (research R-11):

1. `evidence_values`: E per element, F, raw Yinbi transparent roots, FR-015 shares.
2. `combinations`: five-combinations among the year, month and hour stems; complete
   three-harmony / three-meeting groups with the material §10.3 formation check.
3. `validate_yinbi_combination` (+ `pairing_grade`): the seven conditions and grade.
4. `effective_yinbi_roots`: post-combination roots, only after a successful pairing.
5. `cong_candidates`: ranking, parallel set and main status of the followed element.
6. `cong_gates` / `cong_evaluations`, `huaqi_evaluation` / `huaqi_evaluations`.

Validation results reach gate (d) only: `gate_d` is the sole gate taking
`YinbiRootsResult`; every other gate is computed from step-1/2 evidence, and no
chart-field builder accepts these types (FR-027 invariants; US6 #14).

All weights are integer tenths and shares integer twentieths compared by
cross-multiplication without tolerance (research R-03). Outputs are codes, evidence
values and candidate labels only: no structure success, purity or Day Master strength
(FR-045, FR-046). Tomb-branch hidden stems always count like any other branch.

Partial charts (T141; FR-027 last point, FR-037; data-model §0.3, §2.18): the day and
month pillars are required, an undetermined year or hour pillar is `None`. Evidence
values come from the determinable pillars. Each missing pillar only adds a stem and a
branch with its hidden stems, so a gate the known pillars already decide keeps its
state (a known root fails (a), a known F above 1.0 fails (g)), and a branch group short
of more branches than there are missing pillars counts as not formed. The exception is
(d): a year–month combination that may still succeed would turn the known Yinbi stems
into another element, so a known root fails (d) only when it cannot move. A gate that
waits for the missing pillar is `undeterminable` with empty values, and the label
ceiling applies.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal
from typing import Final, Literal

from hbof.bazi.domain.codes import (
    ConditionSource,
    CongLabel,
    CongType,
    GateState,
    HuaqiLabel,
    LabelCode,
    MainStatus,
    PairingGrade,
    PillarPosition,
    QiPosition,
    RelationType,
    StrongRootKind,
    YinbiCondition,
    YinbiRootSource,
)
from hbof.bazi.domain.models import (
    CombinationStem,
    ConditionSubItem,
    CongEvaluation,
    CongEvidenceValues,
    CongGates,
    EffectiveYinbiRoots,
    EValue,
    FormedJu,
    FValue,
    GateResult,
    GateValue,
    HuaqiEvaluation,
    HuaqiGates,
    HuaqiValues,
    ParallelFollower,
    PercentValue,
    PillarDetail,
    Pillars,
    RegularAlternative,
    StemAt,
    StrongRoot,
    WeightItem,
    YinbiCombinationValidation,
    YinbiConditionResult,
    YinbiRoot,
)
from hbof.bazi.domain.structure import build_five_element_distribution
from hbof.bazi.domain.tables.huaqi_months import hua_months
from hbof.bazi.domain.tables.relations import (
    all_branch_triple_relations,
    stem_pair_relations,
)

YINBI_VALIDATION_RULE_CODE: Final = "YINBI_COMBINATION_VALIDATION"
YIN_STEM_TREND_NOTE: Final = "YIN_STEM_TREND_THRESHOLD"
HUAQI_ROOT_NOT_DISTURBED: Final = "7_root_not_disturbed"
HUAQI_COUNTERPART_ROOT: Final = "7_counterpart_root"

# Thresholds in tenths (research R-03).
_ROOT_BLOCK: Final = 5  # gate (d): effective Yinbi root ≥ 0.5
_E_MIN: Final = 30  # gate (e), condition (5b), huaqi (5b): E ≥ 3.0
_PARALLEL_GAP: Final = 5  # first − second < 0.5 → parallel
_F_STRICT: Final = 5  # gate (g): F ≤ 0.5
_F_YIN_TREND: Final = 10  # gate (g) yin-stem trend; F > 1.0 → not following
_HUA_ROOT_MIN: Final = 15  # condition (4), huaqi (4): root ≥ 1.5
_DM_SAME_MAX: Final = 15  # huaqi (5a): same-element hidden weight ≤ 1.5

# Material §11.1 / FR-025: Lu branch per stem; Yang Ren only for yang stems (§14.1),
# independent of the `yangren_method` setting.
_LU_BRANCH: Final = (2, 3, 5, 6, 5, 6, 8, 9, 11, 0)
_YANG_REN_BRANCH: Final[Mapping[int, int]] = {0: 3, 2: 6, 4: 6, 6: 9, 8: 0}

_YMH: Final = (PillarPosition.YEAR, PillarPosition.MONTH, PillarPosition.HOUR)
_PAIRS: Final = (
    (PillarPosition.YEAR, PillarPosition.MONTH),
    (PillarPosition.YEAR, PillarPosition.HOUR),
    (PillarPosition.MONTH, PillarPosition.HOUR),
)
_SOURCES: Final[Mapping[YinbiCondition, ConditionSource]] = {
    YinbiCondition.C1: ConditionSource.PRODUCT_DEFINED,
    YinbiCondition.C2: ConditionSource.CLASSICAL_CORE_GATE,
    YinbiCondition.C3: ConditionSource.MODERN_TEXTBOOK,
    YinbiCondition.C4: ConditionSource.CLASSICAL_PRINCIPLE_PRODUCT_QUANTIFIED,
    YinbiCondition.C5A: ConditionSource.CLASSICAL_CORE_GATE,
    YinbiCondition.C5B: ConditionSource.PRODUCT_DEFINED,
    YinbiCondition.C6: ConditionSource.CLASSICAL_CORE_GATE,
    YinbiCondition.C7: ConditionSource.CLASSICAL_CORE_GATE,
}
# Pairing grade precedence: the first step with a failed condition names the grade.
_GRADE_STEPS: Final = (
    ((YinbiCondition.C1,), PairingGrade.COMBINED_NOT_TRANSFORMED_SEPARATED),
    ((YinbiCondition.C7,), PairingGrade.CONTESTED_COMBINATION),
    ((YinbiCondition.C2,), PairingGrade.COMBINED_NOT_TRANSFORMED_NO_SEASON),
    ((YinbiCondition.C5A,), PairingGrade.COMBINATION_BOUND),
    (
        (YinbiCondition.C3, YinbiCondition.C4, YinbiCondition.C5B, YinbiCondition.C6),
        PairingGrade.FALSE_TRANSFORMATION,
    ),
)
_LABEL_CODES: Final = (LabelCode.GATE_EVIDENCE, LabelCode.CANDIDATE_NOT_CONCLUSION)

type _Group = Literal["same", "resource"]


@dataclass(frozen=True, slots=True)
class CongEvidence:
    """Step 1: raw chart evidence (exact tenths internally; research R-03)."""

    day_stem: int
    e: tuple[EValue, ...]
    e_tenths: tuple[int, ...]
    hidden_tenths: tuple[int, ...]
    f: FValue
    f_tenths: int
    element_units: tuple[int, ...]
    total_units: int
    element_percents: tuple[Decimal, ...]
    raw_yinbi_roots: tuple[YinbiRoot, ...]


@dataclass(frozen=True, slots=True)
class StemCombination:
    """A stem five-combination between two of the year, month and hour stems."""

    stems: tuple[CombinationStem, CombinationStem]
    hua_element: int


@dataclass(frozen=True, slots=True)
class Combinations:
    """Step 2: non-day stem combinations and complete branch triples.

    `open_ju_elements`: elements whose branch group the missing pillars could still
    form; empty on a complete chart.
    """

    stem_combinations: tuple[StemCombination, ...]
    formed_ju: tuple[FormedJu, ...]
    open_ju_elements: frozenset[int]


@dataclass(frozen=True, slots=True)
class YinbiRootsResult:
    """Step 4: roots after a successful combination (if any) and gate (d) input.

    `may_move`: the missing pillar could still make a year–month combination succeed
    and turn its Yinbi stems into an element that is not Yinbi (data-model §2.18).
    """

    after_combination: tuple[YinbiRoot, ...] | None
    effective: EffectiveYinbiRoots
    may_move: bool


@dataclass(frozen=True, slots=True)
class CongCandidates:
    """Step 5: E ranking of the three opposing elements and the parallel set.

    `main_element` is the evaluated element for `single` and `main`; `None` when the
    main follower is undetermined (each parallel element is evaluated).
    """

    ranking: tuple[int, ...]
    parallel: tuple[int, ...]
    main_status: MainStatus
    main_element: int | None


@dataclass(frozen=True, slots=True)
class CongGateOutcome:
    """Gates and label for one followed element."""

    gates: CongGates
    label: CongLabel
    is_partial: bool
    label_ceiling_applied: bool
    is_yin_stem_following_trend: bool | None


@dataclass(frozen=True, slots=True)
class LabelOutcome[L]:
    """A candidate label with its partial flag and whether the ceiling lowered it."""

    label: L
    is_partial: bool
    label_ceiling_applied: bool


@dataclass(frozen=True, slots=True)
class _Known:
    """The determinable pillars of a chart whose day and month pillars are known.

    `pillars` runs year to hour; `visible` holds the year, month and hour pillars
    (transparent stems), `ydh` the year, day and hour pillars (F, gate (a), Huaqi
    (5a)). `partial` is true when the year or hour pillar is undetermined.
    """

    pillars: tuple[PillarDetail, ...]
    visible: tuple[PillarDetail, ...]
    ydh: tuple[PillarDetail, ...]
    year: PillarDetail | None
    month: PillarDetail
    day: PillarDetail
    hour: PillarDetail | None
    partial: bool


# --- Shared helpers -----------------------------------------------------------------


def _known(pillars: Pillars) -> _Known:
    year, month, day, hour = pillars.year, pillars.month, pillars.day, pillars.hour
    if month is None or day is None:
        raise ValueError("Cong/Huaqi evaluation requires the day and month pillars")
    return _Known(
        pillars=tuple(p for p in (year, month, day, hour) if p is not None),
        visible=tuple(p for p in (year, month, hour) if p is not None),
        ydh=tuple(p for p in (year, day, hour) if p is not None),
        year=year,
        month=month,
        day=day,
        hour=hour,
        partial=year is None or hour is None,
    )


def _at_least(known: int, threshold: int, partial: bool) -> GateState:
    """A total the missing pillar can only raise: reaching the threshold passes."""
    if known >= threshold:
        return GateState.PASSED
    return GateState.UNDETERMINABLE if partial else GateState.FAIL


def _at_most(known: int, threshold: int, partial: bool) -> GateState:
    """A total the missing pillar can only raise: exceeding the threshold fails."""
    if known > threshold:
        return GateState.FAIL
    return GateState.UNDETERMINABLE if partial else GateState.PASSED


def _pass_if_found(found: bool, possible: bool) -> GateState:
    """Found passes; not found waits while the missing pillar could still supply it."""
    if found:
        return GateState.PASSED
    return GateState.UNDETERMINABLE if possible else GateState.FAIL


def _fail_if_found(found: bool, partial: bool) -> GateState:
    """Something the missing pillar could still supply: found fails."""
    if found:
        return GateState.FAIL
    return GateState.UNDETERMINABLE if partial else GateState.PASSED


def _gate_in(
    state: GateState, values: Mapping[str, GateValue], notes: tuple[str, ...] = ()
) -> GateResult:
    """An undeterminable gate carries no comparison values (data-model §2.18)."""
    if state is GateState.UNDETERMINABLE:
        return GateResult(state, {}, ())
    return GateResult(state, values, notes)


def _tenths(weight: Decimal) -> int:
    return int(weight.scaleb(1))


def _dec(tenths: int) -> Decimal:
    return Decimal(tenths).scaleb(-1)


def _group(element: int, day_element: int) -> _Group | None:
    if element == day_element:
        return "same"
    if (element + 1) % 5 == day_element:
        return "resource"
    return None


def _cong_type(element: int, day_element: int) -> CongType:
    offset = (element - day_element) % 5
    if offset == 1:
        return CongType.CONG_SHISHANG
    if offset == 2:
        return CongType.CONG_CAI
    if offset == 3:
        return CongType.CONG_GUANSHA
    raise ValueError("Followed element must be output, wealth or officer")


def _percent(numerator: int, denominator: int) -> PercentValue:
    """Half-up to a tenth of a percent from the exact fraction (research R-03)."""
    tenths, remainder = divmod(numerator * 1000, denominator)
    if 2 * remainder >= denominator:
        tenths += 1
    return PercentValue(_dec(tenths), numerator, denominator)


def _gate(
    passed: bool, values: Mapping[str, GateValue], notes: tuple[str, ...] = ()
) -> GateResult:
    return GateResult(GateState.PASSED if passed else GateState.FAIL, values, notes)


def _is_benqi_root(pillar: PillarDetail, element: int) -> bool:
    benqi = pillar.hidden_stems[0]
    return (
        benqi.qi_position in (QiPosition.BENQI, QiPosition.ZHUANQI)
        and benqi.element == element
    )


def _lu_ren_kinds(stem: int, branch: int) -> tuple[StrongRootKind, ...]:
    kinds: list[StrongRootKind] = []
    if _LU_BRANCH[stem] == branch:
        kinds.append(StrongRootKind.LU)
    if _YANG_REN_BRANCH.get(stem) == branch:
        kinds.append(StrongRootKind.YANG_REN)
    return tuple(kinds)


def _yinbi_roots(
    pillars: Sequence[PillarDetail],
    day_element: int,
    stems: Sequence[tuple[StemAt, int]],
) -> tuple[YinbiRoot, ...]:
    """Group transparent Yinbi stems by (counted) element, in order of appearance."""
    grouped: dict[int, tuple[_Group, list[StemAt]]] = {}
    for stem_at, element in stems:
        group = _group(element, day_element)
        if group is not None:
            grouped.setdefault(element, (group, []))[1].append(stem_at)
    roots: list[YinbiRoot] = []
    for element, (group, members) in grouped.items():
        items = tuple(
            WeightItem(p.position, h.stem, h.qi_position, h.weight)
            for p in pillars
            for h in p.hidden_stems
            if h.element == element
        )
        weight = sum(_tenths(item.weight) for item in items)
        roots.append(YinbiRoot(element, group, tuple(members), _dec(weight), items))
    return tuple(roots)


# --- Step 1 ---------------------------------------------------------------------------


def evidence_values(pillars: Pillars) -> CongEvidence:
    """E, F, raw Yinbi transparent roots and FR-015 shares (determinable pillars)."""
    known = _known(pillars)
    day = known.day
    day_element = day.stem_element
    stem_counts = [0] * 5
    hidden = [0] * 5
    for pillar in known.pillars:
        stem_counts[pillar.stem_element] += 1
        for h in pillar.hidden_stems:
            hidden[h.element] += _tenths(h.weight)
    e_tenths = tuple(hidden[i] + 10 * stem_counts[i] for i in range(5))
    f_items = tuple(
        WeightItem(p.position, h.stem, h.qi_position, h.weight)
        for p in known.ydh
        for h in p.hidden_stems
        if _group(h.element, day_element) is not None
    )
    f_tenths = sum(_tenths(item.weight) for item in f_items)
    distribution = build_five_element_distribution(pillars).elements
    raw = _yinbi_roots(
        known.pillars,
        day_element,
        [(StemAt(p.ganzhi.stem, p.position), p.stem_element) for p in known.visible],
    )
    return CongEvidence(
        day_stem=day.ganzhi.stem,
        e=tuple(
            EValue(i, _dec(e_tenths[i]), stem_counts[i], _dec(hidden[i]))
            for i in range(5)
        ),
        e_tenths=e_tenths,
        hidden_tenths=tuple(hidden),
        f=FValue(_dec(f_tenths), f_items),
        f_tenths=f_tenths,
        element_units=tuple(score.numerator for score in distribution),
        total_units=distribution[0].denominator,
        element_percents=tuple(score.percent for score in distribution),
        raw_yinbi_roots=raw,
    )


# --- Step 2 ---------------------------------------------------------------------------


def _five_combination_element(stem_a: int, stem_b: int) -> int | None:
    for entry in stem_pair_relations(stem_a, stem_b):
        if entry.type is RelationType.STEM_COMBINATION:
            return entry.transform_element_candidate
    return None


def combinations(pillars: Pillars) -> Combinations:
    """Five-combinations among year/month/hour stems; complete branch triples.

    Only determinable pillars take part: a pair with an undetermined stem is not
    detected, and a triple is complete only among the known branches. Each missing
    pillar supplies at most one branch, so a group short of more can never form.
    """
    known = _known(pillars)
    month, day = known.month, known.day
    by_position = {p.position: p for p in known.pillars}
    stem_combinations: list[StemCombination] = []
    for first, second in _PAIRS:
        a, b = by_position.get(first), by_position.get(second)
        if a is None or b is None:
            continue
        hua = _five_combination_element(a.ganzhi.stem, b.ganzhi.stem)
        if hua is None:
            continue
        stems = tuple(
            CombinationStem(
                p.ganzhi.stem,
                p.position,
                _group(p.stem_element, day.stem_element) is not None,
            )
            for p in (a, b)
        )
        stem_combinations.append(StemCombination((stems[0], stems[1]), hua))

    branches = {p.ganzhi.branch for p in known.pillars}
    missing_pillars = 4 - len(known.pillars)
    formed: list[FormedJu] = []
    open_elements: set[int] = set()
    for entry in all_branch_triple_relations():
        if entry.type is RelationType.BRANCH_THREE_HARMONY:
            ju_type = RelationType.BRANCH_THREE_HARMONY
        elif entry.type is RelationType.BRANCH_THREE_MEETING:
            ju_type = RelationType.BRANCH_THREE_MEETING
        else:
            continue
        element = entry.transform_element_candidate
        if element is None:
            continue
        lacking = len(set(entry.branches) - branches)
        # A complete group stays open too: a missing stem may show its element (§10.3).
        if missing_pillars and lacking <= missing_pillars:
            open_elements.add(element)
        if lacking:
            continue
        # §10.3: complete and the group element is in season or among the stems.
        is_formed = month.ganzhi.branch in hua_months(element) or any(
            p.stem_element == element for p in known.pillars
        )
        formed.append(
            FormedJu(
                type=ju_type,
                branches=entry.branches,
                positions=tuple(
                    p.position
                    for p in known.pillars
                    if p.ganzhi.branch in entry.branches
                ),
                element=element,
                is_complete=True,
                is_formed_10_3=is_formed,
            )
        )
    return Combinations(
        tuple(stem_combinations), tuple(formed), frozenset(open_elements)
    )


def _formed_10_3(combos: Combinations, element: int) -> bool:
    return any(j.element == element and j.is_formed_10_3 for j in combos.formed_ju)


def _complete_ju(combos: Combinations, element: int) -> bool:
    return any(j.element == element and j.is_complete for j in combos.formed_ju)


# --- Step 3 ---------------------------------------------------------------------------


def _condition(
    code: YinbiCondition,
    state: GateState,
    value: int | None = None,
    threshold: int | None = None,
) -> YinbiConditionResult:
    sub_items = (
        (ConditionSubItem(YinbiCondition.C7_ROOT_NOT_DISTURBED, GateState.NOT_CHECKED),)
        if code is YinbiCondition.C7
        else ()
    )
    return YinbiConditionResult(
        code=code,
        state=state,
        value=None if value is None else _dec(value),
        threshold=None if threshold is None else _dec(threshold),
        source=_SOURCES[code],
        sub_items=sub_items,
    )


def _state(passed: bool) -> GateState:
    return GateState.PASSED if passed else GateState.FAIL


def _strong_roots(pillars: Sequence[PillarDetail], stem: int) -> tuple[StrongRoot, ...]:
    element = stem // 2
    roots: list[StrongRoot] = []
    for pillar in pillars:
        branch = pillar.ganzhi.branch
        if _is_benqi_root(pillar, element):
            roots.append(StrongRoot(pillar.position, branch, StrongRootKind.BENQI))
        roots.extend(
            StrongRoot(pillar.position, branch, kind)
            for kind in _lu_ren_kinds(stem, branch)
        )
    return tuple(roots)


def validate_yinbi_combination(
    combination: StemCombination,
    pillars: Pillars,
    evidence: CongEvidence,
    combos: Combinations,
) -> YinbiCombinationValidation:
    """Seven conditions (1)(2)(3)(4)(5a)(5b)(6)(7) and the pairing grade.

    Both stems are determinable; an undetermined year or hour pillar is always among
    the other stems and branches, so (2)–(6) wait for it unless the known pillars
    already decide them (Edge Cases「印比合化驗證與部分命盤」).
    """
    known = _known(pillars)
    partial = known.partial
    hua = combination.hua_element
    positions = tuple(stem.position for stem in combination.stems)
    others = [p.stem_element for p in known.visible if p.position not in positions]
    adjacent = positions == (PillarPosition.YEAR, PillarPosition.MONTH)
    hua_root = evidence.hidden_tenths[hua]
    hua_e = evidence.e_tenths[hua]

    yinbi = next(stem for stem in combination.stems if stem.is_yinbi)
    if yinbi.stem // 2 == hua:
        c5a_state, strong = GateState.NOT_CHECKED, ()
    else:
        strong = _strong_roots(known.pillars, yinbi.stem)
        c5a_state = _fail_if_found(bool(strong), partial)
    c4_state = _at_least(hua_root, _HUA_ROOT_MIN, partial)
    c5b_state = _at_least(hua_e, _E_MIN, partial)
    jealous = (
        adjacent
        and known.year is not None
        and known.day.ganzhi.stem == known.year.ganzhi.stem
    )

    conditions = (
        _condition(YinbiCondition.C1, _state(adjacent)),
        _condition(
            YinbiCondition.C2,
            _pass_if_found(
                known.month.ganzhi.branch in hua_months(hua)
                or _formed_10_3(combos, hua),
                hua in combos.open_ju_elements,
            ),
        ),
        _condition(
            YinbiCondition.C3,
            _pass_if_found(
                any(e == hua or (e + 1) % 5 == hua for e in others), partial
            ),
        ),
        _condition(
            YinbiCondition.C4,
            c4_state,
            None if c4_state is GateState.UNDETERMINABLE else hua_root,
            _HUA_ROOT_MIN,
        ),
        _condition(YinbiCondition.C5A, c5a_state),
        _condition(
            YinbiCondition.C5B,
            c5b_state,
            None if c5b_state is GateState.UNDETERMINABLE else hua_e,
            _E_MIN,
        ),
        _condition(
            YinbiCondition.C6,
            _fail_if_found(any((e + 2) % 5 == hua for e in others), partial),
        ),
        _condition(YinbiCondition.C7, _state(not jealous)),
    )
    return YinbiCombinationValidation(
        stems=combination.stems,
        hua_element=hua,
        conditions=conditions,
        yinbi_stem_strong_roots=strong,
        counterpart_root_state=GateState.NOT_CHECKED,
        hua_root_weight=_dec(hua_root),
        hua_e=_dec(hua_e),
        pairing_grade=pairing_grade(conditions),
        rule_code=YINBI_VALIDATION_RULE_CODE,
    )


def pairing_grade(conditions: Sequence[YinbiConditionResult]) -> PairingGrade:
    """First failed step by precedence; undeterminable when an earlier step is."""
    states = {c.code: c.state for c in conditions}
    for codes, grade in _GRADE_STEPS:
        step = [states[code] for code in codes]
        if GateState.FAIL in step:
            return grade
        if GateState.UNDETERMINABLE in step:
            return PairingGrade.UNDETERMINABLE
    return PairingGrade.TRANSFORMATION_SUCCESS


# --- Step 4 ---------------------------------------------------------------------------


def effective_yinbi_roots(
    pillars: Pillars,
    evidence: CongEvidence,
    validations: Sequence[YinbiCombinationValidation],
) -> YinbiRootsResult:
    """Recount the combined stems as the transformation element only on success."""
    known = _known(pillars)
    day_element = known.day.stem_element
    # Without the year pillar it is unknown whether the month stem combines at all.
    may_move = known.year is None or any(
        v.pairing_grade is PairingGrade.UNDETERMINABLE
        and _group(v.hua_element, day_element) is None
        for v in validations
    )
    succeeded = [
        v for v in validations if v.pairing_grade is PairingGrade.TRANSFORMATION_SUCCESS
    ]
    if not succeeded:
        return YinbiRootsResult(
            None,
            EffectiveYinbiRoots(YinbiRootSource.RAW, evidence.raw_yinbi_roots),
            may_move,
        )
    counted_as = {stem.position: v.hua_element for v in succeeded for stem in v.stems}
    after = _yinbi_roots(
        known.pillars,
        day_element,
        [
            (
                StemAt(p.ganzhi.stem, p.position),
                counted_as.get(p.position, p.stem_element),
            )
            for p in known.visible
        ],
    )
    return YinbiRootsResult(
        after, EffectiveYinbiRoots(YinbiRootSource.AFTER_COMBINATION, after), may_move
    )


# --- Step 5 ---------------------------------------------------------------------------


def cong_candidates(pillars: Pillars, evidence: CongEvidence) -> CongCandidates:
    """Rank output/wealth/officer by exact E (ties 木火土金水) and set the main row."""
    known = _known(pillars)
    month, day = known.month, known.day
    day_element = day.stem_element
    e = evidence.e_tenths
    opposing = tuple((day_element + offset) % 5 for offset in (1, 2, 3))
    ranking = tuple(sorted(opposing, key=lambda element: (-e[element], element)))
    first, second, third = ranking
    if e[first] - e[second] >= _PARALLEL_GAP:
        parallel: tuple[int, ...] = (first,)
    elif e[third] == e[second]:
        parallel = (first, second, third)
    else:
        parallel = (first, second)
    month_element = month.branch_element
    if len(parallel) == 1:
        return CongCandidates(ranking, parallel, MainStatus.SINGLE, first)
    if month_element in parallel:
        return CongCandidates(ranking, parallel, MainStatus.MAIN, month_element)
    return CongCandidates(ranking, parallel, MainStatus.UNDETERMINED_MAIN, None)


# --- Step 6: Cong gates -------------------------------------------------------------


def gate_d(roots: YinbiRootsResult, partial: bool) -> GateResult:
    """(d) Any effective Yinbi transparent root ≥ 0.5 blocks true following.

    With an undetermined pillar a root below the threshold may still grow, and one that
    blocks may still move away (`roots.may_move`): both wait for the missing pillar. A
    blocking root that cannot move fails.
    """
    effective = roots.effective
    largest = max((_tenths(root.root_weight) for root in effective.roots), default=0)
    return _gate_in(
        _fail_if_found(largest >= _ROOT_BLOCK and not roots.may_move, partial),
        {
            "max_root_weight": _dec(largest),
            "threshold": _dec(_ROOT_BLOCK),
            "source": effective.source.value,
        },
    )


def _gate_a(known: _Known) -> GateResult:
    stem, element = known.day.ganzhi.stem, known.day.stem_element
    benqi = sum(_is_benqi_root(p, element) for p in known.ydh)
    lu_ren = sum(bool(_lu_ren_kinds(stem, p.ganzhi.branch)) for p in known.ydh)
    return _gate_in(
        _fail_if_found(benqi > 0 or lu_ren > 0, known.partial),
        {"benqi_root_count": benqi, "lu_ren_root_count": lu_ren},
    )


def _gate_b(
    known: _Known, element: int, complete_ju: bool, ju_open: bool
) -> GateResult:
    month_benqi = known.month.hidden_stems[0].element
    is_wang = month_benqi == element
    is_xiang = (month_benqi + 1) % 5 == element
    return _gate_in(
        _pass_if_found(is_wang or is_xiang or complete_ju, ju_open),
        {
            "month_benqi_element": month_benqi,
            "is_wang": is_wang,
            "is_xiang": is_xiang,
            "complete_ju": complete_ju,
        },
    )


def _gate_c(transparent: int, complete_ju: bool, partial: bool) -> GateResult:
    return _gate_in(
        _pass_if_found(transparent > 0 or complete_ju, partial),
        {"transparent_count": transparent, "complete_ju": complete_ju},
    )


def _is_followed_max(evidence: CongEvidence, element: int) -> bool:
    units = evidence.element_units
    return all(units[element] >= units[other] for other in range(5))


def _support_units(evidence: CongEvidence) -> int:
    day_element = evidence.day_stem // 2
    return (
        evidence.element_units[day_element]
        + evidence.element_units[(day_element + 4) % 5]
    )


def _gate_f(evidence: CongEvidence, element: int, partial: bool) -> GateResult:
    # Shares move either way when a pillar is added: never decided on a partial chart.
    if partial:
        return GateResult(GateState.UNDETERMINABLE, {}, ())
    followed = evidence.element_units[element]
    support = _support_units(evidence)
    total = evidence.total_units
    is_max = _is_followed_max(evidence, element)
    passed = (is_max and followed * 10 >= total * 3) or followed * 2 >= support * 3
    return _gate(
        passed,
        {
            "followed_percent": evidence.element_percents[element],
            "support_percent": _percent(support, total).percent,
            "is_followed_max": is_max,
            "percent_threshold": Decimal(30),
            "support_multiplier": Decimal("1.5"),
        },
    )


def _gate_g(f_tenths: int, yin_trend: bool | None, partial: bool) -> GateResult:
    """(g) F ≤ 0.5, or ≤ 1.0 under the yin-stem trend; `None` trend waits for it.

    F only grows with a missing pillar, so F above the applicable threshold fails
    (above 1.0 whatever the trend turns out to be).
    """
    threshold = None if yin_trend is None else _F_YIN_TREND if yin_trend else _F_STRICT
    values: dict[str, GateValue] = {"f": _dec(f_tenths)}
    if threshold is not None:
        values["threshold"] = _dec(threshold)
    return _gate_in(
        _at_most(f_tenths, _F_YIN_TREND if threshold is None else threshold, partial),
        values,
        (YIN_STEM_TREND_NOTE,) if yin_trend else (),
    )


def cong_label(gates: CongGates, f_tenths: int | None) -> LabelOutcome[CongLabel]:
    """FR-027 label; undeterminable gates cap it at a false-following candidate."""
    every = (gates.a, gates.b, gates.c, gates.d, gates.e, gates.f, gates.g)
    partial = any(g.state is GateState.UNDETERMINABLE for g in every)
    hard_fail = any(g.state is GateState.FAIL for g in (gates.a, gates.b, gates.c))
    if hard_fail or (f_tenths is not None and f_tenths > _F_YIN_TREND):
        return LabelOutcome(CongLabel.NOT_CONG, partial, False)
    soft_fail = any(
        g.state is GateState.FAIL for g in (gates.d, gates.e, gates.f, gates.g)
    )
    if partial:
        return LabelOutcome(CongLabel.FALSE_CONG_CANDIDATE, True, not soft_fail)
    if soft_fail:
        return LabelOutcome(CongLabel.FALSE_CONG_CANDIDATE, False, False)
    return LabelOutcome(CongLabel.TRUE_CONG_CANDIDATE, False, False)


def cong_gates(
    pillars: Pillars,
    evidence: CongEvidence,
    combos: Combinations,
    roots: YinbiRootsResult,
    element: int,
) -> CongGateOutcome:
    """Gates (a)–(g) and the label for one followed element."""
    known = _known(pillars)
    partial = known.partial
    complete_ju = _complete_ju(combos, element)
    ju_open = element in combos.open_ju_elements
    transparent = sum(p.stem_element == element for p in known.visible)
    yin_trend: bool | None
    if known.day.ganzhi.stem % 2 == 0:
        yin_trend = False
    elif complete_ju and transparent > 0:
        yin_trend = True
    else:
        # The missing pillar could still complete the group or show the element.
        yin_trend = None if ju_open else False
    gates = CongGates(
        a=_gate_a(known),
        b=_gate_b(known, element, complete_ju, ju_open),
        c=_gate_c(transparent, complete_ju, partial),
        d=gate_d(roots, partial),
        e=_gate_in(
            _at_least(evidence.e_tenths[element], _E_MIN, partial),
            {"e": _dec(evidence.e_tenths[element]), "threshold": _dec(_E_MIN)},
        ),
        f=_gate_f(evidence, element, partial),
        g=_gate_g(evidence.f_tenths, yin_trend, partial),
    )
    outcome = cong_label(gates, evidence.f_tenths)
    return CongGateOutcome(
        gates=gates,
        label=outcome.label,
        is_partial=outcome.is_partial,
        label_ceiling_applied=outcome.label_ceiling_applied,
        is_yin_stem_following_trend=yin_trend,
    )


def cong_evaluations(
    pillars: Pillars, regular_alternative: RegularAlternative
) -> tuple[CongEvaluation, ...]:
    """One row for a single or main follower; one row per element when undetermined.

    `regular_alternative` is the month-order Geju name (or Zaqi candidates) kept as
    the regular-structure alternative; it is passed through unchanged.
    """
    evidence = evidence_values(pillars)
    combos = combinations(pillars)
    validations = tuple(
        validate_yinbi_combination(item, pillars, evidence, combos)
        for item in combos.stem_combinations
        if any(stem.is_yinbi for stem in item.stems)
    )
    roots = effective_yinbi_roots(pillars, evidence, validations)
    candidates = cong_candidates(pillars, evidence)
    day_element = evidence.day_stem // 2
    rows = (
        candidates.parallel
        if candidates.main_element is None
        else (candidates.main_element,)
    )
    support = _percent(_support_units(evidence), evidence.total_units)
    evaluations: list[CongEvaluation] = []
    for element in rows:
        outcome = cong_gates(pillars, evidence, combos, roots, element)
        followers = (
            tuple(
                ParallelFollower(
                    other,
                    _cong_type(other, day_element),
                    _dec(evidence.e_tenths[other]),
                    evidence.element_percents[other],
                )
                for other in candidates.parallel
                if other != element
            )
            if candidates.main_status is MainStatus.MAIN
            else ()
        )
        evaluations.append(
            CongEvaluation(
                cong_type=_cong_type(element, day_element),
                followed_element=element,
                label=outcome.label,
                main_status=candidates.main_status,
                rank=candidates.ranking.index(element) + 1,
                parallel_followers=followers,
                evidence_values=CongEvidenceValues(
                    f=evidence.f,
                    e=evidence.e,
                    followed_percent=PercentValue(
                        evidence.element_percents[element],
                        evidence.element_units[element],
                        evidence.total_units,
                    ),
                    support_percent=support,
                    is_followed_max=_is_followed_max(evidence, element),
                    raw_yinbi_roots=evidence.raw_yinbi_roots,
                    after_combination_yinbi_roots=roots.after_combination,
                    effective_yinbi_roots=roots.effective,
                    yinbi_validations=validations,
                    sanhe_sanhui=combos.formed_ju,
                ),
                gates=outcome.gates,
                is_yin_stem_following_trend=outcome.is_yin_stem_following_trend,
                regular_alternative=regular_alternative,
                is_partial=outcome.is_partial,
                label_ceiling_applied=outcome.label_ceiling_applied,
                label_codes=_LABEL_CODES,
            )
        )
    return tuple(evaluations)


# --- Step 6: Huaqi ------------------------------------------------------------------


def huaqi_label(gates: HuaqiGates) -> LabelOutcome[HuaqiLabel]:
    """(1)(2)(5a)(7) failed → not transformed; (3)(4)(5b)(6) failed → false."""
    every = (
        gates.g1,
        gates.g2,
        gates.g3,
        gates.g4,
        gates.g5a,
        gates.g5b,
        gates.g6,
        gates.g7,
    )
    partial = any(g.state is GateState.UNDETERMINABLE for g in every)
    if any(
        g.state is GateState.FAIL for g in (gates.g1, gates.g2, gates.g5a, gates.g7)
    ):
        return LabelOutcome(HuaqiLabel.COMBINED_NOT_TRANSFORMED, partial, False)
    soft_fail = any(
        g.state is GateState.FAIL for g in (gates.g3, gates.g4, gates.g5b, gates.g6)
    )
    if partial:
        return LabelOutcome(HuaqiLabel.FALSE_HUA, True, not soft_fail)
    if soft_fail:
        return LabelOutcome(HuaqiLabel.FALSE_HUA, False, False)
    return LabelOutcome(HuaqiLabel.TRUE_HUA_CANDIDATE, False, False)


def huaqi_evaluation(
    pillars: Pillars,
    evidence: CongEvidence,
    combos: Combinations,
    partner: StemAt,
    regular_alternative: RegularAlternative,
) -> HuaqiEvaluation:
    """Huaqi gates (1)–(7) for the day stem combining with `partner`.

    With an undetermined year or hour pillar the gates the known pillars cannot decide
    are `undeterminable`; the two not-checked sub-items of (7) are always listed.
    """
    known = _known(pillars)
    partial = known.partial
    year, month, day, hour = known.year, known.month, known.day, known.hour
    day_stem = day.ganzhi.stem
    hua = _five_combination_element(day_stem, partner.stem)
    if hua is None:
        raise ValueError("Partner stem does not five-combine with the day stem")
    others = [
        p.stem_element for p in known.visible if p.position is not partner.position
    ]
    same_weight = sum(
        _tenths(h.weight)
        for p in known.ydh
        for h in p.hidden_stems
        if h.element == day.stem_element
    )
    lu_ren = sum(bool(_lu_ren_kinds(day_stem, p.ganzhi.branch)) for p in known.ydh)
    in_months = month.ganzhi.branch in hua_months(hua)
    formed = _formed_10_3(combos, hua)
    inducing = sum(e == hua or (e + 1) % 5 == hua for e in others)
    controlling = sum((e + 2) % 5 == hua for e in others)
    hua_root = evidence.hidden_tenths[hua]
    hua_e = evidence.e_tenths[hua]
    # Contested: month and hour stems both combine with the day stem. Jealous: the
    # partner is the month stem and the year stem equals the day stem.
    contested: bool | None = (
        _five_combination_element(day_stem, month.ganzhi.stem) is not None
    )
    if contested:
        contested = (
            None
            if hour is None
            else _five_combination_element(day_stem, hour.ganzhi.stem) is not None
        )
    jealous: bool | None = partner.position is PillarPosition.MONTH
    if jealous:
        jealous = None if year is None else year.ganzhi.stem == day_stem
    if contested or jealous:
        g7_state = GateState.FAIL
    elif contested is None or jealous is None:
        g7_state = GateState.UNDETERMINABLE
    else:
        g7_state = GateState.PASSED
    gates = HuaqiGates(
        g1=_gate(
            partner.position in (PillarPosition.MONTH, PillarPosition.HOUR),
            {"partner_position": partner.position.value},
        ),
        g2=_gate_in(
            _pass_if_found(in_months or formed, hua in combos.open_ju_elements),
            {
                "month_branch": month.ganzhi.branch,
                "in_hua_months": in_months,
                "formed_ju": formed,
            },
        ),
        g3=_gate_in(
            _pass_if_found(inducing > 0, partial), {"inducing_count": inducing}
        ),
        g4=_gate_in(
            _at_least(hua_root, _HUA_ROOT_MIN, partial),
            {"hua_root_weight": _dec(hua_root), "threshold": _dec(_HUA_ROOT_MIN)},
        ),
        g5a=_gate_in(
            _fail_if_found(same_weight > _DM_SAME_MAX or lu_ren > 0, partial),
            {
                "dm_same_element_weight": _dec(same_weight),
                "threshold": _dec(_DM_SAME_MAX),
                "lu_ren_root_count": lu_ren,
            },
        ),
        g5b=_gate_in(
            _at_least(hua_e, _E_MIN, partial),
            {"hua_e": _dec(hua_e), "threshold": _dec(_E_MIN)},
        ),
        g6=_gate_in(
            _fail_if_found(controlling > 0, partial),
            {"controlling_count": controlling},
        ),
        # The two sub-items are constant `not_checked` (data-model §2.20), so they are
        # kept even when the gate itself is undeterminable.
        g7=GateResult(
            g7_state,
            {
                HUAQI_ROOT_NOT_DISTURBED: GateState.NOT_CHECKED.value,
                HUAQI_COUNTERPART_ROOT: GateState.NOT_CHECKED.value,
            },
            (HUAQI_ROOT_NOT_DISTURBED, HUAQI_COUNTERPART_ROOT),
        ),
    )
    outcome = huaqi_label(gates)
    return HuaqiEvaluation(
        day_stem=day_stem,
        partner=partner,
        hua_element=hua,
        label=outcome.label,
        gates=gates,
        values=HuaqiValues(_dec(hua_root), _dec(same_weight), _dec(hua_e)),
        regular_alternative=regular_alternative,
        is_partial=outcome.is_partial,
        label_ceiling_applied=outcome.label_ceiling_applied,
        label_codes=_LABEL_CODES,
    )


def huaqi_evaluations(
    pillars: Pillars, regular_alternative: RegularAlternative
) -> tuple[HuaqiEvaluation, ...]:
    """One Huaqi row per determinable year/month/hour stem combining with the day."""
    known = _known(pillars)
    day_stem = known.day.ganzhi.stem
    partners = [
        StemAt(p.ganzhi.stem, p.position)
        for p in known.visible
        if _five_combination_element(day_stem, p.ganzhi.stem) is not None
    ]
    if not partners:
        return ()
    evidence = evidence_values(pillars)
    combos = combinations(pillars)
    return tuple(
        huaqi_evaluation(pillars, evidence, combos, partner, regular_alternative)
        for partner in partners
    )
