"""T061（FR-016；SC-002；R-10）。

從 `專案素材/ba-zi-kai-fa-zi-liao-gui-ge-shu.md` v2.4.6 §10.1–§10.3 逐一抄成字面量，
窮舉所有天干兩兩、地支兩兩與地支三支關係組合，以及全部非關係組合為空。

索引約定（data-model §0）：
- 天干 0–9：甲0 乙1 丙2 丁3 戊4 己5 庚6 辛7 壬8 癸9
- 地支 0–11：子0 丑1 寅2 卯3 辰4 巳5 午6 未7 申8 酉9 戌10 亥11
- 五行 0–4：木0 火1 土2 金3 水4
"""

from __future__ import annotations

from itertools import combinations, permutations
from typing import Final

import pytest

from hbof.bazi.domain.codes import RelationType
from hbof.bazi.domain.tables.relations import (
    BranchPairRelationEntry,
    BranchTripleRelationEntry,
    StemPairRelationEntry,
    all_branch_pair_relations,
    all_branch_triple_relations,
    all_stem_pair_relations,
    branch_pair_relations,
    branch_triple_relations,
    stem_pair_relations,
)

# --- §10.1 天干關係字面量 ------------------------------------------------------------

# 五合（5 組）：甲己土、乙庚金、丙辛水、丁壬木、戊癸火
EXPECTED_STEM_COMBINATIONS: Final[tuple[tuple[int, int, int], ...]] = (
    (0, 5, 2),  # 甲己 → 土
    (1, 6, 3),  # 乙庚 → 金
    (2, 7, 4),  # 丙辛 → 水
    (3, 8, 0),  # 丁壬 → 木
    (4, 9, 1),  # 戊癸 → 火
)

# 相沖（4 組）：甲庚、乙辛、丙壬、丁癸（戊己土居中不沖）
EXPECTED_STEM_CLASHES: Final[tuple[tuple[int, int], ...]] = (
    (0, 6),  # 甲庚
    (1, 7),  # 乙辛
    (2, 8),  # 丙壬
    (3, 9),  # 丁癸
)

# 全量天干對照表（用於窮舉全部 10×10 組合，確認無多餘項目）
EXPECTED_STEM_PAIR_MAP: Final[
    dict[tuple[int, int], tuple[tuple[RelationType, int | None, str], ...]]
] = {
    (0, 5): ((RelationType.STEM_COMBINATION, 2, "REL_STEM_COMBINATION"),),
    (1, 6): ((RelationType.STEM_COMBINATION, 3, "REL_STEM_COMBINATION"),),
    (2, 7): ((RelationType.STEM_COMBINATION, 4, "REL_STEM_COMBINATION"),),
    (3, 8): ((RelationType.STEM_COMBINATION, 0, "REL_STEM_COMBINATION"),),
    (4, 9): ((RelationType.STEM_COMBINATION, 1, "REL_STEM_COMBINATION"),),
    (0, 6): ((RelationType.STEM_CLASH, None, "REL_STEM_CLASH"),),
    (1, 7): ((RelationType.STEM_CLASH, None, "REL_STEM_CLASH"),),
    (2, 8): ((RelationType.STEM_CLASH, None, "REL_STEM_CLASH"),),
    (3, 9): ((RelationType.STEM_CLASH, None, "REL_STEM_CLASH"),),
}


# --- §10.2 地支兩兩關係字面量 --------------------------------------------------------

# 六合（6 組）：子丑土、寅亥木、卯戌火、辰酉金、巳申水、午未土（預設）
EXPECTED_BRANCH_SIX_COMBINATIONS: Final[tuple[tuple[int, int, int], ...]] = (
    (0, 1, 2),  # 子丑 → 土
    (2, 11, 0),  # 寅亥 → 木
    (3, 10, 1),  # 卯戌 → 火
    (4, 9, 3),  # 辰酉 → 金
    (5, 8, 4),  # 巳申 → 水
    (6, 7, 2),  # 午未 → 土（預設）
)

# 生半合（4 組）：申子水、亥卯木、寅午火、巳酉金
EXPECTED_SHENG_HALF_HARMONIES: Final[tuple[tuple[int, int, int], ...]] = (
    (0, 8, 4),  # 申子 → 水
    (3, 11, 0),  # 亥卯 → 木
    (2, 6, 1),  # 寅午 → 火
    (5, 9, 3),  # 巳酉 → 金
)

# 墓半合（4 組）：子辰水、卯未木、午戌火、酉丑金
EXPECTED_MU_HALF_HARMONIES: Final[tuple[tuple[int, int, int], ...]] = (
    (0, 4, 4),  # 子辰 → 水
    (3, 7, 0),  # 卯未 → 木
    (6, 10, 1),  # 午戌 → 火
    (1, 9, 3),  # 酉丑 → 金
)

# 拱合（4 組）：申辰拱子水、亥未拱卯木、寅戌拱午火、巳丑拱酉金
EXPECTED_ARCH_HARMONIES: Final[tuple[tuple[int, int, int, int], ...]] = (
    (4, 8, 4, 0),  # 申辰 → 水，拱子(0)
    (7, 11, 0, 3),  # 亥未 → 木，拱卯(3)
    (2, 10, 1, 6),  # 寅戌 → 火，拱午(6)
    (1, 5, 3, 9),  # 巳丑 → 金，拱酉(9)
)

# 六沖（6 組）：子午、丑未、寅申、卯酉、辰戌、巳亥
EXPECTED_BRANCH_CLASHES: Final[tuple[tuple[int, int], ...]] = (
    (0, 6),  # 子午
    (1, 7),  # 丑未
    (2, 8),  # 寅申
    (3, 9),  # 卯酉
    (4, 10),  # 辰戌
    (5, 11),  # 巳亥
)

# 六害（6 組）：子未、丑午、寅巳、卯辰、申亥、酉戌
EXPECTED_BRANCH_HARMS: Final[tuple[tuple[int, int], ...]] = (
    (0, 7),  # 子未
    (1, 6),  # 丑午
    (2, 5),  # 寅巳
    (3, 4),  # 卯辰
    (8, 11),  # 申亥
    (9, 10),  # 酉戌
)

# 三刑兩兩（6 組）：寅巳申（無恩之刑）與丑戌未（恃勢之刑）各兩兩成立
EXPECTED_BRANCH_PUNISHMENT_PAIRS: Final[tuple[tuple[int, int], ...]] = (
    (2, 5),  # 寅巳
    (2, 8),  # 寅申
    (5, 8),  # 巳申
    (1, 7),  # 丑未
    (1, 10),  # 丑戌
    (7, 10),  # 未戌
)

# 子卯刑（1 組）：無禮之刑
EXPECTED_ZI_MAO_PUNISHMENT: Final[tuple[tuple[int, int], ...]] = (
    (0, 3),  # 子卯
)

# 自刑（4 組）：辰、午、酉、亥見同支
EXPECTED_SELF_PUNISHMENTS: Final[tuple[tuple[int, int], ...]] = (
    (4, 4),  # 辰辰
    (6, 6),  # 午午
    (9, 9),  # 酉酉
    (11, 11),  # 亥亥
)

# 六破（6 組）：子酉、丑辰、寅亥、卯午、巳申、未戌
EXPECTED_BRANCH_DESTRUCTIONS: Final[tuple[tuple[int, int], ...]] = (
    (0, 9),  # 子酉
    (1, 4),  # 丑辰
    (2, 11),  # 寅亥
    (3, 6),  # 卯午
    (5, 8),  # 巳申
    (7, 10),  # 未戌
)

# 全部 40 組非空地支兩兩對（合計 47 筆關係，重疊依 RelationType 列舉次序）
EXPECTED_BRANCH_PAIR_MAP: Final[
    dict[
        tuple[int, int],
        tuple[tuple[RelationType, int | None, int | None, str], ...],
    ]
] = {
    (0, 1): (
        (RelationType.BRANCH_SIX_COMBINATION, 2, None, "REL_BRANCH_SIX_COMBINATION"),
    ),
    (0, 3): (
        (
            RelationType.BRANCH_ZI_MAO_PUNISHMENT,
            None,
            None,
            "REL_BRANCH_ZI_MAO_PUNISHMENT",
        ),
    ),
    (0, 4): (
        (RelationType.BRANCH_MU_HALF_HARMONY, 4, None, "REL_BRANCH_MU_HALF_HARMONY"),
    ),
    (0, 6): ((RelationType.BRANCH_CLASH, None, None, "REL_BRANCH_CLASH"),),
    (0, 7): ((RelationType.BRANCH_HARM, None, None, "REL_BRANCH_HARM"),),
    (0, 8): (
        (
            RelationType.BRANCH_SHENG_HALF_HARMONY,
            4,
            None,
            "REL_BRANCH_SHENG_HALF_HARMONY",
        ),
    ),
    (0, 9): ((RelationType.BRANCH_DESTRUCTION, None, None, "REL_BRANCH_DESTRUCTION"),),
    (1, 4): ((RelationType.BRANCH_DESTRUCTION, None, None, "REL_BRANCH_DESTRUCTION"),),
    (1, 5): ((RelationType.BRANCH_ARCH_HARMONY, 3, 9, "REL_BRANCH_ARCH_HARMONY"),),
    (1, 6): ((RelationType.BRANCH_HARM, None, None, "REL_BRANCH_HARM"),),
    (1, 7): (
        (RelationType.BRANCH_CLASH, None, None, "REL_BRANCH_CLASH"),
        (RelationType.BRANCH_PUNISHMENT_PAIR, None, None, "REL_BRANCH_PUNISHMENT_PAIR"),
    ),
    (1, 9): (
        (RelationType.BRANCH_MU_HALF_HARMONY, 3, None, "REL_BRANCH_MU_HALF_HARMONY"),
    ),
    (1, 10): (
        (RelationType.BRANCH_PUNISHMENT_PAIR, None, None, "REL_BRANCH_PUNISHMENT_PAIR"),
    ),
    (2, 5): (
        (RelationType.BRANCH_HARM, None, None, "REL_BRANCH_HARM"),
        (RelationType.BRANCH_PUNISHMENT_PAIR, None, None, "REL_BRANCH_PUNISHMENT_PAIR"),
    ),
    (2, 6): (
        (
            RelationType.BRANCH_SHENG_HALF_HARMONY,
            1,
            None,
            "REL_BRANCH_SHENG_HALF_HARMONY",
        ),
    ),
    (2, 8): (
        (RelationType.BRANCH_CLASH, None, None, "REL_BRANCH_CLASH"),
        (RelationType.BRANCH_PUNISHMENT_PAIR, None, None, "REL_BRANCH_PUNISHMENT_PAIR"),
    ),
    (2, 10): ((RelationType.BRANCH_ARCH_HARMONY, 1, 6, "REL_BRANCH_ARCH_HARMONY"),),
    (2, 11): (
        (RelationType.BRANCH_SIX_COMBINATION, 0, None, "REL_BRANCH_SIX_COMBINATION"),
        (RelationType.BRANCH_DESTRUCTION, None, None, "REL_BRANCH_DESTRUCTION"),
    ),
    (3, 4): ((RelationType.BRANCH_HARM, None, None, "REL_BRANCH_HARM"),),
    (3, 6): ((RelationType.BRANCH_DESTRUCTION, None, None, "REL_BRANCH_DESTRUCTION"),),
    (3, 7): (
        (RelationType.BRANCH_MU_HALF_HARMONY, 0, None, "REL_BRANCH_MU_HALF_HARMONY"),
    ),
    (3, 9): ((RelationType.BRANCH_CLASH, None, None, "REL_BRANCH_CLASH"),),
    (3, 10): (
        (RelationType.BRANCH_SIX_COMBINATION, 1, None, "REL_BRANCH_SIX_COMBINATION"),
    ),
    (3, 11): (
        (
            RelationType.BRANCH_SHENG_HALF_HARMONY,
            0,
            None,
            "REL_BRANCH_SHENG_HALF_HARMONY",
        ),
    ),
    (4, 4): (
        (RelationType.BRANCH_SELF_PUNISHMENT, None, None, "REL_BRANCH_SELF_PUNISHMENT"),
    ),
    (4, 8): ((RelationType.BRANCH_ARCH_HARMONY, 4, 0, "REL_BRANCH_ARCH_HARMONY"),),
    (4, 9): (
        (RelationType.BRANCH_SIX_COMBINATION, 3, None, "REL_BRANCH_SIX_COMBINATION"),
    ),
    (4, 10): ((RelationType.BRANCH_CLASH, None, None, "REL_BRANCH_CLASH"),),
    (5, 8): (
        (RelationType.BRANCH_SIX_COMBINATION, 4, None, "REL_BRANCH_SIX_COMBINATION"),
        (RelationType.BRANCH_PUNISHMENT_PAIR, None, None, "REL_BRANCH_PUNISHMENT_PAIR"),
        (RelationType.BRANCH_DESTRUCTION, None, None, "REL_BRANCH_DESTRUCTION"),
    ),
    (5, 9): (
        (
            RelationType.BRANCH_SHENG_HALF_HARMONY,
            3,
            None,
            "REL_BRANCH_SHENG_HALF_HARMONY",
        ),
    ),
    (5, 11): ((RelationType.BRANCH_CLASH, None, None, "REL_BRANCH_CLASH"),),
    (6, 6): (
        (RelationType.BRANCH_SELF_PUNISHMENT, None, None, "REL_BRANCH_SELF_PUNISHMENT"),
    ),
    (6, 7): (
        (RelationType.BRANCH_SIX_COMBINATION, 2, None, "REL_BRANCH_SIX_COMBINATION"),
    ),
    (6, 10): (
        (RelationType.BRANCH_MU_HALF_HARMONY, 1, None, "REL_BRANCH_MU_HALF_HARMONY"),
    ),
    (7, 10): (
        (RelationType.BRANCH_PUNISHMENT_PAIR, None, None, "REL_BRANCH_PUNISHMENT_PAIR"),
        (RelationType.BRANCH_DESTRUCTION, None, None, "REL_BRANCH_DESTRUCTION"),
    ),
    (7, 11): ((RelationType.BRANCH_ARCH_HARMONY, 0, 3, "REL_BRANCH_ARCH_HARMONY"),),
    (8, 11): ((RelationType.BRANCH_HARM, None, None, "REL_BRANCH_HARM"),),
    (9, 9): (
        (RelationType.BRANCH_SELF_PUNISHMENT, None, None, "REL_BRANCH_SELF_PUNISHMENT"),
    ),
    (9, 10): ((RelationType.BRANCH_HARM, None, None, "REL_BRANCH_HARM"),),
    (11, 11): (
        (RelationType.BRANCH_SELF_PUNISHMENT, None, None, "REL_BRANCH_SELF_PUNISHMENT"),
    ),
}


# --- §10.2 地支三支關係字面量 --------------------------------------------------------

# 三合局（4 組）：申子辰水、亥卯未木、寅午戌火、巳酉丑金
EXPECTED_THREE_HARMONIES: Final[tuple[tuple[int, int, int, int], ...]] = (
    (0, 4, 8, 4),  # 申子辰 → 水
    (3, 7, 11, 0),  # 亥卯未 → 木
    (2, 6, 10, 1),  # 寅午戌 → 火
    (1, 5, 9, 3),  # 巳酉丑 → 金
)

# 三會局（4 組）：寅卯辰木、巳午未火、申酉戌金、亥子丑水
EXPECTED_THREE_MEETINGS: Final[tuple[tuple[int, int, int, int], ...]] = (
    (2, 3, 4, 0),  # 寅卯辰 → 木
    (5, 6, 7, 1),  # 巳午未 → 火
    (8, 9, 10, 3),  # 申酉戌 → 金
    (0, 1, 11, 4),  # 亥子丑 → 水
)

# 三刑整組（2 組）：寅巳申、丑戌未
EXPECTED_PUNISHMENT_FULLS: Final[tuple[tuple[int, int, int], ...]] = (
    (2, 5, 8),  # 寅巳申
    (1, 7, 10),  # 丑戌未
)

EXPECTED_BRANCH_TRIPLE_MAP: Final[
    dict[tuple[int, int, int], tuple[tuple[RelationType, int | None, str], ...]]
] = {
    (0, 4, 8): ((RelationType.BRANCH_THREE_HARMONY, 4, "REL_BRANCH_THREE_HARMONY"),),
    (3, 7, 11): ((RelationType.BRANCH_THREE_HARMONY, 0, "REL_BRANCH_THREE_HARMONY"),),
    (2, 6, 10): ((RelationType.BRANCH_THREE_HARMONY, 1, "REL_BRANCH_THREE_HARMONY"),),
    (1, 5, 9): ((RelationType.BRANCH_THREE_HARMONY, 3, "REL_BRANCH_THREE_HARMONY"),),
    (2, 3, 4): ((RelationType.BRANCH_THREE_MEETING, 0, "REL_BRANCH_THREE_MEETING"),),
    (5, 6, 7): ((RelationType.BRANCH_THREE_MEETING, 1, "REL_BRANCH_THREE_MEETING"),),
    (8, 9, 10): ((RelationType.BRANCH_THREE_MEETING, 3, "REL_BRANCH_THREE_MEETING"),),
    (0, 1, 11): ((RelationType.BRANCH_THREE_MEETING, 4, "REL_BRANCH_THREE_MEETING"),),
    (2, 5, 8): (
        (RelationType.BRANCH_PUNISHMENT_FULL, None, "REL_BRANCH_PUNISHMENT_FULL"),
    ),
    (1, 7, 10): (
        (RelationType.BRANCH_PUNISHMENT_FULL, None, "REL_BRANCH_PUNISHMENT_FULL"),
    ),
}


# --- 1. 天干兩兩關係逐一窮舉 ---------------------------------------------------------


@pytest.mark.parametrize(("stem_a", "stem_b", "element"), EXPECTED_STEM_COMBINATIONS)
def test_stem_five_combinations(stem_a: int, stem_b: int, element: int) -> None:
    expected = (
        StemPairRelationEntry(
            type=RelationType.STEM_COMBINATION,
            stems=(stem_a, stem_b),
            transform_element_candidate=element,
            rule_code="REL_STEM_COMBINATION",
        ),
    )
    assert stem_pair_relations(stem_a, stem_b) == expected
    assert stem_pair_relations(stem_b, stem_a) == expected


@pytest.mark.parametrize(("stem_a", "stem_b"), EXPECTED_STEM_CLASHES)
def test_stem_clashes(stem_a: int, stem_b: int) -> None:
    expected = (
        StemPairRelationEntry(
            type=RelationType.STEM_CLASH,
            stems=(stem_a, stem_b),
            transform_element_candidate=None,
            rule_code="REL_STEM_CLASH",
        ),
    )
    assert stem_pair_relations(stem_a, stem_b) == expected
    assert stem_pair_relations(stem_b, stem_a) == expected


@pytest.mark.parametrize("stem_a", range(10))
@pytest.mark.parametrize("stem_b", range(10))
def test_all_100_stem_pairs_match_material_exhaustively(
    stem_a: int, stem_b: int
) -> None:
    """窮舉全部 10×10 天干對：無多餘關係、戊己不沖、相剋不單列事件（FR-018）。"""
    key = (stem_a, stem_b) if stem_a <= stem_b else (stem_b, stem_a)
    expected_specs = EXPECTED_STEM_PAIR_MAP.get(key, ())
    expected = tuple(
        StemPairRelationEntry(
            type=rel_type,
            stems=key,
            transform_element_candidate=elem,
            rule_code=rule_code,
        )
        for rel_type, elem, rule_code in expected_specs
    )
    assert stem_pair_relations(stem_a, stem_b) == expected


def test_all_stem_pair_relations_catalog_count_and_contents() -> None:
    catalog = all_stem_pair_relations()
    assert len(catalog) == 9
    assert sum(1 for e in catalog if e.type is RelationType.STEM_COMBINATION) == 5
    assert sum(1 for e in catalog if e.type is RelationType.STEM_CLASH) == 4


# --- 2. 地支兩兩關係逐一窮舉 ---------------------------------------------------------


@pytest.mark.parametrize(("b1", "b2", "element"), EXPECTED_BRANCH_SIX_COMBINATIONS)
def test_branch_six_combinations(b1: int, b2: int, element: int) -> None:
    expected_entry = BranchPairRelationEntry(
        type=RelationType.BRANCH_SIX_COMBINATION,
        branches=(b1, b2),
        transform_element_candidate=element,
        virtual_branch=None,
        rule_code="REL_BRANCH_SIX_COMBINATION",
    )
    assert expected_entry in branch_pair_relations(b1, b2)
    assert expected_entry in branch_pair_relations(b2, b1)


@pytest.mark.parametrize(("b1", "b2", "element"), EXPECTED_SHENG_HALF_HARMONIES)
def test_branch_sheng_half_harmonies(b1: int, b2: int, element: int) -> None:
    expected_entry = BranchPairRelationEntry(
        type=RelationType.BRANCH_SHENG_HALF_HARMONY,
        branches=(b1, b2),
        transform_element_candidate=element,
        virtual_branch=None,
        rule_code="REL_BRANCH_SHENG_HALF_HARMONY",
    )
    assert expected_entry in branch_pair_relations(b1, b2)
    assert expected_entry in branch_pair_relations(b2, b1)


@pytest.mark.parametrize(("b1", "b2", "element"), EXPECTED_MU_HALF_HARMONIES)
def test_branch_mu_half_harmonies(b1: int, b2: int, element: int) -> None:
    expected_entry = BranchPairRelationEntry(
        type=RelationType.BRANCH_MU_HALF_HARMONY,
        branches=(b1, b2),
        transform_element_candidate=element,
        virtual_branch=None,
        rule_code="REL_BRANCH_MU_HALF_HARMONY",
    )
    assert expected_entry in branch_pair_relations(b1, b2)
    assert expected_entry in branch_pair_relations(b2, b1)


@pytest.mark.parametrize(("b1", "b2", "element", "virtual"), EXPECTED_ARCH_HARMONIES)
def test_branch_arch_harmonies(b1: int, b2: int, element: int, virtual: int) -> None:
    expected_entry = BranchPairRelationEntry(
        type=RelationType.BRANCH_ARCH_HARMONY,
        branches=(b1, b2),
        transform_element_candidate=element,
        virtual_branch=virtual,
        rule_code="REL_BRANCH_ARCH_HARMONY",
    )
    assert expected_entry in branch_pair_relations(b1, b2)
    assert expected_entry in branch_pair_relations(b2, b1)


@pytest.mark.parametrize(("b1", "b2"), EXPECTED_BRANCH_CLASHES)
def test_branch_clashes(b1: int, b2: int) -> None:
    expected_entry = BranchPairRelationEntry(
        type=RelationType.BRANCH_CLASH,
        branches=(b1, b2),
        transform_element_candidate=None,
        virtual_branch=None,
        rule_code="REL_BRANCH_CLASH",
    )
    assert expected_entry in branch_pair_relations(b1, b2)
    assert expected_entry in branch_pair_relations(b2, b1)


@pytest.mark.parametrize(("b1", "b2"), EXPECTED_BRANCH_HARMS)
def test_branch_harms(b1: int, b2: int) -> None:
    expected_entry = BranchPairRelationEntry(
        type=RelationType.BRANCH_HARM,
        branches=(b1, b2),
        transform_element_candidate=None,
        virtual_branch=None,
        rule_code="REL_BRANCH_HARM",
    )
    assert expected_entry in branch_pair_relations(b1, b2)
    assert expected_entry in branch_pair_relations(b2, b1)


@pytest.mark.parametrize(("b1", "b2"), EXPECTED_BRANCH_PUNISHMENT_PAIRS)
def test_branch_punishment_pairs(b1: int, b2: int) -> None:
    expected_entry = BranchPairRelationEntry(
        type=RelationType.BRANCH_PUNISHMENT_PAIR,
        branches=(b1, b2),
        transform_element_candidate=None,
        virtual_branch=None,
        rule_code="REL_BRANCH_PUNISHMENT_PAIR",
    )
    assert expected_entry in branch_pair_relations(b1, b2)
    assert expected_entry in branch_pair_relations(b2, b1)


@pytest.mark.parametrize(("b1", "b2"), EXPECTED_ZI_MAO_PUNISHMENT)
def test_branch_zi_mao_punishment(b1: int, b2: int) -> None:
    expected = (
        BranchPairRelationEntry(
            type=RelationType.BRANCH_ZI_MAO_PUNISHMENT,
            branches=(b1, b2),
            transform_element_candidate=None,
            virtual_branch=None,
            rule_code="REL_BRANCH_ZI_MAO_PUNISHMENT",
        ),
    )
    assert branch_pair_relations(b1, b2) == expected
    assert branch_pair_relations(b2, b1) == expected


@pytest.mark.parametrize(("b1", "b2"), EXPECTED_SELF_PUNISHMENTS)
def test_branch_self_punishments(b1: int, b2: int) -> None:
    expected = (
        BranchPairRelationEntry(
            type=RelationType.BRANCH_SELF_PUNISHMENT,
            branches=(b1, b2),
            transform_element_candidate=None,
            virtual_branch=None,
            rule_code="REL_BRANCH_SELF_PUNISHMENT",
        ),
    )
    assert branch_pair_relations(b1, b2) == expected


@pytest.mark.parametrize("branch", (0, 1, 2, 3, 5, 7, 8, 10))
def test_non_self_punishment_same_branches_return_empty(branch: int) -> None:
    """除辰午酉亥外，同支不構成自刑（如巳巳不屬自刑）。"""
    assert branch_pair_relations(branch, branch) == ()


@pytest.mark.parametrize(("b1", "b2"), EXPECTED_BRANCH_DESTRUCTIONS)
def test_branch_destructions(b1: int, b2: int) -> None:
    expected_entry = BranchPairRelationEntry(
        type=RelationType.BRANCH_DESTRUCTION,
        branches=(b1, b2),
        transform_element_candidate=None,
        virtual_branch=None,
        rule_code="REL_BRANCH_DESTRUCTION",
    )
    assert expected_entry in branch_pair_relations(b1, b2)
    assert expected_entry in branch_pair_relations(b2, b1)


@pytest.mark.parametrize("branch_a", range(12))
@pytest.mark.parametrize("branch_b", range(12))
def test_all_144_branch_pairs_match_material_exhaustively(
    branch_a: int, branch_b: int
) -> None:
    """窮舉全部 12×12 地支對：每對的重疊與無關係皆精確吻合素材 §10.2。"""
    key = (branch_a, branch_b) if branch_a <= branch_b else (branch_b, branch_a)
    expected_specs = EXPECTED_BRANCH_PAIR_MAP.get(key, ())
    expected = tuple(
        BranchPairRelationEntry(
            type=rel_type,
            branches=key,
            transform_element_candidate=elem,
            virtual_branch=virtual,
            rule_code=rule_code,
        )
        for rel_type, elem, virtual, rule_code in expected_specs
    )
    assert branch_pair_relations(branch_a, branch_b) == expected


def test_all_branch_pair_relations_catalog_counts() -> None:
    catalog = all_branch_pair_relations()
    assert len(catalog) == 47
    counts = {
        rel_type: sum(1 for e in catalog if e.type is rel_type)
        for rel_type in (
            RelationType.BRANCH_SIX_COMBINATION,
            RelationType.BRANCH_SHENG_HALF_HARMONY,
            RelationType.BRANCH_MU_HALF_HARMONY,
            RelationType.BRANCH_ARCH_HARMONY,
            RelationType.BRANCH_CLASH,
            RelationType.BRANCH_HARM,
            RelationType.BRANCH_PUNISHMENT_PAIR,
            RelationType.BRANCH_ZI_MAO_PUNISHMENT,
            RelationType.BRANCH_SELF_PUNISHMENT,
            RelationType.BRANCH_DESTRUCTION,
        )
    }
    assert counts == {
        RelationType.BRANCH_SIX_COMBINATION: 6,
        RelationType.BRANCH_SHENG_HALF_HARMONY: 4,
        RelationType.BRANCH_MU_HALF_HARMONY: 4,
        RelationType.BRANCH_ARCH_HARMONY: 4,
        RelationType.BRANCH_CLASH: 6,
        RelationType.BRANCH_HARM: 6,
        RelationType.BRANCH_PUNISHMENT_PAIR: 6,
        RelationType.BRANCH_ZI_MAO_PUNISHMENT: 1,
        RelationType.BRANCH_SELF_PUNISHMENT: 4,
        RelationType.BRANCH_DESTRUCTION: 6,
    }


# --- 3. 地支三支關係逐一窮舉 ---------------------------------------------------------


@pytest.mark.parametrize(("b1", "b2", "b3", "element"), EXPECTED_THREE_HARMONIES)
def test_branch_three_harmonies_all_permutations(
    b1: int, b2: int, b3: int, element: int
) -> None:
    expected = (
        BranchTripleRelationEntry(
            type=RelationType.BRANCH_THREE_HARMONY,
            branches=(b1, b2, b3),
            transform_element_candidate=element,
            rule_code="REL_BRANCH_THREE_HARMONY",
        ),
    )
    for perm in permutations((b1, b2, b3)):
        assert branch_triple_relations(*perm) == expected


@pytest.mark.parametrize(("b1", "b2", "b3", "element"), EXPECTED_THREE_MEETINGS)
def test_branch_three_meetings_all_permutations(
    b1: int, b2: int, b3: int, element: int
) -> None:
    expected = (
        BranchTripleRelationEntry(
            type=RelationType.BRANCH_THREE_MEETING,
            branches=(b1, b2, b3),
            transform_element_candidate=element,
            rule_code="REL_BRANCH_THREE_MEETING",
        ),
    )
    for perm in permutations((b1, b2, b3)):
        assert branch_triple_relations(*perm) == expected


@pytest.mark.parametrize(("b1", "b2", "b3"), EXPECTED_PUNISHMENT_FULLS)
def test_branch_punishment_full_all_permutations(b1: int, b2: int, b3: int) -> None:
    expected = (
        BranchTripleRelationEntry(
            type=RelationType.BRANCH_PUNISHMENT_FULL,
            branches=(b1, b2, b3),
            transform_element_candidate=None,
            rule_code="REL_BRANCH_PUNISHMENT_FULL",
        ),
    )
    for perm in permutations((b1, b2, b3)):
        assert branch_triple_relations(*perm) == expected


def test_all_220_distinct_branch_triples_match_material_exhaustively() -> None:
    """窮舉 C(12, 3) = 220 組相異三支組合，
    確認恰 10 組成局／整組刑，其餘 210 組為空。
    """
    for triple in combinations(range(12), 3):
        expected_specs = EXPECTED_BRANCH_TRIPLE_MAP.get(triple, ())
        expected = tuple(
            BranchTripleRelationEntry(
                type=rel_type,
                branches=triple,
                transform_element_candidate=elem,
                rule_code=rule_code,
            )
            for rel_type, elem, rule_code in expected_specs
        )
        assert branch_triple_relations(*triple) == expected


def test_duplicate_branches_in_triple_return_empty() -> None:
    assert branch_triple_relations(0, 0, 4) == ()
    assert branch_triple_relations(2, 5, 5) == ()
    assert branch_triple_relations(4, 4, 4) == ()


def test_all_branch_triple_relations_catalog_counts() -> None:
    catalog = all_branch_triple_relations()
    assert len(catalog) == 10
    assert sum(1 for e in catalog if e.type is RelationType.BRANCH_THREE_HARMONY) == 4
    assert sum(1 for e in catalog if e.type is RelationType.BRANCH_THREE_MEETING) == 4
    assert sum(1 for e in catalog if e.type is RelationType.BRANCH_PUNISHMENT_FULL) == 2


# --- 4. 越界輸入檢查 -----------------------------------------------------------------


@pytest.mark.parametrize(("a", "b"), [(-1, 0), (0, 10), (10, 0)])
def test_stem_pair_out_of_range_raises_value_error(a: int, b: int) -> None:
    with pytest.raises(ValueError):
        stem_pair_relations(a, b)


@pytest.mark.parametrize(("a", "b"), [(-1, 0), (0, 12), (12, 0)])
def test_branch_pair_out_of_range_raises_value_error(a: int, b: int) -> None:
    with pytest.raises(ValueError):
        branch_pair_relations(a, b)


@pytest.mark.parametrize(("a", "b", "c"), [(-1, 0, 1), (0, 12, 1), (0, 1, 12)])
def test_branch_triple_out_of_range_raises_value_error(a: int, b: int, c: int) -> None:
    with pytest.raises(ValueError):
        branch_triple_relations(a, b, c)
