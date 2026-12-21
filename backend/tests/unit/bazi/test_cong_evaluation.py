"""T090：從格判定（R-11 第 6 步）：閘門 a～g 四態、判定標籤、主從與正格備選。

素材 ba-zi-kai-fa-zi-liao-gui-ge-shu.md v2.4.6 §14.3、§19.1（六例）；spec FR-027、
US6 #1、#6–#11、#15–#19，「從格印比合化驗證測試案例」表 B1–B3、R1–R10，research R-06。

預期值為 spec／素材原文字面量；並列所從的占比依 §12.2 手算（明細見註解）。
正格備選由格局名稱模組（T103）提供，本檔以字面量注入，cong_huaqi 只原樣保留。
"""

from decimal import Decimal as D

import pytest

from hbof.bazi.domain.codes import (
    CongLabel,
    CongType,
    GateState,
    GejuName,
    LabelCode,
    MainStatus,
    PairingGrade,
    YinbiRootSource,
)
from hbof.bazi.domain.cong_huaqi import LabelOutcome, cong_evaluations, cong_label
from hbof.bazi.domain.models import (
    CongEvaluation,
    CongGates,
    GateResult,
    ParallelFollower,
    Pillars,
    RegularAlternative,
)
from hbof.bazi.domain.pillars import build_pillars
from hbof.bazi.domain.settings import DEFAULT_BAZI_SETTINGS
from hbof.calendar import GanZhi

WOOD, FIRE, EARTH, METAL, WATER = range(5)
P, F, U = GateState.PASSED, GateState.FAIL, GateState.UNDETERMINABLE
TRUE, FALSE, NOT = (
    CongLabel.TRUE_CONG_CANDIDATE,
    CongLabel.FALSE_CONG_CANDIDATE,
    CongLabel.NOT_CONG,
)
CAI, GUANSHA, SHISHANG = (
    CongType.CONG_CAI,
    CongType.CONG_GUANSHA,
    CongType.CONG_SHISHANG,
)
ALT = RegularAlternative((GejuName.QISHA_GE,), False)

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


def states(evaluation: CongEvaluation) -> str:
    gates = evaluation.gates
    order = (gates.a, gates.b, gates.c, gates.d, gates.e, gates.f, gates.g)
    return "".join("✓" if g.state is P else "✗" for g in order)


def single(text: str, alternative: RegularAlternative = ALT) -> CongEvaluation:
    (evaluation,) = cong_evaluations(chart(text), alternative)
    return evaluation


# --- §19.1 六例、§18.1 示範盤 -----------------------------------------------------


def test_example_18_1_not_cong() -> None:
    # US6 #1：火 E 3.0、F 2.3；(a)(b) 通過、(c)(d) 未通過、(e) 通過、(f)(g) 未通過。
    evaluation = single("庚午 辛巳 庚辰 辛巳")
    assert evaluation.label is NOT
    assert evaluation.cong_type is GUANSHA
    assert evaluation.followed_element == FIRE
    assert evaluation.main_status is MainStatus.SINGLE
    assert evaluation.rank == 1
    assert evaluation.parallel_followers == ()
    assert states(evaluation) == "✓✓✗✗✓✗✗"
    values = evaluation.evidence_values
    assert values.f.value == D("2.3")
    # 火 700／2360＝29.7%；扶助（金 1050＋土 450）／2360＝63.6%；金為最大。
    assert values.followed_percent.percent == D("29.7")
    assert (values.followed_percent.numerator, values.followed_percent.denominator) == (
        700,
        2360,
    )
    assert values.support_percent.percent == D("63.6")
    assert values.is_followed_max is False
    assert values.yinbi_validations == ()
    assert values.effective_yinbi_roots.source is YinbiRootSource.RAW
    assert evaluation.regular_alternative == ALT
    assert evaluation.is_partial is False
    assert evaluation.label_ceiling_applied is False
    assert evaluation.is_yin_stem_following_trend is False
    assert evaluation.label_codes == (
        LabelCode.GATE_EVIDENCE,
        LabelCode.CANDIDATE_NOT_CONCLUSION,
    )


def test_ren_tieqiao_true_cong_with_parallel() -> None:
    # US6 #6：真從候選（從官殺），金為主、土（從財）並列；正格備選七殺格。
    alternative = RegularAlternative((GejuName.QISHA_GE,), False)
    evaluation = single("庚戌 甲申 甲戌 乙丑", alternative)
    assert evaluation.label is TRUE
    assert evaluation.cong_type is GUANSHA
    assert evaluation.followed_element == METAL
    assert evaluation.main_status is MainStatus.MAIN
    assert evaluation.rank == 2
    # 土 E 3.3；占比 土 690／2420＝28.5%（戌戊 200×2＋申戊 90＋丑己 200）。
    assert evaluation.parallel_followers == (
        ParallelFollower(EARTH, CAI, D("3.3"), D("28.5")),
    )
    assert states(evaluation) == "✓✓✓✓✓✓✓"
    values = evaluation.evidence_values
    assert values.f.value == D("0.5")
    assert values.followed_percent.percent == D("31.4")
    assert values.support_percent.percent == D("35.1")
    assert values.is_followed_max is True
    # 年干庚–時干乙五合屬隔位：合而不化（隔位），有效印比透根取原始值。
    (validation,) = values.yinbi_validations
    assert validation.pairing_grade is PairingGrade.COMBINED_NOT_TRANSFORMED_SEPARATED
    assert values.after_combination_yinbi_roots is None
    assert values.effective_yinbi_roots.source is YinbiRootSource.RAW
    assert values.effective_yinbi_roots.roots == values.raw_yinbi_roots
    assert evaluation.regular_alternative == alternative


def test_xuantong_true_cong_cai() -> None:
    # US6 #7：真從候選（從財），火 E 4.0、F 0.0、火 37.0%、扶助 26.1%；正格備選偏財格。
    alternative = RegularAlternative((GejuName.PIANCAI_GE,), False)
    evaluation = single("丙午 庚寅 壬午 壬寅", alternative)
    assert evaluation.label is TRUE
    assert evaluation.cong_type is CAI
    assert evaluation.followed_element == FIRE
    assert states(evaluation) == "✓✓✓✓✓✓✓"
    assert evaluation.gates.b.state is P  # 寅本氣甲木生火，火於寅月為相
    values = evaluation.evidence_values
    assert values.f.value == D("0")
    assert values.followed_percent.percent == D("37.0")
    assert values.support_percent.percent == D("26.1")
    assert evaluation.regular_alternative == alternative


def test_wu_tingfang_true_cong_after_combination() -> None:
    # US6 #8：真從候選（從官殺）；(d) 以合化後值通過；陰干從勢 (g) F 0.8 ≤ 1.0。
    alternative = RegularAlternative((GejuName.ZAQI_GE,), True)
    evaluation = single("壬寅 丁未 己卯 乙亥", alternative)
    assert evaluation.label is TRUE
    assert evaluation.cong_type is GUANSHA
    assert evaluation.followed_element == WOOD
    assert states(evaluation) == "✓✓✓✓✓✓✓"
    assert evaluation.is_yin_stem_following_trend is True
    assert evaluation.gates.g.values == {"f": D("0.8"), "threshold": D("1.0")}
    assert evaluation.gates.g.note_codes == ("YIN_STEM_TREND_THRESHOLD",)
    assert evaluation.gates.d.values == {
        "max_root_weight": D("0"),
        "threshold": D("0.5"),
        "source": "after_combination",
    }
    values = evaluation.evidence_values
    assert values.f.value == D("0.8")
    assert values.followed_percent.percent == D("37.1")
    assert values.support_percent.percent == D("45.1")
    assert values.is_followed_max is True
    (validation,) = values.yinbi_validations
    assert validation.pairing_grade is PairingGrade.TRANSFORMATION_SUCCESS
    assert values.after_combination_yinbi_roots == ()
    assert values.effective_yinbi_roots.source is YinbiRootSource.AFTER_COMBINATION
    assert values.effective_yinbi_roots.roots == ()
    # 原始印比透根（火 1.0）同時保留。
    assert [r.root_weight for r in values.raw_yinbi_roots] == [D("1.0")]
    assert evaluation.regular_alternative == alternative


@pytest.mark.parametrize(
    ("text", "element", "f", "percents", "alternative"),
    [
        # US6 #9：虞和德 從官殺 火；F 0.5、火 44.3%／扶 32.0%；正格備選正官格。
        (
            "丁卯 丙午 庚午 己卯",
            FIRE,
            D("0.5"),
            (D("44.3"), D("32.0")),
            RegularAlternative((GejuName.ZHENGGUAN_GE,), False),
        ),
        # US6 #10：許世英 從官殺 金；F 0.5、金 54.7%／扶 23.6%；正格備選七殺格。
        (
            "癸酉 辛酉 乙丑 辛巳",
            METAL,
            D("0.5"),
            (D("54.7"), D("23.6")),
            RegularAlternative((GejuName.QISHA_GE,), False),
        ),
    ],
)
def test_false_cong_only_by_gate_d(
    text: str,
    element: int,
    f: D,
    percents: tuple[D, D],
    alternative: RegularAlternative,
) -> None:
    evaluation = single(text, alternative)
    assert evaluation.label is FALSE
    assert evaluation.cong_type is GUANSHA
    assert evaluation.followed_element == element
    assert states(evaluation) == "✓✓✓✗✓✓✓"
    values = evaluation.evidence_values
    assert values.f.value == f
    assert (values.followed_percent.percent, values.support_percent.percent) == percents
    assert values.yinbi_validations == ()
    assert values.effective_yinbi_roots.source is YinbiRootSource.RAW
    assert evaluation.regular_alternative == alternative


def test_xu_shiying_yin_trend_does_not_exempt_d() -> None:
    evaluation = single("癸酉 辛酉 乙丑 辛巳")
    assert evaluation.is_yin_stem_following_trend is True
    assert evaluation.gates.d.state is F


def test_sun_yue_cong_side_not_cong() -> None:
    # US6 #11：同盤從格 不入從（所從土 E 2.6、
    # F 3.8 > 1.0；(b) 土於卯月不得令且不成局）。
    evaluation = single("戊寅 乙卯 丁未 壬寅")
    assert evaluation.label is NOT
    assert evaluation.cong_type is SHISHANG
    assert evaluation.followed_element == EARTH
    assert evaluation.gates.b.state is F
    assert evaluation.gates.g.state is F
    assert evaluation.evidence_values.f.value == D("3.8")


def test_cai_yuanpei_non_yinbi_combination_has_no_validation() -> None:
    # 素材 §19.1 2.4.2：蔡孑民 丁卯 癸丑 丙申 戊子，F 1.2 > 1.0 → 不入從；
    # 月干癸–時干戊五合兩干皆非印比，不驗證。
    evaluation = single("丁卯 癸丑 丙申 戊子")
    assert evaluation.label is NOT
    assert evaluation.evidence_values.f.value == D("1.2")
    assert evaluation.evidence_values.yinbi_validations == ()


# --- 「從格印比合化驗證測試案例」表 B1–B3、R1–R10 ---------------------------------


@pytest.mark.parametrize(
    ("text", "label", "cong_type", "gates", "f", "percents", "source"),
    [
        ("壬寅 丁未 己卯 乙亥", TRUE, GUANSHA, "✓✓✓✓✓✓✓", "0.8", ("37.1", "45.1"), "A"),
        (
            "癸酉 辛酉 乙丑 辛巳",
            FALSE,
            GUANSHA,
            "✓✓✓✗✓✓✓",
            "0.5",
            ("54.7", "23.6"),
            "R",
        ),
        (
            "丁卯 丙午 庚午 己卯",
            FALSE,
            GUANSHA,
            "✓✓✓✗✓✓✓",
            "0.5",
            ("44.3", "32.0"),
            "R",
        ),
        ("丁卯 壬寅 戊申 乙卯", TRUE, GUANSHA, "✓✓✓✓✓✓✓", "0.3", ("45.0", "32.1"), "A"),
        ("丁卯 壬寅 己卯 乙亥", TRUE, GUANSHA, "✓✓✓✓✓✓✓", "0.0", ("50.9", "30.2"), "A"),
        ("乙丑 庚辰 丁酉 辛丑", FALSE, CAI, "✓✓✓✗✓✓✓", "0.0", ("33.0", "23.9"), "R"),
        ("庚辰 乙酉 丙子 丙申", FALSE, CAI, "✓✓✓✗✓✓✓", "0.5", ("35.8", "33.0"), "R"),
        (
            "乙丑 庚辰 乙酉 辛巳",
            FALSE,
            GUANSHA,
            "✓✓✓✗✓✓✓",
            "0.5",
            ("34.8", "32.2"),
            "R",
        ),
        (
            "丁丑 甲辰 丙申 己丑",
            FALSE,
            SHISHANG,
            "✓✓✓✗✓✓✓",
            "0.0",
            ("39.7", "31.0"),
            "R",
        ),
        ("己亥 甲戌 丙戌 丙申", FALSE, SHISHANG, "✓✓✓✗✓✓✗", "0.8", ("", ""), "A"),
        (
            "癸卯 戊午 庚午 丙子",
            FALSE,
            GUANSHA,
            "✓✓✓✗✓✓✓",
            "0.5",
            ("34.5", "32.0"),
            "R",
        ),
        ("甲子 壬申 戊辰 壬子", NOT, CAI, "✗✓✓✓✓✓✗", "1.0", ("50.0", "22.5"), "R"),
        ("癸卯 甲寅 庚辰 丙子", FALSE, CAI, "✓✓✓✓✓✓✗", "1.0", ("38.5", "22.5"), "R"),
    ],
    ids=[
        "B1",
        "B2",
        "B3",
        "R1",
        "R2",
        "R3",
        "R4",
        "R5",
        "R6",
        "R7",
        "R8",
        "R9",
        "R10",
    ],
)
def test_regression_table(
    text: str,
    label: CongLabel,
    cong_type: CongType,
    gates: str,
    f: str,
    percents: tuple[str, str],
    source: str,
) -> None:
    evaluation = single(text)
    assert evaluation.label is label
    assert evaluation.cong_type is cong_type
    assert evaluation.main_status is MainStatus.SINGLE
    assert states(evaluation) == gates
    values = evaluation.evidence_values
    assert values.f.value == D(f)
    if percents != ("", ""):
        assert (values.followed_percent.percent, values.support_percent.percent) == (
            D(percents[0]),
            D(percents[1]),
        )
    expected_source = (
        YinbiRootSource.AFTER_COMBINATION if source == "A" else YinbiRootSource.RAW
    )
    assert values.effective_yinbi_roots.source is expected_source
    assert evaluation.is_partial is False


# --- 並列與未定主從的對外清單（US6 #16–#19） ----------------------------------------


def test_three_way_tie_main_wood_not_cong() -> None:
    # US6 #16：甲子 丙寅 庚辰 壬午 木火水同 2.5，寅月木為主，F 1.5 > 1.0 → 不入從。
    # 占比：火 550／2240＝24.6%（丙 200＋寅丙 150＋午丁 200）；水 500／2240＝22.3%。
    (evaluation,) = cong_evaluations(chart("甲子 丙寅 庚辰 壬午"), ALT)
    assert evaluation.followed_element == WOOD
    assert evaluation.cong_type is CAI
    assert evaluation.label is NOT
    assert evaluation.main_status is MainStatus.MAIN
    assert evaluation.rank == 1
    assert evaluation.parallel_followers == (
        ParallelFollower(FIRE, GUANSHA, D("2.5"), D("24.6")),
        ParallelFollower(WATER, SHISHANG, D("2.5"), D("22.3")),
    )


def test_three_listed_month_wood_main_false_cong() -> None:
    # US6 #16：甲子 丁卯 戊子 辛酉 卯月取木為主（從官殺，
    # 假從候選），水、金只列 E 與占比。
    (evaluation,) = cong_evaluations(chart("甲子 丁卯 戊子 辛酉"), ALT)
    assert evaluation.followed_element == WOOD
    assert evaluation.cong_type is GUANSHA
    assert evaluation.label is FALSE
    assert evaluation.rank == 2
    assert [p.element for p in evaluation.parallel_followers] == [WATER, METAL]
    assert [p.e for p in evaluation.parallel_followers] == [D("2.4"), D("2.2")]


def test_undetermined_main_lists_each_row() -> None:
    # US6 #17：甲子 己巳 丙子 己丑 未定主從；
    # 依序並列土（從食傷，真從候選）與水（從官殺，不入從）。
    evaluations = cong_evaluations(chart("甲子 己巳 丙子 己丑"), ALT)
    assert [(e.followed_element, e.cong_type, e.label) for e in evaluations] == [
        (EARTH, SHISHANG, TRUE),
        (WATER, GUANSHA, NOT),
    ]
    assert [e.main_status for e in evaluations] == [MainStatus.UNDETERMINED_MAIN] * 2
    assert [e.rank for e in evaluations] == [1, 2]
    assert all(e.parallel_followers == () for e in evaluations)
    assert all(e.regular_alternative == ALT for e in evaluations)


def test_exact_half_gap_single_and_two_row_parallel() -> None:
    # US6 #18：火 1.5、金 1.0 恰差 0.5 → 只取火（單一）。
    (single_row,) = cong_evaluations(chart("甲子 丙寅 甲子 壬申"), ALT)
    assert single_row.followed_element == FIRE
    assert single_row.main_status is MainStatus.SINGLE
    # 土 1.6、火 1.5 並列；寅月屬木不在集合 → 未定主從兩筆。
    rows = cong_evaluations(chart("甲子 丙寅 乙丑 甲申"), ALT)
    assert [(r.followed_element, r.rank) for r in rows] == [(EARTH, 1), (FIRE, 2)]


@pytest.mark.parametrize(
    ("text", "label", "gates"),
    [
        # US6 #19：辛陰干，木成寅卯辰三會、甲透，F 1.0，(g) 通過 → 真從候選。
        ("甲子 丙寅 辛卯 壬辰", TRUE, "✓✓✓✓✓✓✓"),
        # 改乙未時：F 1.0（未中己），木透而未成局 → (g) 未通過，假從候選。
        ("甲子 丙寅 辛卯 乙未", FALSE, "✓✓✓✓✓✓✗"),
    ],
)
def test_yin_stem_trend(text: str, label: CongLabel, gates: str) -> None:
    evaluation = single(text)
    assert evaluation.followed_element == WOOD
    assert evaluation.cong_type is CAI
    assert evaluation.label is label
    assert states(evaluation) == gates
    assert evaluation.evidence_values.f.value == D("1.0")


def test_meeting_without_transparency_fails_g() -> None:
    # US6 #19：甲子 乙亥 丁丑 乙巳 亥子丑三會水局、水未透；F 1.0（巳中丙）。
    evaluation = single("甲子 乙亥 丁丑 乙巳")
    assert evaluation.followed_element == WATER
    assert evaluation.gates.b.state is P
    assert evaluation.gates.c.state is P
    assert evaluation.gates.g.state is F
    assert evaluation.is_yin_stem_following_trend is False
    assert evaluation.evidence_values.f.value == D("1.0")


# --- 四態與標籤上限（合成的不可判定輸入；R-06） ------------------------------------


def _gate(state: GateState) -> GateResult:
    return GateResult(state, {}, ())


def _cong_gates(pattern: str) -> CongGates:
    states_map = {"P": P, "F": F, "U": U}
    a, b, c, d, e, f, g = (_gate(states_map[ch]) for ch in pattern)
    return CongGates(a, b, c, d, e, f, g)


@pytest.mark.parametrize(
    ("pattern", "f_tenths", "expected"),
    [
        ("PPPPPPP", 5, LabelOutcome(TRUE, False, False)),
        ("PPPFPPP", 5, LabelOutcome(FALSE, False, False)),
        ("PFPPPPP", 5, LabelOutcome(NOT, False, False)),
        ("PPPPPPF", 11, LabelOutcome(NOT, False, False)),
        ("PPPPPPF", 10, LabelOutcome(FALSE, False, False)),
        # 有不可判定閘門：標籤最高只到假從候選。
        ("PPPUPPP", 5, LabelOutcome(FALSE, True, True)),
        ("PPPPPPU", None, LabelOutcome(FALSE, True, True)),
        ("PUPPPPP", 5, LabelOutcome(FALSE, True, True)),
        # 依已判定閘門應為不入從者照判。
        ("FPPPUPP", 5, LabelOutcome(NOT, True, False)),
        # 已判定閘門已使其為假從候選：上限未壓低標籤。
        ("PPPFUPP", 5, LabelOutcome(FALSE, True, False)),
    ],
)
def test_label_with_undeterminable_gates(
    pattern: str, f_tenths: int | None, expected: LabelOutcome[CongLabel]
) -> None:
    assert cong_label(_cong_gates(pattern), f_tenths) == expected
