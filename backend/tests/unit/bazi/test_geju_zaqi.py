"""T088（FR-026；SC-013；US6 #4、#5；Edge Cases「雜氣月」）.

預期值全部從 `specs/002-bazi-chart/spec.md`（FR-025 #4、FR-026、US6 #4、#5）與素材
`專案素材/ba-zi-kai-fa-zi-liao-gui-ge-shu.md` v2.4.6（§4.1、§14.1、§14.2）逐案手工展開
為字面量，不由被測程式或查表公式推算。

天干甲=0…癸=9，地支子=0…亥=11（data-model §0）。
"""

from __future__ import annotations

from dataclasses import fields

import pytest

from hbof.bazi.domain.codes import (
    Confidence,
    GejuCategory,
    GejuExceptionCode,
    GejuName,
    PillarPosition,
    QiPosition,
    RelationType,
    TenGod,
)
from hbof.bazi.domain.geju import (
    GEJU_YUEJIE_RULE_CODE,
    GEJU_ZAQI_RULE_CODE,
    build_month_order_geju,
)
from hbof.bazi.domain.models import (
    BaziRuleSettings,
    MonthOrderBasis,
    MonthOrderGeju,
    Pillars,
    ZaqiCandidate,
    ZaqiGround,
)
from hbof.bazi.domain.pillars import build_pillars
from hbof.bazi.domain.settings import DEFAULT_BAZI_SETTINGS
from hbof.calendar import GanZhi, ganzhi_of

YEAR = PillarPosition.YEAR
MONTH = PillarPosition.MONTH
DAY = PillarPosition.DAY
HOUR = PillarPosition.HOUR

JIA, YI, BING, DING, WU, JI, GENG, XIN, REN, GUI = range(10)
ZI, CHOU, YIN, MAO, CHEN, SI, WU_B, WEI, SHEN, YOU, XU, HAI = range(12)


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


# --- 1. US6 #4：伍廷芳例（透干＋三合會支合併雙依據） --------------------------------


def test_us6_4_wu_tingfang_transparent_and_meeting_combined() -> None:
    """US6 #4：壬寅 丁未 己卯 乙亥（己日未月）→ 偏印（丁）與七殺（乙透＋亥卯未）。"""
    pillars = _pillars(
        year=(REN, YIN),
        month=(DING, WEI),
        day=(JI, MAO),
        hour=(YI, HAI),
    )
    result = build_month_order_geju(pillars, settings=DEFAULT_BAZI_SETTINGS)
    assert result is not None
    month_order, zaqi_candidates = result

    assert month_order == MonthOrderGeju(
        kind="zaqi",
        names=(GejuName.ZAQI_GE,),
        category=None,
        basis=MonthOrderBasis(
            month_branch=WEI,
            hidden_stem=None,
            qi_position=None,
            transparent_positions=(),
            ten_god=None,
            lu_ren_jie_position=None,
        ),
        exception_codes=(),
        rule_code=GEJU_ZAQI_RULE_CODE,
    )
    assert zaqi_candidates == (
        ZaqiCandidate(
            hidden_stem=DING,
            qi_position=QiPosition.ZHONGQI,
            ten_god=TenGod.PIANYIN,
            geju_name=GejuName.PIANYIN_GE,
            material_undefined_name=False,
            grounds=(
                ZaqiGround(
                    kind="transparent",
                    positions=(MONTH,),
                    meeting_type=None,
                    meeting_branches=(),
                ),
            ),
            is_provisional=False,
            confidence=Confidence.NORMAL,
        ),
        ZaqiCandidate(
            hidden_stem=YI,
            qi_position=QiPosition.YUQI,
            ten_god=TenGod.QISHA,
            geju_name=GejuName.QISHA_GE,
            material_undefined_name=False,
            grounds=(
                ZaqiGround(
                    kind="transparent",
                    positions=(HOUR,),
                    meeting_type=None,
                    meeting_branches=(),
                ),
                ZaqiGround(
                    kind="meeting",
                    positions=(MONTH, DAY, HOUR),
                    meeting_type=RelationType.BRANCH_THREE_HARMONY,
                    meeting_branches=(MAO, WEI, HAI),
                ),
            ),
            is_provisional=False,
            confidence=Confidence.NORMAL,
        ),
    )


# --- 2. 會支全覆蓋（四組三合局＋四組三會局，半合與拱合不算） --------------------------


@pytest.mark.parametrize(
    (
        "year_pair",
        "month_pair",
        "day_pair",
        "hour_pair",
        "expected_stem",
        "expected_qi",
        "expected_tg",
        "expected_geju",
        "expected_meeting_type",
        "expected_positions",
        "expected_branches",
    ),
    [
        # 丑月三合巳酉丑金 → 丑餘氣辛；甲日主見辛為正官
        (
            (DING, SI),
            (YI, CHOU),
            (JIA, ZI),
            (DING, YOU),
            XIN,
            QiPosition.YUQI,
            TenGod.ZHENGGUAN,
            GejuName.ZHENGGUAN_GE,
            RelationType.BRANCH_THREE_HARMONY,
            (YEAR, MONTH, HOUR),
            (CHOU, SI, YOU),
        ),
        # 丑月三會亥子丑水 → 丑中氣癸；甲日主見癸為正印
        (
            (YI, HAI),
            (DING, CHOU),
            (JIA, ZI),
            (BING, YIN),
            GUI,
            QiPosition.ZHONGQI,
            TenGod.ZHENGYIN,
            GejuName.ZHENGYIN_GE,
            RelationType.BRANCH_THREE_MEETING,
            (YEAR, MONTH, DAY),
            (ZI, CHOU, HAI),
        ),
        # 辰月三合申子辰水 → 辰餘氣癸；丙日主見癸為正官
        (
            (GENG, SHEN),
            (JIA, CHEN),
            (BING, ZI),
            (REN, CHEN),
            GUI,
            QiPosition.YUQI,
            TenGod.ZHENGGUAN,
            GejuName.ZHENGGUAN_GE,
            RelationType.BRANCH_THREE_HARMONY,
            (YEAR, MONTH, DAY, HOUR),
            (ZI, CHEN, SHEN),
        ),
        # 辰月三會寅卯辰木 → 辰中氣乙；丙日主見乙為正印
        (
            (GENG, YIN),
            (JIA, CHEN),
            (BING, WU_B),
            (DING, MAO),
            YI,
            QiPosition.ZHONGQI,
            TenGod.ZHENGYIN,
            GejuName.ZHENGYIN_GE,
            RelationType.BRANCH_THREE_MEETING,
            (YEAR, MONTH, HOUR),
            (YIN, MAO, CHEN),
        ),
        # 未月三會巳午未火 → 未中氣丁；壬日主見丁為正財
        (
            (XIN, SI),
            (GUI, WEI),
            (REN, WU_B),
            (GENG, SHEN),
            DING,
            QiPosition.ZHONGQI,
            TenGod.ZHENGCAI,
            GejuName.ZHENGCAI_GE,
            RelationType.BRANCH_THREE_MEETING,
            (YEAR, MONTH, DAY),
            (SI, WU_B, WEI),
        ),
        # 戌月三合寅午戌火 → 戌餘氣丁；壬日主見丁為正財
        (
            (GENG, YIN),
            (JIA, XU),
            (REN, WU_B),
            (GENG, SHEN),
            DING,
            QiPosition.YUQI,
            TenGod.ZHENGCAI,
            GejuName.ZHENGCAI_GE,
            RelationType.BRANCH_THREE_HARMONY,
            (YEAR, MONTH, DAY),
            (YIN, WU_B, XU),
        ),
        # 戌月三會申酉戌金 → 戌中氣辛；壬日主見辛為正印
        (
            (GENG, SHEN),
            (JIA, XU),
            (REN, ZI),
            (GUI, YOU),
            XIN,
            QiPosition.ZHONGQI,
            TenGod.ZHENGYIN,
            GejuName.ZHENGYIN_GE,
            RelationType.BRANCH_THREE_MEETING,
            (YEAR, MONTH, HOUR),
            (SHEN, YOU, XU),
        ),
    ],
)
def test_zaqi_meeting_three_harmony_and_three_meeting(
    year_pair: tuple[int, int],
    month_pair: tuple[int, int],
    day_pair: tuple[int, int],
    hour_pair: tuple[int, int],
    expected_stem: int,
    expected_qi: QiPosition,
    expected_tg: TenGod,
    expected_geju: GejuName,
    expected_meeting_type: RelationType,
    expected_positions: tuple[PillarPosition, ...],
    expected_branches: tuple[int, ...],
) -> None:
    pillars = _pillars(year_pair, month_pair, day_pair, hour_pair)
    result = build_month_order_geju(pillars, settings=DEFAULT_BAZI_SETTINGS)
    assert result is not None
    month_order, zaqi_candidates = result

    assert month_order.kind == "zaqi"
    assert month_order.names == (GejuName.ZAQI_GE,)
    assert zaqi_candidates == (
        ZaqiCandidate(
            hidden_stem=expected_stem,
            qi_position=expected_qi,
            ten_god=expected_tg,
            geju_name=expected_geju,
            material_undefined_name=False,
            grounds=(
                ZaqiGround(
                    kind="meeting",
                    positions=expected_positions,
                    meeting_type=expected_meeting_type,
                    meeting_branches=expected_branches,
                ),
            ),
            is_provisional=False,
            confidence=Confidence.NORMAL,
        ),
    )


def test_zaqi_half_harmony_and_arch_harmony_do_not_count_as_meeting() -> None:
    """FR-026：半合（卯未）與拱合（亥未拱卯）不算會支；無透干時只出暫定本氣候選。"""
    # 甲日未月，地支只有卯、未（墓半合，缺亥），無未藏干透出 → 僅暫定本氣己（正財）
    half_pillars = _pillars(
        year=(XIN, MAO),
        month=(GUI, WEI),
        day=(JIA, ZI),
        hour=(GENG, SHEN),
    )
    res_half = build_month_order_geju(half_pillars, settings=DEFAULT_BAZI_SETTINGS)
    assert res_half is not None
    _, cands_half = res_half
    assert len(cands_half) == 1
    assert cands_half[0].hidden_stem == JI
    assert cands_half[0].is_provisional is True
    assert cands_half[0].confidence is Confidence.LOW
    assert cands_half[0].grounds == ()

    # 甲日未月，地支只有亥、未（拱卯，缺卯），無未藏干透出 → 僅暫定本氣己（正財）
    arch_pillars = _pillars(
        year=(XIN, HAI),
        month=(GUI, WEI),
        day=(JIA, ZI),
        hour=(GENG, SHEN),
    )
    res_arch = build_month_order_geju(arch_pillars, settings=DEFAULT_BAZI_SETTINGS)
    assert res_arch is not None
    _, cands_arch = res_arch
    assert len(cands_arch) == 1
    assert cands_arch[0].hidden_stem == JI
    assert cands_arch[0].is_provisional is True
    assert cands_arch[0].confidence is Confidence.LOW
    assert cands_arch[0].grounds == ()


# --- 3. US6 #5：土日主雜氣月例外（透會優先；無透無會定月劫格；本氣比肩暫定） ----------


def test_us6_5_wu_chou_transparent_gui_gives_zaqi_zhengcai() -> None:
    """US6 #5：戊日丑月、時干癸透（寅丑午亥不成局）→ 雜氣格候選正財，不定月劫格。"""
    pillars = _pillars(
        year=(JIA, YIN),
        month=(YI, CHOU),
        day=(WU, WU_B),
        hour=(GUI, HAI),
    )
    result = build_month_order_geju(pillars, settings=DEFAULT_BAZI_SETTINGS)
    assert result is not None
    month_order, zaqi_candidates = result

    assert month_order == MonthOrderGeju(
        kind="zaqi",
        names=(GejuName.ZAQI_GE,),
        category=None,
        basis=MonthOrderBasis(
            month_branch=CHOU,
            hidden_stem=None,
            qi_position=None,
            transparent_positions=(),
            ten_god=None,
            lu_ren_jie_position=None,
        ),
        exception_codes=(GejuExceptionCode.EARTH_DM_ZAQI_PRIORITY,),
        rule_code=GEJU_ZAQI_RULE_CODE,
    )
    assert zaqi_candidates == (
        ZaqiCandidate(
            hidden_stem=GUI,
            qi_position=QiPosition.ZHONGQI,
            ten_god=TenGod.ZHENGCAI,
            geju_name=GejuName.ZHENGCAI_GE,
            material_undefined_name=False,
            grounds=(
                ZaqiGround(
                    kind="transparent",
                    positions=(HOUR,),
                    meeting_type=None,
                    meeting_branches=(),
                ),
            ),
            is_provisional=False,
            confidence=Confidence.NORMAL,
        ),
    )


def test_us6_5_wu_chou_meeting_gives_zaqi_priority() -> None:
    """戊日丑月、丑藏干皆不透但成巳酉丑三合金局（取辛傷官）→ 雜氣格優先，不定月劫格。"""
    pillars = _pillars(
        year=(DING, SI),
        month=(YI, CHOU),
        day=(WU, ZI),
        hour=(DING, YOU),
    )
    result = build_month_order_geju(pillars, settings=DEFAULT_BAZI_SETTINGS)
    assert result is not None
    month_order, zaqi_candidates = result

    assert month_order.kind == "zaqi"
    assert month_order.names == (GejuName.ZAQI_GE,)
    assert month_order.exception_codes == (GejuExceptionCode.EARTH_DM_ZAQI_PRIORITY,)
    assert len(zaqi_candidates) == 1
    assert zaqi_candidates[0].hidden_stem == XIN
    assert zaqi_candidates[0].ten_god is TenGod.SHANGGUAN
    assert zaqi_candidates[0].geju_name is GejuName.SHANGGUAN_GE
    assert zaqi_candidates[0].is_provisional is False


def test_us6_5_wu_chou_no_transparent_or_only_ji_transparent_gives_yuejie() -> None:
    """US6 #5：戊日丑月藏干皆不透，或僅比劫己透且不成局 → 月劫格，不列暫定候選。"""
    # 皆不透、不成局
    none_pillars = _pillars(
        year=(JIA, YIN),
        month=(YI, CHOU),
        day=(WU, ZI),
        hour=(BING, YIN),
    )
    res_none = build_month_order_geju(none_pillars, settings=DEFAULT_BAZI_SETTINGS)
    assert res_none is not None
    assert res_none[0] == MonthOrderGeju(
        kind="named",
        names=(GejuName.YUEJIE_GE,),
        category=GejuCategory.JIANLU_YUEJIE,
        basis=MonthOrderBasis(
            month_branch=CHOU,
            hidden_stem=JI,
            qi_position=QiPosition.BENQI,
            transparent_positions=(),
            ten_god=TenGod.JIECAI,
            lu_ren_jie_position="jie",
        ),
        exception_codes=(GejuExceptionCode.EARTH_DM_NO_TRANSPARENT_NO_MEETING_YUEJIE,),
        rule_code=GEJU_YUEJIE_RULE_CODE,
    )
    assert res_none[1] == ()

    # 僅本氣己（劫財）透出於月干，癸、辛不透且不成局 → 仍定月劫格，zaqi_candidates 為空
    only_ji_pillars = _pillars(
        year=(JIA, YIN),
        month=(JI, CHOU),
        day=(WU, ZI),
        hour=(BING, YIN),
    )
    res_ji = build_month_order_geju(only_ji_pillars, settings=DEFAULT_BAZI_SETTINGS)
    assert res_ji is not None
    assert res_ji[0] == MonthOrderGeju(
        kind="named",
        names=(GejuName.YUEJIE_GE,),
        category=GejuCategory.JIANLU_YUEJIE,
        basis=MonthOrderBasis(
            month_branch=CHOU,
            hidden_stem=JI,
            qi_position=QiPosition.BENQI,
            transparent_positions=(MONTH,),
            ten_god=TenGod.JIECAI,
            lu_ren_jie_position="jie",
        ),
        exception_codes=(GejuExceptionCode.EARTH_DM_NO_TRANSPARENT_NO_MEETING_YUEJIE,),
        rule_code=GEJU_YUEJIE_RULE_CODE,
    )
    assert res_ji[1] == ()


@pytest.mark.parametrize(
    (
        "day_stem",
        "month_branch",
        "benqi_stem",
        "non_bijie_stem",
        "non_bijie_geju",
    ),
    [
        # 戊日未月：未藏 己(劫財)、丁(正印)、乙(正官)
        (WU, WEI, JI, DING, GejuName.ZHENGYIN_GE),
        # 己日辰月：辰藏 戊(劫財)、乙(七殺)、癸(偏財)
        (JI, CHEN, WU, YI, GejuName.QISHA_GE),
        # 己日戌月：戌藏 戊(劫財)、辛(食神)、丁(偏印)
        (JI, XU, WU, XIN, GejuName.SHISHEN_GE),
    ],
)
def test_other_three_earth_dm_jiecai_zaqi_exceptions(
    day_stem: int,
    month_branch: int,
    benqi_stem: int,
    non_bijie_stem: int,
    non_bijie_geju: GejuName,
) -> None:
    """其餘三組土日主本氣劫財雜氣月（戊未、己辰、己戌）：無透無會定月劫，有透定雜氣。"""
    day_branch = ZI if day_stem % 2 == 0 else CHOU
    # 僅本氣劫財透（無非比劫透干、無會支）→ 月劫格
    bijie_year_branch = ZI if benqi_stem % 2 == 0 else CHOU
    # 確保不透其他藏干：取已知不在該支藏干內的天干
    safe_month_stem = {WEI: GUI, CHEN: JIA, XU: JIA}[month_branch]
    only_bijie = _pillars(
        year=(benqi_stem, bijie_year_branch),
        month=(safe_month_stem, month_branch),
        day=(day_stem, day_branch),
        hour=(safe_month_stem, month_branch),
    )
    res_yuejie = build_month_order_geju(only_bijie, settings=DEFAULT_BAZI_SETTINGS)
    assert res_yuejie is not None
    assert res_yuejie[0].kind == "named"
    assert res_yuejie[0].names == (GejuName.YUEJIE_GE,)
    assert res_yuejie[0].exception_codes == (
        GejuExceptionCode.EARTH_DM_NO_TRANSPARENT_NO_MEETING_YUEJIE,
    )
    assert res_yuejie[1] == ()

    # 有非比劫藏干透於年干 → 雜氣格＋EARTH_DM_ZAQI_PRIORITY
    nb_branch = ZI if non_bijie_stem % 2 == 0 else CHOU
    with_nb = _pillars(
        year=(non_bijie_stem, nb_branch),
        month=(safe_month_stem, month_branch),
        day=(day_stem, day_branch),
        hour=(safe_month_stem, month_branch),
    )
    res_zaqi = build_month_order_geju(with_nb, settings=DEFAULT_BAZI_SETTINGS)
    assert res_zaqi is not None
    assert res_zaqi[0].kind == "zaqi"
    assert res_zaqi[0].names == (GejuName.ZAQI_GE,)
    assert res_zaqi[0].exception_codes == (GejuExceptionCode.EARTH_DM_ZAQI_PRIORITY,)
    assert len(res_zaqi[1]) == 1
    assert res_zaqi[1][0].geju_name is non_bijie_geju


# --- 4. 暫定候選、低信心與 material_undefined_name -----------------------------------


@pytest.mark.parametrize(
    ("day_stem", "month_branch", "benqi_stem"),
    [
        (WU, CHEN, WU),
        (WU, XU, WU),
        (JI, CHOU, JI),
        (JI, WEI, JI),
    ],
)
def test_us6_5_earth_dm_bijian_zaqi_provisional_material_undefined_name(
    day_stem: int, month_branch: int, benqi_stem: int
) -> None:
    """US6 #5：戊辰、戊戌、己丑、己未無透無會 → 暫定比肩、未定義格名、低信心。"""
    day_branch = ZI if day_stem % 2 == 0 else CHOU
    safe_stem = {CHEN: JIA, XU: JIA, CHOU: YI, WEI: XIN}[month_branch]
    pillars = _pillars(
        year=(safe_stem, month_branch),
        month=(safe_stem, month_branch),
        day=(day_stem, day_branch),
        hour=(safe_stem, month_branch),
    )
    result = build_month_order_geju(pillars, settings=DEFAULT_BAZI_SETTINGS)
    assert result is not None
    month_order, zaqi_candidates = result

    assert month_order.kind == "zaqi"
    assert month_order.names == (GejuName.ZAQI_GE,)
    assert month_order.exception_codes == ()
    assert zaqi_candidates == (
        ZaqiCandidate(
            hidden_stem=benqi_stem,
            qi_position=QiPosition.BENQI,
            ten_god=TenGod.BIJIAN,
            geju_name=None,
            material_undefined_name=True,
            grounds=(),
            is_provisional=True,
            confidence=Confidence.LOW,
        ),
    )


def test_non_earth_dm_zaqi_no_grounds_gives_provisional_benqi_with_geju_name() -> None:
    """非土日主雜氣月無透無會 → 月支本氣暫定候選、低信心、具格名且非未定義格名。"""
    # 甲日辰月：辰本氣戊對甲為偏財；藏干 戊乙癸 皆不透且不成局
    pillars = _pillars(
        year=(BING, WU_B),
        month=(GENG, CHEN),
        day=(JIA, ZI),
        hour=(BING, YIN),
    )
    result = build_month_order_geju(pillars, settings=DEFAULT_BAZI_SETTINGS)
    assert result is not None
    month_order, zaqi_candidates = result

    assert month_order.kind == "zaqi"
    assert month_order.names == (GejuName.ZAQI_GE,)
    assert zaqi_candidates == (
        ZaqiCandidate(
            hidden_stem=WU,
            qi_position=QiPosition.BENQI,
            ten_god=TenGod.PIANCAI,
            geju_name=GejuName.PIANCAI_GE,
            material_undefined_name=False,
            grounds=(),
            is_provisional=True,
            confidence=Confidence.LOW,
        ),
    )


def test_zaqi_only_bijie_transparent_adds_provisional_benqi_candidate() -> None:
    """FR-026：甲日辰月僅透乙（劫財）無會 → 乙標未定義格名，另列本氣戊暫定低信心。"""
    pillars = _pillars(
        year=(YI, CHOU),
        month=(GENG, CHEN),
        day=(JIA, ZI),
        hour=(BING, YIN),
    )
    result = build_month_order_geju(pillars, settings=DEFAULT_BAZI_SETTINGS)
    assert result is not None
    month_order, zaqi_candidates = result

    assert month_order.kind == "zaqi"
    assert zaqi_candidates == (
        ZaqiCandidate(
            hidden_stem=YI,
            qi_position=QiPosition.ZHONGQI,
            ten_god=TenGod.JIECAI,
            geju_name=None,
            material_undefined_name=True,
            grounds=(
                ZaqiGround(
                    kind="transparent",
                    positions=(YEAR,),
                    meeting_type=None,
                    meeting_branches=(),
                ),
            ),
            is_provisional=False,
            confidence=Confidence.NORMAL,
        ),
        ZaqiCandidate(
            hidden_stem=WU,
            qi_position=QiPosition.BENQI,
            ten_god=TenGod.PIANCAI,
            geju_name=GejuName.PIANCAI_GE,
            material_undefined_name=False,
            grounds=(),
            is_provisional=True,
            confidence=Confidence.LOW,
        ),
    )


def test_zaqi_bijian_benqi_transparent_alone_not_duplicated() -> None:
    """戊日辰月僅本氣戊（比肩）透年干無會 → 單筆暫定候選，保留透干依據不重複。"""
    pillars = _pillars(
        year=(WU, ZI),
        month=(JIA, CHEN),
        day=(WU, ZI),
        hour=(BING, CHEN),
    )
    result = build_month_order_geju(pillars, settings=DEFAULT_BAZI_SETTINGS)
    assert result is not None
    _, zaqi_candidates = result

    assert zaqi_candidates == (
        ZaqiCandidate(
            hidden_stem=WU,
            qi_position=QiPosition.BENQI,
            ten_god=TenGod.BIJIAN,
            geju_name=None,
            material_undefined_name=True,
            grounds=(
                ZaqiGround(
                    kind="transparent",
                    positions=(YEAR,),
                    meeting_type=None,
                    meeting_branches=(),
                ),
            ),
            is_provisional=True,
            confidence=Confidence.LOW,
        ),
    )


def test_zaqi_bijian_and_non_bijie_both_transparent_no_provisional() -> None:
    """戊日辰月同透戊（比肩）與乙（正官）→ 兩筆皆正常信心，不另加暫定候選。"""
    pillars = _pillars(
        year=(WU, ZI),
        month=(JIA, CHEN),
        day=(WU, ZI),
        hour=(YI, MAO),
    )
    result = build_month_order_geju(pillars, settings=DEFAULT_BAZI_SETTINGS)
    assert result is not None
    _, zaqi_candidates = result

    assert zaqi_candidates == (
        ZaqiCandidate(
            hidden_stem=WU,
            qi_position=QiPosition.BENQI,
            ten_god=TenGod.BIJIAN,
            geju_name=None,
            material_undefined_name=True,
            grounds=(
                ZaqiGround(
                    kind="transparent",
                    positions=(YEAR,),
                    meeting_type=None,
                    meeting_branches=(),
                ),
            ),
            is_provisional=False,
            confidence=Confidence.NORMAL,
        ),
        ZaqiCandidate(
            hidden_stem=YI,
            qi_position=QiPosition.ZHONGQI,
            ten_god=TenGod.ZHENGGUAN,
            geju_name=GejuName.ZHENGGUAN_GE,
            material_undefined_name=False,
            grounds=(
                ZaqiGround(
                    kind="transparent",
                    positions=(HOUR,),
                    meeting_type=None,
                    meeting_branches=(),
                ),
            ),
            is_provisional=False,
            confidence=Confidence.NORMAL,
        ),
    )


def test_zaqi_partial_chart_without_hour_three_pillars_meeting() -> None:
    """時柱為 None，年月日（辛亥 癸未 辛卯）成亥卯未三合仍列會支，不捏造時干。"""
    pillars = _pillars(
        year=(XIN, HAI),
        month=(GUI, WEI),
        day=(XIN, MAO),
        hour=None,
    )
    result = build_month_order_geju(pillars, settings=DEFAULT_BAZI_SETTINGS)
    assert result is not None
    month_order, zaqi_candidates = result

    assert month_order.kind == "zaqi"
    assert zaqi_candidates == (
        ZaqiCandidate(
            hidden_stem=YI,
            qi_position=QiPosition.YUQI,
            ten_god=TenGod.PIANCAI,
            geju_name=GejuName.PIANCAI_GE,
            material_undefined_name=False,
            grounds=(
                ZaqiGround(
                    kind="meeting",
                    positions=(YEAR, MONTH, DAY),
                    meeting_type=RelationType.BRANCH_THREE_HARMONY,
                    meeting_branches=(MAO, WEI, HAI),
                ),
            ),
            is_provisional=False,
            confidence=Confidence.NORMAL,
        ),
    )


def test_zaqi_candidate_has_no_score_or_forbidden_fields() -> None:
    """FR-026、FR-045：雜氣格候選不得有候選分、人元司令加分或成敗強弱欄位。"""
    forbidden = {
        "score",
        "candidate_score",
        "commander_bonus",
        "youqing",
        "success",
        "clarity",
        "strength",
        "is_primary",
    }
    actual = {f.name for f in fields(ZaqiCandidate)} | {
        f.name for f in fields(ZaqiGround)
    }
    assert actual.isdisjoint(forbidden)
