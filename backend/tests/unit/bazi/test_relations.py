"""T062（FR-016～FR-018、FR-044；US2 #2、#5–#8；Edge Cases）。

驗證原局干支關係偵測、成局抑制、拱合虛支隔離、伏吟分欄、固定成化狀態與可重用介面。
所有預期值皆從 `專案素材/ba-zi-kai-fa-zi-liao-gui-ge-shu.md` v2.4.6 §10.1–§10.3、§18.1
與 `specs/002-bazi-chart/spec.md` US2 情境手工推算並寫成字面量。

索引約定（data-model §0）：
- 天干 0–9：甲0 乙1 丙2 丁3 戊4 己5 庚6 辛7 壬8 癸9
- 地支 0–11：子0 丑1 寅2 卯3 辰4 巳5 午6 未7 申8 酉9 戌10 亥11
- 五行 0–4：木0 火1 土2 金3 水4
"""

from __future__ import annotations

from dataclasses import fields
from typing import Final

from hbof.bazi.domain.codes import (
    FuyinType,
    PillarPosition,
    RelationType,
    TransformationStatus,
)
from hbof.bazi.domain.models import FuyinMark, Member, Relation, RelationsResult
from hbof.bazi.domain.relations import (
    PositionedGanZhi,
    build_natal_fuyin,
    build_natal_relations,
    detect_fuyin,
    detect_relations,
)
from hbof.bazi.domain.settings import DEFAULT_BAZI_SETTINGS
from hbof.calendar import GanZhi, ganzhi_of

YEAR, MONTH, DAY, HOUR = (
    PillarPosition.YEAR,
    PillarPosition.MONTH,
    PillarPosition.DAY,
    PillarPosition.HOUR,
)
NOT_DETERMINED: Final = TransformationStatus.NOT_DETERMINED_IN_THIS_RULE_VERSION

# §18.1 示範命盤四柱：庚午（6）、辛巳（17）、庚辰（16）、辛巳（17）。
GENG_WU: Final = GanZhi(stem=6, branch=6, index=6)
XIN_SI: Final = GanZhi(stem=7, branch=5, index=17)
GENG_CHEN: Final = GanZhi(stem=6, branch=4, index=16)


def _stem(position: PillarPosition | None, value: int) -> Member:
    return Member(position=position, kind="stem", value=value)


def _branch(position: PillarPosition | None, value: int) -> Member:
    return Member(position=position, kind="branch", value=value)


# --- US2 #2：§18.1 示範命盤 ----------------------------------------------------------


def test_us2_2_demo_chart_has_only_natal_fuyin_and_no_general_relations() -> None:
    """§18.1（庚午 辛巳 庚辰 辛巳）：無任何一般關係；僅月–時一筆原局伏吟，無支伏吟。"""
    relations = build_natal_relations(
        year=GENG_WU,
        month=XIN_SI,
        day=GENG_CHEN,
        hour=XIN_SI,
        settings=DEFAULT_BAZI_SETTINGS,
    )
    fuyin = build_natal_fuyin(year=GENG_WU, month=XIN_SI, day=GENG_CHEN, hour=XIN_SI)

    assert relations == RelationsResult(
        basis_positions=(YEAR, MONTH, DAY, HOUR),
        items=(),
    )
    assert fuyin == (
        FuyinMark(
            type=FuyinType.NATAL_FUYIN,
            positions=(MONTH, HOUR),
            rule_code="FUYIN_NATAL",
        ),
    )


# --- US2 #5：子丑六合，化五行候選土，成化狀態固定未判定 ------------------------------


def test_us2_5_zi_chou_six_combination_earth_candidate_and_fixed_status() -> None:
    """合成盤甲子、乙丑、丙寅、戊寅：
    - 天干甲乙丙戊：無五合、無相沖。
    - 地支子丑寅寅：僅子(年)–丑(月)六合（化土候選）；寅寅非自刑（僅列支伏吟）。
    """
    relations = build_natal_relations(
        year=ganzhi_of(0, 0),  # 甲子
        month=ganzhi_of(1, 1),  # 乙丑
        day=ganzhi_of(2, 2),  # 丙寅
        hour=ganzhi_of(4, 2),  # 戊寅
        settings=DEFAULT_BAZI_SETTINGS,
    )

    assert relations == RelationsResult(
        basis_positions=(YEAR, MONTH, DAY, HOUR),
        items=(
            Relation(
                type=RelationType.BRANCH_SIX_COMBINATION,
                members=(_branch(YEAR, 0), _branch(MONTH, 1)),
                is_adjacent=True,
                adjacency_pairs=((YEAR, MONTH),),
                transform_element_candidate=2,  # 土
                transformation_status=NOT_DETERMINED,
                virtual_branch=None,
                rule_code="REL_BRANCH_SIX_COMBINATION",
            ),
        ),
    )


def test_non_adjacent_pair_sets_is_adjacent_false_and_empty_pairs() -> None:
    """年子與日丑隔月柱：is_adjacent=False、adjacency_pairs=()，其餘欄位不變。"""
    relations = build_natal_relations(
        year=ganzhi_of(0, 0),  # 甲子
        month=ganzhi_of(2, 2),  # 丙寅
        day=ganzhi_of(1, 1),  # 乙丑
        hour=ganzhi_of(4, 2),  # 戊寅
        settings=DEFAULT_BAZI_SETTINGS,
    )

    assert relations.items == (
        Relation(
            type=RelationType.BRANCH_SIX_COMBINATION,
            members=(_branch(YEAR, 0), _branch(DAY, 1)),
            is_adjacent=False,
            adjacency_pairs=(),
            transform_element_candidate=2,
            transformation_status=NOT_DETERMINED,
            virtual_branch=None,
            rule_code="REL_BRANCH_SIX_COMBINATION",
        ),
    )


# --- US2 #6 & Edge Cases「拱合的虛支」：拱合分列、虛支隔離、成局抑制 -----------------


def test_us2_6_shen_chen_arch_zi_separated_from_half_and_virtual_zi_isolated() -> None:
    """合成盤甲申、戊辰、丙午、己未：
    - 天干甲戊丙己：甲(年)–己(時)五合土（隔柱）。
    - 地支申辰午未：
      * 申(年)–辰(月) 拱合（水，虛支子=0，與生半合／墓半合分列）。
      * 午(日)–未(時) 六合（預設化土）。
    - 虛拱的子(0) 不得與日支午(6)形成子午沖，不得與時支未(7)形成子未害，
      不得與申/辰形成半合或三合。
    """
    relations = build_natal_relations(
        year=ganzhi_of(0, 8),  # 甲申
        month=ganzhi_of(4, 4),  # 戊辰
        day=ganzhi_of(2, 6),  # 丙午
        hour=ganzhi_of(5, 7),  # 己未
        settings=DEFAULT_BAZI_SETTINGS,
    )

    assert relations == RelationsResult(
        basis_positions=(YEAR, MONTH, DAY, HOUR),
        items=(
            Relation(
                type=RelationType.STEM_COMBINATION,
                members=(_stem(YEAR, 0), _stem(HOUR, 5)),
                is_adjacent=False,
                adjacency_pairs=(),
                transform_element_candidate=2,  # 土
                transformation_status=NOT_DETERMINED,
                virtual_branch=None,
                rule_code="REL_STEM_COMBINATION",
            ),
            Relation(
                type=RelationType.BRANCH_SIX_COMBINATION,
                members=(_branch(DAY, 6), _branch(HOUR, 7)),
                is_adjacent=True,
                adjacency_pairs=((DAY, HOUR),),
                transform_element_candidate=2,  # 土（預設）
                transformation_status=NOT_DETERMINED,
                virtual_branch=None,
                rule_code="REL_BRANCH_SIX_COMBINATION",
            ),
            Relation(
                type=RelationType.BRANCH_ARCH_HARMONY,
                members=(_branch(YEAR, 8), _branch(MONTH, 4)),
                is_adjacent=True,
                adjacency_pairs=((YEAR, MONTH),),
                transform_element_candidate=4,  # 水
                transformation_status=NOT_DETERMINED,
                virtual_branch=0,  # 虛拱子
                rule_code="REL_BRANCH_ARCH_HARMONY",
            ),
        ),
    )


def test_virtual_arch_branch_does_not_trigger_punishment_or_destruction() -> None:
    """合成盤甲申、戊辰、丁卯、己酉（天干甲己合土；地支申辰拱子、卯酉沖、卯辰害、辰酉合）：
    虛拱的子(0) 不得與日支卯(3)觸發子卯刑，不得與時支酉(9)觸發子酉破。
    """
    relations = build_natal_relations(
        year=ganzhi_of(0, 8),  # 甲申
        month=ganzhi_of(4, 4),  # 戊辰
        day=ganzhi_of(3, 3),  # 丁卯
        hour=ganzhi_of(5, 9),  # 己酉
        settings=DEFAULT_BAZI_SETTINGS,
    )
    types = {r.type for r in relations.items}

    assert RelationType.BRANCH_ARCH_HARMONY in types
    assert RelationType.BRANCH_ZI_MAO_PUNISHMENT not in types
    assert RelationType.BRANCH_DESTRUCTION not in types
    assert RelationType.BRANCH_SHENG_HALF_HARMONY not in types
    assert RelationType.BRANCH_MU_HALF_HARMONY not in types
    assert RelationType.BRANCH_THREE_HARMONY not in types
    for rel in relations.items:
        assert all(m.value != 0 for m in rel.members if m.kind == "branch")


def test_us2_6_complete_three_harmony_suppresses_subset_half_and_arch() -> None:
    """申子辰三支俱全：只列三合水局一筆，抑制申子生半合、子辰墓半合與申辰拱合；
    其他無關關係（丙壬天干相沖、寅申沖、寅申刑）仍正常列出。
    合成盤：甲申、丙子、戊辰、壬寅（天干丙壬相沖，其餘無合沖）。
    """
    relations = build_natal_relations(
        year=ganzhi_of(0, 8),  # 甲申
        month=ganzhi_of(2, 0),  # 丙子
        day=ganzhi_of(4, 4),  # 戊辰
        hour=ganzhi_of(8, 2),  # 壬寅
        settings=DEFAULT_BAZI_SETTINGS,
    )

    assert relations == RelationsResult(
        basis_positions=(YEAR, MONTH, DAY, HOUR),
        items=(
            Relation(
                type=RelationType.STEM_CLASH,
                members=(_stem(MONTH, 2), _stem(HOUR, 8)),
                is_adjacent=False,
                adjacency_pairs=(),
                transform_element_candidate=None,
                transformation_status=None,
                virtual_branch=None,
                rule_code="REL_STEM_CLASH",
            ),
            Relation(
                type=RelationType.BRANCH_THREE_HARMONY,
                members=(_branch(YEAR, 8), _branch(MONTH, 0), _branch(DAY, 4)),
                is_adjacent=True,
                adjacency_pairs=((YEAR, MONTH), (MONTH, DAY)),
                transform_element_candidate=4,  # 水
                transformation_status=NOT_DETERMINED,
                virtual_branch=None,
                rule_code="REL_BRANCH_THREE_HARMONY",
            ),
            Relation(
                type=RelationType.BRANCH_CLASH,
                members=(_branch(YEAR, 8), _branch(HOUR, 2)),
                is_adjacent=False,
                adjacency_pairs=(),
                transform_element_candidate=None,
                transformation_status=None,
                virtual_branch=None,
                rule_code="REL_BRANCH_CLASH",
            ),
            Relation(
                type=RelationType.BRANCH_PUNISHMENT_PAIR,
                members=(_branch(YEAR, 8), _branch(HOUR, 2)),
                is_adjacent=False,
                adjacency_pairs=(),
                transform_element_candidate=None,
                transformation_status=None,
                virtual_branch=None,
                rule_code="REL_BRANCH_PUNISHMENT_PAIR",
            ),
        ),
    )


def test_three_harmony_with_gap_reports_partial_adjacency_pairs() -> None:
    """申(年)、子(日)、辰(時) 中間隔月柱寅：
    三合局 is_adjacent=False、adjacency_pairs=((DAY, HOUR),)，同樣抑制子集半合與拱合。
    """
    relations = build_natal_relations(
        year=ganzhi_of(0, 8),  # 甲申
        month=ganzhi_of(2, 2),  # 丙寅
        day=ganzhi_of(4, 0),  # 戊子
        hour=ganzhi_of(8, 4),  # 壬辰
        settings=DEFAULT_BAZI_SETTINGS,
    )
    three_harmonies = [
        r for r in relations.items if r.type is RelationType.BRANCH_THREE_HARMONY
    ]
    assert three_harmonies == [
        Relation(
            type=RelationType.BRANCH_THREE_HARMONY,
            members=(_branch(YEAR, 8), _branch(DAY, 0), _branch(HOUR, 4)),
            is_adjacent=False,
            adjacency_pairs=((DAY, HOUR),),
            transform_element_candidate=4,
            transformation_status=NOT_DETERMINED,
            virtual_branch=None,
            rule_code="REL_BRANCH_THREE_HARMONY",
        )
    ]
    suppressed = {
        RelationType.BRANCH_SHENG_HALF_HARMONY,
        RelationType.BRANCH_MU_HALF_HARMONY,
        RelationType.BRANCH_ARCH_HARMONY,
    }
    assert not any(r.type in suppressed for r in relations.items)


def test_three_harmony_with_duplicate_branch_suppresses_all_subset_half_and_arch() -> (
    None
):
    """原局含兩申一子一辰（甲申 丙子 戊辰 壬申；天干丙壬相沖）：
    兩組三柱組合 (年-月-日) 與 (月-日-時) 各列三合，且全部 5 組子集半合／拱合皆抑制；
    年–時兩申列支伏吟。
    """
    relations = build_natal_relations(
        year=ganzhi_of(0, 8),  # 甲申
        month=ganzhi_of(2, 0),  # 丙子
        day=ganzhi_of(4, 4),  # 戊辰
        hour=ganzhi_of(8, 8),  # 壬申
        settings=DEFAULT_BAZI_SETTINGS,
    )
    fuyin = build_natal_fuyin(
        year=ganzhi_of(0, 8),
        month=ganzhi_of(2, 0),
        day=ganzhi_of(4, 4),
        hour=ganzhi_of(8, 8),
    )
    assert relations.items == (
        Relation(
            type=RelationType.STEM_CLASH,
            members=(_stem(MONTH, 2), _stem(HOUR, 8)),
            is_adjacent=False,
            adjacency_pairs=(),
            transform_element_candidate=None,
            transformation_status=None,
            virtual_branch=None,
            rule_code="REL_STEM_CLASH",
        ),
        Relation(
            type=RelationType.BRANCH_THREE_HARMONY,
            members=(_branch(YEAR, 8), _branch(MONTH, 0), _branch(DAY, 4)),
            is_adjacent=True,
            adjacency_pairs=((YEAR, MONTH), (MONTH, DAY)),
            transform_element_candidate=4,
            transformation_status=NOT_DETERMINED,
            virtual_branch=None,
            rule_code="REL_BRANCH_THREE_HARMONY",
        ),
        Relation(
            type=RelationType.BRANCH_THREE_HARMONY,
            members=(_branch(MONTH, 0), _branch(DAY, 4), _branch(HOUR, 8)),
            is_adjacent=True,
            adjacency_pairs=((MONTH, DAY), (DAY, HOUR)),
            transform_element_candidate=4,
            transformation_status=NOT_DETERMINED,
            virtual_branch=None,
            rule_code="REL_BRANCH_THREE_HARMONY",
        ),
    )
    assert fuyin == (
        FuyinMark(
            type=FuyinType.BRANCH_FUYIN,
            positions=(YEAR, HOUR),
            rule_code="FUYIN_BRANCH",
        ),
    )


def test_three_meeting_keeps_non_half_harm_pair_relation() -> None:
    """寅卯辰三會木局（甲寅 丁卯 戊辰 己巳? 改用天干甲丙戊壬、時支寅）：
    甲寅、丁卯、戊辰、丙寅（天干甲丁戊丙無合沖）：
    - (年寅, 月卯, 日辰) 與 (月卯, 日辰, 時寅) 列三會木局。
    - 月卯–日辰的六害（BRANCH_HARM）非半合／拱合，照常保留。
    """
    relations = build_natal_relations(
        year=ganzhi_of(0, 2),  # 甲寅
        month=ganzhi_of(3, 3),  # 丁卯
        day=ganzhi_of(4, 4),  # 戊辰
        hour=ganzhi_of(2, 2),  # 丙寅
        settings=DEFAULT_BAZI_SETTINGS,
    )

    assert relations.items == (
        Relation(
            type=RelationType.BRANCH_THREE_MEETING,
            members=(_branch(YEAR, 2), _branch(MONTH, 3), _branch(DAY, 4)),
            is_adjacent=True,
            adjacency_pairs=((YEAR, MONTH), (MONTH, DAY)),
            transform_element_candidate=0,  # 木
            transformation_status=NOT_DETERMINED,
            virtual_branch=None,
            rule_code="REL_BRANCH_THREE_MEETING",
        ),
        Relation(
            type=RelationType.BRANCH_THREE_MEETING,
            members=(_branch(MONTH, 3), _branch(DAY, 4), _branch(HOUR, 2)),
            is_adjacent=True,
            adjacency_pairs=((MONTH, DAY), (DAY, HOUR)),
            transform_element_candidate=0,  # 木
            transformation_status=NOT_DETERMINED,
            virtual_branch=None,
            rule_code="REL_BRANCH_THREE_MEETING",
        ),
        Relation(
            type=RelationType.BRANCH_HARM,
            members=(_branch(MONTH, 3), _branch(DAY, 4)),
            is_adjacent=True,
            adjacency_pairs=((MONTH, DAY),),
            transform_element_candidate=None,
            transformation_status=None,
            virtual_branch=None,
            rule_code="REL_BRANCH_HARM",
        ),
    )


# --- US2 #7 & Edge Case「關係重疊」：寅亥合破、巳申合刑破、三刑整組＋兩兩 -----------


def test_us2_7_yin_hai_lists_both_six_combination_and_destruction() -> None:
    """寅亥同時列六合（木）與六破；其餘無關柱不干擾。
    合成盤：甲寅、乙亥、丙寅、戊寅（天干甲乙丙戊無合沖；年–月、月–日、月–時皆寅亥）。
    為求單對清晰，取時柱為 None（三柱：甲寅、乙亥、丙辰？辰與寅亥皆無兩兩關係！）。
    確認 {寅2, 亥11, 辰4}：(2,11)寅亥合破；(2,4)無；(4,11)無；三支無。
    """
    relations = build_natal_relations(
        year=ganzhi_of(0, 2),  # 甲寅
        month=ganzhi_of(1, 11),  # 乙亥
        day=ganzhi_of(2, 4),  # 丙辰
        hour=None,
        settings=DEFAULT_BAZI_SETTINGS,
    )

    assert relations == RelationsResult(
        basis_positions=(YEAR, MONTH, DAY),
        items=(
            Relation(
                type=RelationType.BRANCH_SIX_COMBINATION,
                members=(_branch(YEAR, 2), _branch(MONTH, 11)),
                is_adjacent=True,
                adjacency_pairs=((YEAR, MONTH),),
                transform_element_candidate=0,  # 木
                transformation_status=NOT_DETERMINED,
                virtual_branch=None,
                rule_code="REL_BRANCH_SIX_COMBINATION",
            ),
            Relation(
                type=RelationType.BRANCH_DESTRUCTION,
                members=(_branch(YEAR, 2), _branch(MONTH, 11)),
                is_adjacent=True,
                adjacency_pairs=((YEAR, MONTH),),
                transform_element_candidate=None,
                transformation_status=None,
                virtual_branch=None,
                rule_code="REL_BRANCH_DESTRUCTION",
            ),
        ),
    )


def test_us2_7_si_shen_lists_six_combination_punishment_pair_and_destruction() -> None:
    """巳申同時列六合（水）、三刑兩兩與六破三筆。
    合成三柱：乙巳、丙申、戊午（天干乙丙戊無合沖；地支 {巳5, 申8, 午6}：
    (5,8)巳申合刑破、(5,6)無、(6,8)無、三支無）。
    """
    relations = build_natal_relations(
        year=ganzhi_of(1, 5),  # 乙巳
        month=ganzhi_of(2, 8),  # 丙申
        day=ganzhi_of(4, 6),  # 戊午
        hour=None,
        settings=DEFAULT_BAZI_SETTINGS,
    )

    assert relations == RelationsResult(
        basis_positions=(YEAR, MONTH, DAY),
        items=(
            Relation(
                type=RelationType.BRANCH_SIX_COMBINATION,
                members=(_branch(YEAR, 5), _branch(MONTH, 8)),
                is_adjacent=True,
                adjacency_pairs=((YEAR, MONTH),),
                transform_element_candidate=4,  # 水
                transformation_status=NOT_DETERMINED,
                virtual_branch=None,
                rule_code="REL_BRANCH_SIX_COMBINATION",
            ),
            Relation(
                type=RelationType.BRANCH_PUNISHMENT_PAIR,
                members=(_branch(YEAR, 5), _branch(MONTH, 8)),
                is_adjacent=True,
                adjacency_pairs=((YEAR, MONTH),),
                transform_element_candidate=None,
                transformation_status=None,
                virtual_branch=None,
                rule_code="REL_BRANCH_PUNISHMENT_PAIR",
            ),
            Relation(
                type=RelationType.BRANCH_DESTRUCTION,
                members=(_branch(YEAR, 5), _branch(MONTH, 8)),
                is_adjacent=True,
                adjacency_pairs=((YEAR, MONTH),),
                transform_element_candidate=None,
                transformation_status=None,
                virtual_branch=None,
                rule_code="REL_BRANCH_DESTRUCTION",
            ),
        ),
    )


def test_full_three_punishment_adds_full_record_while_keeping_all_pair_relations() -> (
    None
):
    """寅巳申三支俱全：另記 BRANCH_PUNISHMENT_FULL，且三組兩兩刑及合沖害破全數保留。
    合成三柱：甲寅、乙巳、戊申（天干甲乙戊無合沖）。
    """
    relations = build_natal_relations(
        year=ganzhi_of(0, 2),  # 甲寅
        month=ganzhi_of(1, 5),  # 乙巳
        day=ganzhi_of(4, 8),  # 戊申
        hour=None,
        settings=DEFAULT_BAZI_SETTINGS,
    )

    assert relations.items == (
        Relation(
            type=RelationType.BRANCH_SIX_COMBINATION,
            members=(_branch(MONTH, 5), _branch(DAY, 8)),
            is_adjacent=True,
            adjacency_pairs=((MONTH, DAY),),
            transform_element_candidate=4,  # 水
            transformation_status=NOT_DETERMINED,
            virtual_branch=None,
            rule_code="REL_BRANCH_SIX_COMBINATION",
        ),
        Relation(
            type=RelationType.BRANCH_CLASH,
            members=(_branch(YEAR, 2), _branch(DAY, 8)),
            is_adjacent=False,
            adjacency_pairs=(),
            transform_element_candidate=None,
            transformation_status=None,
            virtual_branch=None,
            rule_code="REL_BRANCH_CLASH",
        ),
        Relation(
            type=RelationType.BRANCH_HARM,
            members=(_branch(YEAR, 2), _branch(MONTH, 5)),
            is_adjacent=True,
            adjacency_pairs=((YEAR, MONTH),),
            transform_element_candidate=None,
            transformation_status=None,
            virtual_branch=None,
            rule_code="REL_BRANCH_HARM",
        ),
        Relation(
            type=RelationType.BRANCH_PUNISHMENT_PAIR,
            members=(_branch(YEAR, 2), _branch(MONTH, 5)),
            is_adjacent=True,
            adjacency_pairs=((YEAR, MONTH),),
            transform_element_candidate=None,
            transformation_status=None,
            virtual_branch=None,
            rule_code="REL_BRANCH_PUNISHMENT_PAIR",
        ),
        Relation(
            type=RelationType.BRANCH_PUNISHMENT_PAIR,
            members=(_branch(YEAR, 2), _branch(DAY, 8)),
            is_adjacent=False,
            adjacency_pairs=(),
            transform_element_candidate=None,
            transformation_status=None,
            virtual_branch=None,
            rule_code="REL_BRANCH_PUNISHMENT_PAIR",
        ),
        Relation(
            type=RelationType.BRANCH_PUNISHMENT_PAIR,
            members=(_branch(MONTH, 5), _branch(DAY, 8)),
            is_adjacent=True,
            adjacency_pairs=((MONTH, DAY),),
            transform_element_candidate=None,
            transformation_status=None,
            virtual_branch=None,
            rule_code="REL_BRANCH_PUNISHMENT_PAIR",
        ),
        Relation(
            type=RelationType.BRANCH_PUNISHMENT_FULL,
            members=(_branch(YEAR, 2), _branch(MONTH, 5), _branch(DAY, 8)),
            is_adjacent=True,
            adjacency_pairs=((YEAR, MONTH), (MONTH, DAY)),
            transform_element_candidate=None,
            transformation_status=None,
            virtual_branch=None,
            rule_code="REL_BRANCH_PUNISHMENT_FULL",
        ),
        Relation(
            type=RelationType.BRANCH_DESTRUCTION,
            members=(_branch(MONTH, 5), _branch(DAY, 8)),
            is_adjacent=True,
            adjacency_pairs=((MONTH, DAY),),
            transform_element_candidate=None,
            transformation_status=None,
            virtual_branch=None,
            rule_code="REL_BRANCH_DESTRUCTION",
        ),
    )


# --- US2 #8 & Edge Case「原局重複柱」：支伏吟、原局伏吟、自刑、重複柱逐筆比對 -------


def test_us2_8_branch_fuyin_is_secondary_mark_and_separate_from_natal_fuyin() -> None:
    """甲子與丙子：地支同、天干異 → 只列支伏吟（次級標記），
    不列原局伏吟，也不列一般關係。
    """
    relations = build_natal_relations(
        year=ganzhi_of(0, 0),  # 甲子
        month=ganzhi_of(2, 0),  # 丙子
        day=ganzhi_of(4, 2),  # 戊寅
        hour=None,
        settings=DEFAULT_BAZI_SETTINGS,
    )
    fuyin = build_natal_fuyin(
        year=ganzhi_of(0, 0),
        month=ganzhi_of(2, 0),
        day=ganzhi_of(4, 2),
        hour=None,
    )

    assert relations.items == ()
    assert fuyin == (
        FuyinMark(
            type=FuyinType.BRANCH_FUYIN,
            positions=(YEAR, MONTH),
            rule_code="FUYIN_BRANCH",
        ),
    )


def test_duplicate_self_punishment_branch_emits_both_self_punishment_and_fuyin() -> (
    None
):
    """辰辰見同支：一般關係列自刑，伏吟另欄依干同／干異分列原局伏吟或支伏吟。
    合成盤：甲辰(年)、甲辰(月)、丙辰(日)、戊寅(時)（天干甲甲丙戊無合沖；辰與寅無關係）。
    """
    relations = build_natal_relations(
        year=ganzhi_of(0, 4),  # 甲辰
        month=ganzhi_of(0, 4),  # 甲辰
        day=ganzhi_of(2, 4),  # 丙辰
        hour=ganzhi_of(4, 2),  # 戊寅
        settings=DEFAULT_BAZI_SETTINGS,
    )
    fuyin = build_natal_fuyin(
        year=ganzhi_of(0, 4),
        month=ganzhi_of(0, 4),
        day=ganzhi_of(2, 4),
        hour=ganzhi_of(4, 2),
    )

    assert relations.items == (
        Relation(
            type=RelationType.BRANCH_SELF_PUNISHMENT,
            members=(_branch(YEAR, 4), _branch(MONTH, 4)),
            is_adjacent=True,
            adjacency_pairs=((YEAR, MONTH),),
            transform_element_candidate=None,
            transformation_status=None,
            virtual_branch=None,
            rule_code="REL_BRANCH_SELF_PUNISHMENT",
        ),
        Relation(
            type=RelationType.BRANCH_SELF_PUNISHMENT,
            members=(_branch(YEAR, 4), _branch(DAY, 4)),
            is_adjacent=False,
            adjacency_pairs=(),
            transform_element_candidate=None,
            transformation_status=None,
            virtual_branch=None,
            rule_code="REL_BRANCH_SELF_PUNISHMENT",
        ),
        Relation(
            type=RelationType.BRANCH_SELF_PUNISHMENT,
            members=(_branch(MONTH, 4), _branch(DAY, 4)),
            is_adjacent=True,
            adjacency_pairs=((MONTH, DAY),),
            transform_element_candidate=None,
            transformation_status=None,
            virtual_branch=None,
            rule_code="REL_BRANCH_SELF_PUNISHMENT",
        ),
    )
    assert fuyin == (
        FuyinMark(
            type=FuyinType.NATAL_FUYIN,
            positions=(YEAR, MONTH),
            rule_code="FUYIN_NATAL",
        ),
        FuyinMark(
            type=FuyinType.BRANCH_FUYIN,
            positions=(YEAR, DAY),
            rule_code="FUYIN_BRANCH",
        ),
        FuyinMark(
            type=FuyinType.BRANCH_FUYIN,
            positions=(MONTH, DAY),
            rule_code="FUYIN_BRANCH",
        ),
    )


def test_duplicate_pillars_compare_pairwise_with_other_pillars() -> None:
    """Edge Case「原局重複柱」：兩個巳分別與申比對，各自列出一組巳申合、刑、破。"""
    relations = build_natal_relations(
        year=ganzhi_of(1, 5),  # 乙巳
        month=ganzhi_of(1, 5),  # 乙巳
        day=ganzhi_of(4, 8),  # 戊申
        hour=None,
        settings=DEFAULT_BAZI_SETTINGS,
    )
    six_combs = [
        r for r in relations.items if r.type is RelationType.BRANCH_SIX_COMBINATION
    ]
    assert len(six_combs) == 2
    assert six_combs[0].members == (_branch(YEAR, 5), _branch(DAY, 8))
    assert six_combs[0].is_adjacent is False
    assert six_combs[1].members == (_branch(MONTH, 5), _branch(DAY, 8))
    assert six_combs[1].is_adjacent is True
    assert (
        sum(1 for r in relations.items if r.type is RelationType.BRANCH_PUNISHMENT_PAIR)
        == 2
    )
    assert (
        sum(1 for r in relations.items if r.type is RelationType.BRANCH_DESTRUCTION)
        == 2
    )


# --- FR-018：天干合沖、不相剋、無成化分級或價值標籤 ---------------------------------


def test_stem_clash_detected_and_stem_control_omitted() -> None:
    """甲庚天干相沖列出；甲戊相剋不單列事件（FR-018）。"""
    relations = build_natal_relations(
        year=ganzhi_of(0, 2),  # 甲寅
        month=ganzhi_of(4, 2),  # 戊寅（甲剋戊，非沖非合）
        day=ganzhi_of(6, 4),  # 庚辰（甲庚相沖）
        hour=None,
        settings=DEFAULT_BAZI_SETTINGS,
    )

    assert relations.items == (
        Relation(
            type=RelationType.STEM_CLASH,
            members=(_stem(YEAR, 0), _stem(DAY, 6)),
            is_adjacent=False,
            adjacency_pairs=(),
            transform_element_candidate=None,
            transformation_status=None,
            virtual_branch=None,
            rule_code="REL_STEM_CLASH",
        ),
    )


def test_no_grading_or_value_label_fields_and_status_invariant() -> None:
    """FR-018 與憲法原則 VI：無真化／假化／合絆／吉凶欄位；有候選五行即固定未判定。"""
    relation_field_names = {f.name for f in fields(Relation)}
    assert relation_field_names == {
        "type",
        "members",
        "is_adjacent",
        "adjacency_pairs",
        "transform_element_candidate",
        "transformation_status",
        "virtual_branch",
        "rule_code",
    }

    # 同時觸發合類（五合、六合、生半合）與非合類（沖、害、刑、破）
    relations = build_natal_relations(
        year=ganzhi_of(0, 2),  # 甲寅
        month=ganzhi_of(5, 5),  # 己巳（甲己合、寅巳害刑）
        day=ganzhi_of(6, 8),  # 庚申（甲庚沖、寅申沖刑、巳申合刑破、寅巳申整組刑）
        hour=ganzhi_of(2, 6),  # 丙午（寅午生半合）
        settings=DEFAULT_BAZI_SETTINGS,
    )
    assert len(relations.items) > 0
    for rel in relations.items:
        if rel.transform_element_candidate is not None:
            assert rel.transformation_status is NOT_DETERMINED
        else:
            assert rel.transformation_status is None


# --- 可重用介面（大運、流年共用）與確定性 --------------------------------------------


def test_reusable_detect_relations_supports_external_none_position() -> None:
    """大運／流年傳入 position=None 的 PositionedGanZhi 時可共用同一偵測器。"""
    natal_day = PositionedGanZhi(position=DAY, ganzhi=GENG_CHEN, source="natal")
    liunian_2024 = PositionedGanZhi(
        position=None,
        ganzhi=ganzhi_of(0, 4),
        source="liunian",  # 甲辰
    )
    rels = detect_relations((natal_day, liunian_2024), settings=DEFAULT_BAZI_SETTINGS)

    assert rels == (
        Relation(
            type=RelationType.STEM_CLASH,
            members=(_stem(DAY, 6), _stem(None, 0)),
            is_adjacent=False,
            adjacency_pairs=(),
            transform_element_candidate=None,
            transformation_status=None,
            virtual_branch=None,
            rule_code="REL_STEM_CLASH",
        ),
        Relation(
            type=RelationType.BRANCH_SELF_PUNISHMENT,
            members=(_branch(DAY, 4), _branch(None, 4)),
            is_adjacent=False,
            adjacency_pairs=(),
            transform_element_candidate=None,
            transformation_status=None,
            virtual_branch=None,
            rule_code="REL_BRANCH_SELF_PUNISHMENT",
        ),
    )


def test_detect_fuyin_ignores_external_none_position_entries() -> None:
    """原局伏吟偵測只針對原局柱位，不把大運／流年混入原局伏吟。"""
    natal_day = PositionedGanZhi(position=DAY, ganzhi=GENG_CHEN, source="natal")
    liunian = PositionedGanZhi(position=None, ganzhi=GENG_CHEN, source="liunian")
    assert detect_fuyin((natal_day, liunian)) == ()


def test_partial_chart_with_missing_day_pillar_tracks_basis_positions() -> None:
    """日柱不可判定時，basis_positions 僅含年月日以外可判定柱，地支關係照常偵測。"""
    relations = build_natal_relations(
        year=ganzhi_of(0, 8),  # 甲申
        month=ganzhi_of(2, 0),  # 丙子
        day=None,
        hour=ganzhi_of(4, 4),  # 戊辰
        settings=DEFAULT_BAZI_SETTINGS,
    )
    assert relations == RelationsResult(
        basis_positions=(YEAR, MONTH, HOUR),
        items=(
            Relation(
                type=RelationType.BRANCH_THREE_HARMONY,
                members=(_branch(YEAR, 8), _branch(MONTH, 0), _branch(HOUR, 4)),
                is_adjacent=False,
                adjacency_pairs=((YEAR, MONTH),),
                transform_element_candidate=4,
                transformation_status=NOT_DETERMINED,
                virtual_branch=None,
                rule_code="REL_BRANCH_THREE_HARMONY",
            ),
        ),
    )


def test_deterministic_repeated_calls_return_identical_results() -> None:
    """FR-043：同輸入重複呼叫回傳完全相同結果。"""
    args = {
        "year": ganzhi_of(0, 2),
        "month": ganzhi_of(5, 5),
        "day": ganzhi_of(6, 8),
        "hour": ganzhi_of(2, 6),
    }
    first_rel = build_natal_relations(**args, settings=DEFAULT_BAZI_SETTINGS)
    second_rel = build_natal_relations(**args, settings=DEFAULT_BAZI_SETTINGS)
    first_fuyin = build_natal_fuyin(**args)
    second_fuyin = build_natal_fuyin(**args)
    assert first_rel == second_rel
    assert first_fuyin == second_fuyin
