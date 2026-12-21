"""T091：印比合化驗證（R-11 第 2～4 步）與「驗證結果只流向閘門 (d)」。

素材 ba-zi-kai-fa-zi-liao-gui-ge-shu.md v2.4.6 §14.3（印比合化驗證七條、配對等級、
合化後重算）、§10.1；spec FR-027、US6 #8、#12–#14，「從格印比合化驗證測試案例」表
B1–B3、R1–R10（條件欄 (1)(2)(3)(4)(5a)(5b)(6)(7) 的 ✓／✗、化神根／化神 E、配對等級、
合化後印比透根），Edge Cases「印比合化驗證不涉日干」。

預期值皆為表列字面量；表未列的強根清單與合化後透根的明細依 §4.1 藏干手算（見註解）。
"""

import inspect
import typing
from decimal import Decimal as D

import pytest

from hbof.bazi.domain import chart as chart_module
from hbof.bazi.domain import cong_huaqi, relations, shensha, structure
from hbof.bazi.domain import pillars as pillars_module
from hbof.bazi.domain.codes import (
    ConditionSource,
    GateState,
    GejuName,
    PairingGrade,
    PillarPosition,
    QiPosition,
    RelationType,
    StrongRootKind,
    TransformationStatus,
    YinbiCondition,
)
from hbof.bazi.domain.cong_huaqi import (
    combinations,
    cong_evaluations,
    effective_yinbi_roots,
    evidence_values,
    pairing_grade,
    validate_yinbi_combination,
)
from hbof.bazi.domain.models import (
    CombinationStem,
    ConditionSubItem,
    EffectiveYinbiRoots,
    Pillars,
    RegularAlternative,
    StemAt,
    StrongRoot,
    WeightItem,
    YinbiCombinationValidation,
    YinbiConditionResult,
    YinbiRoot,
)
from hbof.bazi.domain.pillars import build_pillars
from hbof.bazi.domain.relations import build_natal_relations
from hbof.bazi.domain.settings import DEFAULT_BAZI_SETTINGS
from hbof.bazi.domain.structure import (
    build_day_master_roots,
    build_five_element_distribution,
    build_ten_god_counts,
)
from hbof.calendar import GanZhi

YEAR = PillarPosition.YEAR
MONTH = PillarPosition.MONTH
DAY = PillarPosition.DAY
HOUR = PillarPosition.HOUR
WOOD, FIRE, EARTH, METAL, WATER = range(5)
P, F, N, U = (
    GateState.PASSED,
    GateState.FAIL,
    GateState.NOT_CHECKED,
    GateState.UNDETERMINABLE,
)
CONDITION_ORDER = (
    YinbiCondition.C1,
    YinbiCondition.C2,
    YinbiCondition.C3,
    YinbiCondition.C4,
    YinbiCondition.C5A,
    YinbiCondition.C5B,
    YinbiCondition.C6,
    YinbiCondition.C7,
)
ALT = RegularAlternative((GejuName.QISHA_GE,), False)

_STEMS = "甲乙丙丁戊己庚辛壬癸"
_BRANCHES = "子丑寅卯辰巳午未申酉戌亥"


def _ganzhi(token: str) -> GanZhi:
    stem, branch = _STEMS.index(token[0]), _BRANCHES.index(token[1])
    return GanZhi(stem, branch, (6 * stem - 5 * branch) % 60)


def chart(text: str) -> Pillars:
    """四柱字串（年 月 日 時）→ 預設設定的 Pillars；干支序號由天干地支解出。"""
    year, month, day, hour = (_ganzhi(token) for token in text.split())
    return build_pillars(
        year=year, month=month, day=day, hour=hour, settings=DEFAULT_BAZI_SETTINGS
    )


def validations(text: str) -> tuple[YinbiCombinationValidation, ...]:
    pillars = chart(text)
    evidence = evidence_values(pillars)
    combos = combinations(pillars)
    return tuple(
        validate_yinbi_combination(item, pillars, evidence, combos)
        for item in combos.stem_combinations
        if any(stem.is_yinbi for stem in item.stems)
    )


def marks(validation: YinbiCombinationValidation) -> str:
    symbols = {P: "✓", F: "✗", N: "-", U: "?"}
    return "".join(symbols[c.state] for c in validation.conditions)


# --- 表 B1–B3、R1–R10 逐欄 ---------------------------------------------------------


@pytest.mark.parametrize(
    ("text", "pair", "hua", "conditions", "root", "hua_e", "grade"),
    [
        # B1：年壬–月丁化木；(2) 靠亥卯未成局；(5a) 只查丁。
        (
            "壬寅 丁未 己卯 乙亥",
            (CombinationStem(8, YEAR, False), CombinationStem(3, MONTH, True)),
            WOOD,
            "✓✓✓✓✓✓✓✓",
            "3.0",
            "4.0",
            PairingGrade.TRANSFORMATION_SUCCESS,
        ),
        # R1：年丁–月壬化木；寅月得令。
        (
            "丁卯 壬寅 戊申 乙卯",
            (CombinationStem(3, YEAR, True), CombinationStem(8, MONTH, False)),
            WOOD,
            "✓✓✓✓✓✓✓✓",
            "3.4",
            "4.4",
            PairingGrade.TRANSFORMATION_SUCCESS,
        ),
        # R2：年丁–月壬化木；對方合干壬坐時支亥本氣兼祿未檢驗，不阻化。
        (
            "丁卯 壬寅 己卯 乙亥",
            (CombinationStem(3, YEAR, True), CombinationStem(8, MONTH, False)),
            WOOD,
            "✓✓✓✓✓✓✓✓",
            "3.9",
            "4.9",
            PairingGrade.TRANSFORMATION_SUCCESS,
        ),
        # R3：年乙–月庚化金；辰月非申酉、巳酉丑缺巳 → 不得令不成局。
        (
            "乙丑 庚辰 丁酉 辛丑",
            (CombinationStem(1, YEAR, True), CombinationStem(6, MONTH, False)),
            METAL,
            "✓✗✓✓✓✓✓✓",
            "1.8",
            "3.8",
            PairingGrade.COMBINED_NOT_TRANSFORMED_NO_SEASON,
        ),
        # R4：年庚–月乙化金；時干丙火剋金也不引金 → 假化。
        (
            "庚辰 乙酉 丙子 丙申",
            (CombinationStem(6, YEAR, False), CombinationStem(1, MONTH, True)),
            METAL,
            "✓✓✗✓✓✓✗✓",
            "2.2",
            "3.2",
            PairingGrade.FALSE_TRANSFORMATION,
        ),
        # R5：日干乙同年干，兩乙爭合月干庚；(2) 靠巳酉丑成局。
        (
            "乙丑 庚辰 乙酉 辛巳",
            (CombinationStem(1, YEAR, True), CombinationStem(6, MONTH, False)),
            METAL,
            "✓✓✓✓✓✓✓✗",
            "2.0",
            "4.0",
            PairingGrade.CONTESTED_COMBINATION,
        ),
        # R6：月甲–時己化土，隔位。
        (
            "丁丑 甲辰 丙申 己丑",
            (CombinationStem(0, MONTH, True), CombinationStem(5, HOUR, False)),
            EARTH,
            "✗✓✓✓✓✓✓✓",
            "3.3",
            "4.3",
            PairingGrade.COMBINED_NOT_TRANSFORMED_SEPARATED,
        ),
        # R7：年己–月甲化土；戌月得令；(5a) 查甲。
        (
            "己亥 甲戌 丙戌 丙申",
            (CombinationStem(5, YEAR, False), CombinationStem(0, MONTH, True)),
            EARTH,
            "✓✓✓✓✓✓✓✓",
            "2.3",
            "3.3",
            PairingGrade.TRANSFORMATION_SUCCESS,
        ),
        # R8：年癸–月戊化火；(5a) 戊坐月支、日支午陽刃 → 合絆。
        (
            "癸卯 戊午 庚午 丙子",
            (CombinationStem(9, YEAR, False), CombinationStem(4, MONTH, True)),
            FIRE,
            "✓✓✓✓✗✓✓✓",
            "2.0",
            "3.0",
            PairingGrade.COMBINATION_BOUND,
        ),
    ],
    ids=["B1", "R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8"],
)
def test_validation_table(
    text: str,
    pair: tuple[CombinationStem, CombinationStem],
    hua: int,
    conditions: str,
    root: str,
    hua_e: str,
    grade: PairingGrade,
) -> None:
    (validation,) = validations(text)
    assert validation.stems == pair
    assert validation.hua_element == hua
    assert tuple(c.code for c in validation.conditions) == CONDITION_ORDER
    assert marks(validation) == conditions
    assert validation.hua_root_weight == D(root)
    assert validation.hua_e == D(hua_e)
    assert validation.pairing_grade is grade
    assert validation.counterpart_root_state is GateState.NOT_CHECKED
    assert validation.rule_code == "YINBI_COMBINATION_VALIDATION"


@pytest.mark.parametrize(
    "text",
    [
        "癸酉 辛酉 乙丑 辛巳",  # B2：癸辛、辛辛、癸辛 無五合
        "丁卯 丙午 庚午 己卯",  # B3：丁丙、丁己、丙己 無五合
        "甲子 壬申 戊辰 壬子",  # R9
        "癸卯 甲寅 庚辰 丙子",  # R10
    ],
)
def test_no_record_without_combination(text: str) -> None:
    assert validations(text) == ()


def test_condition_values_sources_and_sub_items() -> None:
    # B1：(4) 木根 3.0（門檻 1.5）、(5b) 木 E 4.0（門檻 3.0）；(7) 附未檢驗子項。
    (validation,) = validations("壬寅 丁未 己卯 乙亥")
    assert validation.conditions == (
        YinbiConditionResult(
            YinbiCondition.C1, P, None, None, ConditionSource.PRODUCT_DEFINED, ()
        ),
        YinbiConditionResult(
            YinbiCondition.C2, P, None, None, ConditionSource.CLASSICAL_CORE_GATE, ()
        ),
        YinbiConditionResult(
            YinbiCondition.C3, P, None, None, ConditionSource.MODERN_TEXTBOOK, ()
        ),
        YinbiConditionResult(
            YinbiCondition.C4,
            P,
            D("3.0"),
            D("1.5"),
            ConditionSource.CLASSICAL_PRINCIPLE_PRODUCT_QUANTIFIED,
            (),
        ),
        YinbiConditionResult(
            YinbiCondition.C5A, P, None, None, ConditionSource.CLASSICAL_CORE_GATE, ()
        ),
        YinbiConditionResult(
            YinbiCondition.C5B,
            P,
            D("4.0"),
            D("3.0"),
            ConditionSource.PRODUCT_DEFINED,
            (),
        ),
        YinbiConditionResult(
            YinbiCondition.C6, P, None, None, ConditionSource.CLASSICAL_CORE_GATE, ()
        ),
        YinbiConditionResult(
            YinbiCondition.C7,
            P,
            None,
            None,
            ConditionSource.CLASSICAL_CORE_GATE,
            (ConditionSubItem(YinbiCondition.C7_ROOT_NOT_DISTURBED, N),),
        ),
    )


def test_strong_roots_only_for_yinbi_stem() -> None:
    # R8：戊的強根＝月支、日支午（戊陽刃）；癸（對方合干）坐子祿不檢驗。
    (r8,) = validations("癸卯 戊午 庚午 丙子")
    assert r8.yinbi_stem_strong_roots == (
        StrongRoot(MONTH, 6, StrongRootKind.YANG_REN),
        StrongRoot(DAY, 6, StrongRootKind.YANG_REN),
    )
    # B1、R2：丁無強根（巳午不見）；壬坐亥本氣兼祿屬對方合干，不列。
    for text in ("壬寅 丁未 己卯 乙亥", "丁卯 壬寅 己卯 乙亥"):
        (validation,) = validations(text)
        assert validation.yinbi_stem_strong_roots == ()


def test_c5a_not_checked_when_yinbi_stem_is_hua_element() -> None:
    # 合成盤 甲戌 己巳 庚辰 丙子（庚日，己正印）：
    # 年甲–月己化土，己即化神五行 → (5a) 未檢驗。
    # 其餘：(2) 巳月非辰戌丑未、無土局 → 未通過；
    # (3) 時干丙火生土；(4) 土根 戌戊 1.0＋巳戊 0.3
    # ＋辰戊 1.0＝2.3；(5b) 2.3＋己 1＝3.3；(6) 丙不剋土；(7) 日干庚非甲。
    (validation,) = validations("甲戌 己巳 庚辰 丙子")
    assert validation.stems == (
        CombinationStem(0, YEAR, False),
        CombinationStem(5, MONTH, True),
    )
    assert marks(validation) == "✓✗✓✓-✓✓✓"
    assert validation.yinbi_stem_strong_roots == ()
    assert validation.hua_root_weight == D("2.3")
    assert validation.hua_e == D("3.3")
    assert validation.pairing_grade is PairingGrade.COMBINED_NOT_TRANSFORMED_NO_SEASON


def test_contested_pair_has_no_day_stem_record() -> None:
    # R5：日干乙也與月干庚五合，只記年–月一筆爭合妒合，不另產生日干配對紀錄。
    records = validations("乙丑 庚辰 乙酉 辛巳")
    assert [(r.stems[0].position, r.stems[1].position) for r in records] == [
        (YEAR, MONTH)
    ]


# --- 第 4 步：合化後印比透根（只在合化成功時計算） -----------------------------------


def _roots(text: str) -> tuple[tuple[YinbiRoot, ...] | None, EffectiveYinbiRoots]:
    pillars = chart(text)
    evidence = evidence_values(pillars)
    result = effective_yinbi_roots(pillars, evidence, validations(text))
    return result.after_combination, result.effective


@pytest.mark.parametrize(
    "text",
    [
        "乙丑 庚辰 丁酉 辛丑",  # R3 不得令不成局
        "庚辰 乙酉 丙子 丙申",  # R4 假化
        "乙丑 庚辰 乙酉 辛巳",  # R5 爭合妒合
        "丁丑 甲辰 丙申 己丑",  # R6 隔位
        "癸卯 戊午 庚午 丙子",  # R8 合絆
    ],
)
def test_no_after_combination_unless_success(text: str) -> None:
    after, effective = _roots(text)
    assert after is None
    assert effective.source.value == "raw"
    assert effective.roots == evidence_values(chart(text)).raw_yinbi_roots


@pytest.mark.parametrize(
    "text", ["壬寅 丁未 己卯 乙亥", "丁卯 壬寅 戊申 乙卯", "丁卯 壬寅 己卯 乙亥"]
)
def test_success_removes_both_stems(text: str) -> None:
    # B1、R1、R2：化神木為官殺，兩合干不再算印比透；其他透干無印比 → 空。
    after, effective = _roots(text)
    assert after == ()
    assert effective.source.value == "after_combination"
    assert effective.roots == ()


def test_r7_success_keeps_other_yinbi() -> None:
    # R7：甲改以土論，合化後印比透根只剩火 0.6（時干丙；戌丁 0.3×2）。
    after, effective = _roots("己亥 甲戌 丙戌 丙申")
    expected = (
        YinbiRoot(
            FIRE,
            "same",
            (StemAt(2, HOUR),),
            D("0.6"),
            (
                WeightItem(MONTH, 3, QiPosition.YUQI, D("0.3")),
                WeightItem(DAY, 3, QiPosition.YUQI, D("0.3")),
            ),
        ),
    )
    assert after == expected
    assert effective.roots == expected


def test_success_into_yinbi_element_regroups_stems() -> None:
    # 合成盤 丁卯 壬寅 丙子 乙未（丙日）：
    # 年丁–月壬化木，七條全過（寅月得令；時干乙引化；
    # 木根 卯乙 1.2＋寅甲 1.0＋未乙 0.3＝2.5；木 E 2.5＋乙 1＝3.5；丁無巳午）。
    # 化神木為丙的印 → 丁、壬改計為木的印比透，與時干乙同組；原火組（丁）消失。
    (validation,) = validations("丁卯 壬寅 丙子 乙未")
    assert validation.pairing_grade is PairingGrade.TRANSFORMATION_SUCCESS
    after, _ = _roots("丁卯 壬寅 丙子 乙未")
    assert after == (
        YinbiRoot(
            WOOD,
            "resource",
            (StemAt(3, YEAR), StemAt(8, MONTH), StemAt(1, HOUR)),
            D("2.5"),
            (
                WeightItem(YEAR, 1, QiPosition.ZHUANQI, D("1.2")),
                WeightItem(MONTH, 0, QiPosition.BENQI, D("1.0")),
                WeightItem(HOUR, 1, QiPosition.YUQI, D("0.3")),
            ),
        ),
    )


# --- 配對等級先後與不可判定（合成條件） ---------------------------------------------


def _conditions(pattern: str) -> tuple[YinbiConditionResult, ...]:
    states_map = {"P": P, "F": F, "N": N, "U": U}
    return tuple(
        YinbiConditionResult(
            code, states_map[ch], None, None, ConditionSource.PRODUCT_DEFINED, ()
        )
        for code, ch in zip(CONDITION_ORDER, pattern, strict=True)
    )


@pytest.mark.parametrize(
    ("pattern", "grade"),
    [
        ("PPPPPPPP", PairingGrade.TRANSFORMATION_SUCCESS),
        ("PPPPNPPP", PairingGrade.TRANSFORMATION_SUCCESS),
        ("FFPPPPPF", PairingGrade.COMBINED_NOT_TRANSFORMED_SEPARATED),
        ("PFPPFPPF", PairingGrade.CONTESTED_COMBINATION),
        ("PFFPFPPP", PairingGrade.COMBINED_NOT_TRANSFORMED_NO_SEASON),
        ("PPFFFPPP", PairingGrade.COMBINATION_BOUND),
        ("PPPPPPFP", PairingGrade.FALSE_TRANSFORMATION),
        # 不可判定：由已判定且未通過的條件依先後決定，無法決定時「不可判定」。
        ("FUPPPPPP", PairingGrade.COMBINED_NOT_TRANSFORMED_SEPARATED),
        ("UPPPPPPF", PairingGrade.UNDETERMINABLE),
        ("PPFUPPPP", PairingGrade.FALSE_TRANSFORMATION),
        ("PPUPPPPP", PairingGrade.UNDETERMINABLE),
    ],
)
def test_pairing_grade_precedence(pattern: str, grade: PairingGrade) -> None:
    assert pairing_grade(_conditions(pattern)) is grade


# --- US6 #14：驗證結果只流向閘門 (d) -----------------------------------------------

_VALIDATION_TYPES = {
    "YinbiCombinationValidation",
    "EffectiveYinbiRoots",
    "YinbiRootsResult",
    "YinbiConditionResult",
}


def _parameter_type_names(function: object) -> set[str]:
    hints = typing.get_type_hints(function)
    hints.pop("return", None)
    return {
        name
        for hint in hints.values()
        for name in _VALIDATION_TYPES
        if name in str(hint)
    }


def _functions(module: object) -> dict[str, object]:
    return dict(inspect.getmembers(module, inspect.isfunction))


def test_validation_types_only_reach_gate_d() -> None:
    # 參數型別：只有第 4 步、閘門 (d)、閘門彙整與配對等級可收驗證相關型別。
    consumers = {
        name
        for name, function in _functions(cong_huaqi).items()
        if getattr(function, "__module__", None) == cong_huaqi.__name__
        and _parameter_type_names(function)
    }
    assert consumers == {
        "effective_yinbi_roots",
        "gate_d",
        "cong_gates",
        "pairing_grade",
    }
    # 盤面欄位的建構函式（天干與藏干十神、十神計數、五行分佈、關係、神煞、組裝）都不收。
    for module in (pillars_module, structure, relations, shensha, chart_module):
        for name, function in _functions(module).items():
            assert not _parameter_type_names(function), (module.__name__, name)


def test_chart_fields_identical_with_validation() -> None:
    # US6 #14：B1 觸發合化成功；天干十神（丁偏印、壬正財）、藏干十神、五行分佈、
    # 十神計數與干支關係（丁壬五合「本規則版本未判定」）與不做驗證時完全相同。
    text = "壬寅 丁未 己卯 乙亥"
    year, month, day, hour = (_ganzhi(token) for token in text.split())

    def fields() -> tuple[object, ...]:
        pillars = chart(text)
        return (
            pillars,
            build_day_master_roots(pillars),
            build_ten_god_counts(pillars),
            build_five_element_distribution(pillars),
            build_natal_relations(
                year=year,
                month=month,
                day=day,
                hour=hour,
                settings=DEFAULT_BAZI_SETTINGS,
            ),
        )

    before = fields()
    pillars = before[0]
    assert isinstance(pillars, Pillars)
    evaluations = cong_evaluations(pillars, ALT)
    assert evaluations[0].evidence_values.yinbi_validations[0].pairing_grade is (
        PairingGrade.TRANSFORMATION_SUCCESS
    )
    assert fields() == before
    assert pillars.year is not None and pillars.month is not None
    assert pillars.year.stem_ten_god is not None
    assert pillars.year.stem_ten_god.value == "zhengcai"
    assert pillars.month.stem_ten_god is not None
    assert pillars.month.stem_ten_god.value == "pianyin"
    relations_result = before[4]
    combination = [
        r
        for r in relations_result.items  # type: ignore[attr-defined]
        if r.type is RelationType.STEM_COMBINATION
    ]
    assert len(combination) == 1
    assert (
        combination[0].transformation_status
        is TransformationStatus.NOT_DETERMINED_IN_THIS_RULE_VERSION
    )
