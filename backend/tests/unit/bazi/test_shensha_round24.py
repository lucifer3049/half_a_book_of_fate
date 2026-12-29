"""T368（FR-020、FR-040、FR-087、FR-093；US2 #15、#16、#18～#20；US5 #1；US7 #7；
SC-035）。

第二十四輪：新增災煞，天官貴人改依古籍。預期值為素材 2.11.0 §11.4 與 spec 的字面量，
不取產品的查表常數：

- 災煞 12 支 × 12 支 × 三種三合系基準；本柱不計、同柱合併、核心集不輸出、沒有自坐旗標；
- US2 #15、#16、#18～#20 的災煞與天官貴人；
- 部分命盤：三種基準 × 缺年柱、缺日柱，災煞與六厄都測；缺時柱。

天官貴人的 10×12 全表在 `test_shensha_round19.py`。
"""

from __future__ import annotations

import dataclasses
from collections.abc import Collection
from typing import Final, cast

import pytest

from hbof.bazi.domain.codes import (
    PillarPosition,
    SanheShenshaBasis,
    ShenshaBasis,
    ShenshaCode,
    ShenshaNoteCode,
    ShenshaSelfSeat,
    ShenshaSet,
    SourceGroup,
)
from hbof.bazi.domain.models import (
    ShenshaGround,
    ShenshaHit,
    ShenshaResult,
    ShenshaTarget,
)
from hbof.bazi.domain.settings import DEFAULT_BAZI_SETTINGS
from hbof.bazi.domain.shensha import build_shensha
from hbof.calendar import GanZhi

Y, M, D, H = (
    PillarPosition.YEAR,
    PillarPosition.MONTH,
    PillarPosition.DAY,
    PillarPosition.HOUR,
)
YS, DS, YB, DB = (
    ShenshaBasis.YEAR_STEM,
    ShenshaBasis.DAY_STEM,
    ShenshaBasis.YEAR_BRANCH,
    ShenshaBasis.DAY_BRANCH,
)
YSG, DSG = SourceGroup.YEAR_STEM_GROUP, SourceGroup.DAY_STEM_GROUP
YBG, DBG = SourceGroup.YEAR_BRANCH_GROUP, SourceGroup.DAY_BRANCH_GROUP
BOTH, YEAR_ONLY, DAY_ONLY = (
    SanheShenshaBasis.YEAR_AND_DAY,
    SanheShenshaBasis.YEAR_ONLY,
    SanheShenshaBasis.DAY_ONLY,
)
LIUE, TIANGUAN = ShenshaCode.LIUE, ShenshaCode.TIANGUAN_GUIREN

# These members come with the implementation. A StrEnum member equals its value, so the
# comparisons hold either way, and this file loads before the members exist.
ZAISHA: Final = cast(ShenshaCode, "zaisha")
CLASSICAL_NOTE: Final = cast(ShenshaNoteCode, "TIANGUAN_CLASSICAL_TABLE")
WU_NOTE: Final = cast(ShenshaNoteCode, "TIANGUAN_WU_ALT_CHOU")

_STEMS: Final = "甲乙丙丁戊己庚辛壬癸"
_BRANCHES: Final = "子丑寅卯辰巳午未申酉戌亥"


def _gz(stem: int, branch: int) -> GanZhi:
    index = next(i for i in range(60) if i % 10 == stem and i % 12 == branch)
    return GanZhi(stem=stem, branch=branch, index=index)


def _p(text: str) -> GanZhi:
    return _gz(_STEMS.index(text[0]), _BRANCHES.index(text[1]))


def _with_branch(branch: int) -> GanZhi:
    return _gz(branch % 2, branch)


def _free_branch(avoid: Collection[int]) -> int:
    return next(b for b in range(12) if b not in avoid)


def _target(branch: str) -> ShenshaTarget:
    return ShenshaTarget(
        stems=(), branches=(_BRANCHES.index(branch),), ganzhi_indices=()
    )


def _run(
    year: GanZhi | None,
    month: GanZhi | None,
    day: GanZhi | None,
    hour: GanZhi | None,
    **changes: object,
) -> ShenshaResult:
    settings = dataclasses.replace(DEFAULT_BAZI_SETTINGS, **changes)
    return build_shensha(year=year, month=month, day=day, hour=hour, settings=settings)


def _chart(
    text: str, *, missing: PillarPosition | None = None, **changes: object
) -> ShenshaResult:
    pillars = dict(zip((Y, M, D, H), map(_p, text.split()), strict=True))
    year, month, day, hour = (
        None if position is missing else pillar for position, pillar in pillars.items()
    )
    return _run(year, month, day, hour, **changes)


def _of(result: ShenshaResult, code: ShenshaCode) -> list[ShenshaHit]:
    return [h for h in result.hits if h.code == code]


def _hit(
    code: ShenshaCode,
    branch: str,
    position: PillarPosition,
    groups: tuple[SourceGroup, ...],
    *,
    note_codes: tuple[ShenshaNoteCode, ...] = (),
) -> ShenshaHit:
    """`branch` found at `position` by `groups`; the first of them is the basis."""
    bases = {YBG: (YB, Y), DBG: (DB, D), YSG: (YS, Y), DSG: (DS, D)}
    target = _target(branch)
    basis, basis_position = bases[groups[0]]
    return ShenshaHit(
        code=code,
        set=ShenshaSet.EXTENDED,
        basis=basis,
        basis_position=basis_position,
        source_groups=groups,
        year_day_both=len(groups) == 2,
        method_version=None,
        target=target,
        position=position,
        grounds=tuple(ShenshaGround(bases[g][0], target) for g in groups),
        is_self_seat=False,
        is_day_stem_hit=False,
        note_codes=note_codes,
        rule_code=f"SHENSHA_{code.upper()}",
    )


# --- 1. 代碼 --------------------------------------------------------------------------


def test_zaisha_is_listed_after_liue() -> None:
    """data-model §1.8：災煞加在列舉的最後，其他代碼的次序不變。"""
    assert [code.value for code in ShenshaCode][-2:] == ["liue", "zaisha"]


def test_tianguan_note_codes_are_replaced() -> None:
    values = {code.value for code in ShenshaNoteCode if "TIANGUAN" in code.value}
    assert values == {"TIANGUAN_CLASSICAL_TABLE", "TIANGUAN_WU_ALT_CHOU"}


# --- 2. 災煞（12×12 × 三種三合系基準） ------------------------------------------------

# 申子辰午、寅午戌子、巳酉丑卯、亥卯未酉；依年支或日支 子…亥
_ZAISHA_BY_BRANCH: Final = "午卯子酉午卯子酉午卯子酉"


@pytest.mark.parametrize("basis", list(SanheShenshaBasis))
@pytest.mark.parametrize("year_branch", range(12), ids=list(_BRANCHES))
def test_zaisha_every_year_and_day_branch_with_three_bases(
    basis: SanheShenshaBasis, year_branch: int
) -> None:
    """年支 12 × 日支 12 × 時支 12，比對四柱的全部命中。

    年支查月、日、時；日支查年、月、時（本柱不計）。兩組在時支查到同一支時合併。
    """
    y_target = _ZAISHA_BY_BRANCH[year_branch]
    for day_branch in range(12):
        d_target = _ZAISHA_BY_BRANCH[day_branch]
        # The month is no basis here, so it holds none of the two targets.
        month = _free_branch((_BRANCHES.index(y_target), _BRANCHES.index(d_target)))
        for hour_branch in range(12):
            result = _run(
                _with_branch(year_branch),
                _with_branch(month),
                _with_branch(day_branch),
                _with_branch(hour_branch),
                sanhe_shensha_basis=basis,
            )
            expected = []
            branches = {Y: year_branch, D: day_branch, H: hour_branch}
            for position, index in branches.items():
                branch = _BRANCHES[index]
                groups: tuple[SourceGroup, ...] = ()
                if basis is not DAY_ONLY and position is not Y and branch == y_target:
                    groups += (YBG,)
                if basis is not YEAR_ONLY and position is not D and branch == d_target:
                    groups += (DBG,)
                if groups:
                    expected.append(_hit(ZAISHA, branch, position, groups))
            assert _of(result, ZAISHA) == expected
            assert [f for f in result.self_seat_flags if f.code == ZAISHA] == []


@pytest.mark.parametrize(
    ("text", "position"),
    [("甲寅 甲子 丙午 戊辰", M), ("甲寅 戊辰 丙午 戊子", H)],
    ids=["month", "hour"],
)
def test_zaisha_found_by_both_groups_is_one_hit(
    text: str, position: PillarPosition
) -> None:
    """年支寅與日支午同屬寅午戌 → 子，合併一筆並標年日同見。"""
    assert _of(_chart(text), ZAISHA) == [_hit(ZAISHA, "子", position, (YBG, DBG))]


def test_zaisha_is_never_in_the_core_set() -> None:
    for year_branch in range(12):
        for day_branch in range(12):
            target = _BRANCHES.index(_ZAISHA_BY_BRANCH[year_branch])
            result = _run(
                _with_branch(year_branch),
                _with_branch(target),
                _with_branch(day_branch),
                _with_branch(_BRANCHES.index(_ZAISHA_BY_BRANCH[day_branch])),
                shensha_set=ShenshaSet.CORE,
            )
            assert _of(result, ZAISHA) == []


def test_zaisha_has_no_self_seat_even_when_self_seat_counts() -> None:
    included = _chart(US2_15, shensha_self_seat=ShenshaSelfSeat.INCLUDE)
    assert _of(included, ZAISHA) == [
        _hit(ZAISHA, "子", Y, (DBG,)),
        _hit(ZAISHA, "午", H, (YBG,)),
    ]
    assert [f for f in included.self_seat_flags if f.code == ZAISHA] == []


# --- 3. US2 情境 ----------------------------------------------------------------------

US2_15: Final = "甲子 癸酉 甲寅 庚午"


def test_us2_scenario_15_zaisha_by_each_group() -> None:
    """US2 #15：年支子 → 午在時支；日支寅 → 子在年支；排在六厄之後。"""
    result = _chart(US2_15)
    assert _of(result, ZAISHA) == [
        _hit(ZAISHA, "子", Y, (DBG,)),
        _hit(ZAISHA, "午", H, (YBG,)),
    ]
    assert [(h.code, h.position) for h in result.hits][-3:] == [
        (LIUE, M),
        (ZAISHA, Y),
        (ZAISHA, H),
    ]


def test_us2_scenario_16_zaisha_only_by_the_day_branch() -> None:
    hits = _of(_chart("甲子 癸酉 甲寅 辛未"), ZAISHA)
    assert hits == [_hit(ZAISHA, "子", Y, (DBG,))]


def test_us2_scenario_18_year_only_keeps_the_hour_and_core_has_none() -> None:
    year_only = _chart(US2_15, sanhe_shensha_basis=YEAR_ONLY)
    assert _of(year_only, LIUE) == []
    assert _of(year_only, ZAISHA) == [_hit(ZAISHA, "午", H, (YBG,))]
    assert _of(_chart(US2_15, shensha_set=ShenshaSet.CORE), ZAISHA) == []


def test_zaisha_of_the_day_branch_only() -> None:
    """US7 #7：「只日」只剩日支查到的一筆。"""
    day_only = _chart(US2_15, sanhe_shensha_basis=DAY_ONLY)
    assert _of(day_only, ZAISHA) == [_hit(ZAISHA, "子", Y, (DBG,))]


US2_19: Final = "戊辰 丙辰 庚戌 己卯"
US2_20: Final = "丙子 壬辰 丁亥 壬寅"


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        # 年干戊 → 卯；日干庚 → 亥，原局沒有。通行表的戊 → 戌會落在日支。
        (US2_19, _hit(TIANGUAN, "卯", H, (YSG,), note_codes=(WU_NOTE,))),
        # 日干丁 → 寅；年干丙 → 巳，原局沒有。
        (US2_20, _hit(TIANGUAN, "寅", H, (DSG,), note_codes=(CLASSICAL_NOTE,))),
    ],
    ids=["us2-19", "us2-20"],
)
def test_us2_scenarios_19_and_20_tianguan(text: str, expected: ShenshaHit) -> None:
    assert _of(_chart(text), TIANGUAN) == [expected]


@pytest.mark.parametrize("text", [US2_19, US2_20], ids=["us2-19", "us2-20"])
def test_us2_scenarios_19_and_20_have_no_zaisha(text: str) -> None:
    assert _of(_chart(text), ZAISHA) == []


def test_a_tianguan_note_belongs_to_the_stem_that_found_the_branch() -> None:
    """年干丁 → 寅在時支，附註記；日干甲 → 未在月支，不附。"""
    assert _of(_chart("丁亥 丁未 甲子 丙寅"), TIANGUAN) == [
        _hit(TIANGUAN, "未", M, (DSG,)),
        _hit(TIANGUAN, "寅", H, (YSG,), note_codes=(CLASSICAL_NOTE,)),
    ]


def test_a_tianguan_found_by_both_stems_has_its_note_once() -> None:
    hits = _of(_chart("丁亥 丙午 丁丑 壬寅"), TIANGUAN)
    assert hits == [_hit(TIANGUAN, "寅", H, (YSG, DSG), note_codes=(CLASSICAL_NOTE,))]


# --- 4. 部分命盤 ----------------------------------------------------------------------

# In each chart the year branch finds one pillar and the day branch another. A rule that
# turns to the other pillar when its own is missing therefore finds something.
#: Chart, then what the year branch finds and what the day branch finds.
_PARTIAL: Final = {
    # 子（申子辰）→ 午在時支；丑（巳酉丑）→ 卯在月支。
    ZAISHA: ("甲子 丁卯 乙丑 壬午", {YBG: ("午", H), DBG: ("卯", M)}),
    # 子（申子辰）→ 卯在月支；未（亥卯未）→ 午在時支。
    LIUE: ("甲子 丁卯 乙未 壬午", {YBG: ("卯", M), DBG: ("午", H)}),
}


@pytest.mark.parametrize("code", [ZAISHA, LIUE], ids=str)
def test_either_branch_finds_a_pillar_of_the_partial_charts(code: ShenshaCode) -> None:
    text, found = _PARTIAL[code]
    for basis, group in ((YEAR_ONLY, YBG), (DAY_ONLY, DBG)):
        result = _chart(text, sanhe_shensha_basis=basis)
        assert _of(result, code) == [_hit(code, *found[group], (group,))]


@pytest.mark.parametrize("code", [ZAISHA, LIUE], ids=str)
@pytest.mark.parametrize(
    ("basis", "missing", "group"),
    [
        pytest.param(BOTH, Y, DBG, id="both-no-year-day_branch_finds"),
        pytest.param(BOTH, D, YBG, id="both-no-day-year_branch_finds"),
        pytest.param(YEAR_ONLY, Y, None, id="year_only-no-year-not_looked_up"),
        pytest.param(YEAR_ONLY, D, YBG, id="year_only-no-day-year_branch_finds"),
        pytest.param(DAY_ONLY, Y, DBG, id="day_only-no-year-day_branch_finds"),
        pytest.param(DAY_ONLY, D, None, id="day_only-no-day-not_looked_up"),
    ],
)
def test_a_missing_basis_pillar_is_not_replaced(
    basis: SanheShenshaBasis,
    missing: PillarPosition,
    group: SourceGroup | None,
    code: ShenshaCode,
) -> None:
    """Edge Cases「擴充神煞與部分命盤」：只用設定允許而且可判定的基準柱。"""
    text, found = _PARTIAL[code]
    result = _chart(text, missing=missing, sanhe_shensha_basis=basis)
    expected = [] if group is None else [_hit(code, *found[group], (group,))]
    assert _of(result, code) == expected
    assert [f for f in result.self_seat_flags if f.code == code] == []
    assert result.undetermined_positions == (missing,)
    assert result.basis_positions == tuple(p for p in (Y, M, D, H) if p is not missing)


def test_without_the_hour_the_other_pillars_are_still_looked_up() -> None:
    """US2 #15 缺時柱：年支的災煞仍成立，時柱標為不可判定。"""
    result = _chart(US2_15, missing=H)
    assert result.undetermined_positions == (H,)
    assert _of(result, LIUE) == [_hit(LIUE, "酉", M, (DBG,))]
    assert _of(result, ZAISHA) == [_hit(ZAISHA, "子", Y, (DBG,))]


def test_us5_scenario_1_zaisha_without_the_hour() -> None:
    """US5 #1（丙子 甲午 丙戌，時辰不詳）：日支戌 → 子在年支；年支子 → 午在月支。"""
    result = _chart("丙子 甲午 丙戌 戊子", missing=H)
    assert _of(result, ZAISHA) == [
        _hit(ZAISHA, "子", Y, (DBG,)),
        _hit(ZAISHA, "午", M, (YBG,)),
    ]
