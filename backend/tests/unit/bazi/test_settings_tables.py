"""T106c（FR-009、FR-010、FR-016、FR-040；SC-002；SPEC-003）。

三個非預設設定的查表全組合。素材 `專案素材/ba-zi-kai-fa-zi-liao-gui-ge-shu.md`
v2.4.6：
- 書本版藏干：§4.1 藏干表與第 169 行「書本版『丙戊庚』作可切換設定，切換只影響
  巳的庚／戊權重與標籤」、§6.7（第 291 行）。巳為丙（本）戊（中）庚（餘）。
- 水土同宮：§9 文字（第 412 行）逐格列出戊、己 24 格；§6.7（第 289 行）「隨壬癸
  （戊申起、己卯起）」。其餘八干同 §9 表。
- 午未合化化火：§10.2「午未（預設土，另說火）」、§6.7「午未合化：化土／化火」；
  data-model §1.6、§2.27（`rule_code` 仍為 `REL_BRANCH_SIX_COMBINATION`）。

預期值全部是字面量：天干甲=0、地支子=0、五行木火土金水=0–4（data-model §0）。
參數化只選取格子，不計算預期值。
"""

from __future__ import annotations

from collections import Counter

import pytest

from hbof.bazi.domain.codes import (
    EarthGrowth,
    GrowthStage,
    HiddenStemOrder,
    QiPosition,
    RelationType,
    WuWeiCombination,
)
from hbof.bazi.domain.tables.growth import growth_stage
from hbof.bazi.domain.tables.hidden_stems import hidden_stems
from hbof.bazi.domain.tables.relations import (
    BranchPairRelationEntry,
    all_branch_pair_relations,
    branch_pair_relations,
)
from tests.unit.bazi._relation_expectations import EXPECTED_BRANCH_PAIR_MAP

# --- 書本版藏干（hidden_stem_order=book） ---------------------------------------------

# §4.1 逐支抄錄（干、氣位、十分之一單位的 w）；巳改為書本版丙戊庚，其餘 11 支同軟體版。
_BOOK_HIDDEN_STEMS = (
    ((9, "zhuanqi", 12),),  # 子 癸
    ((5, "benqi", 10), (9, "zhongqi", 5), (7, "yuqi", 3)),  # 丑 己癸辛
    ((0, "benqi", 10), (2, "zhongqi", 5), (4, "yuqi", 3)),  # 寅 甲丙戊
    ((1, "zhuanqi", 12),),  # 卯 乙
    ((4, "benqi", 10), (1, "zhongqi", 5), (9, "yuqi", 3)),  # 辰 戊乙癸
    ((2, "benqi", 10), (4, "zhongqi", 5), (6, "yuqi", 3)),  # 巳 丙戊庚（書本版）
    ((3, "benqi", 10), (5, "zhongqi", 5)),  # 午 丁己
    ((5, "benqi", 10), (3, "zhongqi", 5), (1, "yuqi", 3)),  # 未 己丁乙
    ((6, "benqi", 10), (8, "zhongqi", 5), (4, "yuqi", 3)),  # 申 庚壬戊
    ((7, "zhuanqi", 12),),  # 酉 辛
    ((4, "benqi", 10), (7, "zhongqi", 5), (3, "yuqi", 3)),  # 戌 戊辛丁
    ((8, "benqi", 10), (0, "zhongqi", 5)),  # 亥 壬甲
)


@pytest.mark.parametrize("branch", range(12))
def test_book_hidden_stems(branch: int) -> None:
    entries = hidden_stems(branch, HiddenStemOrder.BOOK)
    assert isinstance(entries, tuple)
    assert len(entries) == len(_BOOK_HIDDEN_STEMS[branch])
    for entry, expected in zip(entries, _BOOK_HIDDEN_STEMS[branch], strict=True):
        assert isinstance(entry.qi_position, QiPosition)
        assert isinstance(entry.weight_tenths, int)
        assert (entry.stem, entry.qi_position.value, entry.weight_tenths) == expected


def test_software_si_unchanged_by_default_order() -> None:
    # 對照組：預設軟體版巳仍為丙（本）庚（中）戊（餘）。
    entries = hidden_stems(5, HiddenStemOrder.SOFTWARE)
    assert [(e.stem, e.qi_position.value, e.weight_tenths) for e in entries] == [
        (2, "benqi", 10),
        (6, "zhongqi", 5),
        (4, "yuqi", 3),
    ]


# --- 水土同宮（earth_growth=water_earth） ---------------------------------------------

# 列甲至癸，欄子至亥。甲乙丙丁庚辛壬癸抄 §9 表；戊、己抄 §9 水土同宮文字。
_WATER_EARTH_GROWTH = (
    "muyu guandai linguan diwang shuai bing si mu jue tai yang changsheng",  # 甲
    "bing shuai diwang linguan guandai muyu changsheng yang tai jue mu si",  # 乙
    "tai yang changsheng muyu guandai linguan diwang shuai bing si mu jue",  # 丙
    "jue mu si bing shuai diwang linguan guandai muyu changsheng yang tai",  # 丁
    # 戊：長生申 沐浴酉 冠帶戌 臨官亥 帝旺子 衰丑 病寅 死卯 墓辰 絕巳 胎午 養未
    "diwang shuai bing si mu jue tai yang changsheng muyu guandai linguan",
    # 己：長生卯 沐浴寅 冠帶丑 臨官子 帝旺亥 衰戌 病酉 死申 墓未 絕午 胎巳 養辰
    "linguan guandai muyu changsheng yang tai jue mu si bing shuai diwang",
    "si mu jue tai yang changsheng muyu guandai linguan diwang shuai bing",  # 庚
    "changsheng yang tai jue mu si bing shuai diwang linguan guandai muyu",  # 辛
    "diwang shuai bing si mu jue tai yang changsheng muyu guandai linguan",  # 壬
    "linguan guandai muyu changsheng yang tai jue mu si bing shuai diwang",  # 癸
)


@pytest.mark.parametrize("stem", range(10))
@pytest.mark.parametrize("branch", range(12))
def test_water_earth_growth_stage(stem: int, branch: int) -> None:
    actual = growth_stage(stem, branch, EarthGrowth.WATER_EARTH)
    assert isinstance(actual, GrowthStage)
    assert actual.value == _WATER_EARTH_GROWTH[stem].split()[branch]


# 對照組：§9 表「丙、戊」「丁、己」兩列（火土同宮，欄子至亥）。
_FIRE_EARTH_WU_JI = {
    4: "tai yang changsheng muyu guandai linguan diwang shuai bing si mu jue",
    5: "jue mu si bing shuai diwang linguan guandai muyu changsheng yang tai",
}


@pytest.mark.parametrize("stem", [4, 5])
@pytest.mark.parametrize("branch", range(12))
def test_fire_earth_wu_ji_unchanged_by_default(stem: int, branch: int) -> None:
    actual = growth_stage(stem, branch, EarthGrowth.FIRE_EARTH)
    assert actual.value == _FIRE_EARTH_WU_JI[stem].split()[branch]


# --- 午未合化化火（wu_wei_combination=fire） ------------------------------------------


def _six_combination(b1: int, b2: int, element: int) -> BranchPairRelationEntry:
    return BranchPairRelationEntry(
        type=RelationType.BRANCH_SIX_COMBINATION,
        branches=(b1, b2),
        transform_element_candidate=element,
        virtual_branch=None,
        rule_code="REL_BRANCH_SIX_COMBINATION",
    )


@pytest.mark.parametrize(
    ("setting", "element"),
    [(WuWeiCombination.FIRE, 1), (WuWeiCombination.EARTH, 2)],
)
def test_wu_wei_six_combination_candidate(
    setting: WuWeiCombination, element: int
) -> None:
    # §10.2：午未只有六合一種兩支關係（不在六害、六破、刑表內）。
    expected = (_six_combination(6, 7, element),)
    assert branch_pair_relations(6, 7, setting) == expected
    assert branch_pair_relations(7, 6, setting) == expected


# §10.2 其餘五組六合的化五行候選：子丑土、寅亥木、卯戌火、辰酉金、巳申水。
_OTHER_SIX_COMBINATIONS = [(0, 1, 2), (2, 11, 0), (3, 10, 1), (4, 9, 3), (5, 8, 4)]


@pytest.mark.parametrize(("b1", "b2", "element"), _OTHER_SIX_COMBINATIONS)
def test_other_six_combinations_unchanged_under_fire(
    b1: int, b2: int, element: int
) -> None:
    assert _six_combination(b1, b2, element) in branch_pair_relations(
        b1, b2, WuWeiCombination.FIRE
    )


# 化火的預期值：T061 字面量表 EXPECTED_BRANCH_PAIR_MAP，只把午未那一格的六合
# 化五行候選由土（2）換成火（1），其餘照表。
def _fire_expected(key: tuple[int, int]) -> tuple[BranchPairRelationEntry, ...]:
    return tuple(
        BranchPairRelationEntry(
            type=rel_type,
            branches=key,
            transform_element_candidate=(
                1
                if key == (6, 7) and rel_type is RelationType.BRANCH_SIX_COMBINATION
                else element
            ),
            virtual_branch=virtual,
            rule_code=rule_code,
        )
        for rel_type, element, virtual, rule_code in EXPECTED_BRANCH_PAIR_MAP.get(
            key, ()
        )
    )


def test_fire_catalog_differs_only_in_wu_wei() -> None:
    # 化火總表恰為 47 筆，內容與字面量表（午未換成火）相同，午未只有一筆且為火（1）。
    expected = [
        entry for key in EXPECTED_BRANCH_PAIR_MAP for entry in _fire_expected(key)
    ]
    assert len(expected) == 47
    fire = all_branch_pair_relations(WuWeiCombination.FIRE)
    assert len(fire) == 47
    assert Counter(fire) == Counter(expected)
    assert [e for e in fire if e.branches == (6, 7)] == [_six_combination(6, 7, 1)]


_NON_WU_WEI_PAIRS = [
    (b1, b2) for b1 in range(12) for b2 in range(12) if {b1, b2} != {6, 7}
]


@pytest.mark.parametrize(("b1", "b2"), _NON_WU_WEI_PAIRS)
def test_non_wu_wei_pairs_identical_under_fire(b1: int, b2: int) -> None:
    # 午未以外的 142 組有序支對，化火時與 T061 字面量表相同。
    key = (b1, b2) if b1 <= b2 else (b2, b1)
    assert branch_pair_relations(b1, b2, WuWeiCombination.FIRE) == _fire_expected(key)
