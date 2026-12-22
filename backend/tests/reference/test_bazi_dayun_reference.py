"""T076：大運起運、交運與節交接的獨立參考比對（`reference` marker）。

追溯：FR-029、FR-030；SC-004、SC-005；US3 #6、#15、#16；OD-05；R-07、R-13；
Edge Cases「出生時刻恰等於節交接分鐘」「支援範圍端點」。

被測對象是 service 層：`BaziService.chart()` 的 `dayun`、`liunian` 區段（T107 起；
原經已刪除的 `BaziService.timeline`，T085）；
SC-005 的四柱、月柱衍生欄位與五行分佈另以真實 `CalendarService` 的曆法結果交給
`build_pillars`、`build_five_element_distribution`（與 T052、T065 相同路徑）。

預期值來源（tasks「格式與慣例」）：

- 節的對外時刻一律取 `tests/reference/fixtures/solar_terms.csv`（寿星，T043）的
  `rounded_minute_utc`；`rounding_ambiguous = true` 的列，系統分鐘可能是 `T_low` 或
  `T_high`（001 T092 同一規則），兩者各自獨立推算一組預期值，系統結果必須等於其中
  一組，且其節時刻就是該組所用的分鐘。出生時刻落在 `[T_low, T_high)` 內的案例不使用。
- 折算、曆法加法、年月日時柱、十神、藏干、長生與五行計分，全部由本檔「獨立參考」
  一節的函式推得：只用標準函式庫與 `tests.reference._fixtures`，不 import `hbof`。
  系統輸出的交接時刻 `MUST NOT` 作為預期值。
- 歷史時區偏移以字面量寫出（tzdata 2026f）：`Asia/Kolkata` 1900 年 +05:21:10、
  `Asia/Vladivostok` 1910 年 +08:47:31、`Asia/Omsk` 1910 年 +04:53:30；臺北 +08:00。
- 輸入全為合成時刻，不含真實個資。

US3 #16 的五種距離：當地整分鐘輸入只能經由帶秒的歷史偏移產生非整分鐘距離。可用的
偏移秒數只有 10、30、31、50 等，因此 29（逆行）、30、31（順行）、7,200 秒經 service
驗證；「交接前 29 秒順行」與 7,199 秒無法以整分鐘輸入表示，改以 `build_dayun` 搭配
真實 `CalendarService.jie_interval_at` 與合成的 `MomentInstant` 驗證。

SC-005：`SC005_YEARS` 各年所有 `rounding_ambiguous = false` 的「節」（含 1900、1901、
2099、2100 年），以 `UTC` 時區（無夏令時間，鐘面即絕對時刻）在交接前後各 1 分鐘、
立春與農曆兩種年界、男女兩種性別排盤。農曆年界的年柱以
`lunar_month_starts_shouxing.csv` 的正月初一推得。T096（Phase 6）補「格局名稱」：
經 `BaziService.chart()` 取月令格局，預期值由 `ref_geju`（T087 的 120 組字面量名稱表
與 §4.1 字面量藏干表，依 FR-025、FR-026 推得）獨立算出，另核對所據月支與月柱一致。

T138（FR-039；SC-007；US5 #1、#6、#9；BF-19）：等級 B、C 的窗口。逐分鐘的鐘面與偏移以
字面量列出（1979 年台灣夏令時間 +09:00，tzdata 2026f），不取自 `moment_instants`；每一
分鐘各自經上述獨立函式折算，再逐欄取最早、最晚。第一步交運的界限另與 spec 字面值或手算
核對。
"""

from __future__ import annotations

import calendar as gregorian
from collections.abc import Sequence
from dataclasses import astuple, dataclass
from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal
from functools import cache
from itertools import pairwise
from typing import Any, Final

import pytest

from hbof.bazi.application.service import BaziService, build_bazi_service
from hbof.bazi.domain.codes import Gender
from hbof.bazi.domain.dayun import build_dayun
from hbof.bazi.domain.models import (
    BaziChartInput,
    DayunTimeline,
    LiunianEntry,
    PillarDetail,
    Pillars,
)
from hbof.bazi.domain.pillars import build_pillars
from hbof.bazi.domain.settings import resolve_bazi_settings
from hbof.bazi.domain.structure import build_five_element_distribution
from hbof.calendar import (
    BirthMomentInput,
    CalendarResult,
    CalendarService,
    GregorianDateParts,
    MinuteTime,
    MomentInstant,
    ShichenTime,
    UnknownTime,
    YearBoundary,
)
from tests.reference._fixtures import lunar_months, solar_terms

pytestmark = pytest.mark.reference

# =====================================================================================
# 獨立參考（只用標準函式庫與 tests.reference._fixtures；不 import hbof）
# =====================================================================================

REF_STEMS: Final = "甲乙丙丁戊己庚辛壬癸"
REF_BRANCHES: Final = "子丑寅卯辰巳午未申酉戌亥"

# 節 → 月支（寅月起於立春）。
REF_JIE_BRANCH: Final = {
    "lichun": "寅",
    "jingzhe": "卯",
    "qingming": "辰",
    "lixia": "巳",
    "mangzhong": "午",
    "xiaoshu": "未",
    "liqiu": "申",
    "bailu": "酉",
    "hanlu": "戌",
    "lidong": "亥",
    "daxue": "子",
    "xiaohan": "丑",
}
# 五虎遁：年干 → 寅月月干（月干一律依立春年年干，001 FR-015 與 sexagenary 規則）。
REF_YIN_MONTH_STEM: Final = {
    "甲": "丙",
    "己": "丙",
    "乙": "戊",
    "庚": "戊",
    "丙": "庚",
    "辛": "庚",
    "丁": "壬",
    "壬": "壬",
    "戊": "甲",
    "癸": "甲",
}
# 五鼠遁：日干 → 子時時干（晚子時時干跟隨日柱，八字預設）。
REF_ZI_HOUR_STEM: Final = {
    "甲": "甲",
    "己": "甲",
    "乙": "丙",
    "庚": "丙",
    "丙": "戊",
    "辛": "戊",
    "丁": "庚",
    "壬": "庚",
    "戊": "壬",
    "癸": "壬",
}
# 日柱錨點：素材 §18.1，1990-05-15 日柱庚辰。
REF_DAY_ANCHOR: Final = (date(1990, 5, 15), "庚辰")
# 素材 §4.1 藏干表（軟體版巳丙庚戊）與統一權重 w（十分之一單位）。
REF_HIDDEN: Final[dict[str, tuple[tuple[str, str, int], ...]]] = {
    "子": (("癸", "zhuanqi", 12),),
    "丑": (("己", "benqi", 10), ("癸", "zhongqi", 5), ("辛", "yuqi", 3)),
    "寅": (("甲", "benqi", 10), ("丙", "zhongqi", 5), ("戊", "yuqi", 3)),
    "卯": (("乙", "zhuanqi", 12),),
    "辰": (("戊", "benqi", 10), ("乙", "zhongqi", 5), ("癸", "yuqi", 3)),
    "巳": (("丙", "benqi", 10), ("庚", "zhongqi", 5), ("戊", "yuqi", 3)),
    "午": (("丁", "benqi", 10), ("己", "zhongqi", 5)),
    "未": (("己", "benqi", 10), ("丁", "zhongqi", 5), ("乙", "yuqi", 3)),
    "申": (("庚", "benqi", 10), ("壬", "zhongqi", 5), ("戊", "yuqi", 3)),
    "酉": (("辛", "zhuanqi", 12),),
    "戌": (("戊", "benqi", 10), ("辛", "zhongqi", 5), ("丁", "yuqi", 3)),
    "亥": (("壬", "benqi", 10), ("甲", "zhongqi", 5)),
}
# 素材 §9 十二長生表（預設火土同宮：戊同丙、己同丁），自長生至養。
REF_GROWTH_ROWS: Final = {
    "甲": "亥子丑寅卯辰巳午未申酉戌",
    "乙": "午巳辰卯寅丑子亥戌酉申未",
    "丙": "寅卯辰巳午未申酉戌亥子丑",
    "丁": "酉申未午巳辰卯寅丑子亥戌",
    "戊": "寅卯辰巳午未申酉戌亥子丑",
    "己": "酉申未午巳辰卯寅丑子亥戌",
    "庚": "巳午未申酉戌亥子丑寅卯辰",
    "辛": "子亥戌酉申未午巳辰卯寅丑",
    "壬": "申酉戌亥子丑寅卯辰巳午未",
    "癸": "卯寅丑子亥戌酉申未午巳辰",
}
REF_GROWTH_CODES: Final = (
    "changsheng",
    "muyu",
    "guandai",
    "linguan",
    "diwang",
    "shuai",
    "bing",
    "si",
    "mu",
    "jue",
    "tai",
    "yang",
)
# FR-008 十神：(他干五行 − 我干五行) mod 5（木火土金水 0–4）與陰陽同異。
REF_TEN_GODS: Final = {
    (0, True): "bijian",
    (0, False): "jiecai",
    (1, True): "shishen",
    (1, False): "shangguan",
    (2, True): "piancai",
    (2, False): "zhengcai",
    (3, True): "qisha",
    (3, False): "zhengguan",
    (4, True): "pianyin",
    (4, False): "zhengyin",
}


def ref_index(stem: int, branch: int) -> int:
    """甲子序號（甲子 = 0）。"""
    assert stem % 2 == branch % 2
    return (6 * stem - 5 * branch) % 60


def ref_label_index(label: str) -> int:
    return ref_index(REF_STEMS.index(label[0]), REF_BRANCHES.index(label[1]))


def ref_year_index(year: int) -> int:
    """年干支：(Y − 4) mod 60。"""
    return (year - 4) % 60


@dataclass(frozen=True, slots=True)
class RefJie:
    """一個「節」與其可能的對外分鐘（模稜列兩個，否則一個）。"""

    year: int
    code: str
    minutes: tuple[datetime, ...]


@cache
def ref_jie_table() -> tuple[RefJie, ...]:
    table: list[RefJie] = []
    for row in solar_terms():
        if not row.is_jie:
            continue
        if row.rounding_ambiguous:
            assert row.t_low is not None and row.t_high is not None
            minutes = (row.t_low, row.t_high)
        else:
            assert row.rounded_minute_utc is not None
            minutes = (row.rounded_minute_utc,)
        table.append(RefJie(row.year, row.term_code, minutes))
    table.sort(key=lambda jie: jie.minutes[0])
    return tuple(table)


def ref_jie(year: int, code: str) -> RefJie:
    return next(j for j in ref_jie_table() if (j.year, j.code) == (year, code))


def ref_interval(birth_utc: datetime) -> tuple[RefJie, RefJie]:
    """左閉右開 `[start, end)`；出生落在模稜分鐘之內時拒用。"""
    for start, end in pairwise(ref_jie_table()):
        if start.minutes[-1] <= birth_utc < end.minutes[0]:
            return start, end
    raise AssertionError(f"{birth_utc} is not strictly inside one reference interval")


def ref_lichun_year(start: RefJie) -> int:
    """節區間起點為小寒時屬前一個立春年，其餘（含 12 月大雪）屬該年。"""
    return start.year - 1 if start.code == "xiaohan" else start.year


def ref_month_index(lichun_year: int, start: RefJie) -> int:
    year_stem = REF_STEMS[ref_year_index(lichun_year) % 10]
    yin_stem = REF_STEMS.index(REF_YIN_MONTH_STEM[year_stem])
    branch = REF_BRANCHES.index(REF_JIE_BRANCH[start.code])
    return ref_index((yin_stem + (branch - 2) % 12) % 10, branch)


@cache
def ref_new_year_dates() -> dict[int, date]:
    return {
        row.lunar_year: row.start_date
        for row in lunar_months("lunar_month_starts_shouxing.csv")
        if row.month == 1 and not row.is_leap
    }


def ref_lunar_year(effective: date) -> int:
    """農曆年界：有效日期已達該西元年的正月初一則屬該年，否則屬前一年。"""
    new_year = ref_new_year_dates()[effective.year]
    return effective.year if effective >= new_year else effective.year - 1


def ref_day_hour(clock_local: datetime) -> tuple[date, int, int]:
    """(有效日期, 日柱序號, 時柱序號)：晚子時進一日、時干跟隨進位後日柱。"""
    effective = clock_local.date()
    if clock_local.hour == 23:
        effective += timedelta(days=1)
    anchor_date, anchor_label = REF_DAY_ANCHOR
    day = (ref_label_index(anchor_label) + (effective - anchor_date).days) % 60
    branch = (clock_local.hour + 1) // 2 % 12
    zi_stem = REF_STEMS.index(REF_ZI_HOUR_STEM[REF_STEMS[day % 10]])
    return effective, day, ref_index((zi_stem + branch) % 10, branch)


def ref_ten_god(day_stem: int, other_stem: int) -> str:
    relation = (other_stem // 2 - day_stem // 2) % 5
    return REF_TEN_GODS[(relation, day_stem % 2 == other_stem % 2)]


def ref_growth(day_stem: int, branch: int) -> str:
    row = REF_GROWTH_ROWS[REF_STEMS[day_stem]]
    return REF_GROWTH_CODES[row.index(REF_BRANCHES[branch])]


def ref_hidden(branch: int, day_stem: int) -> list[tuple[int, str, Decimal, str]]:
    return [
        (
            REF_STEMS.index(stem),
            qi,
            Decimal(tenths) / 10,
            ref_ten_god(day_stem, REF_STEMS.index(stem)),
        )
        for stem, qi, tenths in REF_HIDDEN[REF_BRANCHES[branch]]
    ]


def ref_five_elements(indices: tuple[int, int, int, int]) -> tuple[list[int], int]:
    """FR-015，二十分之一單位：天干 10 分＝200；藏干 w×10 分＝十分之一單位×20；

    月支藏干再 ×3/2。
    """
    units = [0] * 5
    for position, index in enumerate(indices):
        units[index % 10 // 2] += 200
        for stem, _, tenths in REF_HIDDEN[REF_BRANCHES[index % 12]]:
            points = tenths * 20  # w×10 分 × 20
            if position == 1:
                points = points * 3 // 2
            units[REF_STEMS.index(stem) // 2] += points
    return units, sum(units)


# 月令格局基礎名稱表（T096）：逐字抄自 T087 `test_geju_names.py` 的 120 組字面量
# （10 天干 × 子…亥；月支藏干皆不透、月支不成局；FR-025 順序與兩項例外已展開）。
# 代碼省略 `_ge` 字尾。
REF_GEJU_BASE: Final = {
    "甲": (
        "zhengyin zaqi jianlu yueren zaqi shishen "  # 子丑寅卯辰巳
        "shangguan zaqi qisha zhengguan zaqi pianyin"  # 午未申酉戌亥
    ),
    "乙": (
        "pianyin zaqi yuejie jianlu zaqi shangguan "  # 子丑寅卯辰巳
        "shishen zaqi zhengguan qisha zaqi zhengyin"  # 午未申酉戌亥
    ),
    "丙": (
        "zhengguan zaqi pianyin zhengyin zaqi jianlu "  # 子丑寅卯辰巳
        "yueren zaqi piancai zhengcai zaqi qisha"  # 午未申酉戌亥
    ),
    "丁": (
        "qisha zaqi zhengyin pianyin zaqi yuejie "  # 子丑寅卯辰巳
        "jianlu zaqi zhengcai piancai zaqi zhengguan"  # 午未申酉戌亥
    ),
    "戊": (
        "zhengcai yuejie qisha zhengguan zaqi jianlu "  # 子丑寅卯辰巳
        "yueren yuejie shishen shangguan zaqi piancai"  # 午未申酉戌亥
    ),
    "己": (
        "piancai zaqi zhengguan qisha yuejie zhengyin "  # 子丑寅卯辰巳
        "jianlu zaqi shangguan shishen yuejie zhengcai"  # 午未申酉戌亥
    ),
    "庚": (
        "shangguan zaqi piancai zhengcai zaqi qisha "  # 子丑寅卯辰巳
        "zhengguan zaqi jianlu yueren zaqi shishen"  # 午未申酉戌亥
    ),
    "辛": (
        "shishen zaqi zhengcai piancai zaqi zhengguan "  # 子丑寅卯辰巳
        "qisha zaqi yuejie jianlu zaqi shangguan"  # 午未申酉戌亥
    ),
    "壬": (
        "yueren zaqi shishen shangguan zaqi piancai "  # 子丑寅卯辰巳
        "zhengcai zaqi pianyin zhengyin zaqi jianlu"  # 午未申酉戌亥
    ),
    "癸": (
        "jianlu zaqi shangguan shishen zaqi zhengcai "  # 子丑寅卯辰巳
        "piancai zaqi zhengyin pianyin zaqi yuejie"  # 午未申酉戌亥
    ),
}
REF_ZAQI_BRANCHES: Final = "辰戌丑未"
# FR-016 三合、三會（三支俱全）與局五行（木火土金水 0–4）。
REF_JU: Final = (
    ("申子辰", 4),
    ("亥卯未", 0),
    ("寅午戌", 1),
    ("巳酉丑", 3),
    ("寅卯辰", 0),
    ("巳午未", 1),
    ("申酉戌", 3),
    ("亥子丑", 4),
)


def ref_geju(indices: tuple[int, int, int, int]) -> tuple[str, tuple[str, ...]]:
    """FR-025、FR-026：月令格局 `(kind, names)`。

    1–3. 建祿、月刃、月劫照基礎表。4. 辰戌丑未為雜氣；土日主本氣劫財（基礎表為
    月劫）時先找透干、會支候選，有比劫以外的候選才改列雜氣。5. 正格八格：本氣透
    依本氣；本氣不透時取透出的非比劫中氣、餘氣（並透者依藏干次序並列）；都不透依本氣。
    """
    year, month, day, hour = indices
    day_stem = day % 10
    month_branch = REF_BRANCHES[month % 12]
    base = REF_GEJU_BASE[REF_STEMS[day_stem]].split()[month % 12]
    visible = {year % 10, month % 10, hour % 10}
    hidden = [REF_STEMS.index(stem) for stem, _, _ in REF_HIDDEN[month_branch]]
    if base in ("jianlu", "yueren") or (
        base == "yuejie" and month_branch not in REF_ZAQI_BRANCHES
    ):
        return "named", (f"{base}_ge",)
    if base == "zaqi":
        return "zaqi", ("zaqi_ge",)
    if base == "yuejie":  # 土日主雜氣月例外
        branches = {REF_BRANCHES[index % 12] for index in indices}
        candidates = {stem for stem in hidden if stem in visible}
        for members, element in REF_JU:
            if month_branch in members and set(members) <= branches:
                candidates |= {stem for stem in hidden if stem // 2 == element}
        if any(
            ref_ten_god(day_stem, stem) not in ("bijian", "jiecai")
            for stem in candidates
        ):
            return "zaqi", ("zaqi_ge",)
        return "named", ("yuejie_ge",)
    benqi, *others = hidden
    if benqi not in visible:
        transparent = [
            stem
            for stem in others
            if stem in visible
            and ref_ten_god(day_stem, stem) not in ("bijian", "jiecai")
        ]
        if transparent:
            return "named", tuple(
                f"{ref_ten_god(day_stem, stem)}_ge" for stem in transparent
            )
    assert ref_ten_god(day_stem, benqi) == base
    return "named", (f"{base}_ge",)


def ref_convert(seconds: int, conversion: str) -> tuple[int, tuple[int, int, int, int]]:
    """FR-029：回傳 (對外分鐘差, (年, 月, 天, 小時))。"""
    if conversion == "minute":
        m = (seconds + 30) // 60
        return m, (m // 4320, m % 4320 // 360, m % 360 // 12, m % 12 * 2)
    if conversion == "shichen":
        days = seconds // 7200 * 10
        return seconds // 60, (days // 360, days % 360 // 30, days % 30, 0)
    raise ValueError(conversion)


def ref_add_years(moment: datetime, years: int) -> datetime:
    year = moment.year + years
    last = gregorian.monthrange(year, moment.month)[1]
    return moment.replace(year=year, day=min(moment.day, last))


def ref_add_months(moment: datetime, months: int) -> datetime:
    serial = moment.year * 12 + moment.month - 1 + months
    year, month = serial // 12, serial % 12 + 1
    last = gregorian.monthrange(year, month)[1]
    return moment.replace(year=year, month=month, day=min(moment.day, last))


def ref_jiaoyun(clock_local: datetime, interval: tuple[int, int, int, int]) -> datetime:
    """FR-030：年 → 曆法月（各自夾日）→ 天 → 時，全部加完才捨去分鐘。"""
    years, months, days, hours = interval
    moment = ref_add_months(ref_add_years(clock_local, years), months)
    moment += timedelta(days=days, hours=hours)
    return moment.replace(minute=0, second=0, microsecond=0)


@dataclass(frozen=True, slots=True)
class RefQiyun:
    jie_code: str
    jie_minute: datetime
    seconds: int
    minutes_diff: int
    interval: tuple[int, int, int, int]
    first_jiaoyun: datetime


def ref_qiyun(
    *, birth_utc: datetime, clock_local: datetime, forward: bool, conversion: str
) -> tuple[RefQiyun, ...]:
    """每個可能的對外節分鐘各一組（FR-029：含秒的出生時刻選節，非負整秒差）。"""
    start, end = ref_interval(birth_utc)
    target = end if forward else start
    results: list[RefQiyun] = []
    for minute in target.minutes:
        gap = minute - birth_utc if forward else birth_utc - minute
        seconds, rest = divmod(gap, timedelta(seconds=1))
        assert rest == timedelta(0) and seconds >= 0
        minutes_diff, interval = ref_convert(seconds, conversion)
        results.append(
            RefQiyun(
                target.code,
                minute,
                seconds,
                minutes_diff,
                interval,
                ref_jiaoyun(clock_local, interval),
            )
        )
    return tuple(results)


def _unique[T](value: T) -> tuple[T, T, bool]:
    return (value, value, True)


def ref_timeline_facts(
    qiyun: RefQiyun, clock_local: datetime, conversion: str
) -> dict[str, object]:
    """data-model §2.21、§2.22：第 k 步＝第 1 步加 10(k−1) 年，結束界加 100 年。"""
    birth_year = clock_local.year
    first = qiyun.first_jiaoyun
    bounds = [ref_add_years(first, 10 * k) for k in range(11)]
    years, months, days, _ = qiyun.interval

    def age(extra: int) -> tuple[int, int, int]:
        return (years + extra, months, days)

    def virtual(moment: datetime) -> int:
        return moment.year - birth_year + 1

    return {
        "jie_code": qiyun.jie_code,
        "jie_instant_utc": qiyun.jie_minute,
        "seconds_diff": _unique(qiyun.seconds),
        "minutes_diff": _unique(qiyun.minutes_diff),
        "conversion": conversion,
        "interval": _unique(qiyun.interval),
        "first_jiaoyun": _unique(first),
        "age_label": _unique(age(0)),
        "virtual_age": _unique(virtual(first)),
        "childhood": (
            (_unique((0, 0, 0)), _unique(age(0))),
            (_unique(1), _unique(virtual(first))),
            (_unique(birth_year), _unique(first.year)),
            clock_local.date(),
            _unique(first),
        ),
        "steps": tuple(
            (
                k,
                (_unique(age(10 * (k - 1))), _unique(age(10 * k))),
                (_unique(virtual(bounds[k - 1])), _unique(virtual(bounds[k]))),
                (_unique(bounds[k - 1].year), _unique(bounds[k].year)),
                _unique(bounds[k - 1]),
            )
            for k in range(1, 11)
        ),
        "end_boundary": _unique(bounds[10]),
    }


def ref_minutes(
    first: datetime, last: datetime, offset: timedelta
) -> tuple[tuple[datetime, datetime], ...]:
    """鐘面 `first` 至 `last`（含）逐分鐘的 `(UTC, 鐘面)`；偏移為字面量。"""
    count = (last - first) // timedelta(minutes=1) + 1
    clocks = [first + timedelta(minutes=k) for k in range(count)]
    return tuple(((clock - offset).replace(tzinfo=UTC), clock) for clock in clocks)


def ref_window(
    minutes: tuple[tuple[datetime, datetime], ...], *, forward: bool, conversion: str
) -> tuple[tuple[datetime, RefQiyun], ...]:
    """逐分鐘的 `(鐘面, 起運)`；只用非模稜的節，每分鐘恰一組。"""
    window: list[tuple[datetime, RefQiyun]] = []
    for birth_utc, clock_local in minutes:
        (qiyun,) = ref_qiyun(
            birth_utc=birth_utc,
            clock_local=clock_local,
            forward=forward,
            conversion=conversion,
        )
        window.append((clock_local, qiyun))
    return tuple(window)


def _bounds(values: Sequence[Any]) -> Any:
    """同一欄位的逐分鐘值：`_unique` 三元組取界，其餘的值在窗口內必須相同。"""
    first = values[0]
    if not isinstance(first, tuple):
        assert all(value == first for value in values)
        return first
    if first[-1] is True:
        bounds = [value[0] for value in values]
        return (min(bounds), max(bounds), min(bounds) == max(bounds))
    return tuple(_bounds(column) for column in zip(*values, strict=True))


def ref_window_facts(
    window: tuple[tuple[datetime, RefQiyun], ...], conversion: str
) -> dict[str, object]:
    """FR-039：每個欄位各自取界；極值可能落在窗口中間，不只看首尾。"""
    facts = [
        ref_timeline_facts(qiyun, clock_local, conversion)
        for clock_local, qiyun in window
    ]
    return {field: _bounds([fact[field] for fact in facts]) for field in facts[0]}


def ref_whole_year_age(seconds: int) -> int:
    """FR-031 整歲簡法：滿整天數除以三，餘一天捨、餘兩天進一年，再加一為虛歲。"""
    years, rest = divmod(seconds // 86_400, 3)
    return years + (rest == 2) + 1


# =====================================================================================
# 系統端讀取與比對
# =====================================================================================


def system_timeline_facts(dayun: DayunTimeline) -> dict[str, object]:
    qiyun, childhood = dayun.qiyun, dayun.childhood
    return {
        "jie_code": qiyun.jie_code.value,
        "jie_instant_utc": qiyun.jie_instant_utc,
        "seconds_diff": astuple(qiyun.seconds_diff),
        "minutes_diff": astuple(qiyun.minutes_diff),
        "conversion": qiyun.conversion.value,
        "interval": astuple(qiyun.interval),
        "first_jiaoyun": astuple(qiyun.first_jiaoyun),
        "age_label": astuple(qiyun.age_label),
        "virtual_age": (
            qiyun.virtual_age.earliest,
            qiyun.virtual_age.latest,
            qiyun.virtual_age.is_unique,
        ),
        "childhood": (
            astuple(childhood.real_age),
            astuple(childhood.virtual_age_range),
            astuple(childhood.year_range),
            childhood.start_date,
            astuple(childhood.end),
        ),
        "steps": tuple(
            (
                step.step,
                astuple(step.real_age),
                astuple(step.virtual_age_range),
                astuple(step.year_range),
                astuple(step.jiaoyun),
            )
            for step in dayun.steps
        ),
        "end_boundary": astuple(dayun.end_boundary),
    }


def matching_reference(
    dayun: DayunTimeline, candidates: tuple[RefQiyun, ...]
) -> RefQiyun:
    """取節分鐘與系統相同的那一組獨立預期值；沒有就是系統分鐘不在參考允許範圍內。"""
    chosen = [c for c in candidates if c.jie_minute == dayun.qiyun.jie_instant_utc]
    assert len(chosen) == 1, (
        f"system jie {dayun.qiyun.jie_code} {dayun.qiyun.jie_instant_utc} not in "
        f"{[(c.jie_code, c.jie_minute.isoformat()) for c in candidates]}"
    )
    return chosen[0]


def check_timeline(
    dayun: DayunTimeline,
    liunian: tuple[LiunianEntry, ...],
    *,
    birth_utc: datetime,
    clock_local: datetime,
    gender: str,
    conversion: str,
    year_index: int,
    year_boundary: str,
) -> RefQiyun:
    """方向、10 步干支、起運與交運全欄位、流年範圍與干支，全部對照獨立預期值。"""
    start, _ = ref_interval(birth_utc)
    lichun_year = ref_lichun_year(start)
    month_index = ref_month_index(lichun_year, start)
    year_stem = year_index % 10
    forward = (year_stem % 2 == 0) == (gender == "male")

    basis = dayun.direction_basis
    assert dayun.direction.value == ("forward" if forward else "backward")
    assert (
        basis.year_stem,
        basis.year_stem_yin_yang.value,
        basis.gender.value,
        basis.year_boundary.value,
    ) == (year_stem, "yang" if year_stem % 2 == 0 else "yin", gender, year_boundary)
    sign = 1 if forward else -1
    assert [step.ganzhi.index for step in dayun.steps] == [
        (month_index + sign * k) % 60 for k in range(1, 11)
    ]
    assert dayun.childhood.ganzhi_code.value == "CHILDHOOD"

    candidates = ref_qiyun(
        birth_utc=birth_utc,
        clock_local=clock_local,
        forward=forward,
        conversion=conversion,
    )
    expected = matching_reference(dayun, candidates)
    assert system_timeline_facts(dayun) == ref_timeline_facts(
        expected, clock_local, conversion
    )

    # FR-034：自出生所屬立春年至第 10 步結束的西元年；干支同年柱公式。
    end_year = ref_add_years(expected.first_jiaoyun, 100).year
    years = list(range(lichun_year, end_year + 1))
    assert [entry.year for entry in liunian] == years
    assert [entry.ganzhi.index for entry in liunian] == [
        ref_year_index(y) for y in years
    ]
    assert [entry.virtual_age for entry in liunian] == [
        y - clock_local.year + 1 for y in years
    ]
    return expected


# =====================================================================================
# 共用：service 呼叫
# =====================================================================================


@pytest.fixture(scope="module")
def bazi_service(calendar_service: CalendarService) -> BaziService:
    return build_bazi_service(calendar_service)


def moment_input(
    local: datetime, timezone: str, year_boundary: str = "lichun"
) -> BirthMomentInput:
    return BirthMomentInput(
        calendar="gregorian",
        gregorian_date=GregorianDateParts(local.year, local.month, local.day),
        time=MinuteTime(hour=local.hour, minute=local.minute),
        timezone=timezone,
        settings={"year_boundary": year_boundary},
    )


def run_timeline(
    service: BaziService,
    local: datetime,
    timezone: str,
    gender: str,
    *,
    conversion: str = "minute",
    year_boundary: str = "lichun",
) -> tuple[DayunTimeline, tuple[LiunianEntry, ...]]:
    chart = service.chart(
        BaziChartInput(
            moment=moment_input(local, timezone, year_boundary),
            gender=gender,
            bazi_settings={"qiyun_conversion": conversion},
        )
    ).chart
    assert chart is not None
    assert chart.dayun is not None
    assert chart.liunian is not None
    return chart.dayun, chart.liunian


def resolve(
    calendar: CalendarService, local: datetime, timezone: str, year_boundary: str
) -> CalendarResult:
    return calendar.resolve_birth_moment(moment_input(local, timezone, year_boundary))


def chart_pillars(result: CalendarResult) -> Pillars:
    return build_pillars(
        year=result.year_pillar,
        month=result.month_pillar,
        day=result.day_pillar,
        hour=result.hour_pillar,
        settings=resolve_bazi_settings(None),
    )


# =====================================================================================
# 指名案例（US3 #6、#15、#16；Kolkata；支援範圍端點；恰在交接分鐘）
# =====================================================================================


@dataclass(frozen=True, slots=True)
class NamedCase:
    case_id: str
    local: datetime
    timezone: str
    offset: timedelta  # 字面量歷史偏移（tzdata 2026f）
    gender: str
    conversion: str
    target: tuple[int, str]  # 預期所依據的節（字面量）

    @property
    def birth_utc(self) -> datetime:
        return (self.local - self.offset).replace(tzinfo=UTC)


def local(year: int, month: int, day: int, hour: int, minute: int) -> datetime:
    """當地鐘面讀數（naive）。"""
    return datetime.combine(date(year, month, day), time(hour, minute))


H0: Final = timedelta(0)
TAIPEI: Final = timedelta(hours=8)
KOLKATA_1900: Final = timedelta(hours=5, minutes=21, seconds=10)
VLADIVOSTOK_1910: Final = timedelta(hours=8, minutes=47, seconds=31)
OMSK_1910: Final = timedelta(hours=4, minutes=53, seconds=30)

NAMED_CASES: Final = (
    # US3 #6：2024 驚蟄（csv 2024-03-05T02:23Z，非模稜）。甲辰年干陽：女逆、男順。
    NamedCase(
        "us3-6-backward-after-1min",
        local(2024, 3, 5, 2, 24),
        "UTC",
        H0,
        "female",
        "minute",
        (2024, "jingzhe"),
    ),
    NamedCase(
        "us3-6-forward-before-1min",
        local(2024, 3, 5, 2, 22),
        "UTC",
        H0,
        "male",
        "minute",
        (2024, "jingzhe"),
    ),
    # 恰在交接分鐘：屬交接後；逆行差 0，順行取再下一節（2024 清明，非模稜）。
    NamedCase(
        "at-jie-backward",
        local(2024, 3, 5, 2, 23),
        "UTC",
        H0,
        "female",
        "minute",
        (2024, "jingzhe"),
    ),
    NamedCase(
        "at-jie-forward",
        local(2024, 3, 5, 2, 23),
        "UTC",
        H0,
        "male",
        "minute",
        (2024, "qingming"),
    ),
    # US3 #15：臺北、男，2024 雨水（02-19T04:13Z）前後各 1 分鐘，順行至驚蟄。
    NamedCase(
        "us3-15-before",
        local(2024, 2, 19, 12, 12),
        "Asia/Taipei",
        TAIPEI,
        "male",
        "minute",
        (2024, "jingzhe"),
    ),
    NamedCase(
        "us3-15-after",
        local(2024, 2, 19, 12, 14),
        "Asia/Taipei",
        TAIPEI,
        "male",
        "minute",
        (2024, "jingzhe"),
    ),
    # US3 #16：1910 清明（csv 1910-04-05T16:23Z，非模稜）；庚戌年干陽：男順、女逆。
    *(
        case
        for conversion in ("minute", "shichen")
        for case in (
            NamedCase(
                f"us3-16-backward-29s-{conversion}",
                local(1910, 4, 6, 1, 11),
                "Asia/Vladivostok",
                VLADIVOSTOK_1910,
                "female",
                conversion,
                (1910, "qingming"),
            ),
            NamedCase(
                f"us3-16-forward-31s-{conversion}",
                local(1910, 4, 6, 1, 10),
                "Asia/Vladivostok",
                VLADIVOSTOK_1910,
                "male",
                conversion,
                (1910, "qingming"),
            ),
            NamedCase(
                f"us3-16-forward-30s-{conversion}",
                local(1910, 4, 5, 21, 16),
                "Asia/Omsk",
                OMSK_1910,
                "male",
                conversion,
                (1910, "qingming"),
            ),
            NamedCase(
                f"us3-16-backward-30s-{conversion}",
                local(1910, 4, 5, 21, 17),
                "Asia/Omsk",
                OMSK_1910,
                "female",
                conversion,
                (1910, "qingming"),
            ),
            NamedCase(
                f"us3-16-forward-7200s-{conversion}",
                local(1910, 4, 5, 14, 23),
                "UTC",
                H0,
                "male",
                conversion,
                (1910, "qingming"),
            ),
        )
    ),
    # Kolkata 1900-01-15 07:30（+05:21:10 → 02:08:50Z）；1899 己亥年干陰：男逆、女順。
    *(
        case
        for conversion in ("minute", "shichen")
        for case in (
            NamedCase(
                f"kolkata-backward-{conversion}",
                local(1900, 1, 15, 7, 30),
                "Asia/Kolkata",
                KOLKATA_1900,
                "male",
                conversion,
                (1900, "xiaohan"),
            ),
            NamedCase(
                f"kolkata-forward-{conversion}",
                local(1900, 1, 15, 7, 30),
                "Asia/Kolkata",
                KOLKATA_1900,
                "female",
                conversion,
                (1900, "lichun"),
            ),
        )
    ),
    # 支援範圍端點：1900-01-01 逆行取 1899 大雪；2100-12-31 順行取 2101 小寒。
    NamedCase(
        "range-start-backward",
        local(1900, 1, 1, 0, 0),
        "UTC",
        H0,
        "male",
        "minute",
        (1899, "daxue"),
    ),
    NamedCase(
        "range-end-forward",
        local(2100, 12, 31, 23, 59),
        "UTC",
        H0,
        "male",
        "minute",
        (2101, "xiaohan"),
    ),
)
CASES_BY_ID: Final = {case.case_id: case for case in NAMED_CASES}


def _named(service: BaziService, case: NamedCase) -> RefQiyun:
    dayun, liunian = run_timeline(
        service, case.local, case.timezone, case.gender, conversion=case.conversion
    )
    start, _ = ref_interval(case.birth_utc)
    expected = check_timeline(
        dayun,
        liunian,
        birth_utc=case.birth_utc,
        clock_local=case.local,
        gender=case.gender,
        conversion=case.conversion,
        year_index=ref_year_index(ref_lichun_year(start)),
        year_boundary="lichun",
    )
    # 所依據的節與字面量相符（年、代碼），且節分鐘屬該列允許的對外分鐘。
    assert expected.jie_code == case.target[1]
    assert expected.jie_minute in ref_jie(*case.target).minutes
    return expected


@pytest.mark.parametrize("case", NAMED_CASES, ids=lambda case: case.case_id)
def test_named_case_matches_reference(
    bazi_service: BaziService, case: NamedCase
) -> None:
    _named(bazi_service, case)


def test_us3_6_one_minute_from_jie_is_two_hours(bazi_service: BaziService) -> None:
    for case_id in ("us3-6-backward-after-1min", "us3-6-forward-before-1min"):
        expected = _named(bazi_service, CASES_BY_ID[case_id])
        # 字面量：1 分鐘折 2 小時，起運實歲 0 歲 0 個月 0 天。
        assert (expected.seconds, expected.interval) == (60, (0, 0, 0, 2))


def test_birth_on_the_jie_minute_belongs_after(bazi_service: BaziService) -> None:
    backward = _named(bazi_service, CASES_BY_ID["at-jie-backward"])
    assert (backward.jie_code, backward.seconds) == ("jingzhe", 0)
    assert backward.interval == (0, 0, 0, 0)
    forward = _named(bazi_service, CASES_BY_ID["at-jie-forward"])
    assert forward.jie_code == "qingming"


def test_us3_15_literal_minutes_and_intervals(
    bazi_service: BaziService, calendar_service: CalendarService
) -> None:
    """spec US3 #15 字面量：21,491／21,489 分鐘；4 年 11 個月 20 天 22／18 小時。"""
    literal = {
        "us3-15-before": (21491, (4, 11, 20, 22)),
        "us3-15-after": (21489, (4, 11, 20, 18)),
    }
    charts: list[Pillars] = []
    for case_id, (minutes, interval) in literal.items():
        case = CASES_BY_ID[case_id]
        expected = _named(bazi_service, case)
        assert (expected.minutes_diff, expected.interval) == (minutes, interval)
        pillars = chart_pillars(
            resolve(calendar_service, case.local, case.timezone, "lichun")
        )
        assert [_detail(pillars, i).ganzhi.index for i in range(4)] == [
            ref_label_index(label) for label in ("甲辰", "丙寅", "癸丑", "戊午")
        ]
        charts.append(pillars)
    # 兩盤原局衍生結果相同。
    assert charts[0] == charts[1]
    assert build_five_element_distribution(charts[0]) == (
        build_five_element_distribution(charts[1])
    )


# US3 #16 字面量：(案例, 秒差, 分鐘法分鐘數, 時辰法完整時辰數)。
US3_16_LITERALS: Final = (
    ("us3-16-backward-29s", 29, 0, 0),
    ("us3-16-backward-30s", 30, 1, 0),
    ("us3-16-forward-30s", 30, 1, 0),
    ("us3-16-forward-31s", 31, 1, 0),
    ("us3-16-forward-7200s", 7200, 120, 1),
)


@pytest.mark.parametrize("literal", US3_16_LITERALS, ids=lambda row: row[0])
def test_us3_16_service_distances(
    bazi_service: BaziService, literal: tuple[str, int, int, int]
) -> None:
    prefix, seconds, minutes, shichen = literal
    by_minute = _named(bazi_service, CASES_BY_ID[f"{prefix}-minute"])
    assert (by_minute.jie_code, by_minute.seconds) == ("qingming", seconds)
    assert by_minute.minutes_diff == minutes
    by_shichen = _named(bazi_service, CASES_BY_ID[f"{prefix}-shichen"])
    assert by_shichen.seconds == seconds
    assert by_shichen.interval[:3] == (0, shichen * 10 // 30, shichen * 10 % 30)


# 無法以整分鐘輸入表示的兩種距離：以合成 `MomentInstant` 經真實 `jie_interval_at`。
US3_16_SYNTHETIC: Final = (
    ("forward-29s-before-jie", 29, 0, 0),
    ("forward-7199s-before-jie", 7199, 120, 0),
)


@pytest.mark.parametrize("literal", US3_16_SYNTHETIC, ids=lambda row: row[0])
@pytest.mark.parametrize("conversion", ["minute", "shichen"])
def test_us3_16_synthetic_instants(
    calendar_service: CalendarService,
    literal: tuple[str, int, int, int],
    conversion: str,
) -> None:
    _, seconds, minutes, shichen = literal
    (jie_minute,) = ref_jie(1910, "qingming").minutes
    birth_utc = jie_minute - timedelta(seconds=seconds)
    clock_local = birth_utc.replace(second=0, tzinfo=None)  # 合成鐘面（UTC 讀數）
    moment = moment_input(local(1910, 4, 5, 12, 0), "UTC")
    result = calendar_service.resolve_birth_moment(moment)
    instant = MomentInstant(instant_utc=birth_utc, clock_local=clock_local)
    dayun = build_dayun(
        pillars=chart_pillars(result),
        gender=Gender.MALE,
        year_boundary=YearBoundary.LICHUN,
        settings=resolve_bazi_settings({"qiyun_conversion": conversion}),
        moment=moment,
        moment_instants=lambda _: (instant,),
        jie_interval_at=calendar_service.jie_interval_at,
        events_for_step=lambda _: (),
    )
    assert isinstance(dayun, DayunTimeline)
    # 庚戌年干陽、男：順行，交接前仍選 1910 清明。
    assert dayun.direction.value == "forward"
    (expected,) = ref_qiyun(
        birth_utc=birth_utc,
        clock_local=clock_local,
        forward=True,
        conversion=conversion,
    )
    assert (expected.jie_code, expected.seconds) == ("qingming", seconds)
    assert expected.minutes_diff == (
        minutes if conversion == "minute" else seconds // 60
    )
    if conversion == "shichen":
        assert expected.interval == (0, 0, shichen * 10, 0)
    assert system_timeline_facts(dayun) == ref_timeline_facts(
        expected, clock_local, conversion
    )


@pytest.mark.parametrize("conversion", ["minute", "shichen"])
def test_kolkata_remainder_seconds(bazi_service: BaziService, conversion: str) -> None:
    """R-07：順行餘 10 秒、逆行餘 50 秒，分鐘法 half-up 與時辰法整商各自不同。"""
    backward = _named(bazi_service, CASES_BY_ID[f"kolkata-backward-{conversion}"])
    forward = _named(bazi_service, CASES_BY_ID[f"kolkata-forward-{conversion}"])
    # 手算：1900-01-05 18:04Z 至 1900-01-15 02:08:50Z ＝ 13,444 分 50 秒。
    assert backward.seconds == 13444 * 60 + 50
    assert forward.seconds % 60 == 10
    if conversion == "minute":
        assert backward.minutes_diff == 13445
    else:
        assert backward.minutes_diff == 13444
        # 806,690 // 7,200 ＝ 112 時辰 ＝ 1,120 天 ＝ 3 年 1 個月 10 天。
        assert backward.interval == (3, 1, 10, 0)


def test_range_end_points(bazi_service: BaziService) -> None:
    start = _named(bazi_service, CASES_BY_ID["range-start-backward"])
    assert start.jie_code == "daxue"
    assert start.jie_minute.year == 1899
    end = _named(bazi_service, CASES_BY_ID["range-end-forward"])
    assert (end.jie_code, end.jie_minute.year) == ("xiaohan", 2101)


# =====================================================================================
# T138：等級 B、C 的窗口（US5 #1、#6、#9；BF-19）
# =====================================================================================


@dataclass(frozen=True, slots=True)
class WindowCase:
    case_id: str
    day: date
    time_input: ShichenTime | UnknownTime
    minutes: tuple[tuple[datetime, datetime], ...]
    gender: str
    conversion: str
    month: str
    forward: bool
    first_jiaoyun: tuple[datetime, datetime]


TAIPEI_DST: Final = timedelta(hours=9)

# 起運數依「年、月、天、時」加到出生鐘面，最後捨去分鐘（FR-029、FR-030）。
WINDOW_CASES: Final = (
    # US5 #1：丙子年干陽、男，順行至小暑 1996-07-06T20:00Z（csv:1282）。
    # 00:00：27,600 分 → 6 年 4 個月 20 天 → 2002-11-07 00:00。
    # 23:59：26,161 分 → 6 年 20 天 2 小時 → 2002-07-09 01:59。
    WindowCase(
        case_id="us5-1",
        day=date(1996, 6, 18),
        time_input=UnknownTime(),
        minutes=ref_minutes(
            local(1996, 6, 18, 0, 0), local(1996, 6, 18, 23, 59), TAIPEI
        ),
        gender="male",
        conversion="minute",
        month="甲午",
        forward=True,
        first_jiaoyun=(local(2002, 7, 9, 1, 0), local(2002, 11, 7, 0, 0)),
    ),
    # US5 #6：癸卯年干陰、女，順行至立春 2024-02-04T08:27Z（16:27），時辰法。
    # 14:27：7,200 秒 ＝ 1 時辰 → 10 天 → 02-14 14:27；14:28 起不足 1 時辰 → 0 天。
    WindowCase(
        case_id="us5-6",
        day=date(2024, 2, 4),
        time_input=ShichenTime(branch=7),
        minutes=ref_minutes(
            local(2024, 2, 4, 13, 0), local(2024, 2, 4, 14, 59), TAIPEI
        ),
        gender="female",
        conversion="shichen",
        month="乙丑",
        forward=True,
        first_jiaoyun=(local(2024, 2, 4, 14, 0), local(2024, 2, 14, 14, 0)),
    ),
    # US5 #9：同 #1 的小暑。
    # 00:00：29,040 分 → 6 年 8 個月 20 天 → 2003-03-09 00:00。
    # 23:59：27,601 分 → 6 年 4 個月 20 天 2 小時 → 2002-11-07 01:59。
    WindowCase(
        case_id="us5-9",
        day=date(1996, 6, 17),
        time_input=UnknownTime(),
        minutes=ref_minutes(
            local(1996, 6, 17, 0, 0), local(1996, 6, 17, 23, 59), TAIPEI
        ),
        gender="male",
        conversion="minute",
        month="甲午",
        forward=True,
        first_jiaoyun=(local(2002, 11, 7, 1, 0), local(2003, 3, 9, 0, 0)),
    ),
    # BF-19 跳過分鐘：當日 00:00 撥快到 01:00，沒有 00:00～00:59。己未年干陰、男，
    # 逆行至芒種 1979-06-06T07:05Z（csv:1053）。
    # 01:00：35,095 分 → 8 年 1 個月 14 天 14 小時 → 1987-08-15 15:00。
    # 23:59：36,474 分 → 8 年 5 個月 9 天 12 小時 → 1987-12-11 11:59。
    # 若誤把 00:00～00:59 也算進去，下界會是 1987-08-10 14:00；若由窗口起點以 +08:00
    # 推算鐘面，兩界都會早 1 小時。
    WindowCase(
        case_id="bf-19-gap",
        day=date(1979, 7, 1),
        time_input=UnknownTime(),
        minutes=ref_minutes(
            local(1979, 7, 1, 1, 0), local(1979, 7, 1, 23, 59), TAIPEI_DST
        ),
        gender="male",
        conversion="minute",
        month="庚午",
        forward=False,
        first_jiaoyun=(local(1987, 8, 15, 15, 0), local(1987, 12, 11, 11, 0)),
    ),
    # BF-19 重複分鐘：當日 24:00 撥慢到 23:00，23:00～23:59 出現兩次。逆行至白露
    # 1979-09-08T06:00Z（csv:1056）。
    # 00:00：30,780 分 → 7 年 1 個月 15 天 → 1986-11-14 00:00。
    # 第二次 23:59：32,279 分 → 7 年 5 個月 19 天 22 小時 → 1987-03-20 21:59。
    # 若漏掉第二次，上界會是 1987-03-15 21:00；若以 +09:00 推算整個窗口的鐘面，上界會
    # 是 22:00。
    WindowCase(
        case_id="bf-19-fold",
        day=date(1979, 9, 30),
        time_input=UnknownTime(),
        minutes=(
            *ref_minutes(
                local(1979, 9, 30, 0, 0), local(1979, 9, 30, 23, 59), TAIPEI_DST
            ),
            *ref_minutes(local(1979, 9, 30, 23, 0), local(1979, 9, 30, 23, 59), TAIPEI),
        ),
        gender="male",
        conversion="minute",
        month="癸酉",
        forward=False,
        first_jiaoyun=(local(1986, 11, 14, 0, 0), local(1987, 3, 20, 21, 0)),
    ),
)
WINDOWS_BY_ID: Final = {case.case_id: case for case in WINDOW_CASES}


def window_timeline(
    service: BaziService, case: WindowCase, **bazi_settings: str
) -> DayunTimeline:
    day = case.day
    chart = service.chart(
        BaziChartInput(
            moment=BirthMomentInput(
                calendar="gregorian",
                gregorian_date=GregorianDateParts(day.year, day.month, day.day),
                time=case.time_input,
                timezone="Asia/Taipei",
            ),
            gender=case.gender,
            bazi_settings={"qiyun_conversion": case.conversion, **bazi_settings},
        )
    ).chart
    assert chart is not None
    assert chart.dayun is not None
    return chart.dayun


@pytest.mark.parametrize("case", WINDOW_CASES, ids=lambda case: case.case_id)
def test_window_timeline_matches_reference(
    bazi_service: BaziService, case: WindowCase
) -> None:
    """方向、10 步干支，以及起運、交運、童限、各步與第 10 步終界的逐欄上下界。"""
    window = ref_window(case.minutes, forward=case.forward, conversion=case.conversion)
    expected = ref_window_facts(window, case.conversion)
    # 獨立推導先與字面值相符，之後的失敗才是系統的問題。
    assert expected["first_jiaoyun"] == (*case.first_jiaoyun, False)

    dayun = window_timeline(bazi_service, case)
    assert dayun.direction.value == ("forward" if case.forward else "backward")
    sign = 1 if case.forward else -1
    assert [step.ganzhi.index for step in dayun.steps] == [
        (ref_label_index(case.month) + sign * k) % 60 for k in range(1, 11)
    ]
    assert system_timeline_facts(dayun) == expected


def test_us5_6_upper_bound_is_inside_the_window() -> None:
    """自檢 spec US5 #6 字面值：14:27 折 10 天、14:28 折 0 天，只看首尾得不到上界。"""
    minutes = WINDOWS_BY_ID["us5-6"].minutes
    window = dict(ref_window(minutes, forward=True, conversion="shichen"))
    assert window[local(2024, 2, 4, 14, 27)].interval == (0, 0, 10, 0)
    assert window[local(2024, 2, 4, 14, 28)].interval == (0, 0, 0, 0)
    ends = [window[clock].first_jiaoyun for clock in (min(window), max(window))]
    assert ends == [local(2024, 2, 14, 13, 0), local(2024, 2, 4, 14, 0)]


def test_us5_9_whole_year_shorthand_bounds(bazi_service: BaziService) -> None:
    """US5 #9：04:00 相隔整 20 天（8 歲）、04:01 滿 19 天（7 歲），整日為 7～8 歲。"""
    case = WINDOWS_BY_ID["us5-9"]
    window = dict(ref_window(case.minutes, forward=True, conversion="minute"))
    assert window[local(1996, 6, 17, 4, 0)].seconds == 20 * 86_400
    assert window[local(1996, 6, 17, 4, 1)].seconds // 86_400 == 19
    assert {ref_whole_year_age(qiyun.seconds) for qiyun in window.values()} == {7, 8}

    label = window_timeline(
        bazi_service, case, qiyun_display="with_whole_year_shorthand"
    ).qiyun.shorthand_label
    assert label is not None
    assert astuple(label.years) == (7, 8, False)


# =====================================================================================
# SC-005：至少 50 個「節」交接，前後各 1 分鐘，兩種年界
# =====================================================================================

SC005_YEARS: Final = (1900, 1901, 1950, 2000, 2099, 2100)
SC005_ROWS: Final = tuple(
    jie for jie in ref_jie_table() if jie.year in SC005_YEARS and len(jie.minutes) == 1
)
MINUTE: Final = timedelta(minutes=1)


def _detail(pillars: Pillars, position: int) -> PillarDetail:
    detail = (pillars.year, pillars.month, pillars.day, pillars.hour)[position]
    assert detail is not None
    return detail


def test_sc005_selection() -> None:
    assert len(SC005_ROWS) >= 50
    years = {jie.year for jie in SC005_ROWS}
    assert {1900, 2100} <= years


@pytest.mark.parametrize("year_boundary", ["lichun", "lunar_new_year"])
@pytest.mark.parametrize("jie", SC005_ROWS, ids=lambda jie: f"{jie.year}-{jie.code}")
def test_sc005_jie_handover_consistency(
    bazi_service: BaziService,
    calendar_service: CalendarService,
    jie: RefJie,
    year_boundary: str,
) -> None:
    (handover,) = jie.minutes
    for side in (-1, 1):
        birth_utc = handover + side * MINUTE
        clock_local = birth_utc.replace(tzinfo=None)
        start, end = ref_interval(birth_utc)
        # 參考自身：交接前的區間止於本節，交接後的區間起於本節。
        assert (end if side < 0 else start) is jie
        lichun_year = ref_lichun_year(start)
        effective, day_index, hour_index = ref_day_hour(clock_local)
        year_index = ref_year_index(
            lichun_year if year_boundary == "lichun" else ref_lunar_year(effective)
        )
        month_index = ref_month_index(lichun_year, start)
        indices = (year_index, month_index, day_index, hour_index)

        pillars = chart_pillars(
            resolve(calendar_service, clock_local, "UTC", year_boundary)
        )
        assert [_detail(pillars, i).ganzhi.index for i in range(4)] == list(indices)

        # 月柱衍生欄位：天干十神、藏干（氣位、w、十神）、日主在月支的長生。
        day_stem = day_index % 10
        month = _detail(pillars, 1)
        assert month.stem_ten_god is not None
        assert month.stem_ten_god.value == ref_ten_god(day_stem, month_index % 10)
        assert [
            (
                hidden.stem,
                hidden.qi_position.value,
                hidden.weight,
                hidden.ten_god.value if hidden.ten_god else None,
            )
            for hidden in month.hidden_stems
        ] == ref_hidden(month_index % 12, day_stem)
        assert month.growth_stage is not None
        assert month.growth_stage.value == ref_growth(day_stem, month_index % 12)

        # 五行分佈（SPEC-004）：測試內獨立計分。
        units, total = ref_five_elements(indices)
        distribution = build_five_element_distribution(pillars)
        assert distribution.total == Decimal(total) / 20
        assert [
            (e.element, e.score, e.percent, e.numerator, e.denominator)
            for e in distribution.elements
        ] == [
            (
                element,
                Decimal(points) / 20,
                Decimal((points * 2000 + total) // (2 * total)) / 10,
                points,
                total,
            )
            for element, points in enumerate(units)
        ]

        # 格局名稱（SPEC-004、T096）：測試內獨立推得；所據月支與同盤月柱一致。
        chart = bazi_service.chart(
            BaziChartInput(
                moment=moment_input(clock_local, "UTC", year_boundary), gender="male"
            )
        ).chart
        assert chart is not None
        assert chart.geju is not None
        month_order = chart.geju.month_order
        kind, names = ref_geju(indices)
        assert (month_order.kind, tuple(n.value for n in month_order.names)) == (
            kind,
            names,
        )
        assert month_order.basis is not None
        assert month_order.basis.month_branch == month_index % 12
        assert _detail(chart.pillars, 1).ganzhi.index == month_index

        for gender in ("male", "female"):
            dayun, liunian = run_timeline(
                bazi_service, clock_local, "UTC", gender, year_boundary=year_boundary
            )
            check_timeline(
                dayun,
                liunian,
                birth_utc=birth_utc,
                clock_local=clock_local,
                gender=gender,
                conversion="minute",
                year_index=year_index,
                year_boundary=year_boundary,
            )
            # 與同盤年柱、月柱不矛盾。
            assert dayun.direction_basis.year_stem == _detail(pillars, 0).ganzhi.stem
            step_one = dayun.steps[0].ganzhi.index
            assert step_one in {(month_index + 1) % 60, (month_index - 1) % 60}


def test_ref_geju_base_table_is_t087_literal() -> None:
    """`REF_GEJU_BASE` 與 T087 字面量表逐格相同（防抄寫錯誤；兩者皆為字面量）。"""
    from tests.unit.bazi import test_geju_names

    table = test_geju_names._BASE_GEJU_NAMES  # noqa: SLF001
    assert [
        [f"{name}_ge" for name in REF_GEJU_BASE[stem].split()] for stem in REF_STEMS
    ] == [list(row) for row in table]


@pytest.mark.parametrize(
    ("pillars", "expected"),
    [
        # FR-025 第 5 項與 US6 #1：§18.1 巳中庚透（比肩）不取，仍為七殺格。
        ("庚午 辛巳 庚辰 辛巳", ("named", ("qisha_ge",))),
        # US6 #7：寅本氣甲不透、中氣丙透年干 → 偏財格。
        ("丙午 庚寅 壬午 壬寅", ("named", ("piancai_ge",))),
        # US6 #4：未月雜氣。
        ("壬寅 丁未 己卯 乙亥", ("zaqi", ("zaqi_ge",))),
        # US6 #5：戊日丑月時干癸透 → 雜氣；丑中無透無會 → 月劫格。
        ("甲子 丁丑 戊午 癸丑", ("zaqi", ("zaqi_ge",))),
        ("甲子 丁丑 戊午 戊午", ("named", ("yuejie_ge",))),
    ],
)
def test_ref_geju_spec_examples(
    pillars: str, expected: tuple[str, tuple[str, ...]]
) -> None:
    """`ref_geju` 自檢：以 spec 字面量例子核對參考函式本身。"""
    indices = tuple(ref_label_index(label) for label in pillars.split())
    assert len(indices) == 4
    assert ref_geju((indices[0], indices[1], indices[2], indices[3])) == expected
