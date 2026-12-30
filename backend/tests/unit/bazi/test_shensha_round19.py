"""T286（FR-020、FR-024、FR-048、FR-087；US2 #15～#18；US7 #2、#7；SC-031）。

第十九輪新增十項神煞的全查表與整合測試。預期值為素材 2.7.0 §11.4、§11.3 與 spec
FR-087 的字面量，不取產品的查表常數（天官貴人依素材 2.11.0，第二十四輪改表）：

- 福星、太極、天官（10×12，年干與日干並查、合併標「年日同見」、口徑註記）；
- 德秀（12×10，查四柱天干，藏干不算，不標「日上見」）；
- 飛刃（10×12 × 三種羊刃取法，「僅陽干」時陰干不輸出）；
- 六甲空亡（60 日柱 × 12 支，與 `build_void` 的日柱旬命中一致，年柱旬不列）；
- 紅艷（10×12）、八專日（60 日柱）、勾絞（12×12）、六厄（年支、日支 12×12 × 三種基準）；
- US2 #15～#18 的完整清單與排序；新增十項不產生自坐旗標。
"""

from __future__ import annotations

import dataclasses
from collections.abc import Collection
from typing import Final, cast

import pytest

from hbof.bazi import BaziChartInput, build_bazi_service
from hbof.bazi.domain.codes import (
    PillarPosition,
    SanheShenshaBasis,
    ShenshaBasis,
    ShenshaCode,
    ShenshaNoteCode,
    ShenshaSelfSeat,
    ShenshaSet,
    SourceGroup,
    YangrenMethod,
)
from hbof.bazi.domain.models import (
    ShenshaGround,
    ShenshaHit,
    ShenshaResult,
    ShenshaTarget,
)
from hbof.bazi.domain.pillars import build_void
from hbof.bazi.domain.settings import DEFAULT_BAZI_SETTINGS
from hbof.bazi.domain.shensha import build_shensha
from hbof.calendar import (
    BirthMomentInput,
    CalendarService,
    GanZhi,
    GregorianDateParts,
    MinuteTime,
)

Y, M, D, H = (
    PillarPosition.YEAR,
    PillarPosition.MONTH,
    PillarPosition.DAY,
    PillarPosition.HOUR,
)
C = ShenshaCode
EXT = ShenshaSet.EXTENDED
CORE = ShenshaSet.CORE
YS, DS, YB, DB, MB, DP = (
    ShenshaBasis.YEAR_STEM,
    ShenshaBasis.DAY_STEM,
    ShenshaBasis.YEAR_BRANCH,
    ShenshaBasis.DAY_BRANCH,
    ShenshaBasis.MONTH_BRANCH,
    ShenshaBasis.DAY_PILLAR,
)
YSG, DSG = SourceGroup.YEAR_STEM_GROUP, SourceGroup.DAY_STEM_GROUP
YBG, DBG = SourceGroup.YEAR_BRANCH_GROUP, SourceGroup.DAY_BRANCH_GROUP
NOTE = ShenshaNoteCode

_STEMS: Final = "甲乙丙丁戊己庚辛壬癸"
_BRANCHES: Final = "子丑寅卯辰巳午未申酉戌亥"

ROUND19_CODES: Final = (
    C.FUXING_GUIREN,
    C.DEXIU_GUIREN,
    C.FEIREN,
    C.TAIJI_GUIREN,
    C.LIUJIA_KONGWANG,
    C.HONGYAN_SHA,
    C.TIANGUAN_GUIREN,
    C.BAZHUAN_RI,
    C.GOUJIAO_SHA,
    C.LIUE,
)
ROUND19_SET: Final = frozenset(ROUND19_CODES)


def _gz(stem: int, branch: int) -> GanZhi:
    index = next(i for i in range(60) if i % 10 == stem and i % 12 == branch)
    return GanZhi(stem=stem, branch=branch, index=index)


def _p(text: str) -> GanZhi:
    return _gz(_STEMS.index(text[0]), _BRANCHES.index(text[1]))


def _free_branch(parity: int, avoid: Collection[int] = ()) -> int:
    return next(b for b in range(12) if b % 2 == parity and b not in avoid)


def _with_branch(branch: int, avoid_stems: Collection[int] = ()) -> GanZhi:
    stem = next(s for s in range(10) if s % 2 == branch % 2 and s not in avoid_stems)
    return _gz(stem, branch)


def _bs(chars: str) -> tuple[int, ...]:
    return tuple(_BRANCHES.index(c) for c in chars)


def _ss(chars: str) -> tuple[int, ...]:
    return tuple(_STEMS.index(c) for c in chars)


def _target(
    stems: tuple[int, ...] = (),
    branches: tuple[int, ...] = (),
    ganzhi: tuple[int, ...] = (),
) -> ShenshaTarget:
    return ShenshaTarget(stems=stems, branches=branches, ganzhi_indices=ganzhi)


def _run(
    year: GanZhi | None,
    month: GanZhi | None,
    day: GanZhi | None,
    hour: GanZhi | None,
    **changes: object,
) -> ShenshaResult:
    settings = dataclasses.replace(DEFAULT_BAZI_SETTINGS, **changes)
    return build_shensha(year=year, month=month, day=day, hour=hour, settings=settings)


def _chart(text: str, **changes: object) -> ShenshaResult:
    year, month, day, hour = (_p(t) for t in text.split())
    return _run(year, month, day, hour, **changes)


def _of(result: ShenshaResult, code: ShenshaCode) -> list[ShenshaHit]:
    return [h for h in result.hits if h.code is code]


def _r19_hits(result: ShenshaResult) -> list[ShenshaHit]:
    return [h for h in result.hits if h.code in ROUND19_SET]


def _hit(
    code: ShenshaCode,
    basis: ShenshaBasis,
    basis_position: PillarPosition,
    position: PillarPosition,
    target: ShenshaTarget,
    rule_code: str,
    *,
    source_groups: tuple[SourceGroup, ...] = (),
    year_day_both: bool = False,
    grounds: tuple[ShenshaGround, ...] | None = None,
    note_codes: tuple[ShenshaNoteCode, ...] = (),
) -> ShenshaHit:
    return ShenshaHit(
        code=code,
        set=EXT,
        basis=basis,
        basis_position=basis_position,
        source_groups=source_groups,
        year_day_both=year_day_both,
        method_version=None,
        target=target,
        position=position,
        grounds=(
            (ShenshaGround(basis=basis, target=target),) if grounds is None else grounds
        ),
        is_self_seat=False,
        is_day_stem_hit=False,
        note_codes=note_codes,
        rule_code=rule_code,
    )


# --- 1. 福星貴人（10×12，年干、日干並查，乙癸見卯註記） -----------------------------

# 甲寅子、乙卯丑、丙寅子、丁亥、戊申、己未、庚午、辛巳、壬辰、癸卯丑
_FUXING_TABLE: Final[tuple[str, ...]] = (
    "寅子",
    "卯丑",
    "寅子",
    "亥",
    "申",
    "未",
    "午",
    "巳",
    "辰",
    "卯丑",
)


@pytest.mark.parametrize("stem", range(10), ids=list(_STEMS))
def test_fuxing_guiren_full_10x12_table_year_and_day_stem(stem: int) -> None:
    expected_branches = _bs(_FUXING_TABLE[stem])
    expected_target = _target(branches=expected_branches)
    non_hit_b = _free_branch(stem % 2, expected_branches)
    basis_pillar = _gz(stem, non_hit_b)
    for branch in range(12):
        hour = _with_branch(branch)
        expected_notes = (
            (NOTE.FUXING_MAO_COMMON_TABLE,) if stem in (1, 9) and branch == 3 else ()
        )
        # (a) 僅以年干查（日柱為 None，避免日干干擾並驗證無日柱照常查年干）。
        res_y = _run(basis_pillar, None, None, hour)
        hits_y = [h for h in _of(res_y, C.FUXING_GUIREN) if h.position is H]
        # (b) 僅以日干查（年柱為 None，避免年干干擾並驗證無年柱照常查日干）。
        res_d = _run(None, None, basis_pillar, hour)
        hits_d = [h for h in _of(res_d, C.FUXING_GUIREN) if h.position is H]
        if branch in expected_branches:
            assert hits_y == [
                _hit(
                    C.FUXING_GUIREN,
                    YS,
                    Y,
                    H,
                    expected_target,
                    "SHENSHA_FUXING_GUIREN",
                    source_groups=(YSG,),
                    note_codes=expected_notes,
                )
            ]
            assert hits_d == [
                _hit(
                    C.FUXING_GUIREN,
                    DS,
                    D,
                    H,
                    expected_target,
                    "SHENSHA_FUXING_GUIREN",
                    source_groups=(DSG,),
                    note_codes=expected_notes,
                )
            ]
        else:
            assert hits_y == []
            assert hits_d == []


def test_fuxing_guiren_year_day_merge_and_mao_note_union() -> None:
    """乙年干＋癸日干於卯支合併一筆，年干組在前，註記聯集不重複；於丑支無註記。"""
    # 乙丑 丁卯 癸未 乙卯 → 卯在月支與時支皆由乙、癸查得，丑在年支皆查得且屬一般命中。
    res = _chart("乙丑 丁卯 癸未 乙卯")
    mao_chou = _target(branches=(3, 1))
    grounds = (ShenshaGround(YS, mao_chou), ShenshaGround(DS, mao_chou))
    assert _of(res, C.FUXING_GUIREN) == [
        _hit(
            C.FUXING_GUIREN,
            YS,
            Y,
            Y,
            mao_chou,
            "SHENSHA_FUXING_GUIREN",
            source_groups=(YSG, DSG),
            year_day_both=True,
            grounds=grounds,
            note_codes=(),  # 命中丑支，不附卯註記
        ),
        _hit(
            C.FUXING_GUIREN,
            YS,
            Y,
            M,
            mao_chou,
            "SHENSHA_FUXING_GUIREN",
            source_groups=(YSG, DSG),
            year_day_both=True,
            grounds=grounds,
            note_codes=(NOTE.FUXING_MAO_COMMON_TABLE,),
        ),
        _hit(
            C.FUXING_GUIREN,
            YS,
            Y,
            H,
            mao_chou,
            "SHENSHA_FUXING_GUIREN",
            source_groups=(YSG, DSG),
            year_day_both=True,
            grounds=grounds,
            note_codes=(NOTE.FUXING_MAO_COMMON_TABLE,),
        ),
    ]
    assert [f for f in res.self_seat_flags if f.code is C.FUXING_GUIREN] == []


# --- 2. 德秀貴人（12 月支 × 10 干，藏干不算，不標日上見） ---------------------------

# 寅午戌丙丁戊癸；申子辰壬癸戊己丙辛甲；巳酉丑庚辛乙；亥卯未甲乙丁壬
_DEXIU_BY_MONTH: Final[tuple[str, ...]] = (
    "壬癸戊己丙辛甲",  # 子（申子辰）
    "庚辛乙",  # 丑（巳酉丑）
    "丙丁戊癸",  # 寅（寅午戌）
    "甲乙丁壬",  # 卯（亥卯未）
    "壬癸戊己丙辛甲",  # 辰（申子辰）
    "庚辛乙",  # 巳（巳酉丑）
    "丙丁戊癸",  # 午（寅午戌）
    "甲乙丁壬",  # 未（亥卯未）
    "壬癸戊己丙辛甲",  # 申（申子辰）
    "庚辛乙",  # 酉（巳酉丑）
    "丙丁戊癸",  # 戌（寅午戌）
    "甲乙丁壬",  # 亥（亥卯未）
)


@pytest.mark.parametrize("month_branch", range(12), ids=list(_BRANCHES))
def test_dexiu_guiren_full_12x10_table_and_no_day_stem_hit(month_branch: int) -> None:
    expected_stems = _ss(_DEXIU_BY_MONTH[month_branch])
    expected_target = _target(stems=expected_stems)
    non_hit_stem = next(s for s in range(10) if s not in expected_stems)
    month_stem = next(
        s for s in range(10) if s % 2 == month_branch % 2 and s not in expected_stems
    )
    month = _gz(month_stem, month_branch)
    filler = _gz(non_hit_stem, _free_branch(non_hit_stem % 2))
    for stem in range(10):
        day = _gz(stem, _free_branch(stem % 2))
        res = _run(filler, month, day, filler)
        hits = _of(res, C.DEXIU_GUIREN)
        if stem in expected_stems:
            assert hits == [
                _hit(
                    C.DEXIU_GUIREN,
                    MB,
                    M,
                    D,
                    expected_target,
                    "SHENSHA_DEXIU_GUIREN",
                )
            ]
            assert hits[0].is_day_stem_hit is False
        else:
            assert hits == []


def test_dexiu_guiren_ignores_hidden_stems() -> None:
    """巳月德秀為庚辛乙；四柱天干全為丙丁（非德秀），縱使地支巳藏庚、辰藏乙亦不成立。"""
    res = _chart("丙辰 丁巳 丙辰 丁巳")
    assert _of(res, C.DEXIU_GUIREN) == []


# --- 3. 飛刃（10×12 × 3 種羊刃取法） -------------------------------------------------

_FEIREN_TABLES: Final = (
    # 祿前一位：甲酉、乙戌、丙子、丁丑、戊子、己丑、庚卯、辛辰、壬午、癸未
    (YangrenMethod.LU_NEXT, "酉戌子丑子丑卯辰午未", "SHENSHA_FEIREN_LU_NEXT"),
    # 帝旺說：甲酉、乙申、丙子、丁亥、戊子、己亥、庚卯、辛寅、壬午、癸巳
    (YangrenMethod.DIWANG, "酉申子亥子亥卯寅午巳", "SHENSHA_FEIREN_DIWANG"),
    # 僅陽干：甲酉、丙子、戊子、庚卯、壬午；陰干無飛刃
    (YangrenMethod.YANG_STEM_ONLY, "酉-子-子-卯-午-", "SHENSHA_FEIREN_YANG_STEM_ONLY"),
)


@pytest.mark.parametrize(("method", "targets", "rule_code"), _FEIREN_TABLES)
@pytest.mark.parametrize("stem", range(10), ids=list(_STEMS))
def test_feiren_full_10x12_all_three_yangren_methods(
    method: YangrenMethod, targets: str, rule_code: str, stem: int
) -> None:
    target_char = targets[stem]
    expected_b = None if target_char == "-" else _BRANCHES.index(target_char)
    avoid = () if expected_b is None else (expected_b,)
    filler = _with_branch(_free_branch(0, avoid))
    day = _gz(stem, _free_branch(stem % 2, avoid))
    for branch in range(12):
        res = _run(filler, filler, day, _with_branch(branch), yangren_method=method)
        hits = _of(res, C.FEIREN)
        if branch == expected_b:
            assert hits == [
                _hit(
                    C.FEIREN,
                    DS,
                    D,
                    H,
                    _target(branches=(branch,)),
                    rule_code,
                )
            ]
        else:
            assert hits == []


# --- 4. 太極貴人（10×12，年干、日干並查） --------------------------------------------

# 甲乙子午、丙丁卯酉、戊己辰戌丑未、庚辛寅亥、壬癸巳申
_TAIJI_TABLE: Final[tuple[str, ...]] = (
    "子午",
    "子午",
    "卯酉",
    "卯酉",
    "辰戌丑未",
    "辰戌丑未",
    "寅亥",
    "寅亥",
    "巳申",
    "巳申",
)


@pytest.mark.parametrize("stem", range(10), ids=list(_STEMS))
def test_taiji_guiren_full_10x12_year_and_day_stem(stem: int) -> None:
    expected_branches = _bs(_TAIJI_TABLE[stem])
    expected_target = _target(branches=expected_branches)
    non_hit_b = _free_branch(stem % 2, expected_branches)
    basis_pillar = _gz(stem, non_hit_b)
    for branch in range(12):
        hour = _with_branch(branch)
        res_y = _run(basis_pillar, None, None, hour)
        hits_y = [h for h in _of(res_y, C.TAIJI_GUIREN) if h.position is H]
        res_d = _run(None, None, basis_pillar, hour)
        hits_d = [h for h in _of(res_d, C.TAIJI_GUIREN) if h.position is H]
        if branch in expected_branches:
            assert hits_y == [
                _hit(
                    C.TAIJI_GUIREN,
                    YS,
                    Y,
                    H,
                    expected_target,
                    "SHENSHA_TAIJI_GUIREN",
                    source_groups=(YSG,),
                )
            ]
            assert hits_d == [
                _hit(
                    C.TAIJI_GUIREN,
                    DS,
                    D,
                    H,
                    expected_target,
                    "SHENSHA_TAIJI_GUIREN",
                    source_groups=(DSG,),
                )
            ]
        else:
            assert hits_y == []
            assert hits_d == []


# --- 5. 六甲空亡（60 日柱 × 12 支，與 VoidResult.day_xun 一致，年柱旬空不列） ---------

_XUN_VOID_BRANCHES: Final[tuple[tuple[int, int], ...]] = (
    (10, 11),
    (8, 9),
    (6, 7),
    (4, 5),
    (2, 3),
    (0, 1),
)


def test_liujia_kongwang_all_60_day_pillars_and_12_branches() -> None:
    """FR-081：60 日柱 × 12 支全查，與 build_void.day_xun.hit_positions 完全一致。"""
    for day_idx in range(60):
        day = GanZhi.from_index(day_idx)
        void_branches = _XUN_VOID_BRANCHES[day_idx // 10]
        # 選非空亡 filler 放年月，只讓時支輪遍 12 支，再換年柱驗證年旬不列。
        non_void = _with_branch(_free_branch(0, void_branches))
        for branch in range(12):
            hour = _with_branch(branch)
            res = _run(non_void, non_void, day, hour)
            void_res = build_void(year=non_void, month=non_void, day=day, hour=hour)
            assert void_res.day_xun is not None
            hits = _of(res, C.LIUJIA_KONGWANG)
            assert tuple(h.position for h in hits) == void_res.day_xun.hit_positions
            if branch in void_branches:
                assert hits == [
                    _hit(
                        C.LIUJIA_KONGWANG,
                        DP,
                        D,
                        H,
                        _target(branches=void_branches),
                        "SHENSHA_LIUJIA_KONGWANG",
                    )
                ]
            else:
                assert hits == []


def test_liujia_kongwang_excludes_year_xun_only_void() -> None:
    """年柱甲子旬空戌亥，日柱甲戌旬空申酉：月支戌只落年旬空亡，不得列入六甲空亡。"""
    res = _chart("甲子 丙戌 甲戌 丙寅")
    void_res = build_void(
        year=_p("甲子"), month=_p("丙戌"), day=_p("甲戌"), hour=_p("丙寅")
    )
    assert void_res.day_xun is not None and void_res.year_xun is not None
    assert void_res.day_xun.hit_positions == ()
    assert void_res.year_xun.hit_positions == (M, D)
    assert _of(res, C.LIUJIA_KONGWANG) == []


# --- 6. 紅艷煞（10×12，通行版戊辰壬子，乙日註記） -------------------------------------

# 甲午、乙午、丙寅、丁未、戊辰、己辰、庚戌、辛酉、壬子、癸申
_HONGYAN_TABLE: Final = "午午寅未辰辰戌酉子申"


@pytest.mark.parametrize("stem", range(10), ids=list(_STEMS))
def test_hongyan_sha_full_10x12_table_and_yi_note(stem: int) -> None:
    expected_b = _BRANCHES.index(_HONGYAN_TABLE[stem])
    filler = _with_branch(_free_branch(0, (expected_b,)))
    day = _gz(stem, _free_branch(stem % 2, (expected_b,)))
    expected_notes = (NOTE.HONGYAN_YI_ALT_SHEN,) if stem == 1 else ()
    for branch in range(12):
        res = _run(filler, filler, day, _with_branch(branch))
        hits = _of(res, C.HONGYAN_SHA)
        if branch == expected_b:
            assert hits == [
                _hit(
                    C.HONGYAN_SHA,
                    DS,
                    D,
                    H,
                    _target(branches=(branch,)),
                    "SHENSHA_HONGYAN_SHA",
                    note_codes=expected_notes,
                )
            ]
        else:
            assert hits == []


# --- 7. 天官貴人（10×12，年干、日干並查；丁己壬與戊附註記） ---------------------------

# 甲未、乙辰、丙巳、丁寅、戊卯、己戌、庚亥、辛申、壬酉、癸午（素材 2.11.0 §11.4）
_TIANGUAN_TABLE: Final = "未辰巳寅卯戌亥申酉午"

# Round 24 (FR-087). The two members come with the implementation; a StrEnum member
# equals its value, so the comparisons below hold either way.
_CLASSICAL_NOTE: Final = cast(ShenshaNoteCode, "TIANGUAN_CLASSICAL_TABLE")
_WU_NOTE: Final = cast(ShenshaNoteCode, "TIANGUAN_WU_ALT_CHOU")
_TIANGUAN_NOTES: Final[dict[str, tuple[ShenshaNoteCode, ...]]] = {
    "丁": (_CLASSICAL_NOTE,),
    "戊": (_WU_NOTE,),
    "己": (_CLASSICAL_NOTE,),
    "壬": (_CLASSICAL_NOTE,),
}


def _without_notes(res: ShenshaResult) -> list[ShenshaHit]:
    """天官貴人在時柱的命中，拿掉口徑註記。"""
    hits = [h for h in _of(res, C.TIANGUAN_GUIREN) if h.position is H]
    return [dataclasses.replace(h, note_codes=()) for h in hits]


@pytest.mark.parametrize("stem", range(10), ids=list(_STEMS))
def test_tianguan_guiren_full_10x12_year_and_day_stem(stem: int) -> None:
    """每個天干查到的地支與整筆命中；口徑註記由下一個測試檢查。"""
    expected_b = _BRANCHES.index(_TIANGUAN_TABLE[stem])
    expected_target = _target(branches=(expected_b,))
    non_hit_b = _free_branch(stem % 2, (expected_b,))
    basis_pillar = _gz(stem, non_hit_b)
    for branch in range(12):
        hour = _with_branch(branch)
        res_y = _run(basis_pillar, None, None, hour)
        hits_y = _without_notes(res_y)
        res_d = _run(None, None, basis_pillar, hour)
        hits_d = _without_notes(res_d)
        if branch == expected_b:
            assert hits_y == [
                _hit(
                    C.TIANGUAN_GUIREN,
                    YS,
                    Y,
                    H,
                    expected_target,
                    "SHENSHA_TIANGUAN_GUIREN",
                    source_groups=(YSG,),
                )
            ]
            assert hits_d == [
                _hit(
                    C.TIANGUAN_GUIREN,
                    DS,
                    D,
                    H,
                    expected_target,
                    "SHENSHA_TIANGUAN_GUIREN",
                    source_groups=(DSG,),
                )
            ]
        else:
            assert hits_y == []
            assert hits_d == []


@pytest.mark.parametrize("stem", range(10), ids=list(_STEMS))
def test_tianguan_notes_name_only_the_stems_that_differ(stem: int) -> None:
    """FR-087：丁、己、壬與通行表不同，戊另有「丑」的說法；其他六干不附註記。"""
    expected_b = _BRANCHES.index(_TIANGUAN_TABLE[stem])
    basis_pillar = _gz(stem, _free_branch(stem % 2, (expected_b,)))
    hour = _with_branch(expected_b)
    for res in (
        _run(basis_pillar, None, None, hour),
        _run(None, None, basis_pillar, hour),
    ):
        notes = [h.note_codes for h in _of(res, C.TIANGUAN_GUIREN)]
        assert notes == [_TIANGUAN_NOTES.get(_STEMS[stem], ())]


# --- 8. 八專日（60 日柱） ------------------------------------------------------------

_BAZHUAN_LABELS: Final = frozenset(
    {"甲寅", "乙卯", "丁未", "戊戌", "己未", "庚申", "辛酉", "癸丑"}
)


def test_bazhuan_ri_all_60_day_pillars_day_only() -> None:
    expected_indices = {_p(label).index for label in _BAZHUAN_LABELS}
    assert len(expected_indices) == 8
    # 非日柱擺滿八專干支，也不得因非日柱觸發。
    for idx in range(60):
        day = GanZhi.from_index(idx)
        res = _run(_p("甲寅"), _p("乙卯"), day, _p("庚申"))
        hits = _of(res, C.BAZHUAN_RI)
        if idx in expected_indices:
            assert hits == [
                _hit(
                    C.BAZHUAN_RI,
                    DP,
                    D,
                    D,
                    _target(ganzhi=(idx,)),
                    "SHENSHA_BAZHUAN_RI",
                )
            ]
        else:
            assert hits == []


# --- 9. 勾絞煞（12×12，年支排除本身，性別不變） --------------------------------------

# 子卯酉、丑辰戌、寅巳亥、卯午子、辰未丑、巳申寅
# 午酉卯、未戌辰、申亥巳、酉子午、戌丑未、亥寅申
_GOUJIAO_TABLE: Final[tuple[str, ...]] = (
    "卯酉",
    "辰戌",
    "巳亥",
    "午子",
    "未丑",
    "申寅",
    "酉卯",
    "戌辰",
    "亥巳",
    "子午",
    "丑未",
    "寅申",
)


@pytest.mark.parametrize("year_branch", range(12), ids=list(_BRANCHES))
def test_goujiao_sha_full_12x12_excludes_year_pillar(year_branch: int) -> None:
    expected_branches = _bs(_GOUJIAO_TABLE[year_branch])
    expected_target = _target(branches=expected_branches)
    year = _with_branch(year_branch)
    filler = _with_branch(_free_branch(0, expected_branches))
    for branch in range(12):
        res = _run(year, filler, filler, _with_branch(branch))
        hits = _of(res, C.GOUJIAO_SHA)
        if branch in expected_branches:
            assert hits == [
                _hit(
                    C.GOUJIAO_SHA,
                    YB,
                    Y,
                    H,
                    expected_target,
                    "SHENSHA_GOUJIAO_SHA",
                )
            ]
        else:
            assert hits == []
        assert [f for f in res.self_seat_flags if f.code is C.GOUJIAO_SHA] == []


# --- 10. 六厄（12×12 × 3 種三合基準，核心集不輸出） -----------------------------------

# 申子辰卯、寅午戌酉、亥卯未午、巳酉丑子
_LIUE_BY_BRANCH: Final = "卯子酉午卯子酉午卯子酉午"


@pytest.mark.parametrize("basis_setting", list(SanheShenshaBasis))
@pytest.mark.parametrize("year_branch", range(12), ids=list(_BRANCHES))
def test_liue_every_year_and_day_branch_with_three_bases(
    basis_setting: SanheShenshaBasis, year_branch: int
) -> None:
    """年支 12 × 日支 12 × 時支 12；兩組同支時合併，只算採用的基準。"""
    y_target = _BRANCHES.index(_LIUE_BY_BRANCH[year_branch])
    use_year = basis_setting is not SanheShenshaBasis.DAY_ONLY
    use_day = basis_setting is not SanheShenshaBasis.YEAR_ONLY
    for day_branch in range(12):
        d_target = _BRANCHES.index(_LIUE_BY_BRANCH[day_branch])
        filler = _with_branch(_free_branch(0, (y_target, d_target)))
        for branch in range(12):
            res = _run(
                _with_branch(year_branch),
                filler,
                _with_branch(day_branch),
                _with_branch(branch),
                sanhe_shensha_basis=basis_setting,
            )
            found: list[tuple[ShenshaBasis, PillarPosition, SourceGroup]] = []
            if use_year and branch == y_target:
                found.append((YB, Y, YBG))
            if use_day and branch == d_target:
                found.append((DB, D, DBG))
            target = _target(branches=(branch,))
            expected = [
                _hit(
                    C.LIUE,
                    basis,
                    basis_position,
                    H,
                    target,
                    "SHENSHA_LIUE",
                    source_groups=tuple(group for _, _, group in found),
                    year_day_both=len(found) == 2,
                    grounds=tuple(ShenshaGround(b, target) for b, _, _ in found),
                )
                for basis, basis_position, _ in found[:1]
            ]
            assert [h for h in _of(res, C.LIUE) if h.position is H] == expected
            assert [f for f in res.self_seat_flags if f.code is C.LIUE] == []


def test_liue_year_day_both_merge_and_absent_in_core() -> None:
    """年支寅與日支午同屬寅午戌 → 酉在時支合併為年日同見；核心集完全不輸出。"""
    ext = _chart("甲寅 丙辰 丙午 丁酉")
    you = _target(branches=(9,))
    assert _of(ext, C.LIUE) == [
        _hit(
            C.LIUE,
            YB,
            Y,
            H,
            you,
            "SHENSHA_LIUE",
            source_groups=(YBG, DBG),
            year_day_both=True,
            grounds=(ShenshaGround(YB, you), ShenshaGround(DB, you)),
        )
    ]
    core = _chart("甲寅 丙辰 丙午 丁酉", shensha_set=CORE)
    assert _r19_hits(core) == []


# --- US2 #15～#18 完整驗收情境 -------------------------------------------------------

US2_15: Final = "甲子 癸酉 甲寅 庚午"
US2_16: Final = "甲子 癸酉 甲寅 辛未"


def test_us2_scenario_15_exact_round19_hits() -> None:
    """US2 #15：甲子 癸酉 甲寅 庚午（預設擴充集），新增十項中九項成立、天官不成立。"""
    res = _chart(US2_15)
    assert res.set is EXT
    yin_zi = _target(branches=(2, 0))
    zi_wu = _target(branches=(0, 6))
    assert _r19_hits(res) == [
        _hit(
            C.FUXING_GUIREN,
            YS,
            Y,
            Y,
            yin_zi,
            "SHENSHA_FUXING_GUIREN",
            source_groups=(YSG, DSG),
            year_day_both=True,
            grounds=(ShenshaGround(YS, yin_zi), ShenshaGround(DS, yin_zi)),
        ),
        _hit(
            C.FUXING_GUIREN,
            YS,
            Y,
            D,
            yin_zi,
            "SHENSHA_FUXING_GUIREN",
            source_groups=(YSG, DSG),
            year_day_both=True,
            grounds=(ShenshaGround(YS, yin_zi), ShenshaGround(DS, yin_zi)),
        ),
        _hit(
            C.DEXIU_GUIREN,
            MB,
            M,
            H,
            _target(stems=(6, 7, 1)),
            "SHENSHA_DEXIU_GUIREN",
        ),
        _hit(
            C.FEIREN,
            DS,
            D,
            M,
            _target(branches=(9,)),
            "SHENSHA_FEIREN_LU_NEXT",
        ),
        _hit(
            C.TAIJI_GUIREN,
            YS,
            Y,
            Y,
            zi_wu,
            "SHENSHA_TAIJI_GUIREN",
            source_groups=(YSG, DSG),
            year_day_both=True,
            grounds=(ShenshaGround(YS, zi_wu), ShenshaGround(DS, zi_wu)),
        ),
        _hit(
            C.TAIJI_GUIREN,
            YS,
            Y,
            H,
            zi_wu,
            "SHENSHA_TAIJI_GUIREN",
            source_groups=(YSG, DSG),
            year_day_both=True,
            grounds=(ShenshaGround(YS, zi_wu), ShenshaGround(DS, zi_wu)),
        ),
        _hit(
            C.LIUJIA_KONGWANG,
            DP,
            D,
            Y,
            _target(branches=(0, 1)),
            "SHENSHA_LIUJIA_KONGWANG",
        ),
        _hit(
            C.HONGYAN_SHA,
            DS,
            D,
            H,
            _target(branches=(6,)),
            "SHENSHA_HONGYAN_SHA",
        ),
        _hit(
            C.BAZHUAN_RI,
            DP,
            D,
            D,
            _target(ganzhi=(50,)),
            "SHENSHA_BAZHUAN_RI",
        ),
        _hit(
            C.GOUJIAO_SHA,
            YB,
            Y,
            M,
            _target(branches=(3, 9)),
            "SHENSHA_GOUJIAO_SHA",
        ),
        _hit(
            C.LIUE,
            DB,
            D,
            M,
            _target(branches=(9,)),
            "SHENSHA_LIUE",
            source_groups=(DBG,),
        ),
    ]
    assert _of(res, C.TIANGUAN_GUIREN) == []
    # 即使計入自坐，新增十項也絕不產生自坐旗標或改變 is_self_seat。
    res_inc = _chart(US2_15, shensha_self_seat=ShenshaSelfSeat.INCLUDE)
    assert [f for f in res_inc.self_seat_flags if f.code in ROUND19_SET] == []
    assert _r19_hits(res_inc) == _r19_hits(res)


def test_us2_scenario_16_tianguan_guiren_and_differences() -> None:
    """US2 #16：甲子 癸酉 甲寅 辛未，天官貴人成立於時支並標年日同見，不附口徑註記。"""
    res = _chart(US2_16)
    wei = _target(branches=(7,))
    assert _of(res, C.TIANGUAN_GUIREN) == [
        _hit(
            C.TIANGUAN_GUIREN,
            YS,
            Y,
            H,
            wei,
            "SHENSHA_TIANGUAN_GUIREN",
            source_groups=(YSG, DSG),
            year_day_both=True,
            grounds=(ShenshaGround(YS, wei), ShenshaGround(DS, wei)),
        )
    ]
    assert _of(res, C.DEXIU_GUIREN) == [
        _hit(
            C.DEXIU_GUIREN,
            MB,
            M,
            H,
            _target(stems=(6, 7, 1)),
            "SHENSHA_DEXIU_GUIREN",
        )
    ]
    assert [h.position for h in _of(res, C.TAIJI_GUIREN)] == [Y]
    assert _of(res, C.HONGYAN_SHA) == []


def test_us2_scenario_17_gender_invariance(calendar_service: CalendarService) -> None:
    """US2 #17（FR-048）：1984-09-17 12:00（甲子 癸酉 甲寅 庚午）男女神煞完全相同。"""
    service = build_bazi_service(calendar_service)
    moment = BirthMomentInput(
        calendar="gregorian",
        gregorian_date=GregorianDateParts(1984, 9, 17),
        time=MinuteTime(hour=12, minute=0),
        timezone="Asia/Taipei",
    )
    male = service.chart(BaziChartInput(moment=moment, gender="male")).chart
    female = service.chart(BaziChartInput(moment=moment, gender="female")).chart
    assert male is not None and female is not None
    assert male.shensha == female.shensha
    assert [h.code for h in male.shensha.hits if h.code is C.GOUJIAO_SHA] == [
        C.GOUJIAO_SHA
    ]


def test_us2_scenario_18_sanhe_year_only_and_core_set() -> None:
    """US2 #18：三合只年時無六厄，福星太極不受影響；切核心集時新增十項全無。"""
    year_only = _chart(US2_15, sanhe_shensha_basis=SanheShenshaBasis.YEAR_ONLY)
    assert _of(year_only, C.LIUE) == []
    assert len(_of(year_only, C.FUXING_GUIREN)) == 2
    assert len(_of(year_only, C.TAIJI_GUIREN)) == 2

    core = _chart(US2_15, shensha_set=CORE)
    assert _r19_hits(core) == []
    assert all(h.set is CORE for h in core.hits)


def test_round19_hit_ordering_follows_enum_order_and_has_no_verdict_fields() -> None:
    """FR-024、FR-043：排序依 ShenshaCode 列舉次序再依柱位；無吉凶欄位。"""
    res = _chart(US2_15)
    code_order = {code: i for i, code in enumerate(ShenshaCode)}
    pos_order = {pos: i for i, pos in enumerate(PillarPosition)}
    keys = [(code_order[h.code], pos_order[h.position]) for h in res.hits]
    assert keys == sorted(keys)
    for hit in res.hits:
        field_names = {f.name for f in dataclasses.fields(hit)}
        assert field_names.isdisjoint(
            {"auspicious", "inauspicious", "luck", "fortune", "severity", "category"}
        )
