"""T106c（FR-009、FR-010、FR-016、FR-040；US7 #4、#5；SPEC-003）。

三個非預設設定在領域層（柱明細、整盤結構、干支關係）的效果，並以預設設定為對照組。
素材 `專案素材/ba-zi-kai-fa-zi-liao-gui-ge-shu.md` v2.5.0：§4.1、§6.7、§7.1–7.2、
§9、§10.2、§12.2、§18.1；spec US7 #4、#5；data-model §1.6、§1.18、§2.7、§2.8、
§2.13、§2.27。

預期值全部是字面量與手算。代碼依 data-model §0：天干甲=0、地支子=0、
五行木火土金水=0–4、甲子=0。

規則代碼 `HIDDEN_STEMS_BOOK_<地支代碼>`、`GROWTH_STAGE_WATER_EARTH` 已於 2026-12-20
定案（data-model §2.27）。
"""

from __future__ import annotations

from decimal import Decimal
from typing import Final

import pytest

from hbof.bazi.domain.codes import (
    GrowthStage,
    PillarPosition,
    QiPosition,
    RelationType,
    RootStrength,
    TenGod,
    TransformationStatus,
)
from hbof.bazi.domain.models import (
    BaziEvidence,
    BaziRuleSettings,
    ElementScore,
    HiddenStem,
    Member,
    PillarDetail,
    Pillars,
    Relation,
    RootItem,
)
from hbof.bazi.domain.pillars import build_hidden_stems, build_pillars
from hbof.bazi.domain.relations import (
    PositionedGanZhi,
    build_natal_relations,
    detect_relations,
)
from hbof.bazi.domain.settings import default_bazi_settings, resolve_bazi_settings
from hbof.bazi.domain.structure import (
    build_day_master_roots,
    build_five_element_distribution,
    build_ten_god_counts,
)
from hbof.calendar import GanZhi

YEAR, MONTH, DAY, HOUR = (
    PillarPosition.YEAR,
    PillarPosition.MONTH,
    PillarPosition.DAY,
    PillarPosition.HOUR,
)
ALL: Final = (YEAR, MONTH, DAY, HOUR)

DEFAULT: Final = default_bazi_settings()
BOOK: Final = resolve_bazi_settings({"hidden_stem_order": "book"})
WATER_EARTH: Final = resolve_bazi_settings({"earth_growth": "water_earth"})
FIRE: Final = resolve_bazi_settings({"wu_wei_combination": "fire"})

# §18.1 四柱：庚午（6）、辛巳（17）、庚辰（16）、辛巳（17）；日主庚。
GENG_WU: Final = GanZhi(6, 6, 6)
XIN_SI: Final = GanZhi(7, 5, 17)
GENG_CHEN: Final = GanZhi(6, 4, 16)
GENG: Final = 6


def _demo(settings: BaziRuleSettings) -> Pillars:
    return build_pillars(
        year=GENG_WU, month=XIN_SI, day=GENG_CHEN, hour=XIN_SI, settings=settings
    )


def _detail(pillar: PillarDetail | None) -> PillarDetail:
    assert pillar is not None
    return pillar


def _hs(
    stem: int, element: int, qi: QiPosition, weight: str, god: TenGod, code: str
) -> HiddenStem:
    return HiddenStem(stem, element, qi, Decimal(weight), god, code)


# =====================================================================================
# US7 #4：藏干順序（hidden_stem_order）
# =====================================================================================

# §4.1 + 第 169 行：書本版巳為丙（本 1.0）戊（中 0.5）庚（餘 0.3）。
# 庚日主十神（§7.1）：丙七殺、戊偏印、庚比肩。
BOOK_SI: Final = (
    _hs(2, 1, QiPosition.BENQI, "1.0", TenGod.QISHA, "HIDDEN_STEMS_BOOK_SI"),
    _hs(4, 2, QiPosition.ZHONGQI, "0.5", TenGod.PIANYIN, "HIDDEN_STEMS_BOOK_SI"),
    _hs(6, 3, QiPosition.YUQI, "0.3", TenGod.BIJIAN, "HIDDEN_STEMS_BOOK_SI"),
)
# 對照組：預設軟體版巳為丙（本 1.0）庚（中 0.5）戊（餘 0.3）。
SOFTWARE_SI: Final = (
    _hs(2, 1, QiPosition.BENQI, "1.0", TenGod.QISHA, "HIDDEN_STEMS_SOFTWARE_SI"),
    _hs(6, 3, QiPosition.ZHONGQI, "0.5", TenGod.BIJIAN, "HIDDEN_STEMS_SOFTWARE_SI"),
    _hs(4, 2, QiPosition.YUQI, "0.3", TenGod.PIANYIN, "HIDDEN_STEMS_SOFTWARE_SI"),
)
# 書本版其餘地支與軟體版相同，只有查表代碼前綴不同。午：丁正官、己正印；
# 辰：戊偏印、乙正財、癸傷官。
BOOK_WU: Final = (
    _hs(3, 1, QiPosition.BENQI, "1.0", TenGod.ZHENGGUAN, "HIDDEN_STEMS_BOOK_WU"),
    _hs(5, 2, QiPosition.ZHONGQI, "0.5", TenGod.ZHENGYIN, "HIDDEN_STEMS_BOOK_WU"),
)
BOOK_CHEN: Final = (
    _hs(4, 2, QiPosition.BENQI, "1.0", TenGod.PIANYIN, "HIDDEN_STEMS_BOOK_CHEN"),
    _hs(1, 0, QiPosition.ZHONGQI, "0.5", TenGod.ZHENGCAI, "HIDDEN_STEMS_BOOK_CHEN"),
    _hs(9, 4, QiPosition.YUQI, "0.3", TenGod.SHANGGUAN, "HIDDEN_STEMS_BOOK_CHEN"),
)


@pytest.mark.parametrize(
    ("settings", "expected"), [(BOOK, BOOK_SI), (DEFAULT, SOFTWARE_SI)]
)
def test_build_hidden_stems_si_by_order(
    settings: BaziRuleSettings, expected: tuple[HiddenStem, ...]
) -> None:
    assert build_hidden_stems(5, GENG, settings=settings) == expected


def test_book_order_demo_pillars_hidden_stems() -> None:
    pillars = _demo(BOOK)
    assert _detail(pillars.year).hidden_stems == BOOK_WU
    assert _detail(pillars.month).hidden_stems == BOOK_SI
    assert _detail(pillars.day).hidden_stems == BOOK_CHEN
    assert _detail(pillars.hour).hidden_stems == BOOK_SI


def test_book_order_does_not_touch_growth_stage() -> None:
    # §9 庚：午沐浴、巳長生、辰養；藏干順序不影響長生與其證據。
    pillars = _demo(BOOK)
    stages = [
        (_detail(p).growth_stage, _detail(p).growth_stage_evidence)
        for p in (pillars.year, pillars.month, pillars.day, pillars.hour)
    ]
    assert stages == [
        (GrowthStage.MUYU, _growth_ev(YEAR, GENG, 6, "fire_earth")),
        (GrowthStage.CHANGSHENG, _growth_ev(MONTH, GENG, 5, "fire_earth")),
        (GrowthStage.YANG, _growth_ev(DAY, GENG, 4, "fire_earth")),
        (GrowthStage.CHANGSHENG, _growth_ev(HOUR, GENG, 5, "fire_earth")),
    ]


# 十神加權（§7.2；天干各 1、藏干依 w，日干不計），依 §1.1 順序：
#   書本版                             | 預設（US2 #3）
#   比肩 年庚 1 + 月巳庚 0.3 + 時巳庚 0.3 = 1.6 | 1 + 0.5 + 0.5 = 2.0
#   劫財 月辛 1 + 時辛 1 = 2.0              | 同
#   食神 無壬 0                            | 同
#   傷官 日辰癸 0.3                        | 同
#   偏財 無甲 0                            | 同
#   正財 日辰乙 0.5                        | 同
#   七殺 月巳丙 1 + 時巳丙 1 = 2.0          | 同
#   正官 年午丁 1                          | 同
#   偏印 月巳戊 0.5 + 日辰戊 1 + 時巳戊 0.5 = 2.0 | 0.3 + 1 + 0.3 = 1.6
#   正印 年午己 0.5                        | 同
# 出現次數兩者相同。
BOOK_TEN_GODS: Final = [
    (TenGod.BIJIAN, Decimal("1.6"), 3),
    (TenGod.JIECAI, Decimal("2.0"), 2),
    (TenGod.SHISHEN, Decimal("0.0"), 0),
    (TenGod.SHANGGUAN, Decimal("0.3"), 1),
    (TenGod.PIANCAI, Decimal("0.0"), 0),
    (TenGod.ZHENGCAI, Decimal("0.5"), 1),
    (TenGod.QISHA, Decimal("2.0"), 2),
    (TenGod.ZHENGGUAN, Decimal("1.0"), 1),
    (TenGod.PIANYIN, Decimal("2.0"), 3),
    (TenGod.ZHENGYIN, Decimal("0.5"), 1),
]
DEFAULT_TEN_GODS: Final = [
    (TenGod.BIJIAN, Decimal("2.0"), 3),
    (TenGod.JIECAI, Decimal("2.0"), 2),
    (TenGod.SHISHEN, Decimal("0.0"), 0),
    (TenGod.SHANGGUAN, Decimal("0.3"), 1),
    (TenGod.PIANCAI, Decimal("0.0"), 0),
    (TenGod.ZHENGCAI, Decimal("0.5"), 1),
    (TenGod.QISHA, Decimal("2.0"), 2),
    (TenGod.ZHENGGUAN, Decimal("1.0"), 1),
    (TenGod.PIANYIN, Decimal("1.6"), 3),
    (TenGod.ZHENGYIN, Decimal("0.5"), 1),
]


@pytest.mark.parametrize(
    ("settings", "expected"),
    [(BOOK, BOOK_TEN_GODS), (DEFAULT, DEFAULT_TEN_GODS)],
)
def test_ten_god_counts_by_order(
    settings: BaziRuleSettings, expected: list[tuple[TenGod, Decimal, int]]
) -> None:
    result = build_ten_god_counts(_demo(settings))
    assert result is not None
    assert [(i.ten_god, i.weighted, i.count) for i in result.items] == expected
    assert result.evidence == BaziEvidence(
        "TEN_GOD_COUNT_W_V1", ALL, (6, 7, 6, 7), (6, 5, 4, 5), {"day_master": 6}
    )


# 金的根（比肩、劫財、日主通根）：書本版兩個巳中庚都在餘氣 0.3；預設在中氣 0.5。
BOOK_METAL_ROOTS: Final = (
    RootItem(MONTH, 6, QiPosition.YUQI, Decimal("0.3"), RootStrength.WEAK),
    RootItem(HOUR, 6, QiPosition.YUQI, Decimal("0.3"), RootStrength.WEAK),
)
DEFAULT_METAL_ROOTS: Final = (
    RootItem(MONTH, 6, QiPosition.ZHONGQI, Decimal("0.5"), RootStrength.WEAK),
    RootItem(HOUR, 6, QiPosition.ZHONGQI, Decimal("0.5"), RootStrength.WEAK),
)
# 土的根（偏印、正印）：年午己中氣 0.5、月巳戊、日辰戊本氣 1.0、時巳戊。
BOOK_EARTH_ROOTS: Final = (
    RootItem(YEAR, 5, QiPosition.ZHONGQI, Decimal("0.5"), RootStrength.WEAK),
    RootItem(MONTH, 4, QiPosition.ZHONGQI, Decimal("0.5"), RootStrength.WEAK),
    RootItem(DAY, 4, QiPosition.BENQI, Decimal("1.0"), RootStrength.STRONG),
    RootItem(HOUR, 4, QiPosition.ZHONGQI, Decimal("0.5"), RootStrength.WEAK),
)
DEFAULT_EARTH_ROOTS: Final = (
    RootItem(YEAR, 5, QiPosition.ZHONGQI, Decimal("0.5"), RootStrength.WEAK),
    RootItem(MONTH, 4, QiPosition.YUQI, Decimal("0.3"), RootStrength.WEAK),
    RootItem(DAY, 4, QiPosition.BENQI, Decimal("1.0"), RootStrength.STRONG),
    RootItem(HOUR, 4, QiPosition.YUQI, Decimal("0.3"), RootStrength.WEAK),
)


@pytest.mark.parametrize(
    ("settings", "metal", "earth"),
    [
        (BOOK, BOOK_METAL_ROOTS, BOOK_EARTH_ROOTS),
        (DEFAULT, DEFAULT_METAL_ROOTS, DEFAULT_EARTH_ROOTS),
    ],
)
def test_roots_follow_order(
    settings: BaziRuleSettings,
    metal: tuple[RootItem, ...],
    earth: tuple[RootItem, ...],
) -> None:
    pillars = _demo(settings)
    roots = build_day_master_roots(pillars)
    assert roots is not None
    assert roots.roots == metal
    counts = build_ten_god_counts(pillars)
    assert counts is not None
    items = {item.ten_god: item for item in counts.items}
    assert items[TenGod.BIJIAN].roots == metal
    assert items[TenGod.JIECAI].roots == metal
    assert items[TenGod.PIANYIN].roots == earth
    assert items[TenGod.ZHENGYIN].roots == earth


# 五行分佈（§12.2；天干各 10、藏干 w×10、月支藏干 ×1.5），二十分之一單位：
#   天干：庚辛庚辛皆金，金 40。
#   書本版：年午 丁火 10、己土 5；月巳 丙火 15、戊土 7.5、庚金 4.5；
#           日辰 戊土 10、乙木 5、癸水 3；時巳 丙火 10、戊土 5、庚金 3。
#   木 5；火 10 + 15 + 10 = 35；土 5 + 7.5 + 10 + 5 = 27.5；
#   金 40 + 4.5 + 3 = 47.5；水 3。總分 118（分母 2360）。
#   百分比：100/2360 = 4.24 → 4.2；700/2360 = 29.66 → 29.7；
#   550/2360 = 23.31 → 23.3；950/2360 = 40.25 → 40.3；60/2360 = 2.54 → 2.5。
#   預設（US2 #4）：土 5 + 4.5 + 10 + 3 = 22.5（450，19.1%）；
#   金 40 + 7.5 + 5 = 52.5（1050，44.5%）；木、火、水與總分相同。
BOOK_ELEMENTS: Final = (
    ElementScore(0, Decimal("5"), Decimal("4.2"), 100, 2360),
    ElementScore(1, Decimal("35"), Decimal("29.7"), 700, 2360),
    ElementScore(2, Decimal("27.5"), Decimal("23.3"), 550, 2360),
    ElementScore(3, Decimal("47.5"), Decimal("40.3"), 950, 2360),
    ElementScore(4, Decimal("3"), Decimal("2.5"), 60, 2360),
)
DEFAULT_ELEMENTS: Final = (
    ElementScore(0, Decimal("5"), Decimal("4.2"), 100, 2360),
    ElementScore(1, Decimal("35"), Decimal("29.7"), 700, 2360),
    ElementScore(2, Decimal("22.5"), Decimal("19.1"), 450, 2360),
    ElementScore(3, Decimal("52.5"), Decimal("44.5"), 1050, 2360),
    ElementScore(4, Decimal("3"), Decimal("2.5"), 60, 2360),
)


@pytest.mark.parametrize(
    ("settings", "expected"), [(BOOK, BOOK_ELEMENTS), (DEFAULT, DEFAULT_ELEMENTS)]
)
def test_five_elements_by_order(
    settings: BaziRuleSettings, expected: tuple[ElementScore, ...]
) -> None:
    result = build_five_element_distribution(_demo(settings))
    assert result.total == Decimal("118")
    assert result.elements == expected
    assert result.evidence == BaziEvidence(
        "FIVE_ELEMENT_DISTRIBUTION_V1",
        ALL,
        (6, 7, 6, 7),
        (6, 5, 4, 5),
        {"month_multiplier": Decimal("1.5")},
    )


# =====================================================================================
# US7 #5：土的長生（earth_growth）
# =====================================================================================


def _growth_ev(
    position: PillarPosition, day_master: int, branch: int, earth_growth: str
) -> BaziEvidence:
    code = (
        "GROWTH_STAGE_WATER_EARTH"
        if earth_growth == "water_earth"
        else "GROWTH_STAGE_FIRE_EARTH"
    )
    return BaziEvidence(
        rule_code=code,
        positions=(position,),
        stems=(day_master,),
        branches=(branch,),
        values={"day_master": day_master, "earth_growth": earth_growth},
    )


# 合成盤 甲寅（50）丁卯（3）戊申（44）癸亥（59），日主戊（4）。
WU_CHART: Final = (
    GanZhi(0, 2, 50),
    GanZhi(3, 3, 3),
    GanZhi(4, 8, 44),
    GanZhi(9, 11, 59),
)
# 合成盤 乙酉（21）丙子（12）己卯（15）庚午（6），日主己（5）。
JI_CHART: Final = (
    GanZhi(1, 9, 21),
    GanZhi(2, 0, 12),
    GanZhi(5, 3, 15),
    GanZhi(6, 6, 6),
)

# §9 水土同宮：戊長生申、沐浴酉、冠帶戌、臨官亥、帝旺子、衰丑、病寅、死卯……
#   → 寅病、卯死、申長生、亥臨官。
# §9 表「丙、戊」列（火土同宮）：長生寅、沐浴卯、……、病申、……、絕亥。
# §9 水土同宮：己長生卯、沐浴寅、冠帶丑、臨官子、帝旺亥、衰戌、病酉、死申、墓未、絕午
#   → 酉病、子臨官、卯長生、午絕。
# §9 表「丁、己」列（火土同宮）：長生酉、……、臨官午、……、病卯、……、絕子。
_EARTH_GROWTH_CASES = [
    (
        WU_CHART,
        4,
        WATER_EARTH,
        "water_earth",
        (GrowthStage.BING, GrowthStage.SI, GrowthStage.CHANGSHENG, GrowthStage.LINGUAN),
    ),
    (
        WU_CHART,
        4,
        DEFAULT,
        "fire_earth",
        (GrowthStage.CHANGSHENG, GrowthStage.MUYU, GrowthStage.BING, GrowthStage.JUE),
    ),
    (
        JI_CHART,
        5,
        WATER_EARTH,
        "water_earth",
        (
            GrowthStage.BING,
            GrowthStage.LINGUAN,
            GrowthStage.CHANGSHENG,
            GrowthStage.JUE,
        ),
    ),
    (
        JI_CHART,
        5,
        DEFAULT,
        "fire_earth",
        (
            GrowthStage.CHANGSHENG,
            GrowthStage.JUE,
            GrowthStage.BING,
            GrowthStage.LINGUAN,
        ),
    ),
]


@pytest.mark.parametrize(
    ("chart", "day_master", "settings", "label", "expected"), _EARTH_GROWTH_CASES
)
def test_earth_day_master_growth_by_setting(
    chart: tuple[GanZhi, GanZhi, GanZhi, GanZhi],
    day_master: int,
    settings: BaziRuleSettings,
    label: str,
    expected: tuple[GrowthStage, ...],
) -> None:
    year, month, day, hour = chart
    pillars = build_pillars(
        year=year, month=month, day=day, hour=hour, settings=settings
    )
    details = [
        _detail(p) for p in (pillars.year, pillars.month, pillars.day, pillars.hour)
    ]
    assert tuple(d.growth_stage for d in details) == expected
    assert [d.growth_stage_evidence for d in details] == [
        _growth_ev(position, day_master, gz.branch, label)
        for position, gz in zip(ALL, chart, strict=True)
    ]


def test_water_earth_keeps_non_earth_day_master_stages() -> None:
    # §18.1 庚日主：水土同宮只改戊己兩列，庚仍為午沐浴、巳長生、辰養；
    # 證據改標水土同宮口徑；藏干不受影響（仍為軟體版）。
    pillars = _demo(WATER_EARTH)
    details = [
        _detail(p) for p in (pillars.year, pillars.month, pillars.day, pillars.hour)
    ]
    assert [d.growth_stage for d in details] == [
        GrowthStage.MUYU,
        GrowthStage.CHANGSHENG,
        GrowthStage.YANG,
        GrowthStage.CHANGSHENG,
    ]
    assert [d.growth_stage_evidence for d in details] == [
        _growth_ev(YEAR, GENG, 6, "water_earth"),
        _growth_ev(MONTH, GENG, 5, "water_earth"),
        _growth_ev(DAY, GENG, 4, "water_earth"),
        _growth_ev(HOUR, GENG, 5, "water_earth"),
    ]
    assert details[1].hidden_stems == SOFTWARE_SI


# =====================================================================================
# 午未合化（wu_wei_combination）
# =====================================================================================

# 合成盤 甲午（30）辛未（7）丙辰（52）丙申（32）。手算全部關係（§10.1–§10.2）：
#   天干：辛丙合水（月日相鄰、月時不相鄰）；甲辛、甲丙、丙丙無關係。
#   地支：午未六合（年月相鄰）；辰申拱子（申辰拱子，局五行水，日時相鄰）；
#         午辰、午申、未辰、未申無關係；無三支關係；無伏吟。
# 依 §1.6 列舉順序：天干五合、地支六合、拱合。
WU_WEI_CHART: Final = (
    GanZhi(0, 6, 30),
    GanZhi(7, 7, 7),
    GanZhi(2, 4, 52),
    GanZhi(2, 8, 32),
)
_NOT_DETERMINED: Final = TransformationStatus.NOT_DETERMINED_IN_THIS_RULE_VERSION


def _wu_wei_relations(wu_wei_element: int) -> tuple[Relation, ...]:
    return (
        Relation(
            type=RelationType.STEM_COMBINATION,
            members=(Member(MONTH, "stem", 7), Member(DAY, "stem", 2)),
            is_adjacent=True,
            adjacency_pairs=((MONTH, DAY),),
            transform_element_candidate=4,
            transformation_status=_NOT_DETERMINED,
            virtual_branch=None,
            rule_code="REL_STEM_COMBINATION",
        ),
        Relation(
            type=RelationType.STEM_COMBINATION,
            members=(Member(MONTH, "stem", 7), Member(HOUR, "stem", 2)),
            is_adjacent=False,
            adjacency_pairs=(),
            transform_element_candidate=4,
            transformation_status=_NOT_DETERMINED,
            virtual_branch=None,
            rule_code="REL_STEM_COMBINATION",
        ),
        Relation(
            type=RelationType.BRANCH_SIX_COMBINATION,
            members=(Member(YEAR, "branch", 6), Member(MONTH, "branch", 7)),
            is_adjacent=True,
            adjacency_pairs=((YEAR, MONTH),),
            transform_element_candidate=wu_wei_element,
            transformation_status=_NOT_DETERMINED,
            virtual_branch=None,
            rule_code="REL_BRANCH_SIX_COMBINATION",
        ),
        Relation(
            type=RelationType.BRANCH_ARCH_HARMONY,
            members=(Member(DAY, "branch", 4), Member(HOUR, "branch", 8)),
            is_adjacent=True,
            adjacency_pairs=((DAY, HOUR),),
            transform_element_candidate=4,
            transformation_status=_NOT_DETERMINED,
            virtual_branch=0,
            rule_code="REL_BRANCH_ARCH_HARMONY",
        ),
    )


@pytest.mark.parametrize(
    ("settings", "wu_wei_element"),
    [(FIRE, 1), (DEFAULT, 2)],  # 化火：火 1；預設化土：土 2
)
def test_natal_wu_wei_candidate_by_setting(
    settings: BaziRuleSettings, wu_wei_element: int
) -> None:
    year, month, day, hour = WU_WEI_CHART
    result = build_natal_relations(
        year=year, month=month, day=day, hour=hour, settings=settings
    )
    assert result.basis_positions == ALL
    assert result.items == _wu_wei_relations(wu_wei_element)


@pytest.mark.parametrize(("settings", "wu_wei_element"), [(FIRE, 1), (DEFAULT, 2)])
def test_detect_relations_external_wu_wei_by_setting(
    settings: BaziRuleSettings, wu_wei_element: int
) -> None:
    # 共用引擎（大運、流年）同樣依設定：原局日支午與外部未（如流年）六合。
    natal = PositionedGanZhi(position=DAY, ganzhi=GanZhi(0, 6, 30))
    external = PositionedGanZhi(position=None, ganzhi=GanZhi(7, 7, 7), source="liunian")
    assert detect_relations((natal, external), settings=settings) == (
        Relation(
            type=RelationType.BRANCH_SIX_COMBINATION,
            members=(Member(DAY, "branch", 6), Member(None, "branch", 7)),
            is_adjacent=False,
            adjacency_pairs=(),
            transform_element_candidate=wu_wei_element,
            transformation_status=_NOT_DETERMINED,
            virtual_branch=None,
            rule_code="REL_BRANCH_SIX_COMBINATION",
        ),
    )


def test_wu_wei_fire_leaves_pillars_unchanged() -> None:
    # 午未合化只影響關係候選標籤；柱明細（藏干、長生）與預設相同。
    year, month, day, hour = WU_WEI_CHART
    fire = build_pillars(year=year, month=month, day=day, hour=hour, settings=FIRE)
    default = build_pillars(
        year=year, month=month, day=day, hour=hour, settings=DEFAULT
    )
    assert fire == default
