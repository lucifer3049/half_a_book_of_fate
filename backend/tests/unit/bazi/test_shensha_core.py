"""T063（FR-019、FR-024、FR-040、FR-044；SC-002；US2 #1；US7 #11 預設部分）。

來源：`專案素材/ba-zi-kai-fa-zi-liao-gui-ge-shu.md` v2.5.0 §11.1（核心集查法）、
§18.1（示範命盤）；spec US2 #1、US7 #11；data-model §1.8、§2.15。

預期值全部是字面量：
- 查法表逐格從 §11.1 抄成字串（天干甲至癸、地支子至亥）；天喜表依 §11.1「紅鸞的
  對沖支」逐格手寫；孤辰、寡宿依 §11.1 三會分組逐支手寫。
- §18.1 的命中與自坐旗標依 spec US2 #1 逐筆手寫。
- 參數化只選取表格的格子；測試端的 `_gz`、`_with`、`_free` 只用來組出輸入干支
  （挑一個不含目標的地支或天干），不計算任何預期值。

本檔自訂、規格未明而由實作定案的部分（待負責人確認）：
- `rule_code` 為 `SHENSHA_<神煞代碼大寫>`；有查法版本者加後綴：羊刃
  `SHENSHA_YANGREN_LU_NEXT`、天德四仲月換支版 `SHENSHA_TIANDE_GUIREN_SWAP_BRANCH`。
- 命中依 `ShenshaCode` 定義順序、再依柱位（年月日時）排序；自坐旗標依神煞代碼、
  基準柱、來源組排序。
- 一般命中的 `grounds` 為一筆（基準、目標）；`target` 為查得的全部目標。
- 三合系兩組同柱合併時 `basis` 取年支、`basis_position` 取年柱，`grounds` 列兩筆。
代碼依 data-model §0、§1（天干甲=0、地支子=0、甲子=0）。
"""

from __future__ import annotations

import dataclasses
from collections.abc import Collection
from typing import Final

import pytest

from hbof.bazi.domain.codes import (
    LabelCode,
    PillarPosition,
    ShenshaBasis,
    ShenshaCode,
    ShenshaSelfSeat,
    ShenshaSet,
    SourceGroup,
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

_STEMS: Final = "甲乙丙丁戊己庚辛壬癸"
_BRANCHES: Final = "子丑寅卯辰巳午未申酉戌亥"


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


def _bs(chars: str) -> tuple[int, ...]:
    return tuple(_BRANCHES.index(c) for c in chars)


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
    stems: tuple[int, ...] = (),
    branches: tuple[int, ...] = (),
    ganzhi: tuple[int, ...] = (),
) -> ShenshaTarget:
    return ShenshaTarget(stems=stems, branches=branches, ganzhi_indices=ganzhi)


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
    is_day_stem_hit: bool = False,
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
        is_day_stem_hit=is_day_stem_hit,
        note_codes=(),
        rule_code=rule_code,
    )


def _of(result: ShenshaResult, code: ShenshaCode) -> list[ShenshaHit]:
    return [h for h in result.hits if h.code is code]


def _flags_of(result: ShenshaResult, code: ShenshaCode) -> list[SelfSeatFlag]:
    return [f for f in result.self_seat_flags if f.code is code]


# --- §18.1 示範命盤（US2 #1）

DEMO: Final = "庚午 辛巳 庚辰 辛巳"

DS, YB, DB, MB, DP = (
    ShenshaBasis.DAY_STEM,
    ShenshaBasis.YEAR_BRANCH,
    ShenshaBasis.DAY_BRANCH,
    ShenshaBasis.MONTH_BRANCH,
    ShenshaBasis.DAY_PILLAR,
)

# 辰=4、巳=5、午=6；庚=6、辛=7；庚辰=16。
DEMO_CORE_HITS: Final = (
    # 國印貴人：日干庚 → 辰；日支。
    _hit(C.GUOYIN_GUIREN, DS, D, D, _target(branches=(4,)), "SHENSHA_GUOYIN_GUIREN"),
    # 劫煞：日支組，辰（申子辰）→ 巳；月支、時支。
    _hit(
        C.JIESHA,
        DB,
        D,
        M,
        _target(branches=(5,)),
        "SHENSHA_JIESHA",
        source_groups=(DAY_GROUP,),
    ),
    _hit(
        C.JIESHA,
        DB,
        D,
        H,
        _target(branches=(5,)),
        "SHENSHA_JIESHA",
        source_groups=(DAY_GROUP,),
    ),
    # 亡神：年支組，午（寅午戌）→ 巳；月支、時支。
    _hit(
        C.WANGSHEN,
        YB,
        Y,
        M,
        _target(branches=(5,)),
        "SHENSHA_WANGSHEN",
        source_groups=(YEAR_GROUP,),
    ),
    _hit(
        C.WANGSHEN,
        YB,
        Y,
        H,
        _target(branches=(5,)),
        "SHENSHA_WANGSHEN",
        source_groups=(YEAR_GROUP,),
    ),
    # 寡宿：年支午（巳午未）→ 辰；日支。
    _hit(C.GUASU, YB, Y, D, _target(branches=(4,)), "SHENSHA_GUASU"),
    # 天德貴人：月支巳 → 辛；月干、時干。
    _hit(C.TIANDE_GUIREN, MB, M, M, _target(stems=(7,)), "SHENSHA_TIANDE_GUIREN"),
    _hit(C.TIANDE_GUIREN, MB, M, H, _target(stems=(7,)), "SHENSHA_TIANDE_GUIREN"),
    # 月德貴人：月支巳（巳酉丑）→ 庚；年干、日干，日干命中「日上見」。
    _hit(C.YUEDE_GUIREN, MB, M, Y, _target(stems=(6,)), "SHENSHA_YUEDE_GUIREN"),
    _hit(
        C.YUEDE_GUIREN,
        MB,
        M,
        D,
        _target(stems=(6,)),
        "SHENSHA_YUEDE_GUIREN",
        is_day_stem_hit=True,
    ),
    # 天醫：月支巳 → 辰；日支。
    _hit(C.TIANYI_DOCTOR, MB, M, D, _target(branches=(4,)), "SHENSHA_TIANYI_DOCTOR"),
    # 魁罡：日柱庚辰。
    _hit(C.KUIGANG, DP, D, D, _target(ganzhi=(16,)), "SHENSHA_KUIGANG"),
)

DEMO_FLAGS: Final = (
    # 日支組查華蓋得辰，只落在日柱本身。
    SelfSeatFlag(
        code=C.HUAGAI,
        set=CORE,
        basis_position=D,
        source_group=DAY_GROUP,
        method_version=None,
        rule_code="SHENSHA_HUAGAI",
    ),
    # 年支組查將星得午，只落在年柱本身。
    SelfSeatFlag(
        code=C.JIANGXING,
        set=CORE,
        basis_position=Y,
        source_group=YEAR_GROUP,
        method_version=None,
        rule_code="SHENSHA_JIANGXING",
    ),
)


def test_demo_core_hits_and_flags() -> None:
    result = _chart(DEMO)
    assert result.set is CORE
    assert result.basis_positions == (Y, M, D, H)
    assert result.undetermined_positions == ()
    assert result.label_code is LabelCode.TRADITIONAL_TERM
    assert result.hits == DEMO_CORE_HITS
    assert result.self_seat_flags == DEMO_FLAGS


def test_demo_core_established_codes_are_exactly_eight() -> None:
    result = _chart(DEMO)
    assert {h.code for h in result.hits} == {
        C.TIANDE_GUIREN,
        C.YUEDE_GUIREN,
        C.GUOYIN_GUIREN,
        C.TIANYI_DOCTOR,
        C.GUASU,
        C.KUIGANG,
        C.JIESHA,
        C.WANGSHEN,
    }
    # US2 #1 列明不成立者（含兩個只有自坐旗標的將星、華蓋）。
    for code in (
        C.TIANYI_GUIREN,
        C.WENCHANG_GUIREN,
        C.LUSHEN,
        C.YANGREN,
        C.JINYU,
        C.YIMA,
        C.TAOHUA,
        C.HUAGAI,
        C.JIANGXING,
        C.HONGLUAN,
        C.TIANXI,
        C.GUCHEN,
    ):
        assert _of(result, code) == []
    # 本盤沒有「年日同見」合併項。
    assert not any(h.year_day_both for h in result.hits)


def test_demo_self_seat_include() -> None:
    """SC-002：將星、華蓋自坐計入口徑（SPEC-003）；其餘不變，旗標仍輸出。"""
    result = _chart(DEMO, shensha_self_seat=ShenshaSelfSeat.INCLUDE)
    huagai = _hit(
        C.HUAGAI,
        DB,
        D,
        D,
        _target(branches=(4,)),
        "SHENSHA_HUAGAI",
        source_groups=(DAY_GROUP,),
        is_self_seat=True,
    )
    jiangxing = _hit(
        C.JIANGXING,
        YB,
        Y,
        Y,
        _target(branches=(6,)),
        "SHENSHA_JIANGXING",
        source_groups=(YEAR_GROUP,),
        is_self_seat=True,
    )
    expected = (DEMO_CORE_HITS[0], huagai, jiangxing, *DEMO_CORE_HITS[1:])
    assert result.hits == expected
    assert result.self_seat_flags == DEMO_FLAGS


# --- 以日干查（§11.1）：查四柱地支，含日支

_DAY_STEM_TABLES: Final = (
    (
        C.TIANYI_GUIREN,
        (
            "丑未",
            "子申",
            "亥酉",
            "亥酉",
            "丑未",
            "子申",
            "丑未",
            "午寅",
            "卯巳",
            "卯巳",
        ),
        "SHENSHA_TIANYI_GUIREN",
    ),
    (C.WENCHANG_GUIREN, tuple("巳午申酉申酉亥子寅卯"), "SHENSHA_WENCHANG_GUIREN"),
    (C.LUSHEN, tuple("寅卯巳午巳午申酉亥子"), "SHENSHA_LUSHEN"),
    # 羊刃預設「祿前一位」。
    (C.YANGREN, tuple("卯辰午未午未酉戌子丑"), "SHENSHA_YANGREN_LU_NEXT"),
    (C.JINYU, tuple("辰巳未申未申戌亥丑寅"), "SHENSHA_JINYU"),
    (C.GUOYIN_GUIREN, tuple("戌亥丑寅丑寅辰巳未申"), "SHENSHA_GUOYIN_GUIREN"),
)
_DAY_STEM_CASES: Final = [
    pytest.param(code, stem, targets, rule, id=f"{code.value}-{_STEMS[stem]}")
    for code, table, rule in _DAY_STEM_TABLES
    for stem, targets in enumerate(table)
]


@pytest.mark.parametrize(("code", "stem", "targets", "rule_code"), _DAY_STEM_CASES)
def test_day_stem_items(
    code: ShenshaCode, stem: int, targets: str, rule_code: str
) -> None:
    branches = _bs(targets)
    filler = _with(_free(0, branches))
    day = _gz(stem, _free(stem % 2, branches))
    target = _target(branches=branches)
    for branch in branches:
        result = _run(filler, filler, day, _with(branch))
        assert _of(result, code) == [_hit(code, DS, D, H, target, rule_code)]
    # 反例：四柱地支都不是目標。
    assert _of(_run(filler, filler, day, filler), code) == []


def test_day_stem_item_hits_own_day_branch() -> None:
    """日干系查四柱含日支：日支命中屬一般命中，不是自坐（FR-019）。"""
    # 甲午 丙寅 庚辰 丙子：庚 → 國印辰，只在日支。
    result = _chart("甲午 丙寅 庚辰 丙子")
    assert _of(result, C.GUOYIN_GUIREN) == [
        _hit(C.GUOYIN_GUIREN, DS, D, D, _target(branches=(4,)), "SHENSHA_GUOYIN_GUIREN")
    ]
    assert _flags_of(result, C.GUOYIN_GUIREN) == []


def test_yangren_default_is_lu_next_for_yin_stem() -> None:
    """預設祿前一位：乙刃在辰，不在寅（帝旺說）。"""
    # 甲子 丙寅 乙丑 甲申：寅在月支、無辰。
    assert _of(_chart("甲子 丙寅 乙丑 甲申"), C.YANGREN) == []
    # 甲子 丙寅 乙丑 庚辰：辰在時支。
    assert _of(_chart("甲子 丙寅 乙丑 庚辰"), C.YANGREN) == [
        _hit(C.YANGREN, DS, D, H, _target(branches=(4,)), "SHENSHA_YANGREN_LU_NEXT")
    ]


# --- 以年／日支查三合系（§11.1）：查其餘三柱，基準柱本身為自坐

_SANHE_GROUPS: Final = ("申子辰", "寅午戌", "巳酉丑", "亥卯未")
_SANHE_TABLES: Final = (
    (C.YIMA, "寅申亥巳", "SHENSHA_YIMA"),
    (C.TAOHUA, "酉卯午子", "SHENSHA_TAOHUA"),
    (C.HUAGAI, "辰戌丑未", "SHENSHA_HUAGAI"),
    (C.JIANGXING, "子午酉卯", "SHENSHA_JIANGXING"),
    (C.JIESHA, "巳亥寅申", "SHENSHA_JIESHA"),
    (C.WANGSHEN, "亥巳申寅", "SHENSHA_WANGSHEN"),
)
_SANHE_CASES: Final = [
    pytest.param(
        code,
        basis_char,
        targets[next(i for i, g in enumerate(_SANHE_GROUPS) if basis_char in g)],
        rule,
        group,
        id=f"{code.value}-{basis_char}-{group.value}",
    )
    for code, targets, rule in _SANHE_TABLES
    for basis_char in _BRANCHES
    for group in (YEAR_GROUP, DAY_GROUP)
]


@pytest.mark.parametrize(
    ("code", "basis_char", "target_char", "rule_code", "group"), _SANHE_CASES
)
def test_sanhe_items(
    code: ShenshaCode,
    basis_char: str,
    target_char: str,
    rule_code: str,
    group: SourceGroup,
) -> None:
    basis_branch = _BRANCHES.index(basis_char)
    target_branch = _BRANCHES.index(target_char)
    filler = _with(_free(0, (target_branch,)))
    basis_pillar = _with(basis_branch)
    if group is YEAR_GROUP:
        year, day, basis, basis_position = basis_pillar, filler, YB, Y
    else:
        year, day, basis, basis_position = filler, basis_pillar, DB, D
    ground = ShenshaGround(basis=basis, target=_target(branches=(target_branch,)))
    expected_flags = (
        [SelfSeatFlag(code, CORE, basis_position, group, None, rule_code)]
        if target_branch == basis_branch
        else []
    )

    def group_hits(result: ShenshaResult) -> list[PillarPosition]:
        hits = [h for h in _of(result, code) if group in h.source_groups]
        assert all(ground in h.grounds and h.rule_code == rule_code for h in hits)
        return [h.position for h in hits]

    def group_flags(result: ShenshaResult) -> list[SelfSeatFlag]:
        return [f for f in _flags_of(result, code) if f.source_group is group]

    positive = _run(year, filler, day, _with(target_branch))
    assert group_hits(positive) == [H]
    assert group_flags(positive) == expected_flags
    negative = _run(year, filler, day, filler)
    assert group_hits(negative) == []
    assert group_flags(negative) == expected_flags


def test_sanhe_year_day_both_merged_and_groups_independent() -> None:
    """年午、日戌同屬寅午戌：同柱兩組合併並標年日同見；各組只排除自己的基準柱。"""
    result = _chart("庚午 辛巳 甲戌 甲子")
    sanhe = [
        h
        for h in result.hits
        if h.code in {C.YIMA, C.TAOHUA, C.HUAGAI, C.JIANGXING, C.JIESHA, C.WANGSHEN}
    ]
    xu, wu, si = (
        _target(branches=(10,)),
        _target(branches=(6,)),
        _target(branches=(5,)),
    )
    assert sanhe == [
        # 年支組查華蓋得戌，見日支（日柱不是年支組的基準柱）。
        _hit(C.HUAGAI, YB, Y, D, xu, "SHENSHA_HUAGAI", source_groups=(YEAR_GROUP,)),
        # 日支組查將星得午，見年支。
        _hit(
            C.JIANGXING, DB, D, Y, wu, "SHENSHA_JIANGXING", source_groups=(DAY_GROUP,)
        ),
        # 兩組查亡神皆得巳，同見月支 → 合併一筆。
        ShenshaHit(
            code=C.WANGSHEN,
            set=CORE,
            basis=YB,
            basis_position=Y,
            source_groups=(YEAR_GROUP, DAY_GROUP),
            year_day_both=True,
            method_version=None,
            target=si,
            position=M,
            grounds=(ShenshaGround(YB, si), ShenshaGround(DB, si)),
            is_self_seat=False,
            is_day_stem_hit=False,
            note_codes=(),
            rule_code="SHENSHA_WANGSHEN",
        ),
    ]
    assert [f for f in result.self_seat_flags if f.code in {C.HUAGAI, C.JIANGXING}] == [
        SelfSeatFlag(C.HUAGAI, CORE, D, DAY_GROUP, None, "SHENSHA_HUAGAI"),
        SelfSeatFlag(C.JIANGXING, CORE, Y, YEAR_GROUP, None, "SHENSHA_JIANGXING"),
    ]


def test_sanhe_same_branch_each_group_sees_the_other_basis() -> None:
    """年支子、日支子：將星子在各自組內是自坐，在另一組則命中對方柱。"""
    result = _chart("甲子 丙寅 丙子 戊子")
    zi = _target(branches=(0,))
    # 時支子同時被兩組查到 → 合併；年柱由日支組命中；日柱由年支組命中。
    assert [
        (h.position, h.source_groups, h.year_day_both) for h in _of(result, C.JIANGXING)
    ] == [
        (Y, (DAY_GROUP,), False),
        (D, (YEAR_GROUP,), False),
        (H, (YEAR_GROUP, DAY_GROUP), True),
    ]
    assert all(
        ShenshaGround(YB, zi) in h.grounds or ShenshaGround(DB, zi) in h.grounds
        for h in _of(result, C.JIANGXING)
    )
    assert _flags_of(result, C.JIANGXING) == [
        SelfSeatFlag(C.JIANGXING, CORE, Y, YEAR_GROUP, None, "SHENSHA_JIANGXING"),
        SelfSeatFlag(C.JIANGXING, CORE, D, DAY_GROUP, None, "SHENSHA_JIANGXING"),
    ]


def test_sanhe_include_merges_self_seat_with_other_group() -> None:
    """計入自坐：自坐命中與另一組同柱命中合併一筆，標年日同見與自坐。"""
    result = _chart("庚午 辛巳 甲戌 甲子", shensha_self_seat=ShenshaSelfSeat.INCLUDE)
    huagai = _of(result, C.HUAGAI)
    jiangxing = _of(result, C.JIANGXING)
    assert [
        (h.position, h.source_groups, h.year_day_both, h.is_self_seat) for h in huagai
    ] == [(D, (YEAR_GROUP, DAY_GROUP), True, True)]
    assert [
        (h.position, h.source_groups, h.year_day_both, h.is_self_seat)
        for h in jiangxing
    ] == [(Y, (YEAR_GROUP, DAY_GROUP), True, True)]
    # 旗標仍輸出。
    assert len(_flags_of(result, C.HUAGAI)) == 1
    assert len(_flags_of(result, C.JIANGXING)) == 1


# --- 以年支查（§11.1）：紅鸞、天喜、孤辰、寡宿，查其餘三柱

_YEAR_BRANCH_TABLES: Final = (
    # 子卯、丑寅、寅丑、卯子、辰亥、巳戌、午酉、未申、申未、酉午、戌巳、亥辰
    (C.HONGLUAN, "卯寅丑子亥戌酉申未午巳辰", "SHENSHA_HONGLUAN"),
    # 紅鸞的對沖支（逐格手寫）
    (C.TIANXI, "酉申未午巳辰卯寅丑子亥戌", "SHENSHA_TIANXI"),
    # 亥子丑孤寅、寅卯辰孤巳、巳午未孤申、申酉戌孤亥
    (C.GUCHEN, "寅寅巳巳巳申申申亥亥亥寅", "SHENSHA_GUCHEN"),
    # 亥子丑寡戌、寅卯辰寡丑、巳午未寡辰、申酉戌寡未
    (C.GUASU, "戌戌丑丑丑辰辰辰未未未戌", "SHENSHA_GUASU"),
)
_YEAR_BRANCH_CASES: Final = [
    pytest.param(code, b, targets[b], rule, id=f"{code.value}-{_BRANCHES[b]}")
    for code, targets, rule in _YEAR_BRANCH_TABLES
    for b in range(12)
]


@pytest.mark.parametrize(
    ("code", "branch", "target_char", "rule_code"), _YEAR_BRANCH_CASES
)
def test_year_branch_items(
    code: ShenshaCode, branch: int, target_char: str, rule_code: str
) -> None:
    target_branch = _BRANCHES.index(target_char)
    filler = _with(_free(0, (target_branch,)))
    year = _with(branch)
    target = _target(branches=(target_branch,))
    assert _of(_run(year, filler, filler, _with(target_branch)), code) == [
        _hit(code, YB, Y, H, target, rule_code)
    ]
    assert _of(_run(year, filler, filler, filler), code) == []
    assert _flags_of(_run(year, filler, filler, filler), code) == []


# --- 以月支查（§11.1）：天德、月德、天醫

# 子巳、丑庚、寅丁、卯申、辰壬、巳辛、午亥、未甲、申癸、酉寅、戌丙、亥乙（四仲月換支版）
_TIANDE: Final = "巳庚丁申壬辛亥甲癸寅丙乙"
# 寅午戌丙、申子辰壬、亥卯未甲、巳酉丑庚
_YUEDE: Final = "壬庚丙甲壬庚丙甲壬庚丙甲"
# 月支前一位：子亥、丑子、寅丑、卯寅……亥戌
_TIANYI_DOCTOR: Final = "亥子丑寅卯辰巳午未申酉戌"


def _month_stem_case(
    code: ShenshaCode, month_branch: int, target_stem: int, rule_code: str
) -> None:
    avoid = (target_stem,)
    filler = _with(0, avoid)
    month = _with(month_branch, avoid)
    target = _target(stems=(target_stem,))
    hit_pillar = _gz(target_stem, _free(target_stem % 2))
    # 時干見目標。
    assert _of(_run(filler, month, filler, hit_pillar), code) == [
        _hit(code, MB, M, H, target, rule_code)
    ]
    # 日干見目標：日上見。
    assert _of(_run(filler, month, hit_pillar, filler), code) == [
        _hit(code, MB, M, D, target, rule_code, is_day_stem_hit=True)
    ]
    # 反例：四柱天干都不是目標。
    assert _of(_run(filler, month, filler, filler), code) == []


@pytest.mark.parametrize("month_branch", range(12), ids=list(_BRANCHES))
def test_tiande(month_branch: int) -> None:
    target_char = _TIANDE[month_branch]
    if target_char in _STEMS:
        _month_stem_case(
            C.TIANDE_GUIREN,
            month_branch,
            _STEMS.index(target_char),
            "SHENSHA_TIANDE_GUIREN",
        )
        return
    # 四仲月換支版：目標為地支，查四柱地支（含日支），不標日上見。
    rule_code = "SHENSHA_TIANDE_GUIREN_SWAP_BRANCH"
    target_branch = _BRANCHES.index(target_char)
    target = _target(branches=(target_branch,))
    filler = _with(_free(0, (target_branch,)))
    month = _with(month_branch)
    assert _of(_run(filler, month, filler, _with(target_branch)), C.TIANDE_GUIREN) == [
        _hit(C.TIANDE_GUIREN, MB, M, H, target, rule_code)
    ]
    assert _of(_run(filler, month, _with(target_branch), filler), C.TIANDE_GUIREN) == [
        _hit(C.TIANDE_GUIREN, MB, M, D, target, rule_code)
    ]
    assert _of(_run(filler, month, filler, filler), C.TIANDE_GUIREN) == []


def test_tiande_zhongyue_default_swap_branch() -> None:
    """US7 #11 預設部分：月支卯、時柱丙申 → 天德成立於時柱（卯月見申）。"""
    result = _chart("甲子 丁卯 丙寅 丙申")
    assert _of(result, C.TIANDE_GUIREN) == [
        _hit(
            C.TIANDE_GUIREN,
            MB,
            M,
            H,
            _target(branches=(8,)),
            "SHENSHA_TIANDE_GUIREN_SWAP_BRANCH",
        )
    ]
    assert _flags_of(result, C.TIANDE_GUIREN) == []


@pytest.mark.parametrize("month_branch", range(12), ids=list(_BRANCHES))
def test_yuede(month_branch: int) -> None:
    _month_stem_case(
        C.YUEDE_GUIREN,
        month_branch,
        _STEMS.index(_YUEDE[month_branch]),
        "SHENSHA_YUEDE_GUIREN",
    )


@pytest.mark.parametrize("month_branch", range(12), ids=list(_BRANCHES))
def test_tianyi_doctor(month_branch: int) -> None:
    target_branch = _BRANCHES.index(_TIANYI_DOCTOR[month_branch])
    filler = _with(_free(0, (target_branch,)))
    month = _with(month_branch)
    target = _target(branches=(target_branch,))
    assert _of(_run(filler, month, filler, _with(target_branch)), C.TIANYI_DOCTOR) == [
        _hit(C.TIANYI_DOCTOR, MB, M, H, target, "SHENSHA_TIANYI_DOCTOR")
    ]
    assert _of(_run(filler, month, filler, filler), C.TIANYI_DOCTOR) == []


# --- 以日柱查（§11.1）：魁罡


@pytest.mark.parametrize(
    ("day", "index"), [("庚辰", 16), ("庚戌", 46), ("壬辰", 28), ("戊戌", 34)]
)
def test_kuigang(day: str, index: int) -> None:
    result = _chart(f"甲子 丙寅 {day} 甲子")
    assert _of(result, C.KUIGANG) == [
        _hit(C.KUIGANG, DP, D, D, _target(ganzhi=(index,)), "SHENSHA_KUIGANG")
    ]


def test_kuigang_negative_only_day_pillar_counts() -> None:
    # 年柱庚辰、時柱庚戌，日柱甲子不在表內。
    assert _of(_chart("庚辰 戊寅 甲子 庚戌"), C.KUIGANG) == []
    assert _of(_chart("甲子 丙寅 庚午 丙子"), C.KUIGANG) == []


# --- FR-024：沒有吉凶、強弱、喜忌或吉凶煞分類欄位


def test_output_fields_carry_no_value_labels() -> None:
    assert [f.name for f in dataclasses.fields(ShenshaHit)] == [
        "code",
        "set",
        "basis",
        "basis_position",
        "source_groups",
        "year_day_both",
        "method_version",
        "target",
        "position",
        "grounds",
        "is_self_seat",
        "is_day_stem_hit",
        "note_codes",
        "rule_code",
    ]
    assert [f.name for f in dataclasses.fields(SelfSeatFlag)] == [
        "code",
        "set",
        "basis_position",
        "source_group",
        "method_version",
        "rule_code",
    ]
    assert [f.name for f in dataclasses.fields(ShenshaResult)] == [
        "set",
        "basis_positions",
        "undetermined_positions",
        "hits",
        "self_seat_flags",
        "label_code",
    ]
    result = _chart(DEMO, shensha_self_seat=ShenshaSelfSeat.INCLUDE)
    forbidden = (
        "auspicious",
        "inauspicious",
        "lucky",
        "strength",
        "favorable",
        "xiong",
    )
    for item in (*result.hits, *result.self_seat_flags):
        assert not any(word in item.rule_code.lower() for word in forbidden), (
            item.rule_code
        )
