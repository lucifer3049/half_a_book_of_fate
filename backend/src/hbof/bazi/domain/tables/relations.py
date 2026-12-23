"""Stem/branch pair and triple relation tables (BaZi material §10.1–§10.3; FR-016).

Shared across natal chart, Dayun, and Liunian relation/event detection (research R-10).
The Wu-Wei six-combination candidate element is earth (2) by default and fire (1)
under `wu_wei_combination=fire` (material §6.7, §10.2); every other entry is shared.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType
from typing import Final

from hbof.bazi.domain.codes import RelationType, WuWeiCombination

NATAL_FUYIN_RULE_CODE: Final[str] = "FUYIN_NATAL"
BRANCH_FUYIN_RULE_CODE: Final[str] = "FUYIN_BRANCH"

_RELATION_TYPE_ORDER: Final[Mapping[RelationType, int]] = MappingProxyType(
    {rel_type: idx for idx, rel_type in enumerate(RelationType)}
)


@dataclass(frozen=True, slots=True)
class StemPairRelationEntry:
    """One pair relation between two Heavenly Stems (indices 0–9, sorted)."""

    type: RelationType
    stems: tuple[int, int]
    transform_element_candidate: int | None
    rule_code: str


@dataclass(frozen=True, slots=True)
class BranchPairRelationEntry:
    """One pair relation between two Earthly Branches (indices 0–11, sorted)."""

    type: RelationType
    branches: tuple[int, int]
    transform_element_candidate: int | None
    virtual_branch: int | None
    rule_code: str


@dataclass(frozen=True, slots=True)
class BranchTripleRelationEntry:
    """One triple relation among three distinct Earthly Branches (0–11, sorted)."""

    type: RelationType
    branches: tuple[int, int, int]
    transform_element_candidate: int | None
    rule_code: str


def _rule_code(rel_type: RelationType) -> str:
    return f"REL_{rel_type.value}"


def _stem_entry(
    rel_type: RelationType,
    stem_a: int,
    stem_b: int,
    element: int | None = None,
) -> StemPairRelationEntry:
    pair = (stem_a, stem_b) if stem_a <= stem_b else (stem_b, stem_a)
    return StemPairRelationEntry(
        type=rel_type,
        stems=pair,
        transform_element_candidate=element,
        rule_code=_rule_code(rel_type),
    )


def _branch_pair_entry(
    rel_type: RelationType,
    branch_a: int,
    branch_b: int,
    *,
    element: int | None = None,
    virtual_branch: int | None = None,
) -> BranchPairRelationEntry:
    pair = (branch_a, branch_b) if branch_a <= branch_b else (branch_b, branch_a)
    return BranchPairRelationEntry(
        type=rel_type,
        branches=pair,
        transform_element_candidate=element,
        virtual_branch=virtual_branch,
        rule_code=_rule_code(rel_type),
    )


def _branch_triple_entry(
    rel_type: RelationType,
    branch_a: int,
    branch_b: int,
    branch_c: int,
    *,
    element: int | None = None,
) -> BranchTripleRelationEntry:
    b1, b2, b3 = sorted((branch_a, branch_b, branch_c))
    return BranchTripleRelationEntry(
        type=rel_type,
        branches=(b1, b2, b3),
        transform_element_candidate=element,
        rule_code=_rule_code(rel_type),
    )


# §10.1 天干五合（5 組）與天干相沖（4 組）。五行：木0 火1 土2 金3 水4。
_STEM_PAIR_ENTRIES: Final[tuple[StemPairRelationEntry, ...]] = (
    _stem_entry(RelationType.STEM_COMBINATION, 0, 5, 2),  # 甲己土
    _stem_entry(RelationType.STEM_COMBINATION, 1, 6, 3),  # 乙庚金
    _stem_entry(RelationType.STEM_COMBINATION, 2, 7, 4),  # 丙辛水
    _stem_entry(RelationType.STEM_COMBINATION, 3, 8, 0),  # 丁壬木
    _stem_entry(RelationType.STEM_COMBINATION, 4, 9, 1),  # 戊癸火
    _stem_entry(RelationType.STEM_CLASH, 0, 6),  # 甲庚
    _stem_entry(RelationType.STEM_CLASH, 1, 7),  # 乙辛
    _stem_entry(RelationType.STEM_CLASH, 2, 8),  # 丙壬
    _stem_entry(RelationType.STEM_CLASH, 3, 9),  # 丁癸
)

# §10.2 地支兩兩關係（47 筆）：六合、生半合、墓半合、拱合、六沖、六害、三刑兩兩、
# 子卯刑、自刑、六破。午未預設化土（2）；化火（1）見 _WU_WEI_FIRE。
_WU_WEI_EARTH: Final = _branch_pair_entry(
    RelationType.BRANCH_SIX_COMBINATION, 6, 7, element=2
)  # 午未土（預設）
_WU_WEI_FIRE: Final = _branch_pair_entry(
    RelationType.BRANCH_SIX_COMBINATION, 6, 7, element=1
)  # 午未火（另說，《淵海子平》）
_BRANCH_PAIR_ENTRIES: Final[tuple[BranchPairRelationEntry, ...]] = (
    # 六合（6 組）
    _branch_pair_entry(RelationType.BRANCH_SIX_COMBINATION, 0, 1, element=2),  # 子丑土
    _branch_pair_entry(RelationType.BRANCH_SIX_COMBINATION, 2, 11, element=0),  # 寅亥木
    _branch_pair_entry(RelationType.BRANCH_SIX_COMBINATION, 3, 10, element=1),  # 卯戌火
    _branch_pair_entry(RelationType.BRANCH_SIX_COMBINATION, 4, 9, element=3),  # 辰酉金
    _branch_pair_entry(RelationType.BRANCH_SIX_COMBINATION, 5, 8, element=4),  # 巳申水
    _WU_WEI_EARTH,  # 午未土
    # 生半合（4 組）
    _branch_pair_entry(RelationType.BRANCH_SHENG_HALF_HARMONY, 8, 0, element=4),  # 申子
    _branch_pair_entry(
        RelationType.BRANCH_SHENG_HALF_HARMONY, 11, 3, element=0
    ),  # 亥卯
    _branch_pair_entry(RelationType.BRANCH_SHENG_HALF_HARMONY, 2, 6, element=1),  # 寅午
    _branch_pair_entry(RelationType.BRANCH_SHENG_HALF_HARMONY, 5, 9, element=3),  # 巳酉
    # 墓半合（4 組）
    _branch_pair_entry(RelationType.BRANCH_MU_HALF_HARMONY, 0, 4, element=4),  # 子辰
    _branch_pair_entry(RelationType.BRANCH_MU_HALF_HARMONY, 3, 7, element=0),  # 卯未
    _branch_pair_entry(RelationType.BRANCH_MU_HALF_HARMONY, 6, 10, element=1),  # 午戌
    _branch_pair_entry(RelationType.BRANCH_MU_HALF_HARMONY, 9, 1, element=3),  # 酉丑
    # 拱合（4 組）
    _branch_pair_entry(
        RelationType.BRANCH_ARCH_HARMONY, 8, 4, element=4, virtual_branch=0
    ),  # 申辰拱子
    _branch_pair_entry(
        RelationType.BRANCH_ARCH_HARMONY, 11, 7, element=0, virtual_branch=3
    ),  # 亥未拱卯
    _branch_pair_entry(
        RelationType.BRANCH_ARCH_HARMONY, 2, 10, element=1, virtual_branch=6
    ),  # 寅戌拱午
    _branch_pair_entry(
        RelationType.BRANCH_ARCH_HARMONY, 5, 1, element=3, virtual_branch=9
    ),  # 巳丑拱酉
    # 六沖（6 組）
    _branch_pair_entry(RelationType.BRANCH_CLASH, 0, 6),  # 子午
    _branch_pair_entry(RelationType.BRANCH_CLASH, 1, 7),  # 丑未
    _branch_pair_entry(RelationType.BRANCH_CLASH, 2, 8),  # 寅申
    _branch_pair_entry(RelationType.BRANCH_CLASH, 3, 9),  # 卯酉
    _branch_pair_entry(RelationType.BRANCH_CLASH, 4, 10),  # 辰戌
    _branch_pair_entry(RelationType.BRANCH_CLASH, 5, 11),  # 巳亥
    # 六害（6 組）
    _branch_pair_entry(RelationType.BRANCH_HARM, 0, 7),  # 子未
    _branch_pair_entry(RelationType.BRANCH_HARM, 1, 6),  # 丑午
    _branch_pair_entry(RelationType.BRANCH_HARM, 2, 5),  # 寅巳
    _branch_pair_entry(RelationType.BRANCH_HARM, 3, 4),  # 卯辰
    _branch_pair_entry(RelationType.BRANCH_HARM, 8, 11),  # 申亥
    _branch_pair_entry(RelationType.BRANCH_HARM, 9, 10),  # 酉戌
    # 三刑兩兩（6 組）：寅巳申、丑戌未各兩兩成立
    _branch_pair_entry(RelationType.BRANCH_PUNISHMENT_PAIR, 2, 5),  # 寅巳
    _branch_pair_entry(RelationType.BRANCH_PUNISHMENT_PAIR, 2, 8),  # 寅申
    _branch_pair_entry(RelationType.BRANCH_PUNISHMENT_PAIR, 5, 8),  # 巳申
    _branch_pair_entry(RelationType.BRANCH_PUNISHMENT_PAIR, 1, 7),  # 丑未
    _branch_pair_entry(RelationType.BRANCH_PUNISHMENT_PAIR, 1, 10),  # 丑戌
    _branch_pair_entry(RelationType.BRANCH_PUNISHMENT_PAIR, 7, 10),  # 未戌
    # 子卯刑（1 組）
    _branch_pair_entry(RelationType.BRANCH_ZI_MAO_PUNISHMENT, 0, 3),  # 子卯
    # 自刑（4 組）：辰午酉亥見同支
    _branch_pair_entry(RelationType.BRANCH_SELF_PUNISHMENT, 4, 4),  # 辰辰
    _branch_pair_entry(RelationType.BRANCH_SELF_PUNISHMENT, 6, 6),  # 午午
    _branch_pair_entry(RelationType.BRANCH_SELF_PUNISHMENT, 9, 9),  # 酉酉
    _branch_pair_entry(RelationType.BRANCH_SELF_PUNISHMENT, 11, 11),  # 亥亥
    # 六破（6 組）
    _branch_pair_entry(RelationType.BRANCH_DESTRUCTION, 0, 9),  # 子酉
    _branch_pair_entry(RelationType.BRANCH_DESTRUCTION, 1, 4),  # 丑辰
    _branch_pair_entry(RelationType.BRANCH_DESTRUCTION, 2, 11),  # 寅亥
    _branch_pair_entry(RelationType.BRANCH_DESTRUCTION, 3, 6),  # 卯午
    _branch_pair_entry(RelationType.BRANCH_DESTRUCTION, 5, 8),  # 巳申
    _branch_pair_entry(RelationType.BRANCH_DESTRUCTION, 7, 10),  # 未戌
)

# §10.2 地支三支關係（10 筆）：三合局（4）、三會局（4）、三刑整組（2）。
_BRANCH_TRIPLE_ENTRIES: Final[tuple[BranchTripleRelationEntry, ...]] = (
    # 三合局（4 組）
    _branch_triple_entry(
        RelationType.BRANCH_THREE_HARMONY, 8, 0, 4, element=4
    ),  # 申子辰水
    _branch_triple_entry(
        RelationType.BRANCH_THREE_HARMONY, 11, 3, 7, element=0
    ),  # 亥卯未木
    _branch_triple_entry(
        RelationType.BRANCH_THREE_HARMONY, 2, 6, 10, element=1
    ),  # 寅午戌火
    _branch_triple_entry(
        RelationType.BRANCH_THREE_HARMONY, 5, 9, 1, element=3
    ),  # 巳酉丑金
    # 三會局（4 組）
    _branch_triple_entry(
        RelationType.BRANCH_THREE_MEETING, 2, 3, 4, element=0
    ),  # 寅卯辰木
    _branch_triple_entry(
        RelationType.BRANCH_THREE_MEETING, 5, 6, 7, element=1
    ),  # 巳午未火
    _branch_triple_entry(
        RelationType.BRANCH_THREE_MEETING, 8, 9, 10, element=3
    ),  # 申酉戌金
    _branch_triple_entry(
        RelationType.BRANCH_THREE_MEETING, 11, 0, 1, element=4
    ),  # 亥子丑水
    # 三刑整組（2 組）
    _branch_triple_entry(RelationType.BRANCH_PUNISHMENT_FULL, 2, 5, 8),  # 寅巳申
    _branch_triple_entry(RelationType.BRANCH_PUNISHMENT_FULL, 1, 10, 7),  # 丑戌未
)


def _index_stem_pairs(
    entries: tuple[StemPairRelationEntry, ...],
) -> Mapping[tuple[int, int], tuple[StemPairRelationEntry, ...]]:
    grouped: dict[tuple[int, int], list[StemPairRelationEntry]] = {}
    for entry in entries:
        grouped.setdefault(entry.stems, []).append(entry)
    return MappingProxyType(
        {
            key: tuple(sorted(items, key=lambda e: _RELATION_TYPE_ORDER[e.type]))
            for key, items in grouped.items()
        }
    )


def _index_branch_pairs(
    entries: tuple[BranchPairRelationEntry, ...],
) -> Mapping[tuple[int, int], tuple[BranchPairRelationEntry, ...]]:
    grouped: dict[tuple[int, int], list[BranchPairRelationEntry]] = {}
    for entry in entries:
        grouped.setdefault(entry.branches, []).append(entry)
    return MappingProxyType(
        {
            key: tuple(sorted(items, key=lambda e: _RELATION_TYPE_ORDER[e.type]))
            for key, items in grouped.items()
        }
    )


def _index_branch_triples(
    entries: tuple[BranchTripleRelationEntry, ...],
) -> Mapping[tuple[int, int, int], tuple[BranchTripleRelationEntry, ...]]:
    grouped: dict[tuple[int, int, int], list[BranchTripleRelationEntry]] = {}
    for entry in entries:
        grouped.setdefault(entry.branches, []).append(entry)
    return MappingProxyType(
        {
            key: tuple(sorted(items, key=lambda e: _RELATION_TYPE_ORDER[e.type]))
            for key, items in grouped.items()
        }
    )


_STEM_PAIR_INDEX: Final = _index_stem_pairs(_STEM_PAIR_ENTRIES)
_BRANCH_PAIR_ENTRIES_BY_WU_WEI: Final[
    Mapping[WuWeiCombination, tuple[BranchPairRelationEntry, ...]]
] = MappingProxyType(
    {
        WuWeiCombination.EARTH: _BRANCH_PAIR_ENTRIES,
        WuWeiCombination.FIRE: tuple(
            _WU_WEI_FIRE if entry is _WU_WEI_EARTH else entry
            for entry in _BRANCH_PAIR_ENTRIES
        ),
    }
)
_BRANCH_PAIR_INDEX: Final = MappingProxyType(
    {
        setting: _index_branch_pairs(entries)
        for setting, entries in _BRANCH_PAIR_ENTRIES_BY_WU_WEI.items()
    }
)
_BRANCH_TRIPLE_INDEX: Final = _index_branch_triples(_BRANCH_TRIPLE_ENTRIES)


def _validate_index(value: int, upper_exclusive: int, label: str) -> None:
    if isinstance(value, bool) or not (0 <= value < upper_exclusive):
        raise ValueError(
            f"{label} index out of range [0, {upper_exclusive}): {value!r}"
        )


def stem_pair_relations(stem_a: int, stem_b: int) -> tuple[StemPairRelationEntry, ...]:
    """Look up all relations between two stems (order-independent)."""
    _validate_index(stem_a, 10, "stem")
    _validate_index(stem_b, 10, "stem")
    key = (stem_a, stem_b) if stem_a <= stem_b else (stem_b, stem_a)
    return _STEM_PAIR_INDEX.get(key, ())


def branch_pair_relations(
    branch_a: int, branch_b: int, wu_wei_combination: WuWeiCombination
) -> tuple[BranchPairRelationEntry, ...]:
    """Look up all pair relations between two branches (order-independent)."""
    _validate_index(branch_a, 12, "branch")
    _validate_index(branch_b, 12, "branch")
    key = (branch_a, branch_b) if branch_a <= branch_b else (branch_b, branch_a)
    return _BRANCH_PAIR_INDEX[wu_wei_combination].get(key, ())


def branch_triple_relations(
    branch_a: int, branch_b: int, branch_c: int
) -> tuple[BranchTripleRelationEntry, ...]:
    """Look up all triple relations among three branches (order-independent)."""
    _validate_index(branch_a, 12, "branch")
    _validate_index(branch_b, 12, "branch")
    _validate_index(branch_c, 12, "branch")
    if branch_a == branch_b or branch_a == branch_c or branch_b == branch_c:
        return ()
    b1, b2, b3 = sorted((branch_a, branch_b, branch_c))
    return _BRANCH_TRIPLE_INDEX.get((b1, b2, b3), ())


def all_stem_pair_relations() -> tuple[StemPairRelationEntry, ...]:
    """Return every stem-pair relation in canonical order."""
    return _STEM_PAIR_ENTRIES


def all_branch_pair_relations(
    wu_wei_combination: WuWeiCombination,
) -> tuple[BranchPairRelationEntry, ...]:
    """Return every branch-pair relation in canonical order."""
    return _BRANCH_PAIR_ENTRIES_BY_WU_WEI[wu_wei_combination]


def all_branch_triple_relations() -> tuple[BranchTripleRelationEntry, ...]:
    """Return every branch-triple relation in canonical order."""
    return _BRANCH_TRIPLE_ENTRIES
