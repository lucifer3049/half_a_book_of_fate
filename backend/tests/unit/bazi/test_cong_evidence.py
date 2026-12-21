"""T089：從格證據值（R-11 第 1、2、5 步）與門檻等號邊界。

素材 ba-zi-kai-fa-zi-liao-gui-ge-shu.md v2.4.6 §4.1（藏干與 w）、§12.2（五行分佈）、
§14.3（E、F、所從排序、印比透根）、§19.1（六例）；spec FR-027、US6 #1、#6–#10、#15–#19，
spec「從格印比合化驗證測試案例」表 B1–B3、R1–R10，Edge Cases「從格與化氣判定的邊界」
「墓庫支本氣的邊界」。

預期值皆為 spec／素材原文字面量，或依 §4.1 藏干表逐支手算（明細寫在各測試註解）。
藏干（軟體版）：子癸；丑己癸辛；寅甲丙戊；卯乙；辰戊乙癸；巳丙庚戊；午丁己；未己丁乙；
申庚壬戊；酉辛；戌戊辛丁；亥壬甲。w：專氣 1.2、本氣 1.0、中氣 0.5、餘氣 0.3。
五行分佈（§12.2，二十分之一單位）：天干 200、藏干 w×200，月支藏干再 ×1.5。
"""

from decimal import Decimal as D

import pytest

from hbof.bazi.domain.codes import (
    GateState,
    GejuName,
    MainStatus,
    PillarPosition,
    QiPosition,
    RelationType,
    YinbiCondition,
)
from hbof.bazi.domain.cong_huaqi import (
    CongCandidates,
    StemCombination,
    combinations,
    cong_candidates,
    cong_gates,
    effective_yinbi_roots,
    evidence_values,
    huaqi_evaluation,
    validate_yinbi_combination,
)
from hbof.bazi.domain.models import (
    CombinationStem,
    CongGates,
    EValue,
    FormedJu,
    Pillars,
    RegularAlternative,
    StemAt,
    WeightItem,
    YinbiRoot,
)
from hbof.bazi.domain.pillars import build_pillars
from hbof.bazi.domain.settings import DEFAULT_BAZI_SETTINGS
from hbof.calendar import GanZhi

YEAR = PillarPosition.YEAR
MONTH = PillarPosition.MONTH
DAY = PillarPosition.DAY
HOUR = PillarPosition.HOUR
BENQI = QiPosition.BENQI
ZHONGQI = QiPosition.ZHONGQI
YUQI = QiPosition.YUQI
ZHUANQI = QiPosition.ZHUANQI
WOOD, FIRE, EARTH, METAL, WATER = range(5)

_STEMS = "甲乙丙丁戊己庚辛壬癸"
_BRANCHES = "子丑寅卯辰巳午未申酉戌亥"


def chart(text: str) -> Pillars:
    """四柱字串（年 月 日 時）→ 預設設定的 Pillars；干支序號由天干地支解出。"""
    ganzhi = []
    for token in text.split():
        stem, branch = _STEMS.index(token[0]), _BRANCHES.index(token[1])
        ganzhi.append(GanZhi(stem, branch, (6 * stem - 5 * branch) % 60))
    year, month, day, hour = ganzhi
    return build_pillars(
        year=year, month=month, day=day, hour=hour, settings=DEFAULT_BAZI_SETTINGS
    )


def e_values(chart_text: str) -> tuple[D, ...]:
    return tuple(item.value for item in evidence_values(chart(chart_text)).e)


# --- 第 1 步：E、F、原始印比透根、占比分子分母 ------------------------------------


def test_example_18_1_evidence() -> None:
    # US6 #1：§18.1 庚午 辛巳 庚辰 辛巳，日主庚。
    evidence = evidence_values(chart("庚午 辛巳 庚辰 辛巳"))
    assert evidence.day_stem == 6
    # E：木 辰乙 0.5；火 巳丙 1.0×2＋午丁 1.0＝3.0；土 午己 0.5＋巳戊 0.3×2＋辰戊 1.0
    # ＝2.1；金 天干 4＋巳庚 0.5×2＝5.0；水 辰癸 0.3。
    assert evidence.e == (
        EValue(WOOD, D("0.5"), 0, D("0.5")),
        EValue(FIRE, D("3.0"), 0, D("3.0")),
        EValue(EARTH, D("2.1"), 0, D("2.1")),
        EValue(METAL, D("5.0"), 4, D("1.0")),
        EValue(WATER, D("0.3"), 0, D("0.3")),
    )
    assert evidence.e_tenths == (5, 30, 21, 50, 3)
    # F＝2.3（午己 0.5＋辰戊 1.0＋巳庚 0.5＋巳戊 0.3），月支巳不計。
    assert evidence.f_tenths == 23
    assert evidence.f.value == D("2.3")
    assert evidence.f.items == (
        WeightItem(YEAR, 5, ZHONGQI, D("0.5")),
        WeightItem(DAY, 4, BENQI, D("1.0")),
        WeightItem(HOUR, 6, ZHONGQI, D("0.5")),
        WeightItem(HOUR, 4, YUQI, D("0.3")),
    )
    # 五行分佈：木 辰乙 100；火 午丁 200＋巳丙 300（月）＋巳丙 200＝700；
    # 土 午己 100＋巳戊 90（月）＋辰戊 200＋巳戊 60＝450；
    # 金 天干 800＋巳庚 150（月）＋巳庚 100＝1050；水 辰癸 60；總 2360。
    assert evidence.element_units == (100, 700, 450, 1050, 60)
    assert evidence.total_units == 2360
    # 庚、辛比劫透（年、月、時），金根 w 合計 1.0（兩巳中庚）。
    assert evidence.raw_yinbi_roots == (
        YinbiRoot(
            METAL,
            "same",
            (StemAt(6, YEAR), StemAt(7, MONTH), StemAt(7, HOUR)),
            D("1.0"),
            (
                WeightItem(MONTH, 6, ZHONGQI, D("0.5")),
                WeightItem(HOUR, 6, ZHONGQI, D("0.5")),
            ),
        ),
    )


def test_wu_tingfang_b1_evidence() -> None:
    # US6 #8 第 1 步、B1：壬寅 丁未 己卯 乙亥，日主己。
    evidence = evidence_values(chart("壬寅 丁未 己卯 乙亥"))
    # 木 寅甲 1.0＋未乙 0.3＋卯乙 1.2＋亥甲 0.5＋乙 1＝4.0；火 寅丙 0.5＋未丁 0.5＋丁 1
    # ＝2.0；土 寅戊 0.3＋未己 1.0＋己 1＝2.3；金 0；水 亥壬 1.0＋壬 1＝2.0。
    assert evidence.e == (
        EValue(WOOD, D("4.0"), 1, D("3.0")),
        EValue(FIRE, D("2.0"), 1, D("1.0")),
        EValue(EARTH, D("2.3"), 1, D("1.3")),
        EValue(METAL, D("0"), 0, D("0")),
        EValue(WATER, D("2.0"), 1, D("1.0")),
    )
    # F＝0.8：年支寅丙 0.5（生我）＋寅戊 0.3（同我）；卯、亥無；月支未不計。
    assert evidence.f.value == D("0.8")
    assert evidence.f.items == (
        WeightItem(YEAR, 2, ZHONGQI, D("0.5")),
        WeightItem(YEAR, 4, YUQI, D("0.3")),
    )
    # 木 830／2240＝37.1%；扶助 土 560＋火 450＝1010／2240＝45.1%。
    assert evidence.element_units == (830, 450, 560, 0, 400)
    assert evidence.total_units == 2240
    # 原始印比透根：丁偏印透月干，火根 寅丙 0.5＋未丁 0.5＝1.0。
    assert evidence.raw_yinbi_roots == (
        YinbiRoot(
            FIRE,
            "resource",
            (StemAt(3, MONTH),),
            D("1.0"),
            (
                WeightItem(YEAR, 2, ZHONGQI, D("0.5")),
                WeightItem(MONTH, 3, ZHONGQI, D("0.5")),
            ),
        ),
    )


def test_xu_shiying_b2_evidence() -> None:
    # US6 #10、B2：癸酉 辛酉 乙丑 辛巳；金 E 5.2、F 0.5（丑癸）、水根 0.5（丑癸）。
    evidence = evidence_values(chart("癸酉 辛酉 乙丑 辛巳"))
    assert evidence.e_tenths[METAL] == 52
    assert evidence.f.value == D("0.5")
    assert evidence.f.items == (WeightItem(DAY, 9, ZHONGQI, D("0.5")),)
    assert evidence.raw_yinbi_roots == (
        YinbiRoot(
            WATER,
            "resource",
            (StemAt(9, YEAR),),
            D("0.5"),
            (WeightItem(DAY, 9, ZHONGQI, D("0.5")),),
        ),
    )


def test_yu_hede_b3_evidence() -> None:
    # US6 #9、B3：丁卯 丙午 庚午 己卯；火 E 4.0、
    # F 0.5（日支午己）、土根 1.0（兩午中己）。
    evidence = evidence_values(chart("丁卯 丙午 庚午 己卯"))
    assert evidence.e_tenths[FIRE] == 40
    assert evidence.f.value == D("0.5")
    assert evidence.raw_yinbi_roots == (
        YinbiRoot(
            EARTH,
            "resource",
            (StemAt(5, HOUR),),
            D("1.0"),
            (
                WeightItem(MONTH, 5, ZHONGQI, D("0.5")),
                WeightItem(DAY, 5, ZHONGQI, D("0.5")),
            ),
        ),
    )


def test_ren_tieqiao_and_xuantong_floating_yinbi() -> None:
    # US6 #6：甲（月干比肩）、乙（時干劫財）透，木根 0；水不透。
    ren = evidence_values(chart("庚戌 甲申 甲戌 乙丑"))
    assert ren.f.value == D("0.5")
    assert ren.f.items == (WeightItem(HOUR, 9, ZHONGQI, D("0.5")),)
    assert ren.raw_yinbi_roots == (
        YinbiRoot(WOOD, "same", (StemAt(0, MONTH), StemAt(1, HOUR)), D("0"), ()),
    )
    # US6 #7：庚（印，月干）、壬（比肩，時干）透，金根、水根皆 0；F 0.0。
    xuantong = evidence_values(chart("丙午 庚寅 壬午 壬寅"))
    assert xuantong.f.value == D("0")
    assert xuantong.f.items == ()
    assert xuantong.e_tenths[FIRE] == 40
    assert xuantong.raw_yinbi_roots == (
        YinbiRoot(METAL, "resource", (StemAt(6, MONTH),), D("0"), ()),
        YinbiRoot(WATER, "same", (StemAt(8, HOUR),), D("0"), ()),
    )


def test_raw_yinbi_roots_listed_in_position_order() -> None:
    # R4：印木 0.5（月干乙；辰乙）、比劫火 0.0（時干丙）。
    assert evidence_values(chart("庚辰 乙酉 丙子 丙申")).raw_yinbi_roots == (
        YinbiRoot(
            WOOD,
            "resource",
            (StemAt(1, MONTH),),
            D("0.5"),
            (WeightItem(YEAR, 1, ZHONGQI, D("0.5")),),
        ),
        YinbiRoot(FIRE, "same", (StemAt(2, HOUR),), D("0"), ()),
    )
    # R6：比劫火 0.0（年干丁）、印木 0.5（月干甲；辰乙）。
    assert evidence_values(chart("丁丑 甲辰 丙申 己丑")).raw_yinbi_roots == (
        YinbiRoot(FIRE, "same", (StemAt(3, YEAR),), D("0"), ()),
        YinbiRoot(
            WOOD,
            "resource",
            (StemAt(0, MONTH),),
            D("0.5"),
            (WeightItem(MONTH, 1, ZHONGQI, D("0.5")),),
        ),
    )


def test_sun_yue_f() -> None:
    # US6 #11：F＝3.8（寅甲 1.0＋寅丙 0.5、未丁 0.5＋未乙 0.3、寅甲 1.0＋寅丙 0.5）。
    evidence = evidence_values(chart("戊寅 乙卯 丁未 壬寅"))
    assert evidence.f.value == D("3.8")
    assert evidence.f.items == (
        WeightItem(YEAR, 0, BENQI, D("1.0")),
        WeightItem(YEAR, 2, ZHONGQI, D("0.5")),
        WeightItem(DAY, 3, ZHONGQI, D("0.5")),
        WeightItem(DAY, 1, YUQI, D("0.3")),
        WeightItem(HOUR, 0, BENQI, D("1.0")),
        WeightItem(HOUR, 2, ZHONGQI, D("0.5")),
    )
    assert evidence.e_tenths[EARTH] == 26


@pytest.mark.parametrize(
    ("chart_text", "item"),
    [
        # US6 #15 R9：申子辰成局、壬透，日支辰本氣戊照計 F 1.0。
        ("甲子 壬申 戊辰 壬子", WeightItem(DAY, 4, BENQI, D("1.0"))),
        # US6 #15 R10：寅卯辰成局、甲透，日支辰本氣戊（印）照計 F 1.0。
        ("癸卯 甲寅 庚辰 丙子", WeightItem(DAY, 4, BENQI, D("1.0"))),
    ],
)
def test_tomb_branch_benqi_counted_in_f(chart_text: str, item: WeightItem) -> None:
    evidence = evidence_values(chart(chart_text))
    assert evidence.f.value == D("1.0")
    assert evidence.f.items == (item,)
    assert evidence.raw_yinbi_roots == ()


# --- 第 2 步：三干五合與三支俱全的局 ----------------------------------------------


def test_combinations_wu_tingfang() -> None:
    # 年干壬–月干丁緊貼五合化木；亥卯未三支俱全、乙透時干，依 §10.3 成局。
    combos = combinations(chart("壬寅 丁未 己卯 乙亥"))
    assert combos.stem_combinations == (
        StemCombination(
            (CombinationStem(8, YEAR, False), CombinationStem(3, MONTH, True)), WOOD
        ),
    )
    assert combos.formed_ju == (
        FormedJu(
            RelationType.BRANCH_THREE_HARMONY,
            (3, 7, 11),
            (MONTH, DAY, HOUR),
            WOOD,
            True,
            True,
        ),
    )


def test_combinations_separated_and_non_yinbi_pairs_listed() -> None:
    # 任鐵樵：年干庚–時干乙五合（乙劫財），隔位仍列出。
    assert combinations(chart("庚戌 甲申 甲戌 乙丑")).stem_combinations == (
        StemCombination(
            (CombinationStem(6, YEAR, False), CombinationStem(1, HOUR, True)), METAL
        ),
    )
    # 蔡孑民（§19.1 2.4.2 更正四柱）：月干癸–時干戊五合，兩干皆非印比。
    assert combinations(chart("丁卯 癸丑 丙申 戊子")).stem_combinations == (
        StemCombination(
            (CombinationStem(9, MONTH, False), CombinationStem(4, HOUR, False)), FIRE
        ),
    )


def test_formed_ju_by_10_3() -> None:
    # R9：申子辰俱全，月支申非亥子，但壬透 → §10.3 成局。
    assert combinations(chart("甲子 壬申 戊辰 壬子")).formed_ju == (
        FormedJu(
            RelationType.BRANCH_THREE_HARMONY,
            (0, 4, 8),
            (YEAR, MONTH, DAY, HOUR),
            WATER,
            True,
            True,
        ),
    )
    # R10：寅卯辰三會，寅月得令。
    assert combinations(chart("癸卯 甲寅 庚辰 丙子")).formed_ju == (
        FormedJu(
            RelationType.BRANCH_THREE_MEETING,
            (2, 3, 4),
            (YEAR, MONTH, DAY),
            WOOD,
            True,
            True,
        ),
    )
    # 合成盤 癸亥 己未 己卯 庚午：亥卯未俱全，未月非寅卯，
    # 四干無木 → 俱全但不依 §10.3 成局。
    assert combinations(chart("癸亥 己未 己卯 庚午")).formed_ju == (
        FormedJu(
            RelationType.BRANCH_THREE_HARMONY,
            (3, 7, 11),
            (YEAR, MONTH, DAY),
            WOOD,
            True,
            False,
        ),
    )
    # R3：巳酉丑缺巳，無局。
    assert combinations(chart("乙丑 庚辰 丁酉 辛丑")).formed_ju == ()


# --- 第 5 步：所從排序、並列集合與主從 ----------------------------------------------


def test_ren_tieqiao_tie_month_decides_main() -> None:
    # US6 #6：土 3.3、金 3.3 同分依木火土金水排土先；月支申屬金 → 金為主。
    pillars = chart("庚戌 甲申 甲戌 乙丑")
    evidence = evidence_values(pillars)
    assert evidence.e_tenths[EARTH] == 33
    assert evidence.e_tenths[METAL] == 33
    assert cong_candidates(pillars, evidence) == CongCandidates(
        (EARTH, METAL, FIRE), (EARTH, METAL), MainStatus.MAIN, METAL
    )


@pytest.mark.parametrize(
    ("chart_text", "e", "expected"),
    [
        # US6 #16：水 2.4、木 2.2、金 2.2，三行均列入；卯月取木為主。
        (
            "甲子 丁卯 戊子 辛酉",
            {WATER: 24, WOOD: 22, METAL: 22},
            CongCandidates(
                (WATER, WOOD, METAL), (WATER, WOOD, METAL), MainStatus.MAIN, WOOD
            ),
        ),
        # US6 #16：木、火、水 E 同為 2.5，三行全列，寅月取木為主。
        (
            "甲子 丙寅 庚辰 壬午",
            {WOOD: 25, FIRE: 25, WATER: 25},
            CongCandidates(
                (WOOD, FIRE, WATER), (WOOD, FIRE, WATER), MainStatus.MAIN, WOOD
            ),
        ),
        # US6 #17：土 3.3、水 2.9，月支巳屬火 → 未定主從。
        (
            "甲子 己巳 丙子 己丑",
            {EARTH: 33, WATER: 29},
            CongCandidates(
                (EARTH, WATER, METAL),
                (EARTH, WATER),
                MainStatus.UNDETERMINED_MAIN,
                None,
            ),
        ),
        # US6 #18：火 1.5、金 1.0 恰差 0.5 → 只取火。
        (
            "甲子 丙寅 甲子 壬申",
            {FIRE: 15, METAL: 10},
            CongCandidates((FIRE, METAL, EARTH), (FIRE,), MainStatus.SINGLE, FIRE),
        ),
        # US6 #18：土 1.6、火 1.5、金 1.3；金未與第二名同分，只並列土、火；寅月屬木。
        (
            "甲子 丙寅 乙丑 甲申",
            {EARTH: 16, FIRE: 15, METAL: 13},
            CongCandidates(
                (EARTH, FIRE, METAL),
                (EARTH, FIRE),
                MainStatus.UNDETERMINED_MAIN,
                None,
            ),
        ),
    ],
)
def test_ranking_parallel_and_main(
    chart_text: str, e: dict[int, int], expected: CongCandidates
) -> None:
    pillars = chart(chart_text)
    evidence = evidence_values(pillars)
    assert {element: evidence.e_tenths[element] for element in e} == e
    assert cong_candidates(pillars, evidence) == expected


def test_single_followed_examples() -> None:
    # 宣統：火 4.0（木 2.0、土 1.6）→ 單一火。
    pillars = chart("丙午 庚寅 壬午 壬寅")
    assert cong_candidates(pillars, evidence_values(pillars)) == CongCandidates(
        (FIRE, WOOD, EARTH), (FIRE,), MainStatus.SINGLE, FIRE
    )


def test_e_values_untouched_by_ranking() -> None:
    # US6 #16 的三行 E 原值（排序不改 E）。
    assert e_values("甲子 丁卯 戊子 辛酉") == (
        D("2.2"),
        D("1.0"),
        D("1.0"),
        D("2.2"),
        D("2.4"),
    )


# --- 門檻等號邊界（整數比較、不加容差；R-03） ----------------------------------------


def _gates(chart_text: str, element: int) -> CongGates:
    pillars = chart(chart_text)
    evidence = evidence_values(pillars)
    combos = combinations(pillars)
    validations = tuple(
        validate_yinbi_combination(item, pillars, evidence, combos)
        for item in combos.stem_combinations
        if any(stem.is_yinbi for stem in item.stems)
    )
    roots = effective_yinbi_roots(pillars, evidence, validations)
    return cong_gates(pillars, evidence, combos, roots.effective, element).gates


def test_gate_e_at_exactly_3_0_passes() -> None:
    # US6 #1：§18.1 火 E 恰 3.0 → (e) 通過。
    gate = _gates("庚午 辛巳 庚辰 辛巳", FIRE).e
    assert gate.state is GateState.PASSED
    assert gate.values == {"e": D("3.0"), "threshold": D("3.0")}


def test_gate_g_f_at_exactly_0_5_passes_for_yang_stem() -> None:
    # US6 #6：任鐵樵 甲（陽干）F 恰 0.5 → (g) 通過。
    gate = _gates("庚戌 甲申 甲戌 乙丑", METAL).g
    assert gate.state is GateState.PASSED
    assert gate.values == {"f": D("0.5"), "threshold": D("0.5")}
    assert gate.note_codes == ()


def test_gate_g_f_at_exactly_1_0() -> None:
    # US6 #19：辛（陰干）木成寅卯辰三會、甲透 → 陰干從勢，F 恰 1.0 通過。
    relaxed = _gates("甲子 丙寅 辛卯 壬辰", WOOD).g
    assert relaxed.state is GateState.PASSED
    assert relaxed.values == {"f": D("1.0"), "threshold": D("1.0")}
    assert relaxed.note_codes == ("YIN_STEM_TREND_THRESHOLD",)
    # US6 #15 R10：庚（陽干）F 恰 1.0 → 未通過。
    strict = _gates("癸卯 甲寅 庚辰 丙子", WOOD).g
    assert strict.state is GateState.FAIL
    assert strict.values == {"f": D("1.0"), "threshold": D("0.5")}


def test_gate_d_root_at_exactly_0_5_blocks() -> None:
    # US6 #10：許世英 癸水根恰 0.5 → (d) 未通過。
    gate = _gates("癸酉 辛酉 乙丑 辛巳", METAL).d
    assert gate.state is GateState.FAIL
    assert gate.values == {
        "max_root_weight": D("0.5"),
        "threshold": D("0.5"),
        "source": "raw",
    }


def test_hua_root_at_exactly_1_5_passes() -> None:
    # 合成盤 丁亥 壬寅 戊申 庚申（戊日，丁偏印）：年丁–月壬化木，
    # 木根 亥甲 0.5＋寅甲 1.0＝1.5 → (4) 通過；木 E 1.5（無木干）→ (5b) 未通過。
    pillars = chart("丁亥 壬寅 戊申 庚申")
    evidence = evidence_values(pillars)
    combos = combinations(pillars)
    (item,) = combos.stem_combinations
    validation = validate_yinbi_combination(item, pillars, evidence, combos)
    states = {c.code: c.state for c in validation.conditions}
    assert validation.hua_root_weight == D("1.5")
    assert states[YinbiCondition.C4] is GateState.PASSED
    assert validation.hua_e == D("1.5")
    assert states[YinbiCondition.C5B] is GateState.FAIL


def test_dm_same_element_weight_at_exactly_1_5_passes() -> None:
    # US6 #11：孫岳 同我藏干 寅丙 0.5×2＋未丁 0.5＝1.5 → 化氣 (5a) 通過。
    pillars = chart("戊寅 乙卯 丁未 壬寅")
    evidence = evidence_values(pillars)
    huaqi = huaqi_evaluation(
        pillars,
        evidence,
        combinations(pillars),
        StemAt(8, HOUR),
        RegularAlternative((GejuName.PIANYIN_GE,), False),
    )
    assert huaqi.values.dm_same_element_weight == D("1.5")
    assert huaqi.gates.g5a.state is GateState.PASSED
