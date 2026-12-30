"""T064、T349（FR-019～FR-024、FR-037、FR-040；SC-002；US2 #9–#14；SPEC-003）。

來源：`專案素材/ba-zi-kai-fa-zi-liao-gui-ge-shu.md` v2.5.0 §11.4（擴充集查法、
學堂詞館三套與配對、血刃年支版表）、§5.2（納音）、§18.1；v2.9.0 §6.7（血刃的預設）；
v2.11.0 §11.4（災煞）；
spec US2 #9–#14、Edge Cases「擴充神煞的設定組合」「擴充神煞與部分命盤」「擴充神煞查到
自身柱」；data-model §1.8、§2.15；research R-46。

預期值全部是字面量：查法表逐格從 §11.4 抄成字串；喪門、弔客、披麻依「前二辰、
後二辰、後三辰」逐格手寫；§18.1 與合成命盤的命中、自坐旗標逐筆手寫。參數化只
選取格子；`_gz`、`_with`、`_free` 只組輸入干支，不計算預期值。合成命盤皆為合成
資料，不含真實個資。

本檔自訂、規格未明而由實作定案的部分（待負責人確認）：
- `rule_code`：`SHENSHA_XUETANG_{ZIPING|WHOLE_PILLAR|NAYIN}`、
  `SHENSHA_CIGUAN_{WHOLE_PILLAR|NAYIN}`、
  `SHENSHA_XUEREN_{MONTH_BRANCH_COMMON|YEAR_BRANCH_XINGXUE}`，其餘為
  `SHENSHA_<神煞代碼大寫>`。
- 童子煞的 `grounds` 依「月令季節、年納音」順序；`basis`、`basis_position`、
  `target` 取第一個依據（月令季節 → 月柱；年納音 → 年柱）。季節目標依素材列序
  （春秋寅、子；夏冬卯、未、辰）。
- 整柱查法與日柱系的 `target` 只填 `ganzhi_indices`。
代碼依 data-model §0、§1（天干甲=0、地支子=0、甲子=0）。
"""

from __future__ import annotations

import dataclasses
import functools
from collections.abc import Collection
from typing import Final, cast

import pytest

from hbof.bazi.domain.codes import (
    PillarPosition,
    ShenshaBasis,
    ShenshaCode,
    ShenshaMethodVersion,
    ShenshaNoteCode,
    ShenshaSelfSeat,
    ShenshaSet,
    SourceGroup,
    TongziSha,
    XuerenMethod,
    XuetangMethod,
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
CORE, EXT = ShenshaSet.CORE, ShenshaSet.EXTENDED
MV = ShenshaMethodVersion
NOTE = ShenshaNoteCode
DS, YB, DB, MB, DP, YN, MS = (
    ShenshaBasis.DAY_STEM,
    ShenshaBasis.YEAR_BRANCH,
    ShenshaBasis.DAY_BRANCH,
    ShenshaBasis.MONTH_BRANCH,
    ShenshaBasis.DAY_PILLAR,
    ShenshaBasis.YEAR_NAYIN,
    ShenshaBasis.MONTH_SEASON,
)
INCLUDE = ShenshaSelfSeat.INCLUDE

_STEMS: Final = "甲乙丙丁戊己庚辛壬癸"
_BRANCHES: Final = "子丑寅卯辰巳午未申酉戌亥"


# --- 輸入組裝（不計算預期值）


def _gz(stem: int, branch: int) -> GanZhi:
    index = next(i for i in range(60) if i % 10 == stem and i % 12 == branch)
    return GanZhi(stem=stem, branch=branch, index=index)


def _p(text: str) -> GanZhi:
    return _gz(_STEMS.index(text[0]), _BRANCHES.index(text[1]))


def _free(parity: int, avoid: Collection[int] = ()) -> int:
    return next(b for b in range(12) if b % 2 == parity and b not in avoid)


def _with(branch: int, avoid_stems: Collection[int] = ()) -> GanZhi:
    stem = next(s for s in range(10) if s % 2 == branch % 2 and s not in avoid_stems)
    return _gz(stem, branch)


def _run(
    year: GanZhi, month: GanZhi, day: GanZhi, hour: GanZhi, **changes: object
) -> ShenshaResult:
    changes.setdefault("shensha_set", EXT)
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
    set_: ShenshaSet = EXT,
    method: ShenshaMethodVersion | None = None,
    notes: tuple[ShenshaNoteCode, ...] = (),
    source_groups: tuple[SourceGroup, ...] = (),
    year_day_both: bool = False,
    is_self_seat: bool = False,
    is_day_stem_hit: bool = False,
    grounds: tuple[ShenshaGround, ...] | None = None,
) -> ShenshaHit:
    return ShenshaHit(
        code=code,
        set=set_,
        basis=basis,
        basis_position=basis_position,
        source_groups=source_groups,
        year_day_both=year_day_both,
        method_version=method,
        target=target,
        position=position,
        grounds=(
            (ShenshaGround(basis=basis, target=target),) if grounds is None else grounds
        ),
        is_self_seat=is_self_seat,
        is_day_stem_hit=is_day_stem_hit,
        note_codes=notes,
        rule_code=rule_code,
    )


def _of(result: ShenshaResult, *codes: ShenshaCode) -> list[ShenshaHit]:
    return [h for h in result.hits if h.code in codes]


def _flags_of(result: ShenshaResult, *codes: ShenshaCode) -> list[SelfSeatFlag]:
    return [f for f in result.self_seat_flags if f.code in codes]


def _ext_hits(result: ShenshaResult) -> list[ShenshaHit]:
    return [h for h in result.hits if h.set is EXT]


# --- §18.1 示範命盤（US2 #9–#11、#13）

DEMO: Final = "庚午 辛巳 庚辰 辛巳"
YG, DG = SourceGroup.YEAR_BRANCH_GROUP, SourceGroup.DAY_BRANCH_GROUP


_core = functools.partial(_hit, set_=CORE)


# 與 test_shensha_core.DEMO_CORE_HITS 同（US2 #1），在此獨立手寫一次。
DEMO_CORE_HITS: Final = (
    _core(C.GUOYIN_GUIREN, DS, D, D, _target(branches=(4,)), "SHENSHA_GUOYIN_GUIREN"),
    _core(
        C.JIESHA,
        DB,
        D,
        M,
        _target(branches=(5,)),
        "SHENSHA_JIESHA",
        source_groups=(DG,),
    ),
    _core(
        C.JIESHA,
        DB,
        D,
        H,
        _target(branches=(5,)),
        "SHENSHA_JIESHA",
        source_groups=(DG,),
    ),
    _core(
        C.WANGSHEN,
        YB,
        Y,
        M,
        _target(branches=(5,)),
        "SHENSHA_WANGSHEN",
        source_groups=(YG,),
    ),
    _core(
        C.WANGSHEN,
        YB,
        Y,
        H,
        _target(branches=(5,)),
        "SHENSHA_WANGSHEN",
        source_groups=(YG,),
    ),
    _core(C.GUASU, YB, Y, D, _target(branches=(4,)), "SHENSHA_GUASU"),
    _core(C.TIANDE_GUIREN, MB, M, M, _target(stems=(7,)), "SHENSHA_TIANDE_GUIREN"),
    _core(C.TIANDE_GUIREN, MB, M, H, _target(stems=(7,)), "SHENSHA_TIANDE_GUIREN"),
    _core(C.YUEDE_GUIREN, MB, M, Y, _target(stems=(6,)), "SHENSHA_YUEDE_GUIREN"),
    _core(
        C.YUEDE_GUIREN,
        MB,
        M,
        D,
        _target(stems=(6,)),
        "SHENSHA_YUEDE_GUIREN",
        is_day_stem_hit=True,
    ),
    _core(C.TIANYI_DOCTOR, MB, M, D, _target(branches=(4,)), "SHENSHA_TIANYI_DOCTOR"),
    _core(C.KUIGANG, DP, D, D, _target(ganzhi=(16,)), "SHENSHA_KUIGANG"),
)
DEMO_FLAGS: Final = (
    SelfSeatFlag(C.HUAGAI, CORE, D, DG, None, "SHENSHA_HUAGAI"),
    SelfSeatFlag(C.JIANGXING, CORE, Y, YG, None, "SHENSHA_JIANGXING"),
)

SI = _target(branches=(5,))
CHEN = _target(branches=(4,))
# 學堂（子平本）：日干庚長生在巳；月支、時支。
XUETANG_ZIPING_DEMO: Final = (
    _hit(C.XUETANG, DS, D, M, SI, "SHENSHA_XUETANG_ZIPING", method=MV.ZIPING),
    _hit(C.XUETANG, DS, D, H, SI, "SHENSHA_XUETANG_ZIPING", method=MV.ZIPING),
)
# 十惡大敗：日柱庚辰（16）。
SHIE_DABAI_DEMO: Final = _hit(
    C.SHIE_DABAI, DP, D, D, _target(ganzhi=(16,)), "SHENSHA_SHIE_DABAI"
)
# 流霞：日干庚 → 辰；日支。
LIUXIA_DEMO: Final = _hit(C.LIUXIA, DS, D, D, CHEN, "SHENSHA_LIUXIA")
# 血刃（第二十二輪起預設年支版；US2 #9、#13）：年支午 → 辰；日支。
XUEREN_DEMO: Final = _hit(
    C.XUEREN,
    YB,
    Y,
    D,
    CHEN,
    "SHENSHA_XUEREN_YEAR_BRANCH_XINGXUE",
    method=MV.YEAR_BRANCH_XINGXUE,
    notes=(NOTE.XUEREN_XINGXUE_DAQUAN_VOL3,),
)
# 弔客：年支午後二辰 → 辰；日支。
DIAOKE_DEMO: Final = _hit(C.DIAOKE, YB, Y, D, CHEN, "SHENSHA_DIAOKE")
# 第十九輪（US2 #9）：§18.1 另成立福星貴人（年日同見，庚→午，年支）
# 與德秀貴人（巳酉丑→庚辛乙，四柱天干）。
_WU = _target(branches=(6,))
FUXING_DEMO: Final = _hit(
    C.FUXING_GUIREN,
    ShenshaBasis.YEAR_STEM,
    Y,
    Y,
    _WU,
    "SHENSHA_FUXING_GUIREN",
    source_groups=(SourceGroup.YEAR_STEM_GROUP, SourceGroup.DAY_STEM_GROUP),
    year_day_both=True,
    grounds=(
        ShenshaGround(ShenshaBasis.YEAR_STEM, _WU),
        ShenshaGround(DS, _WU),
    ),
)
DEXIU_DEMO: Final = tuple(
    _hit(C.DEXIU_GUIREN, MB, M, pos, _target(stems=(6, 7, 1)), "SHENSHA_DEXIU_GUIREN")
    for pos in (Y, M, D, H)
)
ROUND19_DEMO: Final = (FUXING_DEMO, *DEXIU_DEMO)
# 第二十四輪（US2 #9）：災煞，日支組辰（申子辰）→ 午，年支；年支組午 → 子，原局沒有。
# The member comes with the implementation; a StrEnum member equals its value.
ZAISHA: Final = cast(ShenshaCode, "zaisha")
ZAISHA_DEMO: Final = _hit(ZAISHA, DB, D, Y, _WU, "SHENSHA_ZAISHA", source_groups=(DG,))


def test_demo_extended_default() -> None:
    """US2 #9：預設設定即為擴充集；核心 8 項與 2 旗標不變，擴充另成立恰 8 項。"""
    result = build_shensha(
        year=_p("庚午"),
        month=_p("辛巳"),
        day=_p("庚辰"),
        hour=_p("辛巳"),
        settings=DEFAULT_BAZI_SETTINGS,
    )
    assert result.set is EXT
    assert result.hits == (
        *DEMO_CORE_HITS,
        *XUETANG_ZIPING_DEMO,
        SHIE_DABAI_DEMO,
        LIUXIA_DEMO,
        XUEREN_DEMO,
        DIAOKE_DEMO,
        *ROUND19_DEMO,
        ZAISHA_DEMO,
    )
    assert result.self_seat_flags == DEMO_FLAGS
    assert {h.code for h in _ext_hits(result)} == {
        C.XUETANG,
        C.SHIE_DABAI,
        C.LIUXIA,
        C.XUEREN,
        C.DIAOKE,
        C.FUXING_GUIREN,
        C.DEXIU_GUIREN,
        ZAISHA,
    }
    # 不成立：詞館（整柱本壬申）、陰陽差錯、喪門（申）、披麻（卯）、童子煞與
    # 其餘 8 項第十九輪神煞。
    assert (
        _of(
            result,
            C.CIGUAN,
            C.YINYANG_CHACUO,
            C.SANGMEN,
            C.PIMA,
            C.TONGZI_SHA,
            C.FEIREN,
            C.TAIJI_GUIREN,
            C.LIUJIA_KONGWANG,
            C.HONGYAN_SHA,
            C.TIANGUAN_GUIREN,
            C.BAZHUAN_RI,
            C.GOUJIAO_SHA,
            C.LIUE,
        )
        == []
    )
    # 本盤擴充項目沒有自坐旗標。
    assert [f for f in result.self_seat_flags if f.set is EXT] == []


def test_demo_tongzi_on() -> None:
    """US2 #10：童子煞日支辰兩依據合併一筆、時支巳一筆，皆標民間說法。"""
    result = _chart(DEMO, tongzi_sha=TongziSha.ON)
    summer = _target(branches=(3, 7, 4))  # 巳月屬夏：卯、未、辰
    earth = _target(branches=(4, 5))  # 年納音路旁土屬土：辰、巳
    folk = (NOTE.TONGZI_FOLK_NO_CLASSICAL_SOURCE,)
    tongzi = (
        _hit(
            C.TONGZI_SHA,
            MS,
            M,
            D,
            summer,
            "SHENSHA_TONGZI_SHA",
            notes=folk,
            grounds=(ShenshaGround(MS, summer), ShenshaGround(YN, earth)),
        ),
        _hit(C.TONGZI_SHA, YN, Y, H, earth, "SHENSHA_TONGZI_SHA", notes=folk),
    )
    assert result.hits == (
        *DEMO_CORE_HITS,
        *XUETANG_ZIPING_DEMO,
        SHIE_DABAI_DEMO,
        LIUXIA_DEMO,
        XUEREN_DEMO,
        DIAOKE_DEMO,
        *tongzi,
        *ROUND19_DEMO,
        ZAISHA_DEMO,
    )
    assert result.self_seat_flags == DEMO_FLAGS


def test_demo_xuetang_whole_pillar_and_nayin() -> None:
    """US2 #11：整柱本學堂庚 → 辛巳（月、時），詞館仍不成立；納音本皆不成立。"""
    whole = _chart(DEMO, xuetang_method=XuetangMethod.WHOLE_PILLAR)
    xin_si = _target(ganzhi=(17,))
    assert _of(whole, C.XUETANG, C.CIGUAN) == [
        _hit(
            C.XUETANG,
            DS,
            D,
            M,
            xin_si,
            "SHENSHA_XUETANG_WHOLE_PILLAR",
            method=MV.WHOLE_PILLAR,
        ),
        _hit(
            C.XUETANG,
            DS,
            D,
            H,
            xin_si,
            "SHENSHA_XUETANG_WHOLE_PILLAR",
            method=MV.WHOLE_PILLAR,
        ),
    ]
    assert _ext_hits(whole) == [
        *_of(whole, C.XUETANG),
        SHIE_DABAI_DEMO,
        LIUXIA_DEMO,
        XUEREN_DEMO,
        DIAOKE_DEMO,
        *ROUND19_DEMO,
        ZAISHA_DEMO,
    ]
    # 納音本：年柱庚午路旁土（土）→ 學堂戊申、詞館丁亥，原局皆無。
    nayin = _chart(DEMO, xuetang_method=XuetangMethod.NAYIN)
    assert _of(nayin, C.XUETANG, C.CIGUAN) == []
    assert _flags_of(nayin, C.XUETANG, C.CIGUAN) == []
    assert _ext_hits(nayin) == [
        SHIE_DABAI_DEMO,
        LIUXIA_DEMO,
        XUEREN_DEMO,
        DIAOKE_DEMO,
        *ROUND19_DEMO,
        ZAISHA_DEMO,
    ]
    assert nayin.self_seat_flags == DEMO_FLAGS


def test_demo_xueren_default_and_month_branch_version() -> None:
    """US2 #13：預設年支版午 → 辰，成立於日支；改月支通行版時巳 → 申，原局沒有，
    不列命中與自坐旗標，也不輸出年支版結果；其餘同情境 9。"""
    default = _chart(DEMO)
    explicit = _chart(DEMO, xueren_method=XuerenMethod.YEAR_BRANCH_XINGXUE)
    assert _of(default, C.XUEREN) == [XUEREN_DEMO]
    assert explicit == default

    month = _chart(DEMO, xueren_method=XuerenMethod.MONTH_BRANCH_COMMON)
    assert month.hits == (
        *DEMO_CORE_HITS,
        *XUETANG_ZIPING_DEMO,
        SHIE_DABAI_DEMO,
        LIUXIA_DEMO,
        DIAOKE_DEMO,
        *ROUND19_DEMO,
        ZAISHA_DEMO,
    )
    assert month.self_seat_flags == default.self_seat_flags == DEMO_FLAGS


@pytest.mark.parametrize(
    ("month", "day", "month_version"),
    [
        # 只剩月柱（US5 #3 的形狀）：丙寅 → 丑，原局沒有。
        ("丙寅", None, ([], [])),
        # 合成：丙寅 → 丑，月支版會命中日支乙丑。
        ("丙寅", "乙丑", ([D], [])),
        # 合成：己亥 → 亥，月支版會標月支自坐。
        ("己亥", None, ([], [M])),
    ],
    ids=["month-only", "month-version-hit", "month-version-self-seat"],
)
def test_xueren_default_needs_the_year_pillar(
    month: str,
    day: str | None,
    month_version: tuple[list[PillarPosition], list[PillarPosition]],
) -> None:
    """Edge Case「擴充神煞與部分命盤」、R-46：年柱不可判定而月柱已知時，預設不查血刃，
    不列命中也不列旗標；明確指定月支通行版時照常查月支。"""

    def run(**changes: object) -> ShenshaResult:
        return build_shensha(
            year=None,
            month=_p(month),
            day=None if day is None else _p(day),
            hour=None,
            settings=dataclasses.replace(DEFAULT_BAZI_SETTINGS, **changes),
        )

    default = run()
    assert Y in default.undetermined_positions and M in default.basis_positions
    assert _of(default, C.XUEREN) == []
    assert _flags_of(default, C.XUEREN) == []

    common = run(xueren_method=XuerenMethod.MONTH_BRANCH_COMMON)
    assert (
        [hit.position for hit in _of(common, C.XUEREN)],
        [flag.basis_position for flag in _flags_of(common, C.XUEREN)],
    ) == month_version


def test_core_set_records_extended_settings_without_output() -> None:
    """Edge Case「擴充神煞的設定組合」：核心集時擴充設定不產生輸出。"""
    baseline = _chart(DEMO, shensha_set=CORE)
    changed = _chart(
        DEMO,
        shensha_set=CORE,
        xuetang_method=XuetangMethod.NAYIN,
        tongzi_sha=TongziSha.ON,
        xueren_method=XuerenMethod.MONTH_BRANCH_COMMON,
    )
    assert changed == baseline
    assert changed.set is CORE
    assert changed.hits == DEMO_CORE_HITS
    assert changed.self_seat_flags == DEMO_FLAGS


# --- US2 #12、#14：擴充項目自坐

# 辛巳 己亥 甲子 丙寅：年柱辛巳（白蠟金），月支亥；其他三柱沒有亥、沒有辛巳。
SELF_SEAT_CHART: Final = "辛巳 己亥 甲子 丙寅"


def test_xueren_month_self_seat_and_nayin_xuetang_year_self_seat() -> None:
    """US2 #12：月支自坐血刃、年柱自坐學堂（納音本）；計入自坐改列命中。"""
    flags = [
        SelfSeatFlag(C.XUETANG, EXT, Y, None, MV.NAYIN, "SHENSHA_XUETANG_NAYIN"),
        SelfSeatFlag(
            C.XUEREN,
            EXT,
            M,
            None,
            MV.MONTH_BRANCH_COMMON,
            "SHENSHA_XUEREN_MONTH_BRANCH_COMMON",
        ),
    ]
    codes = (C.XUETANG, C.CIGUAN, C.XUEREN)
    month_version = XuerenMethod.MONTH_BRANCH_COMMON
    excluded = _chart(
        SELF_SEAT_CHART,
        xuetang_method=XuetangMethod.NAYIN,
        xueren_method=month_version,
    )
    assert _of(excluded, *codes) == []
    assert _flags_of(excluded, *codes) == flags

    included = _chart(
        SELF_SEAT_CHART,
        xuetang_method=XuetangMethod.NAYIN,
        xueren_method=month_version,
        shensha_self_seat=INCLUDE,
    )
    assert _of(included, *codes) == [
        _hit(
            C.XUETANG,
            YN,
            Y,
            Y,
            _target(ganzhi=(17,)),
            "SHENSHA_XUETANG_NAYIN",
            method=MV.NAYIN,
            is_self_seat=True,
        ),
        _hit(
            C.XUEREN,
            MB,
            M,
            M,
            _target(branches=(11,)),
            "SHENSHA_XUEREN_MONTH_BRANCH_COMMON",
            method=MV.MONTH_BRANCH_COMMON,
            notes=(NOTE.XUEREN_QIANJIN_BLOOD_TABOO,),
            is_self_seat=True,
        ),
    ]
    assert _flags_of(included, *codes) == flags


def _xueren_year(
    position: PillarPosition, branch: int, *, is_self_seat: bool = False
) -> ShenshaHit:
    return _hit(
        C.XUEREN,
        YB,
        Y,
        position,
        _target(branches=(branch,)),
        "SHENSHA_XUEREN_YEAR_BRANCH_XINGXUE",
        method=MV.YEAR_BRANCH_XINGXUE,
        notes=(NOTE.XUEREN_XINGXUE_DAQUAN_VOL3,),
        is_self_seat=is_self_seat,
    )


@pytest.mark.parametrize(
    ("alone", "with_day", "branch"),
    [
        # 巳年血刃巳：辛巳 己亥 甲子 丙寅；日支也為巳：辛巳 己亥 丁巳 庚子。
        ("辛巳 己亥 甲子 丙寅", "辛巳 己亥 丁巳 庚子", 5),
        # 亥年血刃亥：乙亥 戊寅 甲子 甲子；日支也為亥：乙亥 戊寅 辛亥 戊子。
        ("乙亥 戊寅 甲子 甲子", "乙亥 戊寅 辛亥 戊子", 11),
    ],
    ids=["si", "hai"],
)
def test_xueren_year_version_self_seat(alone: str, with_day: str, branch: int) -> None:
    """US2 #14：年支自坐血刃（年支版）；日支命中時旗標仍輸出；計入自坐改列命中。"""
    year_version = XuerenMethod.YEAR_BRANCH_XINGXUE
    flag = [
        SelfSeatFlag(
            C.XUEREN,
            EXT,
            Y,
            None,
            MV.YEAR_BRANCH_XINGXUE,
            "SHENSHA_XUEREN_YEAR_BRANCH_XINGXUE",
        )
    ]
    result = _chart(alone, xueren_method=year_version)
    assert _of(result, C.XUEREN) == []
    assert _flags_of(result, C.XUEREN) == flag

    result = _chart(with_day, xueren_method=year_version)
    assert _of(result, C.XUEREN) == [_xueren_year(D, branch)]
    assert _flags_of(result, C.XUEREN) == flag

    result = _chart(with_day, xueren_method=year_version, shensha_self_seat=INCLUDE)
    assert _of(result, C.XUEREN) == [
        _xueren_year(Y, branch, is_self_seat=True),
        _xueren_year(D, branch),
    ]
    assert _flags_of(result, C.XUEREN) == flag


# --- 學堂、詞館三套查法（§11.4；SC-002）

# 子平本：學堂＝日干長生支，甲亥、乙午、丙寅、丁酉、戊寅、己酉、庚巳、辛子、壬申、癸卯。
_XUETANG_ZIPING: Final = "亥午寅酉寅酉巳子申卯"
# 十干整柱本學堂柱與詞館柱（甲至癸）。
_XUETANG_WHOLE: Final = (
    "己亥",
    "壬午",
    "丙寅",
    "丁酉",
    "戊寅",
    "己酉",
    "辛巳",
    "甲子",
    "甲申",
    "乙卯",
)
_CIGUAN_WHOLE: Final = (
    "庚寅",
    "辛卯",
    "乙巳",
    "戊午",
    "丁巳",
    "庚午",
    "壬申",
    "癸酉",
    "癸亥",
    "壬戌",
)
# 上兩表各柱的甲子序號（手算：序號 i 滿足 i%10＝干、i%12＝支）。
_XUETANG_WHOLE_INDEX: Final = (35, 18, 2, 33, 14, 45, 17, 0, 20, 51)
_CIGUAN_WHOLE_INDEX: Final = (26, 27, 41, 54, 53, 6, 8, 9, 59, 58)


def _day_for(stem: int, avoid_branch: int) -> GanZhi:
    return _gz(stem, _free(stem % 2, (avoid_branch,)))


@pytest.mark.parametrize("stem", range(10), ids=list(_STEMS))
def test_xuetang_ziping(stem: int) -> None:
    target_branch = _BRANCHES.index(_XUETANG_ZIPING[stem])
    filler = _with(_free(0, (target_branch,)))
    day = _day_for(stem, target_branch)
    target = _target(branches=(target_branch,))
    result = _run(filler, filler, day, _with(target_branch))
    assert _of(result, C.XUETANG) == [
        _hit(C.XUETANG, DS, D, H, target, "SHENSHA_XUETANG_ZIPING", method=MV.ZIPING)
    ]
    assert _of(_run(filler, filler, day, filler), C.XUETANG) == []


def _other_stem_same_branch(pillar: GanZhi) -> GanZhi:
    """同支、不同干（只看支的放寬版不採用）。"""
    return _gz((pillar.stem + 2) % 10, pillar.branch)


@pytest.mark.parametrize("stem", range(10), ids=list(_STEMS))
@pytest.mark.parametrize(
    ("code", "table", "indices", "rule_code"),
    [
        (
            C.XUETANG,
            _XUETANG_WHOLE,
            _XUETANG_WHOLE_INDEX,
            "SHENSHA_XUETANG_WHOLE_PILLAR",
        ),
        (C.CIGUAN, _CIGUAN_WHOLE, _CIGUAN_WHOLE_INDEX, "SHENSHA_CIGUAN_WHOLE_PILLAR"),
    ],
    ids=["xuetang", "ciguan"],
)
def test_whole_pillar(
    code: ShenshaCode,
    table: tuple[str, ...],
    indices: tuple[int, ...],
    rule_code: str,
    stem: int,
) -> None:
    pillar = _p(table[stem])
    filler = _with(_free(0, (pillar.branch,)))
    day = _day_for(stem, pillar.branch)
    target = _target(ganzhi=(indices[stem],))
    result = _run(
        filler, filler, day, pillar, xuetang_method=XuetangMethod.WHOLE_PILLAR
    )
    assert _of(result, code) == [
        _hit(code, DS, D, H, target, rule_code, method=MV.WHOLE_PILLAR)
    ]
    # 反例：時柱同支不同干（干支俱全才算）。
    wrong = _other_stem_same_branch(pillar)
    result = _run(filler, filler, day, wrong, xuetang_method=XuetangMethod.WHOLE_PILLAR)
    assert _of(result, code) == []


def test_ciguan_whole_pillar_gui_sees_ren_xu() -> None:
    """SC-002：整柱本詞館癸見壬戌（口訣原樣，不改子）。"""
    ren_xu = _target(ganzhi=(58,))
    for method in (XuetangMethod.ZIPING, XuetangMethod.WHOLE_PILLAR):
        result = _chart("甲子 丙寅 癸卯 壬戌", xuetang_method=method)
        assert _of(result, C.CIGUAN) == [
            _hit(
                C.CIGUAN,
                DS,
                D,
                H,
                ren_xu,
                "SHENSHA_CIGUAN_WHOLE_PILLAR",
                method=MV.WHOLE_PILLAR,
            )
        ]
        # 反例：癸日見壬子（臨官支子）不算詞館。
        assert _of(_chart("甲子 丙寅 癸卯 壬子", xuetang_method=method), C.CIGUAN) == []


# 納音本：年柱納音五行 → 學堂柱／詞館柱（§11.4）；年柱例取自 §5.2。
# (年柱, 月柱, 學堂柱, 學堂序號, 詞館柱, 詞館序號, 學堂同支異干, 詞館同支異干)
_NAYIN_CASES: Final = [
    pytest.param(
        "甲子", "丙寅", "辛巳", 17, "壬申", 8, "癸巳", "甲申", id="metal-海中金"
    ),
    pytest.param(
        "戊辰", "甲寅", "己亥", 35, "庚寅", 26, "辛亥", "壬寅", id="wood-大林木"
    ),
    pytest.param(
        "丙子", "庚寅", "甲申", 20, "癸亥", 59, "丙申", "乙亥", id="water-澗下水"
    ),
    pytest.param(
        "丁卯", "壬寅", "丙寅", 2, "乙巳", 41, "戊寅", "丁巳", id="fire-爐中火"
    ),
    pytest.param(
        "庚午", "戊寅", "戊申", 44, "丁亥", 23, "庚申", "己亥", id="earth-路旁土"
    ),
]


@pytest.mark.parametrize(
    (
        "year",
        "month",
        "xuetang",
        "xuetang_index",
        "ciguan",
        "ciguan_index",
        "xuetang_wrong",
        "ciguan_wrong",
    ),
    _NAYIN_CASES,
)
def test_nayin_xuetang_ciguan(
    year: str,
    month: str,
    xuetang: str,
    xuetang_index: int,
    ciguan: str,
    ciguan_index: int,
    xuetang_wrong: str,
    ciguan_wrong: str,
) -> None:
    def run(hour: str) -> ShenshaResult:
        return _chart(f"{year} {month} 甲子 {hour}", xuetang_method=XuetangMethod.NAYIN)

    assert _of(run(xuetang), C.XUETANG, C.CIGUAN) == [
        _hit(
            C.XUETANG,
            YN,
            Y,
            H,
            _target(ganzhi=(xuetang_index,)),
            "SHENSHA_XUETANG_NAYIN",
            method=MV.NAYIN,
        )
    ]
    assert _of(run(ciguan), C.XUETANG, C.CIGUAN) == [
        _hit(
            C.CIGUAN,
            YN,
            Y,
            H,
            _target(ganzhi=(ciguan_index,)),
            "SHENSHA_CIGUAN_NAYIN",
            method=MV.NAYIN,
        )
    ]
    # 反例：同支異干不算（不採只看支的簡化版）。
    assert _of(run(xuetang_wrong), C.XUETANG, C.CIGUAN) == []
    assert _of(run(ciguan_wrong), C.XUETANG, C.CIGUAN) == []


def test_nayin_ciguan_year_self_seat() -> None:
    """SC-002：詞館（納音本）落在年柱本身：壬申劍鋒金 → 詞館壬申。"""
    flag = [SelfSeatFlag(C.CIGUAN, EXT, Y, None, MV.NAYIN, "SHENSHA_CIGUAN_NAYIN")]
    result = _chart("壬申 壬寅 甲子 甲子", xuetang_method=XuetangMethod.NAYIN)
    assert _of(result, C.CIGUAN) == []
    assert _flags_of(result, C.CIGUAN, C.XUETANG) == flag
    result = _chart(
        "壬申 壬寅 甲子 甲子",
        xuetang_method=XuetangMethod.NAYIN,
        shensha_self_seat=INCLUDE,
    )
    assert _of(result, C.CIGUAN) == [
        _hit(
            C.CIGUAN,
            YN,
            Y,
            Y,
            _target(ganzhi=(8,)),
            "SHENSHA_CIGUAN_NAYIN",
            method=MV.NAYIN,
            is_self_seat=True,
        )
    ]
    assert _flags_of(result, C.CIGUAN, C.XUETANG) == flag


def test_ciguan_pairing_follows_xuetang_method() -> None:
    """三種配對：子平本 → 詞館整柱本；整柱本 → 整柱本；納音本 → 納音本。"""
    # 年柱甲子（海中金）、日干庚：整柱本詞館壬申；納音本詞館亦為壬申（金）。
    text = "甲子 丙寅 庚辰 壬申"
    ren_shen = _target(ganzhi=(8,))
    for method in (XuetangMethod.ZIPING, XuetangMethod.WHOLE_PILLAR):
        assert _of(_chart(text, xuetang_method=method), C.CIGUAN) == [
            _hit(
                C.CIGUAN,
                DS,
                D,
                H,
                ren_shen,
                "SHENSHA_CIGUAN_WHOLE_PILLAR",
                method=MV.WHOLE_PILLAR,
            )
        ]
    assert _of(_chart(text, xuetang_method=XuetangMethod.NAYIN), C.CIGUAN) == [
        _hit(C.CIGUAN, YN, Y, H, ren_shen, "SHENSHA_CIGUAN_NAYIN", method=MV.NAYIN)
    ]


def test_day_stem_extended_items_hit_own_day_pillar() -> None:
    """Edge Case「擴充神煞查到自身柱」：日支或日柱命中屬一般命中，無自坐旗標。"""
    # 甲子 己巳 丙寅 戊子：丙學堂子平本寅、整柱本丙寅，都只在日柱。
    text = "甲子 己巳 丙寅 戊子"
    ziping = _chart(text)
    assert _of(ziping, C.XUETANG) == [
        _hit(
            C.XUETANG,
            DS,
            D,
            D,
            _target(branches=(2,)),
            "SHENSHA_XUETANG_ZIPING",
            method=MV.ZIPING,
        )
    ]
    whole = _chart(text, xuetang_method=XuetangMethod.WHOLE_PILLAR)
    assert _of(whole, C.XUETANG) == [
        _hit(
            C.XUETANG,
            DS,
            D,
            D,
            _target(ganzhi=(2,)),
            "SHENSHA_XUETANG_WHOLE_PILLAR",
            method=MV.WHOLE_PILLAR,
        )
    ]
    # 流霞：§18.1 庚辰日支辰屬一般命中（見 LIUXIA_DEMO）。
    for result in (ziping, whole, _chart(DEMO)):
        assert [f for f in result.self_seat_flags if f.set is EXT] == []


# --- 陰陽差錯、十惡大敗（日柱系，§11.4）

_YINYANG_CHACUO: Final = [
    ("丙子", 12),
    ("丁丑", 13),
    ("戊寅", 14),
    ("辛卯", 27),
    ("壬辰", 28),
    ("癸巳", 29),
    ("丙午", 42),
    ("丁未", 43),
    ("戊申", 44),
    ("辛酉", 57),
    ("壬戌", 58),
    ("癸亥", 59),
]
_SHIE_DABAI: Final = [
    ("甲辰", 40),
    ("乙巳", 41),
    ("丙申", 32),
    ("丁亥", 23),
    ("戊戌", 34),
    ("己丑", 25),
    ("庚辰", 16),
    ("辛巳", 17),
    ("壬申", 8),
    ("癸亥", 59),
]


@pytest.mark.parametrize(
    ("code", "day", "index", "rule_code"),
    [(C.YINYANG_CHACUO, d, i, "SHENSHA_YINYANG_CHACUO") for d, i in _YINYANG_CHACUO]
    + [(C.SHIE_DABAI, d, i, "SHENSHA_SHIE_DABAI") for d, i in _SHIE_DABAI],
)
def test_day_pillar_items(
    code: ShenshaCode, day: str, index: int, rule_code: str
) -> None:
    result = _chart(f"甲子 丙寅 {day} 甲子")
    assert _of(result, code) == [
        _hit(code, DP, D, D, _target(ganzhi=(index,)), rule_code)
    ]


def test_day_pillar_items_negative() -> None:
    # 日柱甲子兩表皆無；年柱丙子、時柱甲辰在表內但只看日柱。
    result = _chart("丙子 庚寅 甲子 甲辰")
    assert _of(result, C.YINYANG_CHACUO, C.SHIE_DABAI) == []


# --- 流霞（日干，§11.4）

# 甲酉、乙戌、丙未、丁申、戊巳、己午、庚辰、辛卯（四庫本作寅）、壬亥、癸寅
_LIUXIA: Final = "酉戌未申巳午辰卯亥寅"


@pytest.mark.parametrize("stem", range(10), ids=list(_STEMS))
def test_liuxia(stem: int) -> None:
    target_branch = _BRANCHES.index(_LIUXIA[stem])
    filler = _with(_free(0, (target_branch,)))
    day = _day_for(stem, target_branch)
    notes = (NOTE.LIUXIA_XIN_SIKU_YIN,) if _STEMS[stem] == "辛" else ()
    result = _run(filler, filler, day, _with(target_branch))
    assert _of(result, C.LIUXIA) == [
        _hit(
            C.LIUXIA,
            DS,
            D,
            H,
            _target(branches=(target_branch,)),
            "SHENSHA_LIUXIA",
            notes=notes,
        )
    ]
    assert _of(_run(filler, filler, day, filler), C.LIUXIA) == []


# --- 血刃兩版（§11.4）

# 月支通行版：子午、丑子、寅丑、卯未、辰寅、巳申、午卯、未酉、申辰、酉戌、戌巳、亥亥
_XUEREN_MONTH: Final = "午子丑未寅申卯酉辰戌巳亥"
# 年支版（《星學大成》卷三）：子戌、丑酉、寅申、卯未、辰午、巳巳、
# 午辰、未卯、申寅、酉丑、戌子、亥亥
_XUEREN_YEAR: Final = "戌酉申未午巳辰卯寅丑子亥"


@pytest.mark.parametrize("basis_branch", range(12), ids=list(_BRANCHES))
@pytest.mark.parametrize(
    ("method", "table", "rule_code"),
    [
        (
            XuerenMethod.MONTH_BRANCH_COMMON,
            _XUEREN_MONTH,
            "SHENSHA_XUEREN_MONTH_BRANCH_COMMON",
        ),
        (
            XuerenMethod.YEAR_BRANCH_XINGXUE,
            _XUEREN_YEAR,
            "SHENSHA_XUEREN_YEAR_BRANCH_XINGXUE",
        ),
    ],
    ids=["month", "year"],
)
def test_xueren(
    method: XuerenMethod, table: str, rule_code: str, basis_branch: int
) -> None:
    target_branch = _BRANCHES.index(table[basis_branch])
    filler = _with(_free(0, (target_branch,)))
    basis_pillar = _with(basis_branch)
    if method is XuerenMethod.MONTH_BRANCH_COMMON:
        year, month, basis, basis_position = filler, basis_pillar, MB, M
        version, note = MV.MONTH_BRANCH_COMMON, NOTE.XUEREN_QIANJIN_BLOOD_TABOO
    else:
        year, month, basis, basis_position = basis_pillar, filler, YB, Y
        version, note = MV.YEAR_BRANCH_XINGXUE, NOTE.XUEREN_XINGXUE_DAQUAN_VOL3
    target = _target(branches=(target_branch,))
    flags = (
        [SelfSeatFlag(C.XUEREN, EXT, basis_position, None, version, rule_code)]
        if target_branch == basis_branch
        else []
    )
    result = _run(year, month, filler, _with(target_branch), xueren_method=method)
    assert _of(result, C.XUEREN) == [
        _hit(
            C.XUEREN,
            basis,
            basis_position,
            H,
            target,
            rule_code,
            method=version,
            notes=(note,),
        )
    ]
    assert _flags_of(result, C.XUEREN) == flags
    result = _run(year, month, filler, filler, xueren_method=method)
    assert _of(result, C.XUEREN) == []
    assert _flags_of(result, C.XUEREN) == flags


def test_xueren_versions_never_both_output() -> None:
    """兩版同名異源，不同時輸出：通行版下不出年支版，反之亦然。"""
    # 庚午 戊子 庚申 丙子：通行版子月 → 午（年支非基準柱，命中）；
    # 年支版午 → 辰（無）。
    text = "庚午 戊子 庚申 丙子"
    common = _of(_chart(text, xueren_method=XuerenMethod.MONTH_BRANCH_COMMON), C.XUEREN)
    assert [(h.position, h.method_version) for h in common] == [
        (Y, MV.MONTH_BRANCH_COMMON)
    ]
    xingxue = _chart(text, xueren_method=XuerenMethod.YEAR_BRANCH_XINGXUE)
    assert _of(xingxue, C.XUEREN) == []
    assert _flags_of(xingxue, C.XUEREN) == []


# --- 喪門、弔客、披麻（年支，§11.4）

_YEAR_EXT_TABLES: Final = (
    # 喪門：年支前二辰
    (C.SANGMEN, "寅卯辰巳午未申酉戌亥子丑", "SHENSHA_SANGMEN", ()),
    # 弔客：年支後二辰
    (C.DIAOKE, "戌亥子丑寅卯辰巳午未申酉", "SHENSHA_DIAOKE", ()),
    # 披麻：年支後三辰，附未見古籍出處註記
    (
        C.PIMA,
        "酉戌亥子丑寅卯辰巳午未申",
        "SHENSHA_PIMA",
        (NOTE.PIMA_NO_CLASSICAL_SOURCE,),
    ),
)


@pytest.mark.parametrize("year_branch", range(12), ids=list(_BRANCHES))
@pytest.mark.parametrize(
    ("code", "table", "rule_code", "notes"),
    _YEAR_EXT_TABLES,
    ids=["sangmen", "diaoke", "pima"],
)
def test_year_branch_extended_items(
    code: ShenshaCode,
    table: str,
    rule_code: str,
    notes: tuple[ShenshaNoteCode, ...],
    year_branch: int,
) -> None:
    target_branch = _BRANCHES.index(table[year_branch])
    filler = _with(_free(0, (target_branch,)))
    year = _with(year_branch)
    result = _run(year, filler, filler, _with(target_branch))
    assert _of(result, code) == [
        _hit(code, YB, Y, H, _target(branches=(target_branch,)), rule_code, notes=notes)
    ]
    result = _run(year, filler, filler, filler)
    assert _of(result, code) == []
    assert _flags_of(result, code) == []


# --- 童子煞（§11.4；預設關閉）

FOLK: Final = (NOTE.TONGZI_FOLK_NO_CLASSICAL_SOURCE,)


def _tongzi(position: PillarPosition, *grounds: ShenshaGround) -> ShenshaHit:
    first = grounds[0]
    basis_position = M if first.basis is MS else Y
    return _hit(
        C.TONGZI_SHA,
        first.basis,
        basis_position,
        position,
        first.target,
        "SHENSHA_TONGZI_SHA",
        notes=FOLK,
        grounds=grounds,
    )


SPRING_AUTUMN = ShenshaGround(MS, _target(branches=(2, 0)))  # 寅、子
SUMMER_WINTER = ShenshaGround(MS, _target(branches=(3, 7, 4)))  # 卯、未、辰
METAL_WOOD = ShenshaGround(YN, _target(branches=(6, 3)))  # 午、卯
WATER_FIRE = ShenshaGround(YN, _target(branches=(9, 10)))  # 酉、戌
EARTH = ShenshaGround(YN, _target(branches=(4, 5)))  # 辰、巳


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        # 春（寅月）：日支子、時支子；月支寅、年支子不查。年納音海中金查午、卯，無。
        ("甲子 丙寅 甲子 甲子", [(D, (SPRING_AUTUMN,)), (H, (SPRING_AUTUMN,))]),
        # 夏（午月）：日支辰；月支午雖為年納音金的目標，月支不查。
        ("甲子 庚午 甲辰 甲戌", [(D, (SUMMER_WINTER,))]),
        # 秋（申月）：日支子、時支子。
        ("甲子 壬申 丙子 戊子", [(D, (SPRING_AUTUMN,)), (H, (SPRING_AUTUMN,))]),
        # 冬（子月）：日支未。
        ("甲子 丙子 乙未 丙子", [(D, (SUMMER_WINTER,))]),
        # 年納音金（甲子海中金）：日支午、時支卯。
        ("甲子 丙寅 甲午 丁卯", [(D, (METAL_WOOD,)), (H, (METAL_WOOD,))]),
        # 年納音木（戊辰大林木）：日支午。
        ("戊辰 甲寅 甲午 乙丑", [(D, (METAL_WOOD,))]),
        # 年納音水（丙子澗下水）：日支酉、時支戌。
        ("丙子 庚寅 丁酉 庚戌", [(D, (WATER_FIRE,)), (H, (WATER_FIRE,))]),
        # 年納音火（丁卯爐中火）：日支酉。
        ("丁卯 壬寅 丁酉 乙巳", [(D, (WATER_FIRE,))]),
        # 年納音土（庚午路旁土）：日支辰、時支巳。
        ("庚午 戊寅 甲辰 己巳", [(D, (EARTH,)), (H, (EARTH,))]),
    ],
    ids=[
        "spring",
        "summer",
        "autumn",
        "winter",
        "metal",
        "wood",
        "water",
        "fire",
        "earth",
    ],
)
def test_tongzi(
    text: str, expected: list[tuple[PillarPosition, tuple[ShenshaGround, ...]]]
) -> None:
    on = _chart(text, tongzi_sha=TongziSha.ON)
    assert _of(on, C.TONGZI_SHA) == [_tongzi(p, *g) for p, g in expected]
    # 開關關閉時不輸出。
    assert _of(_chart(text), C.TONGZI_SHA) == []


def test_tongzi_negative() -> None:
    # 寅月（春：寅、子）、年納音金（午、卯）；日支辰、時支戌皆非目標。
    result = _chart("甲子 丙寅 甲辰 甲戌", tongzi_sha=TongziSha.ON)
    assert _of(result, C.TONGZI_SHA) == []
