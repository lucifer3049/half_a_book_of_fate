"""T087（FR-025；SC-002、SC-013；US6 #1–#3；Edge Cases「月令本氣為劫財」「透干取格」）.

預期值全部從 `specs/002-bazi-chart/spec.md`（FR-025、US6 #1–#3、#7）與素材
`專案素材/ba-zi-kai-fa-zi-liao-gui-ge-shu.md` v2.5.0（§4.1、§7.1、§11.1、§14.1、§18.3）
逐格手工抄成字面量，不由被測程式或查表公式推算。

天干甲=0…癸=9，地支子=0…亥=11（data-model §0）。
"""

from __future__ import annotations

from dataclasses import fields, replace
from typing import Final

import pytest

from hbof.bazi.domain.codes import (
    EarthGrowth,
    GejuCategory,
    GejuExceptionCode,
    GejuName,
    HiddenStemOrder,
    PillarPosition,
    QiPosition,
    TenGod,
    YangrenMethod,
)
from hbof.bazi.domain.geju import (
    GEJU_JIANLU_RULE_CODE,
    GEJU_MONTH_BENQI_RULE_CODE,
    GEJU_TRANSPARENT_STEM_RULE_CODE,
    GEJU_YUEJIE_RULE_CODE,
    GEJU_YUEREN_RULE_CODE,
    GEJU_ZAQI_RULE_CODE,
    build_month_order_geju,
)
from hbof.bazi.domain.models import (
    BaziRuleSettings,
    MonthOrderBasis,
    MonthOrderGeju,
    Pillars,
)
from hbof.bazi.domain.pillars import build_pillars
from hbof.bazi.domain.settings import DEFAULT_BAZI_SETTINGS
from hbof.bazi.domain.tables.geju import (
    MonthOrderTableEntry,
    is_earth_dm_jiecai_zaqi,
    is_zaqi_branch,
    month_order_base_entry,
    ten_god_geju_name,
)
from hbof.calendar import GanZhi, ganzhi_of

YEAR = PillarPosition.YEAR
MONTH = PillarPosition.MONTH
DAY = PillarPosition.DAY
HOUR = PillarPosition.HOUR

# 天干 0–9
JIA, YI, BING, DING, WU, JI, GENG, XIN, REN, GUI = range(10)
# 地支 0–11
ZI, CHOU, YIN, MAO, CHEN, SI, WU_B, WEI, SHEN, YOU, XU, HAI = range(12)

# 10 天干 × 12 月支（子至亥）月令格局基礎名稱表（月支藏干皆不透、月支不成局）。
# 依 FR-025 固定順序（建祿 → 月刃 → 月劫 → 雜氣／土日主例外 → 本氣十神）手工展開：
# - 建祿 10 組：甲寅、乙卯、丙巳、丁午、戊巳、己午、庚申、辛酉、壬亥、癸子
# - 月刃 5 組（僅陽干）：甲卯、丙午、戊午、庚酉、壬子
# - 月劫 8 組：乙寅、丁巳、辛申、癸亥（陰干 4 組）
#   ＋ 戊丑、戊未、己辰、己戌（土日主雜氣月無透無會 4 組）
# - 雜氣 36 組：非土日主本氣劫財之辰戌丑未月
# - 正格八格 61 組（含己巳走正印格）
_BASE_GEJU_NAMES: Final[tuple[tuple[str, ...], ...]] = (
    # 每列 12 支依序：子、丑、寅、卯、辰、巳、午、未、申、酉、戌、亥
    # 0 甲（陽木）
    (
        "zhengyin_ge",
        "zaqi_ge",
        "jianlu_ge",
        "yueren_ge",
        "zaqi_ge",
        "shishen_ge",
        "shangguan_ge",
        "zaqi_ge",
        "qisha_ge",
        "zhengguan_ge",
        "zaqi_ge",
        "pianyin_ge",
    ),
    # 1 乙（陰木）
    (
        "pianyin_ge",
        "zaqi_ge",
        "yuejie_ge",
        "jianlu_ge",
        "zaqi_ge",
        "shangguan_ge",
        "shishen_ge",
        "zaqi_ge",
        "zhengguan_ge",
        "qisha_ge",
        "zaqi_ge",
        "zhengyin_ge",
    ),
    # 2 丙（陽火）
    (
        "zhengguan_ge",
        "zaqi_ge",
        "pianyin_ge",
        "zhengyin_ge",
        "zaqi_ge",
        "jianlu_ge",
        "yueren_ge",
        "zaqi_ge",
        "piancai_ge",
        "zhengcai_ge",
        "zaqi_ge",
        "qisha_ge",
    ),
    # 3 丁（陰火）
    (
        "qisha_ge",
        "zaqi_ge",
        "zhengyin_ge",
        "pianyin_ge",
        "zaqi_ge",
        "yuejie_ge",
        "jianlu_ge",
        "zaqi_ge",
        "zhengcai_ge",
        "piancai_ge",
        "zaqi_ge",
        "zhengguan_ge",
    ),
    # 4 戊（陽土）
    (
        "zhengcai_ge",
        "yuejie_ge",
        "qisha_ge",
        "zhengguan_ge",
        "zaqi_ge",
        "jianlu_ge",
        "yueren_ge",
        "yuejie_ge",
        "shishen_ge",
        "shangguan_ge",
        "zaqi_ge",
        "piancai_ge",
    ),
    # 5 己（陰土）
    (
        "piancai_ge",
        "zaqi_ge",
        "zhengguan_ge",
        "qisha_ge",
        "yuejie_ge",
        "zhengyin_ge",
        "jianlu_ge",
        "zaqi_ge",
        "shangguan_ge",
        "shishen_ge",
        "yuejie_ge",
        "zhengcai_ge",
    ),
    # 6 庚（陽金）
    (
        "shangguan_ge",
        "zaqi_ge",
        "piancai_ge",
        "zhengcai_ge",
        "zaqi_ge",
        "qisha_ge",
        "zhengguan_ge",
        "zaqi_ge",
        "jianlu_ge",
        "yueren_ge",
        "zaqi_ge",
        "shishen_ge",
    ),
    # 7 辛（陰金）
    (
        "shishen_ge",
        "zaqi_ge",
        "zhengcai_ge",
        "piancai_ge",
        "zaqi_ge",
        "zhengguan_ge",
        "qisha_ge",
        "zaqi_ge",
        "yuejie_ge",
        "jianlu_ge",
        "zaqi_ge",
        "shangguan_ge",
    ),
    # 8 壬（陽水）
    (
        "yueren_ge",
        "zaqi_ge",
        "shishen_ge",
        "shangguan_ge",
        "zaqi_ge",
        "piancai_ge",
        "zhengcai_ge",
        "zaqi_ge",
        "pianyin_ge",
        "zhengyin_ge",
        "zaqi_ge",
        "jianlu_ge",
    ),
    # 9 癸（陰水）
    (
        "jianlu_ge",
        "zaqi_ge",
        "shangguan_ge",
        "shishen_ge",
        "zaqi_ge",
        "zhengcai_ge",
        "piancai_ge",
        "zaqi_ge",
        "zhengyin_ge",
        "pianyin_ge",
        "zaqi_ge",
        "yuejie_ge",
    ),
)

# 每個地支選一個「同陰陽且非該支任一藏干」的天干，用來組出藏干皆不透、
# 且至多兩支不重複（必不成三合／三會）的基準合成四柱。
_NON_HIDDEN_STEM_BY_BRANCH: Final[tuple[int, ...]] = (
    JIA,  # 0 子（藏癸）→ 甲子
    YI,  # 1 丑（藏己癸辛）→ 乙丑
    GENG,  # 2 寅（藏甲丙戊）→ 庚寅
    DING,  # 3 卯（藏乙）→ 丁卯
    JIA,  # 4 辰（藏戊乙癸）→ 甲辰
    YI,  # 5 巳（藏丙庚戊）→ 乙巳
    JIA,  # 6 午（藏丁己）→ 甲午
    XIN,  # 7 未（藏己丁乙）→ 辛未
    JIA,  # 8 申（藏庚壬戊）→ 甲申
    YI,  # 9 酉（藏辛）→ 乙酉
    JIA,  # 10 戌（藏戊辛丁）→ 甲戌
    YI,  # 11 亥（藏壬甲）→ 乙亥
)


def _pillars(
    year: tuple[int, int] | None,
    month: tuple[int, int] | None,
    day: tuple[int, int] | None,
    hour: tuple[int, int] | None,
    *,
    settings: BaziRuleSettings = DEFAULT_BAZI_SETTINGS,
) -> Pillars:
    def _gz(pair: tuple[int, int] | None) -> GanZhi | None:
        return None if pair is None else ganzhi_of(pair[0], pair[1])

    return build_pillars(
        year=_gz(year),
        month=_gz(month),
        day=_gz(day),
        hour=_gz(hour),
        settings=settings,
    )


def _base_chart_pillars(
    day_stem: int,
    month_branch: int,
    *,
    settings: BaziRuleSettings = DEFAULT_BAZI_SETTINGS,
) -> Pillars:
    """構造月支藏干皆不透、月支不成三合三會的合法四柱（年、月、時同支同非藏干）。"""
    non_hidden_stem = _NON_HIDDEN_STEM_BY_BRANCH[month_branch]
    day_branch = ZI if day_stem % 2 == 0 else CHOU
    pillar = (non_hidden_stem, month_branch)
    return _pillars(
        year=pillar,
        month=pillar,
        day=(day_stem, day_branch),
        hour=pillar,
        settings=settings,
    )


# --- 1. 120 組月令格局名稱全表（查表層＋領域層） -----------------------------------


@pytest.mark.parametrize("day_stem", range(10))
@pytest.mark.parametrize("month_branch", range(12))
def test_base_table_all_120_combinations(day_stem: int, month_branch: int) -> None:
    expected_name = GejuName(_BASE_GEJU_NAMES[day_stem][month_branch])
    entry = month_order_base_entry(day_stem, month_branch)

    assert isinstance(entry, MonthOrderTableEntry)
    assert entry.day_stem == day_stem
    assert entry.month_branch == month_branch
    assert entry.geju_name is expected_name

    if expected_name in (GejuName.JIANLU_GE, GejuName.YUEJIE_GE):
        assert entry.category is GejuCategory.JIANLU_YUEJIE
    else:
        assert entry.category is None


@pytest.mark.parametrize("day_stem", range(10))
@pytest.mark.parametrize("month_branch", range(12))
def test_build_month_order_geju_all_120_base_combinations(
    day_stem: int, month_branch: int
) -> None:
    expected_name = GejuName(_BASE_GEJU_NAMES[day_stem][month_branch])
    pillars = _base_chart_pillars(day_stem, month_branch)

    result = build_month_order_geju(pillars, settings=DEFAULT_BAZI_SETTINGS)
    assert result is not None
    month_order, zaqi_candidates = result

    assert month_order.names == (expected_name,)
    if expected_name is GejuName.ZAQI_GE:
        assert month_order.kind == "zaqi"
        assert month_order.rule_code == GEJU_ZAQI_RULE_CODE
        assert len(zaqi_candidates) == 1
        assert zaqi_candidates[0].is_provisional is True
    else:
        assert month_order.kind == "named"
        assert zaqi_candidates == ()


# --- 2. US6 #1：§18.1 示範命盤（庚午 辛巳 庚辰 辛巳） --------------------------------


def test_us6_1_demo_chart_qisha_ge_bijian_not_used() -> None:
    """US6 #1：§18.1 庚日巳月定七殺格；巳中庚透年干為比肩不據以取格。"""
    pillars = _pillars(
        year=(GENG, WU_B),
        month=(XIN, SI),
        day=(GENG, CHEN),
        hour=(XIN, SI),
    )

    result = build_month_order_geju(pillars, settings=DEFAULT_BAZI_SETTINGS)
    assert result is not None
    month_order, zaqi_candidates = result

    assert month_order == MonthOrderGeju(
        kind="named",
        names=(GejuName.QISHA_GE,),
        category=None,
        basis=MonthOrderBasis(
            month_branch=SI,
            hidden_stem=BING,
            qi_position=QiPosition.BENQI,
            transparent_positions=(),
            ten_god=TenGod.QISHA,
            lu_ren_jie_position=None,
        ),
        exception_codes=(GejuExceptionCode.BIJIE_TRANSPARENT_NOT_USED,),
        rule_code=GEJU_MONTH_BENQI_RULE_CODE,
    )
    assert zaqi_candidates == ()


def test_us6_1_demo_chart_unchanged_under_book_hidden_stem_order() -> None:
    """US7 #4：§18.1 書本版藏干順序不影響格局名稱（仍為七殺格）。"""
    book_settings = replace(
        DEFAULT_BAZI_SETTINGS, hidden_stem_order=HiddenStemOrder.BOOK
    )
    pillars = _pillars(
        year=(GENG, WU_B),
        month=(XIN, SI),
        day=(GENG, CHEN),
        hour=(XIN, SI),
        settings=book_settings,
    )

    result = build_month_order_geju(pillars, settings=book_settings)
    assert result is not None
    month_order, zaqi_candidates = result
    assert month_order.names == (GejuName.QISHA_GE,)
    assert month_order.exception_codes == (
        GejuExceptionCode.BIJIE_TRANSPARENT_NOT_USED,
    )
    assert zaqi_candidates == ()


# --- 3. US6 #2：建祿格、月刃格、戊巳與己午兩項例外、不受設定影響 ----------------------


@pytest.mark.parametrize(
    ("day_stem", "month_branch", "expected_exceptions"),
    [
        (JIA, YIN, ()),
        (YI, MAO, ()),
        (BING, SI, ()),
        (DING, WU_B, ()),
        (WU, SI, (GejuExceptionCode.JIANLU_OVER_RESOURCE_WU_SI_JI_WU,)),
        (JI, WU_B, (GejuExceptionCode.JIANLU_OVER_RESOURCE_WU_SI_JI_WU,)),
        (GENG, SHEN, ()),
        (XIN, YOU, ()),
        (REN, HAI, ()),
        (GUI, ZI, ()),
    ],
)
def test_us6_2_jianlu_all_ten_stems_and_wu_si_ji_wu_exceptions(
    day_stem: int,
    month_branch: int,
    expected_exceptions: tuple[GejuExceptionCode, ...],
) -> None:
    pillars = _base_chart_pillars(day_stem, month_branch)
    result = build_month_order_geju(pillars, settings=DEFAULT_BAZI_SETTINGS)
    assert result is not None
    month_order, zaqi_candidates = result

    assert month_order == MonthOrderGeju(
        kind="named",
        names=(GejuName.JIANLU_GE,),
        category=GejuCategory.JIANLU_YUEJIE,
        basis=MonthOrderBasis(
            month_branch=month_branch,
            hidden_stem=None,
            qi_position=None,
            transparent_positions=(),
            ten_god=None,
            lu_ren_jie_position="lu",
        ),
        exception_codes=expected_exceptions,
        rule_code=GEJU_JIANLU_RULE_CODE,
    )
    assert zaqi_candidates == ()


def test_wu_si_and_ji_wu_remain_jianlu_even_when_benqi_transparent() -> None:
    """戊日巳月透丙、己日午月透丁，仍依判定順序 1 定建祿格優先於印格。"""
    wu_si_pillars = _pillars(
        year=(BING, YIN),
        month=(DING, SI),
        day=(WU, ZI),
        hour=(GENG, SHEN),
    )
    res_wu = build_month_order_geju(wu_si_pillars, settings=DEFAULT_BAZI_SETTINGS)
    assert res_wu is not None
    assert res_wu[0].names == (GejuName.JIANLU_GE,)
    assert res_wu[0].exception_codes == (
        GejuExceptionCode.JIANLU_OVER_RESOURCE_WU_SI_JI_WU,
    )

    ji_wu_pillars = _pillars(
        year=(DING, CHOU),
        month=(GENG, WU_B),
        day=(JI, CHOU),
        hour=(XIN, WEI),
    )
    res_ji = build_month_order_geju(ji_wu_pillars, settings=DEFAULT_BAZI_SETTINGS)
    assert res_ji is not None
    assert res_ji[0].names == (GejuName.JIANLU_GE,)
    assert res_ji[0].exception_codes == (
        GejuExceptionCode.JIANLU_OVER_RESOURCE_WU_SI_JI_WU,
    )


@pytest.mark.parametrize(
    ("day_stem", "month_branch"),
    [
        (JIA, MAO),
        (BING, WU_B),
        (WU, WU_B),
        (GENG, YOU),
        (REN, ZI),
    ],
)
def test_us6_2_yueren_all_five_yang_stems(day_stem: int, month_branch: int) -> None:
    pillars = _base_chart_pillars(day_stem, month_branch)
    result = build_month_order_geju(pillars, settings=DEFAULT_BAZI_SETTINGS)
    assert result is not None
    month_order, zaqi_candidates = result

    assert month_order == MonthOrderGeju(
        kind="named",
        names=(GejuName.YUEREN_GE,),
        category=None,
        basis=MonthOrderBasis(
            month_branch=month_branch,
            hidden_stem=None,
            qi_position=None,
            transparent_positions=(),
            ten_god=None,
            lu_ren_jie_position="ren",
        ),
        exception_codes=(),
        rule_code=GEJU_YUEREN_RULE_CODE,
    )
    assert zaqi_candidates == ()


def test_jianlu_yueren_yuejie_independent_of_earth_growth_and_yangren_settings() -> (
    None
):
    """FR-025、US7 #2、#5：建祿、月刃、月劫不受土的長生或羊刃取法設定影響。"""
    alt_settings = replace(
        DEFAULT_BAZI_SETTINGS,
        earth_growth=EarthGrowth.WATER_EARTH,
        yangren_method=YangrenMethod.DIWANG,
    )
    # 戊日巳月（建祿）、戊日午月（月刃）、戊日申月（食神，水土同宮申為長生不改格）
    for day_stem, month_branch, expected in (
        (WU, SI, GejuName.JIANLU_GE),
        (WU, WU_B, GejuName.YUEREN_GE),
        (WU, SHEN, GejuName.SHISHEN_GE),
        (JI, WU_B, GejuName.JIANLU_GE),
        # 乙日寅月為月劫格，即使羊刃設為帝旺說（乙寅），月刃格仍只認陽干
        (YI, YIN, GejuName.YUEJIE_GE),
        # 乙日辰月為雜氣格，不受祿前一位（乙辰）影響
        (YI, CHEN, GejuName.ZAQI_GE),
    ):
        pillars = _base_chart_pillars(day_stem, month_branch, settings=alt_settings)
        res = build_month_order_geju(pillars, settings=alt_settings)
        assert res is not None
        assert res[0].names == (expected,)

    yang_only = replace(
        DEFAULT_BAZI_SETTINGS, yangren_method=YangrenMethod.YANG_STEM_ONLY
    )
    res_yi_yin = build_month_order_geju(
        _base_chart_pillars(YI, YIN, settings=yang_only), settings=yang_only
    )
    assert res_yi_yin is not None
    assert res_yi_yin[0].names == (GejuName.YUEJIE_GE,)


# --- 4. US6 #3：陰干月劫格 4 組與己日巳月正印格例外 ----------------------------------


@pytest.mark.parametrize(
    ("day_stem", "month_branch", "benqi_stem"),
    [
        (YI, YIN, JIA),
        (DING, SI, BING),
        (XIN, SHEN, GENG),
        (GUI, HAI, REN),
    ],
)
def test_us6_3_yin_yuejie_four_combinations(
    day_stem: int, month_branch: int, benqi_stem: int
) -> None:
    pillars = _base_chart_pillars(day_stem, month_branch)
    result = build_month_order_geju(pillars, settings=DEFAULT_BAZI_SETTINGS)
    assert result is not None
    month_order, zaqi_candidates = result

    assert month_order == MonthOrderGeju(
        kind="named",
        names=(GejuName.YUEJIE_GE,),
        category=GejuCategory.JIANLU_YUEJIE,
        basis=MonthOrderBasis(
            month_branch=month_branch,
            hidden_stem=benqi_stem,
            qi_position=QiPosition.BENQI,
            transparent_positions=(),
            ten_god=TenGod.JIECAI,
            lu_ren_jie_position="jie",
        ),
        exception_codes=(),
        rule_code=GEJU_YUEJIE_RULE_CODE,
    )
    assert zaqi_candidates == ()


def test_us6_3_ji_si_zhengyin_exception_not_yuejie() -> None:
    """US6 #3：己日巳月藏干皆不透定正印格（不入月劫，附 JI_SI_ZHENGYIN 例外）。"""
    pillars = _base_chart_pillars(JI, SI)
    result = build_month_order_geju(pillars, settings=DEFAULT_BAZI_SETTINGS)
    assert result is not None
    month_order, zaqi_candidates = result

    assert month_order == MonthOrderGeju(
        kind="named",
        names=(GejuName.ZHENGYIN_GE,),
        category=None,
        basis=MonthOrderBasis(
            month_branch=SI,
            hidden_stem=BING,
            qi_position=QiPosition.BENQI,
            transparent_positions=(),
            ten_god=TenGod.ZHENGYIN,
            lu_ren_jie_position=None,
        ),
        exception_codes=(GejuExceptionCode.JI_SI_ZHENGYIN,),
        rule_code=GEJU_MONTH_BENQI_RULE_CODE,
    )
    assert zaqi_candidates == ()


# --- 5. 透干取格（本氣透、中氣透、餘氣透、中餘並透、比劫不取格） ------------------


def test_transparent_benqi_takes_precedence_over_zhongqi_and_yuqi() -> None:
    """本氣透干時以本氣取格，中餘氣並透仍不改格且不列 TRANSPARENT_STEM_RULE。"""
    # 壬日寅月：寅藏 甲(食神,本氣)、丙(偏財,中氣)、戊(七殺,餘氣)
    # 年干甲、月干丙、時干戊 → 本氣甲透，定食神格
    pillars = _pillars(
        year=(JIA, ZI),
        month=(BING, YIN),
        day=(REN, CHEN),
        hour=(WU, SHEN),
    )
    result = build_month_order_geju(pillars, settings=DEFAULT_BAZI_SETTINGS)
    assert result is not None
    month_order, _ = result

    assert month_order == MonthOrderGeju(
        kind="named",
        names=(GejuName.SHISHEN_GE,),
        category=None,
        basis=MonthOrderBasis(
            month_branch=YIN,
            hidden_stem=JIA,
            qi_position=QiPosition.BENQI,
            transparent_positions=(YEAR,),
            ten_god=TenGod.SHISHEN,
            lu_ren_jie_position=None,
        ),
        exception_codes=(),
        rule_code=GEJU_MONTH_BENQI_RULE_CODE,
    )


def test_transparent_zhongqi_xuantong_example_us6_7() -> None:
    """US6 #7 宣統例（丙午 庚寅 壬午 壬寅）：寅本氣甲不透、中氣丙透年干，定偏財格。"""
    pillars = _pillars(
        year=(BING, WU_B),
        month=(GENG, YIN),
        day=(REN, WU_B),
        hour=(REN, YIN),
    )
    result = build_month_order_geju(pillars, settings=DEFAULT_BAZI_SETTINGS)
    assert result is not None
    month_order, zaqi_candidates = result

    assert month_order == MonthOrderGeju(
        kind="named",
        names=(GejuName.PIANCAI_GE,),
        category=None,
        basis=MonthOrderBasis(
            month_branch=YIN,
            hidden_stem=BING,
            qi_position=QiPosition.ZHONGQI,
            transparent_positions=(YEAR,),
            ten_god=TenGod.PIANCAI,
            lu_ren_jie_position=None,
        ),
        exception_codes=(GejuExceptionCode.TRANSPARENT_STEM_RULE,),
        rule_code=GEJU_TRANSPARENT_STEM_RULE_CODE,
    )
    assert zaqi_candidates == ()


def test_transparent_yuqi_and_book_order_qi_position() -> None:
    """本氣不透、餘氣透時以餘氣取格；巳月戊在軟體版為餘氣、書本版為中氣。"""
    # 甲日巳月：巳藏 丙(食神)、庚(七殺)、戊(偏財)。年干戊透，丙、庚不透 → 偏財格。
    sw_pillars = _pillars(
        year=(WU, ZI),
        month=(YI, SI),
        day=(JIA, ZI),
        hour=(GUI, YOU),
    )
    res_sw = build_month_order_geju(sw_pillars, settings=DEFAULT_BAZI_SETTINGS)
    assert res_sw is not None
    assert res_sw[0] == MonthOrderGeju(
        kind="named",
        names=(GejuName.PIANCAI_GE,),
        category=None,
        basis=MonthOrderBasis(
            month_branch=SI,
            hidden_stem=WU,
            qi_position=QiPosition.YUQI,
            transparent_positions=(YEAR,),
            ten_god=TenGod.PIANCAI,
            lu_ren_jie_position=None,
        ),
        exception_codes=(GejuExceptionCode.TRANSPARENT_STEM_RULE,),
        rule_code=GEJU_TRANSPARENT_STEM_RULE_CODE,
    )

    book_settings = replace(
        DEFAULT_BAZI_SETTINGS, hidden_stem_order=HiddenStemOrder.BOOK
    )
    bk_pillars = _pillars(
        year=(WU, ZI),
        month=(YI, SI),
        day=(JIA, ZI),
        hour=(GUI, YOU),
        settings=book_settings,
    )
    res_bk = build_month_order_geju(bk_pillars, settings=book_settings)
    assert res_bk is not None
    assert res_bk[0].names == (GejuName.PIANCAI_GE,)
    assert res_bk[0].basis is not None
    assert res_bk[0].basis.qi_position is QiPosition.ZHONGQI


def test_transparent_zhongqi_and_yuqi_both_listed_without_ranking() -> None:
    """FR-025 #5：本氣不透而中、餘氣並透時兩者並列、不定主次。"""
    # 壬日寅月：寅藏 甲(食神,本氣)、丙(偏財,中氣)、戊(七殺,餘氣)
    # 年干丙、時干戊，甲不透 → 並列偏財格與七殺格
    pillars = _pillars(
        year=(BING, ZI),
        month=(GENG, YIN),
        day=(REN, ZI),
        hour=(WU, SHEN),
    )
    result = build_month_order_geju(pillars, settings=DEFAULT_BAZI_SETTINGS)
    assert result is not None
    month_order, zaqi_candidates = result

    assert month_order == MonthOrderGeju(
        kind="named",
        names=(GejuName.PIANCAI_GE, GejuName.QISHA_GE),
        category=None,
        basis=MonthOrderBasis(
            month_branch=YIN,
            hidden_stem=None,
            qi_position=None,
            transparent_positions=(YEAR, HOUR),
            ten_god=None,
            lu_ren_jie_position=None,
        ),
        exception_codes=(
            GejuExceptionCode.TRANSPARENT_STEM_RULE,
            GejuExceptionCode.ZHONG_YU_BOTH_TRANSPARENT,
        ),
        rule_code=GEJU_TRANSPARENT_STEM_RULE_CODE,
    )
    assert zaqi_candidates == ()


def test_transparent_bijie_skipped_and_other_usable_stem_used() -> None:
    """己日巳月：丙(正印)不透，年干戊(劫財)不取，時干庚(傷官)取傷官格，兩例外皆記錄。"""
    pillars = _pillars(
        year=(WU, ZI),
        month=(YI, SI),
        day=(JI, CHOU),
        hour=(GENG, WU_B),
    )
    result = build_month_order_geju(pillars, settings=DEFAULT_BAZI_SETTINGS)
    assert result is not None
    month_order, _ = result

    assert month_order == MonthOrderGeju(
        kind="named",
        names=(GejuName.SHANGGUAN_GE,),
        category=None,
        basis=MonthOrderBasis(
            month_branch=SI,
            hidden_stem=GENG,
            qi_position=QiPosition.ZHONGQI,
            transparent_positions=(HOUR,),
            ten_god=TenGod.SHANGGUAN,
            lu_ren_jie_position=None,
        ),
        exception_codes=(
            GejuExceptionCode.TRANSPARENT_STEM_RULE,
            GejuExceptionCode.BIJIE_TRANSPARENT_NOT_USED,
        ),
        rule_code=GEJU_TRANSPARENT_STEM_RULE_CODE,
    )


def test_ji_si_only_jiecai_wu_transparent_falls_back_to_zhengyin() -> None:
    """己日巳月僅透餘氣戊(劫財)，不據以取格，回本氣正印格並記兩項例外。"""
    pillars = _pillars(
        year=(WU, ZI),
        month=(YI, SI),
        day=(JI, CHOU),
        hour=(GUI, YOU),
    )
    result = build_month_order_geju(pillars, settings=DEFAULT_BAZI_SETTINGS)
    assert result is not None
    month_order, _ = result

    assert month_order.names == (GejuName.ZHENGYIN_GE,)
    assert month_order.exception_codes == (
        GejuExceptionCode.JI_SI_ZHENGYIN,
        GejuExceptionCode.BIJIE_TRANSPARENT_NOT_USED,
    )


def test_day_stem_itself_does_not_count_as_transparent() -> None:
    """日干不列入透干判定（僅查年、月、時天干）。"""
    # 戊日寅月：寅藏 甲(七殺,本氣)、丙(偏印,中氣)、戊(比肩,餘氣)。
    # 日干戊不算透干，年、月、時為庚、壬、辛皆非寅藏干 → 回本氣七殺格，
    # 不帶 BIJIE_TRANSPARENT_NOT_USED。
    pillars = _pillars(
        year=(GENG, ZI),
        month=(REN, YIN),
        day=(WU, ZI),
        hour=(XIN, YOU),
    )
    result = build_month_order_geju(pillars, settings=DEFAULT_BAZI_SETTINGS)
    assert result is not None
    month_order, _ = result

    assert month_order.names == (GejuName.QISHA_GE,)
    assert month_order.exception_codes == ()
    assert month_order.basis is not None
    assert month_order.basis.transparent_positions == ()


# --- 6. 部分命盤與輔助查表函式、倫理紅線檢查 ------------------------------------------


def test_undetermined_day_or_month_pillar_returns_none() -> None:
    """日柱或月柱不可判定時回傳 None（FR-038；data-model §2.5）。"""
    no_day = _pillars(year=(GENG, WU_B), month=(XIN, SI), day=None, hour=(XIN, SI))
    assert build_month_order_geju(no_day, settings=DEFAULT_BAZI_SETTINGS) is None

    no_month = _pillars(year=(GENG, WU_B), month=None, day=(GENG, CHEN), hour=(XIN, SI))
    assert build_month_order_geju(no_month, settings=DEFAULT_BAZI_SETTINGS) is None


def test_partial_chart_without_hour_pillar_azhe_us5_1() -> None:
    """US5 #1 阿哲（丙子 甲午 丙戌，時柱 None）：丙日午月仍判定月刃格。"""
    pillars = _pillars(
        year=(BING, ZI),
        month=(JIA, WU_B),
        day=(BING, XU),
        hour=None,
    )
    result = build_month_order_geju(pillars, settings=DEFAULT_BAZI_SETTINGS)
    assert result is not None
    month_order, zaqi_candidates = result
    assert month_order.names == (GejuName.YUEREN_GE,)
    assert zaqi_candidates == ()


@pytest.mark.parametrize(
    ("god", "expected"),
    [
        (TenGod.BIJIAN, None),
        (TenGod.JIECAI, None),
        (TenGod.SHISHEN, GejuName.SHISHEN_GE),
        (TenGod.SHANGGUAN, GejuName.SHANGGUAN_GE),
        (TenGod.PIANCAI, GejuName.PIANCAI_GE),
        (TenGod.ZHENGCAI, GejuName.ZHENGCAI_GE),
        (TenGod.QISHA, GejuName.QISHA_GE),
        (TenGod.ZHENGGUAN, GejuName.ZHENGGUAN_GE),
        (TenGod.PIANYIN, GejuName.PIANYIN_GE),
        (TenGod.ZHENGYIN, GejuName.ZHENGYIN_GE),
    ],
)
def test_ten_god_geju_name_mapping(god: TenGod, expected: GejuName | None) -> None:
    assert ten_god_geju_name(god) is expected


def test_table_helpers_and_range_validation() -> None:
    for branch in range(12):
        assert is_zaqi_branch(branch) is (branch in (CHOU, CHEN, WEI, XU))

    expected_earth_jiecai = {(WU, CHOU), (WU, WEI), (JI, CHEN), (JI, XU)}
    for stem in range(10):
        for branch in range(12):
            assert is_earth_dm_jiecai_zaqi(stem, branch) is (
                (stem, branch) in expected_earth_jiecai
            )

    for bad_stem in (-1, 10, True):
        with pytest.raises(ValueError):
            month_order_base_entry(bad_stem, ZI)
    for bad_branch in (-1, 12, False):
        with pytest.raises(ValueError):
            month_order_base_entry(JIA, bad_branch)


def test_month_order_geju_has_no_forbidden_judgment_fields() -> None:
    """原則 VI、FR-045：不得有格局成敗、清濁、日主強弱、用神、喜忌欄位。"""
    forbidden = {
        "success",
        "failure",
        "chengbai",
        "clarity",
        "qingzhuo",
        "strength",
        "day_master_strength",
        "yongshen",
        "xiji",
        "score",
        "auspicious",
    }
    actual_fields = {f.name for f in fields(MonthOrderGeju)} | {
        f.name for f in fields(MonthOrderBasis)
    }
    assert actual_fields.isdisjoint(forbidden)
