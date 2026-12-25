"""T106a（FR-019、FR-040；SC-002；US7 #2、#7、#11；SPEC-003）：神煞替代設定。

來源：`專案素材/ba-zi-kai-fa-zi-liao-gui-ge-shu.md` v2.5.0 §6.7（羊刃取法、三合系神煞
基準、天德四仲月取法）、§11.1（羊刃、天德、三合系查法）、§18.1（示範命盤）；
spec US2 #1、US7 #2、#7、#11、FR-019、FR-040；data-model §1.8、§1.18、§2.15、§2.27。

預期值全部是字面量：
- 羊刃三種取法逐格從 §11.1、§6.7 抄成字串（天干甲至癸）：祿前一位「甲卯、乙辰、丙午、
  丁未、戊午、己未、庚酉、辛戌、壬子、癸丑」；帝旺說陽干同祿前一位（§11.1「陽干即帝旺
  位」），陰干「乙寅、丁巳、己巳、辛申、癸亥」；僅陽干說陰干無刃（以 `-` 表示）。
- 天德表逐格從 §11.1 抄成字串（月支子至亥）。
- 整盤命中依手算逐筆寫出（手算明細見各測試註解）；§18.1 依 spec US2 #1。
- 測試端的 `_gz`、`_with`、`_free` 只用來組出輸入干支，不計算任何預期值。

本檔使用的規則代碼與口徑已於 2026-12-21 定案（data-model §2.27）：
- 羊刃帝旺說 `SHENSHA_YANGREN_DIWANG`、僅陽干說 `SHENSHA_YANGREN_YANG_STEM_ONLY`；
  比照 `HIDDEN_STEMS_BOOK_<地支>`「標示實際查的表」，陽干在三種取法目標相同，代碼
  仍依所選取法。
- 三合系只取年支／只取日支不另立代碼，沿用 `SHENSHA_<CODE>`（查表不變，只改查哪
  一組；來源以 `source_groups` 標示，比照午未合化不論設定皆為
  `REL_BRANCH_SIX_COMBINATION`）。
- 天德「不取天德」在四仲月不輸出任何命中或旗標，因此不產生規則代碼；非四仲月沿用
  `SHENSHA_TIANDE_GUIREN`。
代碼依 data-model §0、§1（天干甲=0、地支子=0、甲子=0）。
"""

from __future__ import annotations

import dataclasses
from collections.abc import Collection
from typing import Final

import pytest

from hbof.bazi.domain.codes import (
    PillarPosition,
    SanheShenshaBasis,
    ShenshaBasis,
    ShenshaCode,
    ShenshaSelfSeat,
    ShenshaSet,
    SourceGroup,
    TiandeZhongyue,
    YangrenMethod,
)
from hbof.bazi.domain.models import (
    SelfSeatFlag,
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
C = ShenshaCode
CORE = ShenshaSet.CORE
YEAR_GROUP = SourceGroup.YEAR_BRANCH_GROUP
DAY_GROUP = SourceGroup.DAY_BRANCH_GROUP
DS, YB, DB, MB, DP = (
    ShenshaBasis.DAY_STEM,
    ShenshaBasis.YEAR_BRANCH,
    ShenshaBasis.DAY_BRANCH,
    ShenshaBasis.MONTH_BRANCH,
    ShenshaBasis.DAY_PILLAR,
)
LU_NEXT = YangrenMethod.LU_NEXT
DIWANG = YangrenMethod.DIWANG
YANG_STEM_ONLY = YangrenMethod.YANG_STEM_ONLY
YEAR_AND_DAY = SanheShenshaBasis.YEAR_AND_DAY
YEAR_ONLY = SanheShenshaBasis.YEAR_ONLY
DAY_ONLY = SanheShenshaBasis.DAY_ONLY
SWAP_BRANCH = TiandeZhongyue.SWAP_BRANCH
NOT_TAKEN = TiandeZhongyue.NOT_TAKEN

_STEMS: Final = "甲乙丙丁戊己庚辛壬癸"
_BRANCHES: Final = "子丑寅卯辰巳午未申酉戌亥"
_SANHE_CODES: Final = frozenset(
    {C.YIMA, C.TAOHUA, C.HUAGAI, C.JIANGXING, C.JIESHA, C.WANGSHEN}
)


# --- 輸入組裝（不計算預期值）


def _gz(stem: int, branch: int) -> GanZhi:
    index = next(i for i in range(60) if i % 10 == stem and i % 12 == branch)
    return GanZhi(stem=stem, branch=branch, index=index)


def _p(text: str) -> GanZhi:
    return _gz(_STEMS.index(text[0]), _BRANCHES.index(text[1]))


def _free(parity: int, avoid: Collection[int] = ()) -> int:
    """第一個指定陰陽、且不在 avoid 中的地支。"""
    return next(b for b in range(12) if b % 2 == parity and b not in avoid)


def _with(branch: int, avoid_stems: Collection[int] = ()) -> GanZhi:
    """以指定地支組柱，天干取第一個陰陽相符且不在 avoid_stems 中者。"""
    stem = next(s for s in range(10) if s % 2 == branch % 2 and s not in avoid_stems)
    return _gz(stem, branch)


def _run(
    year: GanZhi, month: GanZhi, day: GanZhi, hour: GanZhi, **changes: object
) -> ShenshaResult:
    changes.setdefault("shensha_set", CORE)
    settings = dataclasses.replace(DEFAULT_BAZI_SETTINGS, **changes)
    return build_shensha(year=year, month=month, day=day, hour=hour, settings=settings)


def _chart(text: str, **changes: object) -> ShenshaResult:
    year, month, day, hour = (_p(t) for t in text.split())
    return _run(year, month, day, hour, **changes)


def _target(
    stems: tuple[int, ...] = (), branches: tuple[int, ...] = ()
) -> ShenshaTarget:
    return ShenshaTarget(stems=stems, branches=branches, ganzhi_indices=())


def _hit(
    code: ShenshaCode,
    basis: ShenshaBasis,
    basis_position: PillarPosition,
    position: PillarPosition,
    target: ShenshaTarget,
    rule_code: str,
    *,
    source_groups: tuple[SourceGroup, ...] = (),
    is_self_seat: bool = False,
) -> ShenshaHit:
    return ShenshaHit(
        code=code,
        set=CORE,
        basis=basis,
        basis_position=basis_position,
        source_groups=source_groups,
        year_day_both=False,
        method_version=None,
        target=target,
        position=position,
        grounds=(ShenshaGround(basis=basis, target=target),),
        is_self_seat=is_self_seat,
        is_day_stem_hit=False,
        note_codes=(),
        rule_code=rule_code,
    )


def _flag(
    code: ShenshaCode, basis_position: PillarPosition, group: SourceGroup | None
) -> SelfSeatFlag:
    return SelfSeatFlag(
        code=code,
        set=CORE,
        basis_position=basis_position,
        source_group=group,
        method_version=None,
        rule_code=f"SHENSHA_{code.value.upper()}",
    )


def _of(result: ShenshaResult, code: ShenshaCode) -> list[ShenshaHit]:
    return [h for h in result.hits if h.code is code]


Summary = tuple[
    ShenshaCode,
    ShenshaBasis,
    PillarPosition | None,
    PillarPosition,
    tuple[SourceGroup, ...],
    bool,
    bool,
    str,
]


def _summary(result: ShenshaResult) -> list[Summary]:
    """整盤命中摘要：代碼、基準、基準柱、所在柱、來源組、年日同見、自坐、規則代碼。"""
    return [
        (
            h.code,
            h.basis,
            h.basis_position,
            h.position,
            h.source_groups,
            h.year_day_both,
            h.is_self_seat,
            h.rule_code,
        )
        for h in result.hits
    ]


# --- 羊刃三種取法（§6.7、§11.1；US7 #2；SC-002）

_YANGREN_TABLES: Final = (
    # 祿前一位（預設）：甲卯、乙辰、丙午、丁未、戊午、己未、庚酉、辛戌、壬子、癸丑
    (LU_NEXT, "卯辰午未午未酉戌子丑", "SHENSHA_YANGREN_LU_NEXT"),
    # 帝旺說：陽干即帝旺位；陰干乙寅、丁巳、己巳、辛申、癸亥
    (DIWANG, "卯寅午巳午巳酉申子亥", "SHENSHA_YANGREN_DIWANG"),
    # 僅陽干：陰干無刃
    (YANG_STEM_ONLY, "卯-午-午-酉-子-", "SHENSHA_YANGREN_YANG_STEM_ONLY"),
)
# 每個日干要擺入盤中的候選地支：祿前一位與帝旺說的目標（陽干兩者相同）。
_YANGREN_CANDIDATES: Final = (
    "卯",
    "辰寅",
    "午",
    "未巳",
    "午",
    "未巳",
    "酉",
    "戌申",
    "子",
    "丑亥",
)
_YANGREN_CASES: Final = [
    pytest.param(method, stem, targets[stem], rule, id=f"{method.value}-{_STEMS[stem]}")
    for method, targets, rule in _YANGREN_TABLES
    for stem in range(10)
]


@pytest.mark.parametrize(("method", "stem", "target_char", "rule_code"), _YANGREN_CASES)
def test_yangren_methods_table(
    method: YangrenMethod, stem: int, target_char: str, rule_code: str
) -> None:
    candidates = tuple(_BRANCHES.index(c) for c in _YANGREN_CANDIDATES[stem])
    filler = _with(_free(0, candidates))
    day = _gz(stem, _free(stem % 2, candidates))
    for branch in candidates:
        result = _run(filler, filler, day, _with(branch), yangren_method=method)
        if _BRANCHES[branch] == target_char:
            assert _of(result, C.YANGREN) == [
                _hit(C.YANGREN, DS, D, H, _target(branches=(branch,)), rule_code)
            ]
        else:
            assert _of(result, C.YANGREN) == []
    # 反例：四柱地支都不是候選。
    result = _run(filler, filler, day, filler, yangren_method=method)
    assert _of(result, C.YANGREN) == []


# 甲子 丙寅 乙丑 庚辰（手算）：
# - 日干乙：天乙子申 → 年支子；羊刃依取法（辰在時支、寅在月支）；文昌午、祿卯、金輿巳、
#   國印亥皆無。
# - 年支組子（申子辰）：驛馬寅 → 月支；華蓋辰 → 時支；將星子落年柱本身（自坐旗標）；
#   桃花酉、劫煞巳、亡神亥皆無。
# - 日支組丑（巳酉丑）：劫煞寅 → 月支；華蓋丑落日柱本身（自坐旗標）；驛馬亥、桃花午、
#   將星酉、亡神申皆無。
# - 年支子：孤辰寅 → 月支；紅鸞卯、天喜酉、寡宿戌皆無。
# - 月支寅：天德丁，四柱天干甲丙乙庚皆無；月德丙 → 月干；天醫丑 → 日支。
# - 日柱乙丑不是魁罡。
US7_2_CHART: Final = "甲子 丙寅 乙丑 庚辰"


def _us7_2_expected(yangren: list[Summary]) -> list[Summary]:
    return [
        (C.TIANYI_GUIREN, DS, D, Y, (), False, False, "SHENSHA_TIANYI_GUIREN"),
        *yangren,
        (C.YIMA, YB, Y, M, (YEAR_GROUP,), False, False, "SHENSHA_YIMA"),
        (C.HUAGAI, YB, Y, H, (YEAR_GROUP,), False, False, "SHENSHA_HUAGAI"),
        (C.JIESHA, DB, D, M, (DAY_GROUP,), False, False, "SHENSHA_JIESHA"),
        (C.GUCHEN, YB, Y, M, (), False, False, "SHENSHA_GUCHEN"),
        (C.YUEDE_GUIREN, MB, M, M, (), False, False, "SHENSHA_YUEDE_GUIREN"),
        (C.TIANYI_DOCTOR, MB, M, D, (), False, False, "SHENSHA_TIANYI_DOCTOR"),
    ]


US7_2_FLAGS: Final = (
    _flag(C.HUAGAI, D, DAY_GROUP),
    _flag(C.JIANGXING, Y, YEAR_GROUP),
)


def test_us7_2_default_lu_next_targets_chen() -> None:
    """預設對照組：祿前一位，乙刃在辰（時支）。"""
    result = _chart(US7_2_CHART)
    assert _summary(result) == _us7_2_expected(
        [(C.YANGREN, DS, D, H, (), False, False, "SHENSHA_YANGREN_LU_NEXT")]
    )
    assert _of(result, C.YANGREN)[0].target == _target(branches=(4,))
    assert result.self_seat_flags == US7_2_FLAGS


def test_us7_2_diwang_targets_yin() -> None:
    """帝旺說：乙刃在寅（月支）；其餘神煞不變。"""
    result = _chart(US7_2_CHART, yangren_method=DIWANG)
    assert _summary(result) == _us7_2_expected(
        [(C.YANGREN, DS, D, M, (), False, False, "SHENSHA_YANGREN_DIWANG")]
    )
    assert _of(result, C.YANGREN)[0].target == _target(branches=(2,))
    assert result.self_seat_flags == US7_2_FLAGS


def test_us7_2_yang_stem_only_lists_none() -> None:
    """僅陽干：乙無刃，不列羊刃；其餘神煞不變。"""
    result = _chart(US7_2_CHART, yangren_method=YANG_STEM_ONLY)
    assert _summary(result) == _us7_2_expected([])
    assert result.self_seat_flags == US7_2_FLAGS


# --- 三合系神煞基準（§6.7、§11.1；US7 #7；SPEC-003 day_only）

# §18.1 示範命盤 庚午 辛巳 庚辰 辛巳（spec US2 #1）：
# - 年支組午（寅午戌）：亡神巳 → 月支、時支；將星午只落年柱本身（年支自坐將星）。
# - 日支組辰（申子辰）：劫煞巳 → 月支、時支；華蓋辰只落日柱本身（日支自坐華蓋）。
# - 非三合系命中：國印辰（日）、寡宿辰（日）、天德辛（月、時）、
#   月德庚（年、日，日上見）、天醫辰（日）、魁罡庚辰（日）。
DEMO: Final = "庚午 辛巳 庚辰 辛巳"
_DEMO_NON_SANHE: Final[tuple[tuple[ShenshaCode, PillarPosition], ...]] = (
    (C.GUOYIN_GUIREN, D),
    (C.GUASU, D),
    (C.TIANDE_GUIREN, M),
    (C.TIANDE_GUIREN, H),
    (C.YUEDE_GUIREN, Y),
    (C.YUEDE_GUIREN, D),
    (C.TIANYI_DOCTOR, D),
    (C.KUIGANG, D),
)
_DEMO_WANGSHEN: Final = [
    (C.WANGSHEN, YB, Y, M, (YEAR_GROUP,), False, False, "SHENSHA_WANGSHEN"),
    (C.WANGSHEN, YB, Y, H, (YEAR_GROUP,), False, False, "SHENSHA_WANGSHEN"),
]
_DEMO_JIESHA: Final = [
    (C.JIESHA, DB, D, M, (DAY_GROUP,), False, False, "SHENSHA_JIESHA"),
    (C.JIESHA, DB, D, H, (DAY_GROUP,), False, False, "SHENSHA_JIESHA"),
]


def _sanhe_summary(result: ShenshaResult) -> list[Summary]:
    return [s for s in _summary(result) if s[0] in _SANHE_CODES]


def _non_sanhe(result: ShenshaResult) -> list[tuple[ShenshaCode, PillarPosition]]:
    return [(h.code, h.position) for h in result.hits if h.code not in _SANHE_CODES]


def test_us7_7_demo_default_year_and_day() -> None:
    """預設對照組：年日兩者並取，兩組皆查並分別標來源。"""
    result = _chart(DEMO)
    assert _sanhe_summary(result) == [*_DEMO_JIESHA, *_DEMO_WANGSHEN]
    assert result.self_seat_flags == (
        _flag(C.HUAGAI, D, DAY_GROUP),
        _flag(C.JIANGXING, Y, YEAR_GROUP),
    )
    assert _non_sanhe(result) == list(_DEMO_NON_SANHE)


def test_us7_7_demo_year_only() -> None:
    """只取年支：只剩年支組的亡神與年支自坐將星；非三合系神煞不變。"""
    result = _chart(DEMO, sanhe_shensha_basis=YEAR_ONLY)
    assert _sanhe_summary(result) == _DEMO_WANGSHEN
    assert result.self_seat_flags == (_flag(C.JIANGXING, Y, YEAR_GROUP),)
    assert _non_sanhe(result) == list(_DEMO_NON_SANHE)


def test_demo_day_only() -> None:
    """只取日支（SPEC-003）：只剩日支組的劫煞與日支自坐華蓋；非三合系神煞不變。"""
    result = _chart(DEMO, sanhe_shensha_basis=DAY_ONLY)
    assert _sanhe_summary(result) == _DEMO_JIESHA
    assert result.self_seat_flags == (_flag(C.HUAGAI, D, DAY_GROUP),)
    assert _non_sanhe(result) == list(_DEMO_NON_SANHE)


# 庚午 辛巳 甲戌 甲子：年支午、日支戌同屬寅午戌，三合系目標相同——
# 驛馬申、桃花卯、劫煞亥皆無；華蓋戌在日支；將星午在年支；亡神巳在月支。
# 年支組：華蓋 → 日柱；將星落年柱本身（自坐）；亡神 → 月柱。
# 日支組：將星 → 年柱；華蓋落日柱本身（自坐）；亡神 → 月柱。
MERGE: Final = "庚午 辛巳 甲戌 甲子"


def test_merge_chart_default_year_day_both() -> None:
    """預設對照組：兩組同見月支亡神，合併一筆並標年日同見。"""
    result = _chart(MERGE)
    assert _sanhe_summary(result) == [
        (C.HUAGAI, YB, Y, D, (YEAR_GROUP,), False, False, "SHENSHA_HUAGAI"),
        (C.JIANGXING, DB, D, Y, (DAY_GROUP,), False, False, "SHENSHA_JIANGXING"),
        (
            C.WANGSHEN,
            YB,
            Y,
            M,
            (YEAR_GROUP, DAY_GROUP),
            True,
            False,
            "SHENSHA_WANGSHEN",
        ),
    ]


def test_merge_chart_year_only_no_year_day_both() -> None:
    """只取年支：亡神只由年支組查得，不標年日同見；只輸出年支自坐將星。"""
    result = _chart(MERGE, sanhe_shensha_basis=YEAR_ONLY)
    xu, si = _target(branches=(10,)), _target(branches=(5,))
    assert [h for h in result.hits if h.code in _SANHE_CODES] == [
        _hit(C.HUAGAI, YB, Y, D, xu, "SHENSHA_HUAGAI", source_groups=(YEAR_GROUP,)),
        _hit(C.WANGSHEN, YB, Y, M, si, "SHENSHA_WANGSHEN", source_groups=(YEAR_GROUP,)),
    ]
    assert result.self_seat_flags == (_flag(C.JIANGXING, Y, YEAR_GROUP),)


def test_merge_chart_day_only_no_year_day_both() -> None:
    """只取日支：亡神只由日支組查得，不標年日同見；只輸出日支自坐華蓋。"""
    result = _chart(MERGE, sanhe_shensha_basis=DAY_ONLY)
    wu, si = _target(branches=(6,)), _target(branches=(5,))
    assert [h for h in result.hits if h.code in _SANHE_CODES] == [
        _hit(
            C.JIANGXING, DB, D, Y, wu, "SHENSHA_JIANGXING", source_groups=(DAY_GROUP,)
        ),
        _hit(C.WANGSHEN, DB, D, M, si, "SHENSHA_WANGSHEN", source_groups=(DAY_GROUP,)),
    ]
    assert result.self_seat_flags == (_flag(C.HUAGAI, D, DAY_GROUP),)


def test_merge_chart_year_only_include_self_seat() -> None:
    """只取年支＋計入自坐：年柱將星只由年支組計入，不與日支組合併。"""
    result = _chart(
        MERGE,
        sanhe_shensha_basis=YEAR_ONLY,
        shensha_self_seat=ShenshaSelfSeat.INCLUDE,
    )
    assert _sanhe_summary(result) == [
        (C.HUAGAI, YB, Y, D, (YEAR_GROUP,), False, False, "SHENSHA_HUAGAI"),
        (C.JIANGXING, YB, Y, Y, (YEAR_GROUP,), False, True, "SHENSHA_JIANGXING"),
        (C.WANGSHEN, YB, Y, M, (YEAR_GROUP,), False, False, "SHENSHA_WANGSHEN"),
    ]
    assert result.self_seat_flags == (_flag(C.JIANGXING, Y, YEAR_GROUP),)


def test_merge_chart_day_only_include_self_seat() -> None:
    """只取日支＋計入自坐：日柱華蓋只由日支組計入，不與年支組合併。"""
    result = _chart(
        MERGE,
        sanhe_shensha_basis=DAY_ONLY,
        shensha_self_seat=ShenshaSelfSeat.INCLUDE,
    )
    assert _sanhe_summary(result) == [
        (C.HUAGAI, DB, D, D, (DAY_GROUP,), False, True, "SHENSHA_HUAGAI"),
        (C.JIANGXING, DB, D, Y, (DAY_GROUP,), False, False, "SHENSHA_JIANGXING"),
        (C.WANGSHEN, DB, D, M, (DAY_GROUP,), False, False, "SHENSHA_WANGSHEN"),
    ]
    assert result.self_seat_flags == (_flag(C.HUAGAI, D, DAY_GROUP),)


@pytest.mark.parametrize(
    ("basis", "excluded_group"),
    [
        pytest.param(YEAR_ONLY, DAY_GROUP, id="year_only"),
        pytest.param(DAY_ONLY, YEAR_GROUP, id="day_only"),
    ],
)
@pytest.mark.parametrize("year_branch", range(12), ids=list(_BRANCHES))
def test_sanhe_single_basis_never_uses_other_group(
    basis: SanheShenshaBasis, excluded_group: SourceGroup, year_branch: int
) -> None:
    """年支×日支 144 種組合：另一組不產生命中、不產生自坐旗標，也不標年日同見。"""
    for day_branch in range(12):
        result = _run(
            _with(year_branch),
            _with(2),
            _with(day_branch),
            _with(year_branch),
            sanhe_shensha_basis=basis,
            shensha_self_seat=ShenshaSelfSeat.INCLUDE,
        )
        for hit in result.hits:
            assert excluded_group not in hit.source_groups
            assert not hit.year_day_both
        for flag in result.self_seat_flags:
            assert flag.source_group is not excluded_group


# --- 天德四仲月取法（§6.7、§11.1；US7 #11；SC-002）

# 月支子至亥：子巳、丑庚、寅丁、卯申、辰壬、巳辛、午亥、未甲、申癸、酉寅、戌丙、亥乙
_TIANDE: Final = "巳庚丁申壬辛亥甲癸寅丙乙"
_ZHONGYUE: Final = frozenset({0, 3, 6, 9})  # 子、卯、午、酉


@pytest.mark.parametrize("month_branch", range(12), ids=list(_BRANCHES))
def test_tiande_not_taken_by_month(month_branch: int) -> None:
    """不取天德：四仲月目標在盤中也不輸出；其他八個月與換支版相同。"""
    target_char = _TIANDE[month_branch]
    month = _with(month_branch)
    if target_char in _STEMS:
        stem = _STEMS.index(target_char)
        filler = _with(0, (stem,))
        month = _with(month_branch, (stem,))
        hit_pillar = _gz(stem, _free(stem % 2))
        target = _target(stems=(stem,))
        rule_code = "SHENSHA_TIANDE_GUIREN"
    else:
        branch = _BRANCHES.index(target_char)
        filler = _with(_free(0, (branch,)))
        hit_pillar = _with(branch)
        target = _target(branches=(branch,))
        rule_code = "SHENSHA_TIANDE_GUIREN_SWAP_BRANCH"
    for setting in (SWAP_BRANCH, NOT_TAKEN):
        result = _run(filler, month, filler, hit_pillar, tiande_zhongyue=setting)
        if setting is NOT_TAKEN and month_branch in _ZHONGYUE:
            assert _of(result, C.TIANDE_GUIREN) == []
        else:
            assert _of(result, C.TIANDE_GUIREN) == [
                _hit(C.TIANDE_GUIREN, MB, M, H, target, rule_code)
            ]
        assert [f for f in result.self_seat_flags if f.code is C.TIANDE_GUIREN] == []


# 甲子 丁卯 丙寅 丙申（手算）：
# - 日干丙：文昌申 → 時支；天乙亥酉、祿巳、羊刃午、金輿未、國印丑皆無。
# - 年支組子（申子辰）：驛馬寅 → 日支；將星子落年柱本身（自坐旗標）；桃花酉、華蓋辰、
#   劫煞巳、亡神亥皆無。
# - 日支組寅（寅午戌）：驛馬申 → 時支；桃花卯 → 月支；華蓋戌、將星午、劫煞亥、亡神巳
#   皆無。
# - 年支子：紅鸞卯 → 月支；孤辰寅 → 日支；天喜酉、寡宿戌皆無。
# - 月支卯：天德換支版申 → 時支；月德甲 → 年干；天醫寅 → 日支。
# - 日柱丙寅不是魁罡。
US7_11_CHART: Final = "甲子 丁卯 丙寅 丙申"
_US7_11_TIANDE: Final = (
    C.TIANDE_GUIREN,
    MB,
    M,
    H,
    (),
    False,
    False,
    "SHENSHA_TIANDE_GUIREN_SWAP_BRANCH",
)


def _us7_11_expected(tiande: list[Summary]) -> list[Summary]:
    return [
        (C.WENCHANG_GUIREN, DS, D, H, (), False, False, "SHENSHA_WENCHANG_GUIREN"),
        (C.YIMA, YB, Y, D, (YEAR_GROUP,), False, False, "SHENSHA_YIMA"),
        (C.YIMA, DB, D, H, (DAY_GROUP,), False, False, "SHENSHA_YIMA"),
        (C.TAOHUA, DB, D, M, (DAY_GROUP,), False, False, "SHENSHA_TAOHUA"),
        (C.HONGLUAN, YB, Y, M, (), False, False, "SHENSHA_HONGLUAN"),
        (C.GUCHEN, YB, Y, D, (), False, False, "SHENSHA_GUCHEN"),
        *tiande,
        (C.YUEDE_GUIREN, MB, M, Y, (), False, False, "SHENSHA_YUEDE_GUIREN"),
        (C.TIANYI_DOCTOR, MB, M, D, (), False, False, "SHENSHA_TIANYI_DOCTOR"),
    ]


def test_us7_11_default_swap_branch() -> None:
    """預設對照組：卯月見申，天德成立於時柱。"""
    result = _chart(US7_11_CHART)
    assert _summary(result) == _us7_11_expected([_US7_11_TIANDE])
    assert result.self_seat_flags == (_flag(C.JIANGXING, Y, YEAR_GROUP),)


def test_us7_11_not_taken() -> None:
    """不取天德：不輸出天德命中或天德自坐旗標，其餘神煞不變。"""
    result = _chart(US7_11_CHART, tiande_zhongyue=NOT_TAKEN)
    assert _summary(result) == _us7_11_expected([])
    assert result.self_seat_flags == (_flag(C.JIANGXING, Y, YEAR_GROUP),)


@pytest.mark.parametrize("setting", [SWAP_BRANCH, NOT_TAKEN], ids=lambda s: s.value)
def test_us7_11_non_zhongyue_demo_same_for_both(setting: TiandeZhongyue) -> None:
    """§18.1 巳月不是四仲月：兩種設定的天德皆為月干、時干辛。"""
    result = _chart(DEMO, tiande_zhongyue=setting)
    xin = _target(stems=(7,))
    assert _of(result, C.TIANDE_GUIREN) == [
        _hit(C.TIANDE_GUIREN, MB, M, M, xin, "SHENSHA_TIANDE_GUIREN"),
        _hit(C.TIANDE_GUIREN, MB, M, H, xin, "SHENSHA_TIANDE_GUIREN"),
    ]
