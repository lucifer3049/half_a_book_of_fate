"""T152（FR-003、FR-040；SC-005；US7 #1、#9、#12；R-13）：曆法層設定透傳後的整盤結果。

年界與晚子時的設定由八字層原樣傳給 001；本檔檢查年柱、月柱、日時柱、大運方向，以及所有
依日主計算的欄位都跟著採用的設定走。

預期值來源（tasks「格式與慣例」）：
- 節的時刻取 `tests/reference/fixtures/solar_terms.csv`（寿星）的 `rounded_minute_utc`，
  正月初一取 `lunar_month_starts_shouxing.csv`；年柱、月柱、方向由本檔「獨立推算」一節的
  函式推得，該節只用標準函式庫與 `tests.reference._fixtures`，不使用 `hbof`。結果另與
  spec US7 #9、#12 的干支字面量核對。
- US7 #1 依素材 §4.1、§7.1、§9、§11.1、§11.3 逐格手算，寫成字面量。
- 代碼依 data-model §0：天干甲=0、地支子=0、甲子=0。
輸入為 spec 指定的時刻，不含真實個資。
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from typing import Any, Final

import pytest

from hbof.bazi.api.schemas import serialize_bazi_chart_result
from hbof.bazi.application.service import BaziService, build_bazi_service
from hbof.bazi.domain.models import BaziChartInput
from hbof.calendar import (
    BirthMomentInput,
    CalendarService,
    GregorianDateParts,
    MinuteTime,
)
from tests.reference._fixtures import SolarTermRow, lunar_months, solar_terms

pytestmark = pytest.mark.reference

type Json = dict[str, Any]

STEMS: Final = "甲乙丙丁戊己庚辛壬癸"
BRANCHES: Final = "子丑寅卯辰巳午未申酉戌亥"
PILLARS: Final = ("year", "month", "day", "hour")
TAIPEI: Final = timedelta(hours=8)

# --- 獨立推算（不使用 hbof） ----------------------------------------------------------

# 節 → 月支；年干 → 寅月月干（五虎遁：甲己丙、乙庚戊、丙辛庚、丁壬壬、戊癸甲）。
JIE_BRANCH: Final = {"xiaohan": "丑", "lichun": "寅", "jingzhe": "卯"}
YIN_MONTH_STEM: Final = dict(zip(STEMS, "丙戊庚壬甲丙戊庚壬甲", strict=True))


def ref_label(index: int) -> str:
    return STEMS[index % 10] + BRANCHES[index % 12]


def ref_jie(year: int, code: str) -> datetime:
    """非模稜的節對外分鐘（UTC）；模稜的列不得用來推算一分鐘邊界。"""
    row: SolarTermRow = next(r for r in solar_terms() if r.key == (year, code))
    assert row.rounding_ambiguous is False
    assert row.rounded_minute_utc is not None
    return row.rounded_minute_utc


def ref_new_year(year: int) -> date:
    return next(
        row.start_date
        for row in lunar_months("lunar_month_starts_shouxing.csv")
        if row.key == (year, 1, False)
    )


@dataclass(frozen=True, slots=True)
class RefChart:
    year: str
    month: str
    direction: str


def ref_chart(clock: datetime, year_boundary: str) -> RefChart:
    """2024 年小寒至驚蟄之間、臺北時間、男命的年柱、月柱與大運方向。

    立春界：已達立春屬該年，否則屬前一年。農曆界：23:00 起進一日後的日期已達正月初一屬
    該年，否則屬前一年。月柱一律依節與立春界年干（FR-003）。陽年干男命順行（FR-028）。
    """
    instant = (clock - TAIPEI).replace(tzinfo=UTC)
    lichun = ref_jie(2024, "lichun")
    assert ref_jie(2024, "xiaohan") <= instant < ref_jie(2024, "jingzhe")
    lichun_year, jie = (2024, "lichun") if instant >= lichun else (2023, "xiaohan")
    effective = clock.date() + timedelta(days=1 if clock.hour == 23 else 0)
    lunar_year = 2024 if effective >= ref_new_year(2024) else 2023

    chosen = {"lichun": lichun_year, "lunar_new_year": lunar_year}[year_boundary]
    branch = JIE_BRANCH[jie]
    yin_stem = STEMS.index(YIN_MONTH_STEM[ref_label(lichun_year - 4)[0]])
    month_stem = STEMS[(yin_stem + (BRANCHES.index(branch) - 2) % 12) % 10]
    year = ref_label(chosen - 4)
    return RefChart(
        year=year,
        month=month_stem + branch,
        direction="forward" if STEMS.index(year[0]) % 2 == 0 else "backward",
    )


# --- 系統端 -------------------------------------------------------------------------


@pytest.fixture(scope="module")
def service(calendar_service: CalendarService) -> BaziService:
    return build_bazi_service(calendar_service)


def _document(
    service: BaziService, clock: datetime, settings: Mapping[str, object]
) -> Json:
    result = service.chart(
        BaziChartInput(
            moment=BirthMomentInput(
                calendar="gregorian",
                gregorian_date=GregorianDateParts(clock.year, clock.month, clock.day),
                time=MinuteTime(hour=clock.hour, minute=clock.minute),
                timezone="Asia/Taipei",
                settings=settings,
            ),
            gender="male",
            bazi_settings=None,
        )
    )
    return json.loads(serialize_bazi_chart_result(result))


def _local(text: str) -> datetime:
    """臺北鐘面讀數（naive）。"""
    return datetime.fromisoformat(text)


def _label(ganzhi: Json) -> str:
    return STEMS[ganzhi["stem"]] + BRANCHES[ganzhi["branch"]]


def _pillars(document: Json) -> str:
    pillars = document["chart"]["pillars"]
    return " ".join(_label(pillars[position]["ganzhi"]) for position in PILLARS)


def _steps(document: Json) -> str:
    return " ".join(_label(s["ganzhi"]) for s in document["chart"]["dayun"]["steps"])


# --- US7 #1：晚子時不進日 ------------------------------------------------------------

LATE_ZI: Final = "2024-02-10T23:30"
# 素材 §7.1 例：甲木日主見甲至癸；乙木日主同法（同陰陽取前者）。
TEN_GODS: Final = {
    "甲": dict(
        zip(
            STEMS,
            "bijian jiecai shishen shangguan piancai "
            "zhengcai qisha zhengguan pianyin zhengyin".split(),
            strict=True,
        )
    ),
    "乙": dict(
        zip(
            STEMS,
            "jiecai bijian shangguan shishen zhengcai "
            "piancai zhengguan qisha zhengyin pianyin".split(),
            strict=True,
        )
    ),
}
# 素材 §4.1（軟體版順序）。
HIDDEN: Final = dict(
    zip(
        BRANCHES,
        "癸 己癸辛 甲丙戊 乙 戊乙癸 丙庚戊 丁己 己丁乙 庚壬戊 辛 戊辛丁 壬甲".split(),
        strict=True,
    )
)


@dataclass(frozen=True, slots=True)
class LateZi:
    pillars: str
    day_master: str
    month_order: str
    # 年、月、日、時的十二長生（素材 §9 甲、乙兩列）。
    growth: str
    # 以日干查的核心神煞（素材 §11.1）：代碼@柱位。
    day_stem_hits: frozenset[str]
    # 十神加權計數（§7.2：年月時干各 1，藏干依 w），未列者為 0。
    weighted: Mapping[str, float]


LATE_ZI_EXPECTED: Final = {
    # 甲日：天乙丑未、文昌巳、祿寅、羊刃卯、金輿辰、國印戌 → 月寅祿、年辰日辰金輿。
    # 透干：年甲時甲比肩、月丙食神。辰（戊1.0 乙0.5 癸0.3）×2、寅（甲1.0 丙0.5 戊0.3）、
    # 子（癸1.2）：比肩 2＋1.0、劫財 0.5×2、食神 1＋0.5、偏財 1.0×2＋0.3、
    # 正印 0.3×2＋1.2。月支寅是甲的祿：建祿格。
    "no_advance": LateZi(
        pillars="甲辰 丙寅 甲辰 甲子",
        day_master="甲",
        month_order="jianlu_ge",
        growth="shuai linguan shuai muyu",
        day_stem_hits=frozenset({"lushen@month", "jinyu@year", "jinyu@day"}),
        weighted={
            "bijian": 3.0,
            "jiecai": 1.0,
            "shishen": 1.5,
            "piancai": 2.3,
            "zhengyin": 1.8,
        },
    ),
    # 乙日：天乙子申、文昌午、祿卯、羊刃辰、金輿巳、國印亥 → 時子天乙、年辰羊刃、
    # 日巳金輿。第十九輪（素材 2.7.0 §11.4）：乙日天官辰 → 年辰；年干甲查未，不併入。
    # 飛刃戌、福星卯丑、太極子午（時子由年干甲、日干乙同見，主欄為年干）、紅艷午，
    # 都不另增以日干為主欄的項目。
    # 透干：年甲劫財、月丙時丙傷官。辰（戊1.0 乙0.5 癸0.3）、寅（甲1.0 丙0.5 戊0.3）、
    # 巳（丙1.0 庚0.5 戊0.3）、子（癸1.2）：劫財 1＋1.0、比肩 0.5、傷官 2＋0.5＋1.0、
    # 正財 1.0＋0.3＋0.3、正官 0.5、偏印 0.3＋1.2。月支寅本氣甲為劫財且非祿位：月劫格。
    "advance": LateZi(
        pillars="甲辰 丙寅 乙巳 丙子",
        day_master="乙",
        month_order="yuejie_ge",
        growth="guandai diwang muyu bing",
        day_stem_hits=frozenset(
            {
                "tianyi_guiren@hour",
                "yangren@year",
                "jinyu@day",
                "tianguan_guiren@year",
            }
        ),
        weighted={
            "bijian": 0.5,
            "jiecai": 2.0,
            "shangguan": 3.5,
            "zhengcai": 1.6,
            "zhengguan": 0.5,
            "pianyin": 1.5,
        },
    ),
}


@pytest.mark.parametrize("late_zi_day", LATE_ZI_EXPECTED)
def test_us7_1_every_day_master_field_follows_the_late_zi_setting(
    service: BaziService, late_zi_day: str
) -> None:
    expected = LATE_ZI_EXPECTED[late_zi_day]
    ten_gods = TEN_GODS[expected.day_master]
    document = _document(service, _local(LATE_ZI), {"late_zi_day": late_zi_day})
    chart = document["chart"]
    assert document["calendar"]["settings_applied"]["late_zi_day"] == late_zi_day
    assert _pillars(document) == expected.pillars
    assert STEMS[chart["day_master"]["stem"]] == expected.day_master

    def check_hidden(branch: str, hidden: list[Json]) -> None:
        assert [(STEMS[h["stem"]], h["ten_god"]) for h in hidden] == [
            (stem, ten_gods[stem]) for stem in HIDDEN[branch]
        ]

    for position, label, stage in zip(
        PILLARS, expected.pillars.split(), expected.growth.split(), strict=True
    ):
        pillar = chart["pillars"][position]
        is_day = position == "day"
        assert pillar["stem_ten_god"] == (
            "day_master" if is_day else ten_gods[label[0]]
        )
        check_hidden(label[1], pillar["hidden_stems"])
        assert pillar["growth_stage"] == stage

    items = chart["ten_god_counts"]["items"]
    assert {i["ten_god"]: i["weighted"] for i in items if i["weighted"]} == (
        expected.weighted
    )
    assert {
        f"{hit['code']}@{hit['position']}"
        for hit in chart["shensha"]["hits"]
        if hit["basis"] == "day_stem"
    } == expected.day_stem_hits
    month_order = chart["geju"]["month_order"]
    assert (month_order["kind"], month_order["names"]) == (
        "named",
        [expected.month_order],
    )

    # 甲年干陽、男命順行；丙寅之後 10 步。
    assert _steps(document) == "丁卯 戊辰 己巳 庚午 辛未 壬申 癸酉 甲戌 乙亥 丙子"
    for step in chart["dayun"]["steps"]:
        label = _label(step["ganzhi"])
        assert step["stem_ten_god"] == ten_gods[label[0]]
        check_hidden(label[1], step["hidden_stems"])
    liunian = chart["liunian"]
    assert liunian[0]["year"] == 2024
    for entry in liunian:
        label = ref_label(entry["year"] - 4)
        assert _label(entry["ganzhi"]) == label
        assert entry["stem_ten_god"] == ten_gods[label[0]]
        check_hidden(label[1], entry["hidden_stem_ten_gods"])


def test_us7_1_late_zi_setting_leaves_year_month_and_qiyun_alone(
    service: BaziService,
) -> None:
    """晚子時只動日柱與時柱；起運以絕對時刻計算，與日界無關（FR-029）。"""
    default, changed = (
        _document(service, _local(LATE_ZI), {"late_zi_day": value})
        for value in ("advance", "no_advance")
    )
    for position in ("year", "month"):
        assert (
            changed["chart"]["pillars"][position]["ganzhi"]
            == default["chart"]["pillars"][position]["ganzhi"]
        )
    for section in ("direction", "direction_basis", "qiyun", "childhood"):
        assert changed["chart"]["dayun"][section] == default["chart"]["dayun"][section]


# --- US7 #9：春節後、立春前 -----------------------------------------------------------

SPRING_FESTIVAL: Final = "2025-01-30T12:00"


@pytest.mark.parametrize(
    ("year_boundary", "year", "direction", "steps"),
    [
        (
            "lichun",
            "甲辰",
            "forward",
            "戊寅 己卯 庚辰 辛巳 壬午 癸未 甲申 乙酉 丙戌 丁亥",
        ),
        (
            "lunar_new_year",
            "乙巳",
            "backward",
            "丙子 乙亥 甲戌 癸酉 壬申 辛未 庚午 己巳 戊辰 丁卯",
        ),
    ],
)
def test_us7_9_year_boundary_after_new_year_before_lichun(
    service: BaziService, year_boundary: str, year: str, direction: str, steps: str
) -> None:
    """2024-02-10 甲辰日＋355 天為己亥日，己日午時庚午；丑月依甲辰年為丁丑。"""
    # 參考資料：正月初一 1 月 29 日已過，立春（最早 2 月 3 日 14:10 UTC）未到。
    lichun = next(r for r in solar_terms() if r.key == (2025, "lichun"))
    assert lichun.t_low is not None
    assert ref_new_year(2025) == date(2025, 1, 29)
    assert datetime(2025, 1, 30, 4, 0, tzinfo=UTC) < lichun.t_low

    document = _document(
        service, _local(SPRING_FESTIVAL), {"year_boundary": year_boundary}
    )
    calendar, chart = document["calendar"], document["chart"]
    assert _pillars(document) == f"{year} 丁丑 己亥 庚午"
    assert chart["dayun"]["direction"] == direction
    basis = chart["dayun"]["direction_basis"]
    assert STEMS[basis["year_stem"]] == year[0]
    assert basis["year_boundary"] == year_boundary
    assert _steps(document) == steps
    # 兩種年界的年干支都保留，並帶「年界差異」旗標（li-fa-he-xin.md §8.3）。
    boundaries = calendar["year_pillar_by_boundary"]
    assert {name: _label(ganzhi) for name, ganzhi in boundaries.items()} == {
        "lichun": "甲辰",
        "lunar_new_year": "乙巳",
    }
    assert calendar["settings_applied"]["year_boundary"] == year_boundary
    flags = {f["code"]: f["affected_fields"] for f in calendar["boundary_flags"]}
    assert flags["YEAR_BOUNDARY_DIFFERS"] == ["year_pillar"]
    # 流年仍以立春為年界，起於出生所屬的立春年 2024 甲辰（FR-034）。
    assert chart["liunian"][0]["year"] == 2024
    assert _label(chart["liunian"][0]["ganzhi"]) == "甲辰"


def test_us7_9_only_year_derived_sections_change(service: BaziService) -> None:
    """年界只換年柱與依年柱計算的欄位；月、日、時柱與日主不變。"""
    default, changed = (
        _document(service, _local(SPRING_FESTIVAL), {"year_boundary": value})
        for value in ("lichun", "lunar_new_year")
    )

    def changed_keys(section: str) -> set[str]:
        before, after = default[section], changed[section]
        assert before.keys() == after.keys()
        return {key for key in before if before[key] != after[key]}

    # 曆法層：採用的年柱、採用設定，以及規則清單內的版本摘要（FR-041）。
    assert changed_keys("calendar") == {"year_pillar", "settings_applied", "rule"}
    chart_keys = changed_keys("chart")
    # 日主己：年干由甲（正官）改乙（七殺）、年支由辰改巳，方向由順改逆。
    assert chart_keys >= {
        "pillars",
        "ten_god_counts",
        "five_element_distribution",
        "dayun",
        "liunian",
        "xiaoyun",
    }
    assert not chart_keys & {
        "data_quality_grade",
        "is_partial",
        "partial_basis",
        "day_master",
        "undetermined_fields",
        # 生肖一律以立春換年，不隨採用的年界改變（FR-079）。
        "zodiac_branch",
        "sun_signs",
        "seasonal_states",
        "month_commander",
    }
    for position in ("month", "day", "hour"):
        before = default["chart"]["pillars"][position]
        after = changed["chart"]["pillars"][position]
        # 年柱旬空的落宮（`in_void.year_xun`）依年柱計算，其餘欄位不變。
        assert {k: v for k, v in after.items() if k != "in_void"} == {
            k: v for k, v in before.items() if k != "in_void"
        }
        assert after["in_void"]["day_xun"] == before["in_void"]["day_xun"]


# --- US7 #12：立春與晚子時跨春節前後各一分鐘 ---------------------------------------


@pytest.mark.parametrize(
    ("clock", "year_boundary", "year", "month", "direction"),
    [
        ("2024-02-04T16:26", "lichun", "癸卯", "乙丑", "backward"),
        ("2024-02-04T16:28", "lichun", "甲辰", "丙寅", "forward"),
        ("2024-02-04T16:26", "lunar_new_year", "癸卯", "乙丑", "backward"),
        ("2024-02-04T16:28", "lunar_new_year", "癸卯", "丙寅", "backward"),
        ("2024-02-09T22:59", "lichun", "甲辰", "丙寅", "forward"),
        ("2024-02-09T23:01", "lichun", "甲辰", "丙寅", "forward"),
        ("2024-02-09T22:59", "lunar_new_year", "癸卯", "丙寅", "backward"),
        ("2024-02-09T23:01", "lunar_new_year", "甲辰", "丙寅", "forward"),
    ],
)
def test_us7_12_one_minute_around_lichun_and_late_zi_new_year(
    service: BaziService,
    clock: str,
    year_boundary: str,
    year: str,
    month: str,
    direction: str,
) -> None:
    # 參考時刻就是 spec 的 16:27（UTC+8），正月初一就是 2 月 10 日。
    assert ref_jie(2024, "lichun") == datetime(2024, 2, 4, 8, 27, tzinfo=UTC)
    assert ref_new_year(2024) == date(2024, 2, 10)
    expected = ref_chart(_local(clock), year_boundary)
    assert expected == RefChart(year, month, direction)

    chart = _document(service, _local(clock), {"year_boundary": year_boundary})["chart"]
    assert _label(chart["pillars"]["year"]["ganzhi"]) == expected.year
    assert _label(chart["pillars"]["month"]["ganzhi"]) == expected.month
    assert chart["dayun"]["direction"] == expected.direction
    # 大運自當時月柱依方向起步（FR-032）。
    order = [ref_label(i) for i in range(60)]
    sign = 1 if expected.direction == "forward" else -1
    first = order[(order.index(expected.month) + sign) % 60]
    assert _label(chart["dayun"]["steps"][0]["ganzhi"]) == first
