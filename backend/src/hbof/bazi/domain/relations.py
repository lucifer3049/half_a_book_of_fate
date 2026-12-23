"""Stem/branch relation and Fuyin detection (tasks T069; FR-016–FR-018, FR-044).

Data model §2.13–§2.14; research R-10. Core detection accepts sequences of
`PositionedGanZhi` so natal charts, Dayun steps, and Liunian years share one engine.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from itertools import combinations
from types import MappingProxyType
from typing import Final

from hbof.bazi.domain.codes import (
    FuyinType,
    PillarPosition,
    RelationType,
    TransformationStatus,
    WuWeiCombination,
)
from hbof.bazi.domain.models import (
    BaziRuleSettings,
    FuyinMark,
    Member,
    Relation,
    RelationsResult,
)
from hbof.bazi.domain.tables.relations import (
    BRANCH_FUYIN_RULE_CODE,
    NATAL_FUYIN_RULE_CODE,
    branch_pair_relations,
    branch_triple_relations,
    stem_pair_relations,
)
from hbof.calendar import GanZhi

_PILLAR_ORDER: Final[Mapping[PillarPosition, int]] = MappingProxyType(
    {
        PillarPosition.YEAR: 0,
        PillarPosition.MONTH: 1,
        PillarPosition.DAY: 2,
        PillarPosition.HOUR: 3,
    }
)
_EXTERNAL_ORDER_RANK: Final[int] = len(_PILLAR_ORDER)
_RELATION_TYPE_ORDER: Final[Mapping[RelationType, int]] = MappingProxyType(
    {rel_type: idx for idx, rel_type in enumerate(RelationType)}
)
_COMPLETE_JU_TYPES: Final[frozenset[RelationType]] = frozenset(
    {RelationType.BRANCH_THREE_HARMONY, RelationType.BRANCH_THREE_MEETING}
)
_SUPPRESSED_BY_COMPLETE_JU: Final[frozenset[RelationType]] = frozenset(
    {
        RelationType.BRANCH_SHENG_HALF_HARMONY,
        RelationType.BRANCH_MU_HALF_HARMONY,
        RelationType.BRANCH_ARCH_HARMONY,
    }
)


@dataclass(frozen=True, slots=True)
class PositionedGanZhi:
    """A GanZhi paired with its natal PillarPosition (or None for Dayun/Liunian)."""

    position: PillarPosition | None
    ganzhi: GanZhi
    source: str = "natal"


def _order_entries(
    entries: Sequence[PositionedGanZhi],
) -> tuple[PositionedGanZhi, ...]:
    """Order natal pillars canonically (year..hour); keep external entries after."""
    indexed = list(enumerate(entries))
    indexed.sort(
        key=lambda item: (
            _EXTERNAL_ORDER_RANK
            if item[1].position is None
            else _PILLAR_ORDER[item[1].position],
            item[0],
        )
    )
    return tuple(entry for _, entry in indexed)


def _adjacency(
    positions: tuple[PillarPosition | None, ...],
) -> tuple[bool, tuple[tuple[PillarPosition, PillarPosition], ...]]:
    """Compute adjacency flag and adjacent natal pillar pairs for ordered members."""
    if any(pos is None for pos in positions):
        return False, ()
    natal_positions = tuple(pos for pos in positions if pos is not None)
    pairs = tuple(
        (natal_positions[i], natal_positions[i + 1])
        for i in range(len(natal_positions) - 1)
        if _PILLAR_ORDER[natal_positions[i + 1]] - _PILLAR_ORDER[natal_positions[i]]
        == 1
    )
    return len(pairs) == len(natal_positions) - 1, pairs


def _transformation_status(
    transform_element_candidate: int | None,
) -> TransformationStatus | None:
    if transform_element_candidate is None:
        return None
    return TransformationStatus.NOT_DETERMINED_IN_THIS_RULE_VERSION


def _detect_stem_pairs(ordered: tuple[PositionedGanZhi, ...]) -> list[Relation]:
    found: list[Relation] = []
    for left, right in combinations(ordered, 2):
        entries = stem_pair_relations(left.ganzhi.stem, right.ganzhi.stem)
        if not entries:
            continue
        is_adjacent, adjacency_pairs = _adjacency((left.position, right.position))
        members = (
            Member(position=left.position, kind="stem", value=left.ganzhi.stem),
            Member(position=right.position, kind="stem", value=right.ganzhi.stem),
        )
        for entry in entries:
            found.append(
                Relation(
                    type=entry.type,
                    members=members,
                    is_adjacent=is_adjacent,
                    adjacency_pairs=adjacency_pairs,
                    transform_element_candidate=entry.transform_element_candidate,
                    transformation_status=_transformation_status(
                        entry.transform_element_candidate
                    ),
                    virtual_branch=None,
                    rule_code=entry.rule_code,
                )
            )
    return found


def _detect_branch_triples(
    ordered: tuple[PositionedGanZhi, ...],
) -> tuple[list[Relation], set[frozenset[int]]]:
    found: list[Relation] = []
    formed_ju_sets: set[frozenset[int]] = set()
    for first, second, third in combinations(ordered, 3):
        entries = branch_triple_relations(
            first.ganzhi.branch, second.ganzhi.branch, third.ganzhi.branch
        )
        if not entries:
            continue
        is_adjacent, adjacency_pairs = _adjacency(
            (first.position, second.position, third.position)
        )
        members = (
            Member(position=first.position, kind="branch", value=first.ganzhi.branch),
            Member(position=second.position, kind="branch", value=second.ganzhi.branch),
            Member(position=third.position, kind="branch", value=third.ganzhi.branch),
        )
        for entry in entries:
            if entry.type in _COMPLETE_JU_TYPES:
                formed_ju_sets.add(frozenset(entry.branches))
            found.append(
                Relation(
                    type=entry.type,
                    members=members,
                    is_adjacent=is_adjacent,
                    adjacency_pairs=adjacency_pairs,
                    transform_element_candidate=entry.transform_element_candidate,
                    transformation_status=_transformation_status(
                        entry.transform_element_candidate
                    ),
                    virtual_branch=None,
                    rule_code=entry.rule_code,
                )
            )
    return found, formed_ju_sets


def _detect_branch_pairs(
    ordered: tuple[PositionedGanZhi, ...],
    formed_ju_sets: set[frozenset[int]],
    wu_wei_combination: WuWeiCombination,
) -> list[Relation]:
    found: list[Relation] = []
    for left, right in combinations(ordered, 2):
        entries = branch_pair_relations(
            left.ganzhi.branch, right.ganzhi.branch, wu_wei_combination
        )
        if not entries:
            continue
        pair_branches = frozenset((left.ganzhi.branch, right.ganzhi.branch))
        suppressed = any(pair_branches <= ju_set for ju_set in formed_ju_sets)
        is_adjacent, adjacency_pairs = _adjacency((left.position, right.position))
        members = (
            Member(position=left.position, kind="branch", value=left.ganzhi.branch),
            Member(position=right.position, kind="branch", value=right.ganzhi.branch),
        )
        for entry in entries:
            # Complete three-harmony / three-meeting suppresses subset half/arch pairs
            # (FR-016). Virtual arch branches never re-enter pair or triple detection.
            if suppressed and entry.type in _SUPPRESSED_BY_COMPLETE_JU:
                continue
            found.append(
                Relation(
                    type=entry.type,
                    members=members,
                    is_adjacent=is_adjacent,
                    adjacency_pairs=adjacency_pairs,
                    transform_element_candidate=entry.transform_element_candidate,
                    transformation_status=_transformation_status(
                        entry.transform_element_candidate
                    ),
                    virtual_branch=entry.virtual_branch,
                    rule_code=entry.rule_code,
                )
            )
    return found


def detect_relations(
    entries: Sequence[PositionedGanZhi], *, settings: BaziRuleSettings
) -> tuple[Relation, ...]:
    """Detect stem/branch relations across a sequence of positioned GanZhi.

    `settings.wu_wei_combination` selects the Wu-Wei six-combination candidate
    element (FR-016, FR-040); every other relation is setting-independent.
    """
    ordered = _order_entries(entries)
    stem_rels = _detect_stem_pairs(ordered)
    triple_rels, formed_ju_sets = _detect_branch_triples(ordered)
    branch_pair_rels = _detect_branch_pairs(
        ordered, formed_ju_sets, settings.wu_wei_combination
    )
    combined = [*stem_rels, *triple_rels, *branch_pair_rels]
    combined.sort(key=lambda rel: _RELATION_TYPE_ORDER[rel.type])
    return tuple(combined)


def detect_fuyin(entries: Sequence[PositionedGanZhi]) -> tuple[FuyinMark, ...]:
    """Detect natal Fuyin and branch Fuyin marks among natal pillar entries."""
    natal = tuple(
        entry for entry in _order_entries(entries) if entry.position is not None
    )
    marks: list[FuyinMark] = []
    for left, right in combinations(natal, 2):
        if left.position is None or right.position is None:
            continue
        if left.ganzhi.branch != right.ganzhi.branch:
            continue
        if left.ganzhi.stem == right.ganzhi.stem:
            marks.append(
                FuyinMark(
                    type=FuyinType.NATAL_FUYIN,
                    positions=(left.position, right.position),
                    rule_code=NATAL_FUYIN_RULE_CODE,
                )
            )
        else:
            marks.append(
                FuyinMark(
                    type=FuyinType.BRANCH_FUYIN,
                    positions=(left.position, right.position),
                    rule_code=BRANCH_FUYIN_RULE_CODE,
                )
            )
    marks.sort(key=lambda mark: 0 if mark.type is FuyinType.NATAL_FUYIN else 1)
    return tuple(marks)


def _natal_entries(
    *,
    year: GanZhi | None,
    month: GanZhi | None,
    day: GanZhi | None,
    hour: GanZhi | None,
) -> tuple[PositionedGanZhi, ...]:
    candidates = (
        (PillarPosition.YEAR, year),
        (PillarPosition.MONTH, month),
        (PillarPosition.DAY, day),
        (PillarPosition.HOUR, hour),
    )
    return tuple(
        PositionedGanZhi(position=pos, ganzhi=gz, source="natal")
        for pos, gz in candidates
        if gz is not None
    )


def build_natal_relations(
    *,
    year: GanZhi | None,
    month: GanZhi | None,
    day: GanZhi | None,
    hour: GanZhi | None,
    settings: BaziRuleSettings,
) -> RelationsResult:
    """Detect all natal chart stem/branch relations (FR-016, FR-018)."""
    entries = _natal_entries(year=year, month=month, day=day, hour=hour)
    basis_positions = tuple(
        entry.position for entry in entries if entry.position is not None
    )
    return RelationsResult(
        basis_positions=basis_positions,
        items=detect_relations(entries, settings=settings),
    )


def build_natal_fuyin(
    *,
    year: GanZhi | None,
    month: GanZhi | None,
    day: GanZhi | None,
    hour: GanZhi | None,
) -> tuple[FuyinMark, ...]:
    """Detect natal Fuyin and branch Fuyin marks for the four pillars (FR-017)."""
    entries = _natal_entries(year=year, month=month, day=day, hour=hour)
    return detect_fuyin(entries)
