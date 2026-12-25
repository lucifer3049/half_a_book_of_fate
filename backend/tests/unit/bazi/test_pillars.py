"""T051、T284（FR-006～FR-012、FR-044、FR-085；US1 #1、#6；SC-001、SC-002）。

以素材 `專案素材/ba-zi-kai-fa-zi-liao-gui-ge-shu.md` v2.5.0 §18.1 示範命盤四柱
（庚午 辛巳 庚辰 辛巳）直接呼叫 `domain/pillars.py` 的建構函式，逐欄斷言。

預期值全部是字面量，不由被測程式或查表推算：
- 天干十神、藏干十神、長生、納音：§18.1 表與 spec US1 #1。
- 旬與空亡：§18.1（日柱庚辰屬甲戌旬，空亡申酉）、US1 #1（年柱庚午屬甲子旬，
  空亡戌亥）、§11.3 旬空表。
- 柱空亡：US1 #1（戌亥、申酉、申酉、申酉）；60 甲子依 §11.3 旬空表。
- 天干陰陽五行：§3 表；地支五行：§4.2 表；地支陰陽：data-model §0。
- 藏干順序、氣位與 w：§4.1（軟體版；本氣 1.0、中氣 0.5、餘氣 0.3）。
代碼依 data-model §0、§1（天干甲=0、地支子=0、五行木火土金水=0–4、甲子=0）。
"""

from __future__ import annotations

import dataclasses
from dataclasses import dataclass
from decimal import Decimal
from typing import Final

import pytest

from hbof.bazi.domain.codes import (
    EarthGrowth,
    GrowthStage,
    NayinCode,
    PillarPosition,
    QiPosition,
    StemTenGod,
    TenGod,
    YinYang,
)
from hbof.bazi.domain.models import (
    BaziEvidence,
    DayMaster,
    HiddenStem,
    InVoid,
    Nayin,
    PillarDetail,
    Pillars,
    PillarVoid,
    VoidResult,
    XunVoid,
)
from hbof.bazi.domain.pillars import (
    build_day_master,
    build_hidden_stems,
    build_pillars,
    build_void,
)
from hbof.bazi.domain.settings import DEFAULT_BAZI_SETTINGS
from hbof.calendar import GanZhi

YEAR, MONTH, DAY, HOUR = (
    PillarPosition.YEAR,
    PillarPosition.MONTH,
    PillarPosition.DAY,
    PillarPosition.HOUR,
)

# §18.1 四柱：庚午（6）、辛巳（17）、庚辰（16）、辛巳（17）。
GENG_WU: Final = GanZhi(stem=6, branch=6, index=6)
XIN_SI: Final = GanZhi(stem=7, branch=5, index=17)
GENG_CHEN: Final = GanZhi(stem=6, branch=4, index=16)

GENG: Final = 6  # 日主庚
DAY_MASTER_EVIDENCE: Final = BaziEvidence(
    rule_code="DAY_MASTER_FROM_DAY_STEM",
    positions=(DAY,),
    stems=(GENG,),
    branches=(),
    values={"day_master": GENG},
)


def _hidden(
    stem: int,
    element: int,
    qi: QiPosition,
    weight: str,
    ten_god: TenGod | None,
    rule_code: str,
) -> HiddenStem:
    return HiddenStem(
        stem=stem,
        element=element,
        qi_position=qi,
        weight=Decimal(weight),
        ten_god=ten_god,
        rule_code=rule_code,
    )


# 午〔丁（正官）、己（正印）〕：丁陰火、己陰土。
WU_HIDDEN: Final = (
    _hidden(
        3, 1, QiPosition.BENQI, "1.0", TenGod.ZHENGGUAN, "HIDDEN_STEMS_SOFTWARE_WU"
    ),
    _hidden(
        5, 2, QiPosition.ZHONGQI, "0.5", TenGod.ZHENGYIN, "HIDDEN_STEMS_SOFTWARE_WU"
    ),
)
# 巳〔丙（七殺）、庚（比肩）、戊（偏印）〕：丙陽火、庚陽金、戊陽土。
SI_HIDDEN: Final = (
    _hidden(2, 1, QiPosition.BENQI, "1.0", TenGod.QISHA, "HIDDEN_STEMS_SOFTWARE_SI"),
    _hidden(6, 3, QiPosition.ZHONGQI, "0.5", TenGod.BIJIAN, "HIDDEN_STEMS_SOFTWARE_SI"),
    _hidden(4, 2, QiPosition.YUQI, "0.3", TenGod.PIANYIN, "HIDDEN_STEMS_SOFTWARE_SI"),
)
# 辰〔戊（偏印）、乙（正財）、癸（傷官）〕：戊陽土、乙陰木、癸陰水。
CHEN_HIDDEN: Final = (
    _hidden(
        4, 2, QiPosition.BENQI, "1.0", TenGod.PIANYIN, "HIDDEN_STEMS_SOFTWARE_CHEN"
    ),
    _hidden(
        1, 0, QiPosition.ZHONGQI, "0.5", TenGod.ZHENGCAI, "HIDDEN_STEMS_SOFTWARE_CHEN"
    ),
    _hidden(
        9, 4, QiPosition.YUQI, "0.3", TenGod.SHANGGUAN, "HIDDEN_STEMS_SOFTWARE_CHEN"
    ),
)


def _growth_evidence(position: PillarPosition, branch: int) -> BaziEvidence:
    """FR-044：長生附日主、對照地支與長生表版本 `earth_growth`（data-model §2.7）。"""
    return BaziEvidence(
        rule_code="GROWTH_STAGE_FIRE_EARTH",
        positions=(position,),
        stems=(GENG,),
        branches=(branch,),
        values={"day_master": GENG, "earth_growth": "fire_earth"},
    )


NO_VOID: Final = InVoid(day_xun=False, year_xun=False)
# 年柱庚午屬甲子旬（0）空戌亥；辛巳（17）、庚辰（16）屬甲戌旬（10）空申酉。
VOID_XU_HAI: Final = PillarVoid(xun_head_index=0, void_branches=(10, 11))
VOID_SHEN_YOU: Final = PillarVoid(xun_head_index=10, void_branches=(8, 9))

EXPECTED_YEAR: Final = PillarDetail(
    position=YEAR,
    ganzhi=GENG_WU,
    stem_element=3,  # 庚陽金
    branch_element=1,  # 午火
    stem_yin_yang=YinYang.YANG,
    branch_yin_yang=YinYang.YANG,
    stem_ten_god=StemTenGod.BIJIAN,
    hidden_stems=WU_HIDDEN,
    growth_stage=GrowthStage.MUYU,
    growth_stage_evidence=_growth_evidence(YEAR, 6),
    own_growth_stage=GrowthStage.MUYU,
    nayin=Nayin(code=NayinCode.LU_PANG_TU, element=2),
    in_void=NO_VOID,
    pillar_void=VOID_XU_HAI,
)
EXPECTED_MONTH: Final = PillarDetail(
    position=MONTH,
    ganzhi=XIN_SI,
    stem_element=3,  # 辛陰金
    branch_element=1,  # 巳火
    stem_yin_yang=YinYang.YIN,
    branch_yin_yang=YinYang.YIN,
    stem_ten_god=StemTenGod.JIECAI,
    hidden_stems=SI_HIDDEN,
    growth_stage=GrowthStage.CHANGSHENG,
    growth_stage_evidence=_growth_evidence(MONTH, 5),
    own_growth_stage=GrowthStage.SI,
    nayin=Nayin(code=NayinCode.BAI_LA_JIN, element=3),
    in_void=NO_VOID,
    pillar_void=VOID_SHEN_YOU,
)
EXPECTED_DAY: Final = PillarDetail(
    position=DAY,
    ganzhi=GENG_CHEN,
    stem_element=3,  # 庚陽金
    branch_element=2,  # 辰土
    stem_yin_yang=YinYang.YANG,
    branch_yin_yang=YinYang.YANG,
    stem_ten_god=StemTenGod.DAY_MASTER,
    hidden_stems=CHEN_HIDDEN,
    growth_stage=GrowthStage.YANG,
    growth_stage_evidence=_growth_evidence(DAY, 4),
    own_growth_stage=GrowthStage.YANG,
    nayin=Nayin(code=NayinCode.BAI_LA_JIN, element=3),
    in_void=NO_VOID,
    pillar_void=VOID_SHEN_YOU,
)
EXPECTED_HOUR: Final = PillarDetail(
    position=HOUR,
    ganzhi=XIN_SI,
    stem_element=3,
    branch_element=1,
    stem_yin_yang=YinYang.YIN,
    branch_yin_yang=YinYang.YIN,
    stem_ten_god=StemTenGod.JIECAI,
    hidden_stems=SI_HIDDEN,
    growth_stage=GrowthStage.CHANGSHENG,
    growth_stage_evidence=_growth_evidence(HOUR, 5),
    own_growth_stage=GrowthStage.SI,
    nayin=Nayin(code=NayinCode.BAI_LA_JIN, element=3),
    in_void=NO_VOID,
    pillar_void=VOID_SHEN_YOU,
)


def _demo_pillars() -> Pillars:
    return build_pillars(
        year=GENG_WU,
        month=XIN_SI,
        day=GENG_CHEN,
        hour=XIN_SI,
        settings=DEFAULT_BAZI_SETTINGS,
    )


# --- 日主（FR-006） ------------------------------------------------------------------


def test_day_master_is_yang_metal_geng() -> None:
    assert build_day_master(GENG_CHEN) == DayMaster(
        stem=GENG,
        element=3,
        yin_yang=YinYang.YANG,
        evidence=DAY_MASTER_EVIDENCE,
    )


# --- 每柱逐欄（FR-007～FR-012） ------------------------------------------------------


@dataclass(frozen=True, slots=True)
class _Row:
    position: PillarPosition
    expected: PillarDetail


ROWS: Final = (
    _Row(YEAR, EXPECTED_YEAR),
    _Row(MONTH, EXPECTED_MONTH),
    _Row(DAY, EXPECTED_DAY),
    _Row(HOUR, EXPECTED_HOUR),
)


def _pillar(pillars: Pillars, position: PillarPosition) -> PillarDetail | None:
    return {
        YEAR: pillars.year,
        MONTH: pillars.month,
        DAY: pillars.day,
        HOUR: pillars.hour,
    }[position]


@pytest.mark.parametrize("row", ROWS, ids=[row.position.value for row in ROWS])
def test_demo_pillar_fields(row: _Row) -> None:
    actual = _pillar(_demo_pillars(), row.position)
    assert actual is not None
    expected = row.expected
    assert actual.position == expected.position
    assert actual.ganzhi == expected.ganzhi
    assert actual.stem_element == expected.stem_element
    assert actual.branch_element == expected.branch_element
    assert actual.stem_yin_yang == expected.stem_yin_yang
    assert actual.branch_yin_yang == expected.branch_yin_yang
    assert actual.stem_ten_god == expected.stem_ten_god
    assert actual.hidden_stems == expected.hidden_stems
    assert actual.growth_stage == expected.growth_stage
    assert actual.growth_stage_evidence == expected.growth_stage_evidence
    assert actual.nayin == expected.nayin
    assert actual.in_void == expected.in_void
    assert actual.pillar_void == expected.pillar_void
    assert actual == expected


def test_hidden_stem_weights_are_exact_tenths() -> None:
    """w 以十分之一精確十進位呈現（data-model §0.1、§2.8；不得是 float）。"""
    weights = [
        hs.weight for hs in build_hidden_stems(5, GENG, settings=DEFAULT_BAZI_SETTINGS)
    ]
    assert weights == [Decimal("1.0"), Decimal("0.5"), Decimal("0.3")]
    assert all(type(w) is Decimal for w in weights)
    assert [str(w) for w in weights] == ["1.0", "0.5", "0.3"]


def test_build_hidden_stems_matches_si_row() -> None:
    assert build_hidden_stems(5, GENG, settings=DEFAULT_BAZI_SETTINGS) == SI_HIDDEN


# --- 空亡（FR-012） ------------------------------------------------------------------


def test_demo_void_day_and_year_xun() -> None:
    """主空亡：日柱庚辰屬甲戌旬（序號 10）空申酉；輔空亡：年柱庚午屬甲子旬空戌亥。"""
    assert build_void(
        year=GENG_WU, month=XIN_SI, day=GENG_CHEN, hour=XIN_SI
    ) == VoidResult(
        day_xun=XunVoid(xun_head_index=10, void_branches=(8, 9), hit_positions=()),
        year_xun=XunVoid(xun_head_index=0, void_branches=(10, 11), hit_positions=()),
    )


# §19 案例 2 四柱（甲辰 丙寅 甲辰 甲子）：年、日柱同屬甲辰旬（序號 40），空寅卯
# （§11.3），月支寅落空。
JIA_CHEN: Final = GanZhi(stem=0, branch=4, index=40)
BING_YIN: Final = GanZhi(stem=2, branch=2, index=2)
JIA_ZI: Final = GanZhi(stem=0, branch=0, index=0)


def test_void_hit_positions_and_in_void_flags() -> None:
    void = build_void(year=JIA_CHEN, month=BING_YIN, day=JIA_CHEN, hour=JIA_ZI)
    assert void == VoidResult(
        day_xun=XunVoid(
            xun_head_index=40, void_branches=(2, 3), hit_positions=(MONTH,)
        ),
        year_xun=XunVoid(
            xun_head_index=40, void_branches=(2, 3), hit_positions=(MONTH,)
        ),
    )
    pillars = build_pillars(
        year=JIA_CHEN,
        month=BING_YIN,
        day=JIA_CHEN,
        hour=JIA_ZI,
        settings=DEFAULT_BAZI_SETTINGS,
    )
    assert pillars.month is not None
    assert pillars.month.in_void == InVoid(day_xun=True, year_xun=True)
    for detail in (pillars.year, pillars.day, pillars.hour):
        assert detail is not None
        assert detail.in_void == InVoid(day_xun=False, year_xun=False)


# --- 柱空亡（FR-085；T284） ------------------------------------------------------

# §11.3：甲子旬空戌亥、甲戌旬空申酉、甲申旬空午未、甲午旬空辰巳、甲辰旬空寅卯、
# 甲寅旬空子丑。
XUN_VOIDS: Final = (
    (0, (10, 11)),
    (10, (8, 9)),
    (20, (6, 7)),
    (30, (4, 5)),
    (40, (2, 3)),
    (50, (0, 1)),
)


@pytest.mark.parametrize("index", range(60))
def test_pillar_void_of_every_ganzhi_in_every_position(index: int) -> None:
    """只看該柱自己的旬：四個位置、兩種土長生取法、其他柱缺漏時都一樣。"""
    head, branches = XUN_VOIDS[index // 10]
    expected = PillarVoid(xun_head_index=head, void_branches=branches)
    ganzhi = GanZhi.from_index(index)
    others = {"year": GENG_WU, "month": XIN_SI, "day": GENG_CHEN, "hour": XIN_SI}
    for earth_growth in EarthGrowth:
        settings = dataclasses.replace(DEFAULT_BAZI_SETTINGS, earth_growth=earth_growth)
        for position in PillarPosition:
            only: dict[str, GanZhi | None] = dict.fromkeys(others)
            for base in (others, only):
                pillars = build_pillars(
                    **{**base, position.value: ganzhi}, settings=settings
                )
                detail = _pillar(pillars, position)
                assert detail is not None
                assert detail.pillar_void == expected


# --- 不可判定柱（data-model §0.2、§2.7、§2.11） --------------------------------------


def test_missing_hour_pillar_is_none_and_not_a_hit_candidate() -> None:
    pillars = build_pillars(
        year=GENG_WU,
        month=XIN_SI,
        day=GENG_CHEN,
        hour=None,
        settings=DEFAULT_BAZI_SETTINGS,
    )
    assert pillars == Pillars(
        year=EXPECTED_YEAR, month=EXPECTED_MONTH, day=EXPECTED_DAY, hour=None
    )
    void = build_void(year=JIA_CHEN, month=BING_YIN, day=JIA_CHEN, hour=None)
    assert void.day_xun == XunVoid(
        xun_head_index=40, void_branches=(2, 3), hit_positions=(MONTH,)
    )


def test_missing_day_pillar_nulls_day_master_dependent_fields() -> None:
    """日柱不可判定：十神、藏干十神、長生與主空亡為 null；不依賴日主者照常回傳。"""
    pillars = build_pillars(
        year=GENG_WU,
        month=XIN_SI,
        day=None,
        hour=XIN_SI,
        settings=DEFAULT_BAZI_SETTINGS,
    )
    assert pillars.day is None
    assert pillars.year == PillarDetail(
        position=YEAR,
        ganzhi=GENG_WU,
        stem_element=3,
        branch_element=1,
        stem_yin_yang=YinYang.YANG,
        branch_yin_yang=YinYang.YANG,
        stem_ten_god=None,
        hidden_stems=(
            _hidden(3, 1, QiPosition.BENQI, "1.0", None, "HIDDEN_STEMS_SOFTWARE_WU"),
            _hidden(5, 2, QiPosition.ZHONGQI, "0.5", None, "HIDDEN_STEMS_SOFTWARE_WU"),
        ),
        growth_stage=None,
        growth_stage_evidence=None,
        own_growth_stage=GrowthStage.MUYU,
        nayin=Nayin(code=NayinCode.LU_PANG_TU, element=2),
        in_void=InVoid(day_xun=None, year_xun=False),
        pillar_void=VOID_XU_HAI,
    )
    assert build_void(year=GENG_WU, month=XIN_SI, day=None, hour=XIN_SI) == VoidResult(
        day_xun=None,
        year_xun=XunVoid(xun_head_index=0, void_branches=(10, 11), hit_positions=()),
    )


def test_missing_year_pillar_nulls_year_xun() -> None:
    pillars = build_pillars(
        year=None,
        month=XIN_SI,
        day=GENG_CHEN,
        hour=XIN_SI,
        settings=DEFAULT_BAZI_SETTINGS,
    )
    assert pillars.year is None
    assert pillars.day is not None
    assert pillars.day.in_void == InVoid(day_xun=False, year_xun=None)
    assert build_void(
        year=None, month=XIN_SI, day=GENG_CHEN, hour=XIN_SI
    ) == VoidResult(
        day_xun=XunVoid(xun_head_index=10, void_branches=(8, 9), hit_positions=()),
        year_xun=None,
    )
