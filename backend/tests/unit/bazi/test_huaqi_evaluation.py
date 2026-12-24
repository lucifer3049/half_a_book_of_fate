"""T092：化氣判定：閘門 1、2、3、4、5a、5b、6、7 的四態與判定標籤。

素材 ba-zi-kai-fa-zi-liao-gui-ge-shu.md v2.5.0 §10.1（化氣七條、化神月份、分級）、
§19.1（孫岳例）；spec FR-027「化氣閘門」「化氣判定標籤」、FR-018、US6 #11、表 R1、R2，
research R-10、R-11。

預期值為 spec／素材原文字面量；合成盤的各閘門依 §4.1 藏干與 §10.1 逐條手算（見註解）。
"""

from decimal import Decimal as D

import pytest

from hbof.bazi.domain.codes import (
    GateState,
    GejuName,
    HuaqiLabel,
    LabelCode,
    PillarPosition,
    RelationType,
    TransformationStatus,
)
from hbof.bazi.domain.cong_huaqi import LabelOutcome, huaqi_evaluations, huaqi_label
from hbof.bazi.domain.models import (
    GateResult,
    HuaqiEvaluation,
    HuaqiGates,
    HuaqiValues,
    Pillars,
    RegularAlternative,
    StemAt,
)
from hbof.bazi.domain.pillars import build_pillars
from hbof.bazi.domain.relations import build_natal_relations
from hbof.bazi.domain.settings import DEFAULT_BAZI_SETTINGS
from hbof.bazi.domain.tables.huaqi_months import hua_months
from hbof.calendar import GanZhi

YEAR = PillarPosition.YEAR
MONTH = PillarPosition.MONTH
HOUR = PillarPosition.HOUR
WOOD, FIRE, EARTH, METAL, WATER = range(5)
P, F, U = GateState.PASSED, GateState.FAIL, GateState.UNDETERMINABLE
TRUE, FALSE, NOT = (
    HuaqiLabel.TRUE_HUA_CANDIDATE,
    HuaqiLabel.FALSE_HUA,
    HuaqiLabel.COMBINED_NOT_TRANSFORMED,
)
ALT = RegularAlternative((GejuName.PIANYIN_GE,), False)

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


def marks(evaluation: HuaqiEvaluation) -> str:
    g = evaluation.gates
    order = (g.g1, g.g2, g.g3, g.g4, g.g5a, g.g5b, g.g6, g.g7)
    return "".join("✓" if gate.state is P else "✗" for gate in order)


def test_hua_months_table() -> None:
    # §10.1 (2)：甲己化土辰戌丑未月、乙庚化金申酉月、丙辛化水亥子月、丁壬化木寅卯月、
    # 戊癸化火巳午月。
    assert hua_months(EARTH) == frozenset({4, 10, 1, 7})
    assert hua_months(METAL) == frozenset({8, 9})
    assert hua_months(WATER) == frozenset({11, 0})
    assert hua_months(WOOD) == frozenset({2, 3})
    assert hua_months(FIRE) == frozenset({5, 6})


def test_sun_yue_true_hua() -> None:
    # US6 #11：孫岳 戊寅 乙卯 丁未 壬寅，丁壬化木為真化候選。
    (evaluation,) = huaqi_evaluations(chart("戊寅 乙卯 丁未 壬寅"), ALT)
    assert evaluation.day_stem == 3
    assert evaluation.partner == StemAt(8, HOUR)
    assert evaluation.hua_element == WOOD
    assert evaluation.label is TRUE
    assert marks(evaluation) == "✓✓✓✓✓✓✓✓"
    # (4) 木根 寅甲 1.0×2＋卯乙 1.2＋未乙 0.3＝3.5；
    # (5a) 同我 寅丙 0.5×2＋未丁 0.5＝1.5；
    # (5b) 木 E 3.5＋乙 1＝4.5。
    assert evaluation.values == HuaqiValues(D("3.5"), D("1.5"), D("4.5"))
    assert evaluation.gates.g4.values == {
        "hua_root_weight": D("3.5"),
        "threshold": D("1.5"),
    }
    assert evaluation.gates.g5a.values == {
        "dm_same_element_weight": D("1.5"),
        "threshold": D("1.5"),
        "lu_ren_root_count": 0,
    }
    assert evaluation.gates.g5b.values == {"hua_e": D("4.5"), "threshold": D("3.0")}
    # (7) 的「化神根不被沖合走」與對方合干壬的根列為未檢驗。
    assert evaluation.gates.g7.values == {
        "7_root_not_disturbed": GateState.NOT_CHECKED.value,
        "7_counterpart_root": GateState.NOT_CHECKED.value,
    }
    assert evaluation.gates.g7.note_codes == (
        "7_root_not_disturbed",
        "7_counterpart_root",
    )
    assert evaluation.regular_alternative == ALT
    assert evaluation.is_partial is False
    assert evaluation.label_ceiling_applied is False
    assert evaluation.label_codes == (
        LabelCode.GATE_EVIDENCE,
        LabelCode.CANDIDATE_NOT_CONCLUSION,
    )


def test_huaqi_does_not_touch_relation_records() -> None:
    # FR-018：丁壬五合關係本身的「是否成化」仍為「本規則版本未判定」。
    text = "戊寅 乙卯 丁未 壬寅"
    year, month, day, hour = (_ganzhi(token) for token in text.split())

    def natal() -> object:
        return build_natal_relations(
            year=year, month=month, day=day, hour=hour, settings=DEFAULT_BAZI_SETTINGS
        )

    before = natal()
    huaqi_evaluations(chart(text), ALT)
    after = natal()
    assert after == before
    combos = [
        r
        for r in after.items  # type: ignore[attr-defined]
        if r.type is RelationType.STEM_COMBINATION
    ]
    assert [r.transformation_status for r in combos] == [
        TransformationStatus.NOT_DETERMINED_IN_THIS_RULE_VERSION
    ]


@pytest.mark.parametrize("text", ["丁卯 壬寅 戊申 乙卯", "丁卯 壬寅 己卯 乙亥"])
def test_r1_r2_have_no_huaqi(text: str) -> None:
    # R1（戊日）、R2（己日）：丁壬五合在年–月，
    # 不涉日干，只走印比合化驗證，不產生化氣判定。
    assert huaqi_evaluations(chart(text), ALT) == ()


def test_jealous_combination_and_failures() -> None:
    # 合成盤 甲子 己巳 甲子 甲子：日干甲與月干己合（化土）；
    # 年干甲與日干相同 → (7) 妒合。
    # (2) 巳月非辰戌丑未、無土局；(3) 他干 甲、甲 非土非火；(4) 土根 巳戊 0.3；
    # (5a) 同我木 0、無寅卯；(5b) 土 E 0.3＋己 1＝1.3；(6) 甲剋土。
    (evaluation,) = huaqi_evaluations(chart("甲子 己巳 甲子 甲子"), ALT)
    assert evaluation.partner == StemAt(5, MONTH)
    assert evaluation.hua_element == EARTH
    assert marks(evaluation) == "✓✗✗✗✓✗✗✗"
    assert evaluation.values == HuaqiValues(D("0.3"), D("0"), D("1.3"))
    assert evaluation.label is NOT


def test_contested_combination_two_rows() -> None:
    # 合成盤 壬申 辛亥 丙子 辛卯：月干、時干辛都與日干丙合（化水）→ 兩筆，(7) 爭合。
    # (2) 亥月；(3) 他干有壬；
    # (4) 水根 申壬 0.5＋亥壬 1.0＋子癸 1.2＝2.7；(5a) 同我火 0；
    # (5b) 2.7＋壬 1＝3.7；(6) 無戊己。
    evaluations = huaqi_evaluations(chart("壬申 辛亥 丙子 辛卯"), ALT)
    assert [e.partner for e in evaluations] == [StemAt(7, MONTH), StemAt(7, HOUR)]
    for evaluation in evaluations:
        assert evaluation.hua_element == WATER
        assert marks(evaluation) == "✓✓✓✓✓✓✓✗"
        assert evaluation.values == HuaqiValues(D("2.7"), D("0"), D("3.7"))
        assert evaluation.label is NOT


def test_false_hua_by_induction_strength_and_control() -> None:
    # 合成盤 庚子 戊寅 丁酉 壬寅：日丁–時壬化木；
    # (3) 他干庚、戊無木水；(4) 木根 寅甲 1.0×2
    # ＝2.0；(5a) 同我 寅丙 0.5；(5b) 木 E 2.0；(6) 庚剋木 → 假化。
    (evaluation,) = huaqi_evaluations(chart("庚子 戊寅 丁酉 壬寅"), ALT)
    assert evaluation.partner == StemAt(8, HOUR)
    assert marks(evaluation) == "✓✓✗✓✓✗✗✓"
    assert evaluation.values == HuaqiValues(D("2.0"), D("0.5"), D("2.0"))
    assert evaluation.label is FALSE


def test_separated_year_partner() -> None:
    # 合成盤 己丑 戊辰 甲辰 甲子：日甲–年己合（化土），年干屬隔位 → (1) 未通過。
    # (2) 辰月；(3) 月干戊為土；(4) 土根 丑己 1.0＋辰戊 1.0×2＝3.0；(5a) 同我 辰乙 0.5；
    # (5b) 3.0＋己、戊 2＝5.0；(6) 時干甲剋土。
    (evaluation,) = huaqi_evaluations(chart("己丑 戊辰 甲辰 甲子"), ALT)
    assert evaluation.partner == StemAt(5, YEAR)
    assert marks(evaluation) == "✗✓✓✓✓✓✗✓"
    assert evaluation.values == HuaqiValues(D("3.0"), D("0.5"), D("5.0"))
    assert evaluation.label is NOT


# --- 四態與標籤上限（合成的不可判定輸入；R-06） ------------------------------------


def _gates(pattern: str) -> HuaqiGates:
    states_map = {"P": P, "F": F, "U": U}
    return HuaqiGates(*(GateResult(states_map[ch], {}, ()) for ch in pattern))


@pytest.mark.parametrize(
    ("pattern", "expected"),
    [
        ("PPPPPPPP", LabelOutcome(TRUE, False, False)),
        ("PPFPPPPP", LabelOutcome(FALSE, False, False)),
        ("PFPPPPPP", LabelOutcome(NOT, False, False)),
        ("PPPPPPPF", LabelOutcome(NOT, False, False)),
        # 有不可判定閘門：標籤最高只到假化；依已判定閘門應為合而不化者照判。
        ("UPPPPPPP", LabelOutcome(FALSE, True, True)),
        ("PPPPUPPP", LabelOutcome(FALSE, True, True)),
        ("PPUPPPPP", LabelOutcome(FALSE, True, True)),
        ("PFUPPPPP", LabelOutcome(NOT, True, False)),
        ("PPPUPPFP", LabelOutcome(FALSE, True, False)),
    ],
)
def test_label_with_undeterminable_gates(
    pattern: str, expected: LabelOutcome[HuaqiLabel]
) -> None:
    assert huaqi_label(_gates(pattern)) == expected


# 閘門 2（成局路徑）對照組：於實作後補寫（負責人建議，2026-12-21），首次執行結果
# 照實記入 tasks.md「Phase 6」紀錄，不屬紅燈先行。data-model §2.20：閘門 2「成局」
# 採素材 §10.3——三支俱全，且化神得令或透干。兩盤都是丁日、時干壬（丁壬化木），
# 月支亥或未不在化木月（寅卯），地支亥卯未三支俱全；差別只在有無木干透出。
# 辛卯 己亥 丁未 壬寅：天干辛、己、丁、壬無木 → 不成局 → 閘門 2 未通過。
# 辛卯 乙未 丁亥 壬寅：月干乙木透 → 成局 → 閘門 2 通過。
# （辛年五虎遁庚寅起：亥月己亥、未月乙未；丁日五鼠遁庚子起：寅時壬寅。）
@pytest.mark.parametrize(
    ("text", "state", "values"),
    [
        (
            "辛卯 己亥 丁未 壬寅",
            F,
            {"month_branch": 11, "in_hua_months": False, "formed_ju": False},
        ),
        (
            "辛卯 乙未 丁亥 壬寅",
            P,
            {"month_branch": 7, "in_hua_months": False, "formed_ju": True},
        ),
    ],
    ids=["no-hua-stem-fail", "hua-stem-transparent-pass"],
)
def test_gate_2_formation_needs_season_or_transparent_hua_stem(
    text: str, state: GateState, values: dict[str, object]
) -> None:
    (evaluation,) = huaqi_evaluations(chart(text), ALT)
    assert evaluation.partner == StemAt(8, HOUR)
    assert evaluation.hua_element == WOOD
    assert evaluation.gates.g2.state is state
    assert evaluation.gates.g2.values == values
