"""T050 (FR-008–012). 專案素材/ba-zi-kai-fa-zi-liao-gui-ge-shu.md v2.4.6.

逐格列出素材對應的代碼（data-model §0、§1.1–1.4）。天干從甲、地支從子、
甲子序號從甲子起，皆由 0 開始。參數化只選取格子，不計算預期值。
"""

import pytest

from hbof.bazi.domain.codes import (
    EarthGrowth,
    GrowthStage,
    HiddenStemOrder,
    NayinCode,
    QiPosition,
    TenGod,
)
from hbof.bazi.domain.tables.growth import growth_stage
from hbof.bazi.domain.tables.hidden_stems import hidden_stems
from hbof.bazi.domain.tables.nayin import nayin
from hbof.bazi.domain.tables.ten_gods import ten_god
from hbof.bazi.domain.tables.xunkong import xun_void
from hbof.calendar import GanZhi

# §7.1 依 §2.1–2.2 的陰陽、五行手工展開。列為日干，欄為對照干，均甲至癸。
_TEN_GODS = (
    "bijian jiecai shishen shangguan piancai zhengcai qisha zhengguan pianyin zhengyin",
    "jiecai bijian shangguan shishen zhengcai piancai zhengguan qisha zhengyin pianyin",
    "pianyin zhengyin bijian jiecai shishen shangguan piancai zhengcai qisha zhengguan",
    "zhengyin pianyin jiecai bijian shangguan shishen zhengcai piancai zhengguan qisha",
    "qisha zhengguan pianyin zhengyin bijian jiecai shishen shangguan piancai zhengcai",
    "zhengguan qisha zhengyin pianyin jiecai bijian shangguan shishen zhengcai piancai",
    "piancai zhengcai qisha zhengguan pianyin zhengyin bijian jiecai shishen shangguan",
    "zhengcai piancai zhengguan qisha zhengyin pianyin jiecai bijian shangguan shishen",
    "shishen shangguan piancai zhengcai qisha zhengguan pianyin zhengyin bijian jiecai",
    "shangguan shishen zhengcai piancai zhengguan qisha zhengyin pianyin jiecai bijian",
)


@pytest.mark.parametrize("day_stem", range(10))
@pytest.mark.parametrize("other_stem", range(10))
def test_ten_god(day_stem: int, other_stem: int) -> None:
    actual = ten_god(day_stem, other_stem)
    assert isinstance(actual, TenGod)
    assert actual.value == _TEN_GODS[day_stem].split()[other_stem]


# §4.1 軟體版，依序比對藏干、氣位、十分之一單位的 w。
_HIDDEN_STEMS = (
    ((9, "zhuanqi", 12),),
    ((5, "benqi", 10), (9, "zhongqi", 5), (7, "yuqi", 3)),
    ((0, "benqi", 10), (2, "zhongqi", 5), (4, "yuqi", 3)),
    ((1, "zhuanqi", 12),),
    ((4, "benqi", 10), (1, "zhongqi", 5), (9, "yuqi", 3)),
    ((2, "benqi", 10), (6, "zhongqi", 5), (4, "yuqi", 3)),
    ((3, "benqi", 10), (5, "zhongqi", 5)),
    ((5, "benqi", 10), (3, "zhongqi", 5), (1, "yuqi", 3)),
    ((6, "benqi", 10), (8, "zhongqi", 5), (4, "yuqi", 3)),
    ((7, "zhuanqi", 12),),
    ((4, "benqi", 10), (7, "zhongqi", 5), (3, "yuqi", 3)),
    ((8, "benqi", 10), (0, "zhongqi", 5)),
)


@pytest.mark.parametrize("branch", range(12))
def test_hidden_stems(branch: int) -> None:
    entries = hidden_stems(branch, HiddenStemOrder.SOFTWARE)
    assert isinstance(entries, tuple)
    assert len(entries) == len(_HIDDEN_STEMS[branch])
    for entry, expected in zip(entries, _HIDDEN_STEMS[branch], strict=True):
        assert isinstance(entry.qi_position, QiPosition)
        assert isinstance(entry.weight_tenths, int)
        assert (entry.stem, entry.qi_position.value, entry.weight_tenths) == expected


# §9 火土同宮。列甲至癸，欄子至亥。
_GROWTH = (
    "muyu guandai linguan diwang shuai bing si mu jue tai yang changsheng",
    "bing shuai diwang linguan guandai muyu changsheng yang tai jue mu si",
    "tai yang changsheng muyu guandai linguan diwang shuai bing si mu jue",
    "jue mu si bing shuai diwang linguan guandai muyu changsheng yang tai",
    "tai yang changsheng muyu guandai linguan diwang shuai bing si mu jue",
    "jue mu si bing shuai diwang linguan guandai muyu changsheng yang tai",
    "si mu jue tai yang changsheng muyu guandai linguan diwang shuai bing",
    "changsheng yang tai jue mu si bing shuai diwang linguan guandai muyu",
    "diwang shuai bing si mu jue tai yang changsheng muyu guandai linguan",
    "linguan guandai muyu changsheng yang tai jue mu si bing shuai diwang",
)


@pytest.mark.parametrize("stem", range(10))
@pytest.mark.parametrize("branch", range(12))
def test_growth_stage(stem: int, branch: int) -> None:
    actual = growth_stage(stem, branch, EarthGrowth.FIRE_EARTH)
    assert isinstance(actual, GrowthStage)
    assert actual.value == _GROWTH[stem].split()[branch]


# §5.1–5.2、§11.3 依甲子序號逐筆列出納音、五行、旬首序號與兩個空亡地支。
_CYCLE = (
    ("hai_zhong_jin", 3, 0, (10, 11)),
    ("hai_zhong_jin", 3, 0, (10, 11)),
    ("lu_zhong_huo", 1, 0, (10, 11)),
    ("lu_zhong_huo", 1, 0, (10, 11)),
    ("da_lin_mu", 0, 0, (10, 11)),
    ("da_lin_mu", 0, 0, (10, 11)),
    ("lu_pang_tu", 2, 0, (10, 11)),
    ("lu_pang_tu", 2, 0, (10, 11)),
    ("jian_feng_jin", 3, 0, (10, 11)),
    ("jian_feng_jin", 3, 0, (10, 11)),
    ("shan_tou_huo", 1, 10, (8, 9)),
    ("shan_tou_huo", 1, 10, (8, 9)),
    ("jian_xia_shui", 4, 10, (8, 9)),
    ("jian_xia_shui", 4, 10, (8, 9)),
    ("cheng_tou_tu", 2, 10, (8, 9)),
    ("cheng_tou_tu", 2, 10, (8, 9)),
    ("bai_la_jin", 3, 10, (8, 9)),
    ("bai_la_jin", 3, 10, (8, 9)),
    ("yang_liu_mu", 0, 10, (8, 9)),
    ("yang_liu_mu", 0, 10, (8, 9)),
    ("quan_zhong_shui", 4, 20, (6, 7)),
    ("quan_zhong_shui", 4, 20, (6, 7)),
    ("wu_shang_tu", 2, 20, (6, 7)),
    ("wu_shang_tu", 2, 20, (6, 7)),
    ("pi_li_huo", 1, 20, (6, 7)),
    ("pi_li_huo", 1, 20, (6, 7)),
    ("song_bai_mu", 0, 20, (6, 7)),
    ("song_bai_mu", 0, 20, (6, 7)),
    ("chang_liu_shui", 4, 20, (6, 7)),
    ("chang_liu_shui", 4, 20, (6, 7)),
    ("sha_zhong_jin", 3, 30, (4, 5)),
    ("sha_zhong_jin", 3, 30, (4, 5)),
    ("shan_xia_huo", 1, 30, (4, 5)),
    ("shan_xia_huo", 1, 30, (4, 5)),
    ("ping_di_mu", 0, 30, (4, 5)),
    ("ping_di_mu", 0, 30, (4, 5)),
    ("bi_shang_tu", 2, 30, (4, 5)),
    ("bi_shang_tu", 2, 30, (4, 5)),
    ("jin_bo_jin", 3, 30, (4, 5)),
    ("jin_bo_jin", 3, 30, (4, 5)),
    ("fu_deng_huo", 1, 40, (2, 3)),
    ("fu_deng_huo", 1, 40, (2, 3)),
    ("tian_he_shui", 4, 40, (2, 3)),
    ("tian_he_shui", 4, 40, (2, 3)),
    ("da_yi_tu", 2, 40, (2, 3)),
    ("da_yi_tu", 2, 40, (2, 3)),
    ("chai_chuan_jin", 3, 40, (2, 3)),
    ("chai_chuan_jin", 3, 40, (2, 3)),
    ("sang_zhe_mu", 0, 40, (2, 3)),
    ("sang_zhe_mu", 0, 40, (2, 3)),
    ("da_xi_shui", 4, 50, (0, 1)),
    ("da_xi_shui", 4, 50, (0, 1)),
    ("sha_zhong_tu", 2, 50, (0, 1)),
    ("sha_zhong_tu", 2, 50, (0, 1)),
    ("tian_shang_huo", 1, 50, (0, 1)),
    ("tian_shang_huo", 1, 50, (0, 1)),
    ("shi_liu_mu", 0, 50, (0, 1)),
    ("shi_liu_mu", 0, 50, (0, 1)),
    ("da_hai_shui", 4, 50, (0, 1)),
    ("da_hai_shui", 4, 50, (0, 1)),
)


@pytest.mark.parametrize("index", range(60))
def test_nayin(index: int) -> None:
    code, element, _, _ = _CYCLE[index]
    actual = nayin(GanZhi.from_index(index))
    assert isinstance(actual.code, NayinCode)
    assert (actual.code.value, actual.element) == (code, element)


@pytest.mark.parametrize("index", range(60))
def test_xun_void(index: int) -> None:
    _, _, head, branches = _CYCLE[index]
    actual = xun_void(GanZhi.from_index(index))
    assert (actual.xun_head_index, actual.void_branches) == (head, branches)
