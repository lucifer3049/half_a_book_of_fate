"""T195：胎元、胎息、命宮、身宮的參考案例與中氣、節邊界（FR-070、FR-071；SC-022）。

追溯：US8 #1～#3；US3 #15；research R-23；素材 2.5.0 §6.9、§19.0。

- P1～P6 抄自素材 §19.0；納音依素材 §5.2 對照表人工查得。
- `bazi_auxiliary_shouxing.csv`（T193）是寿星的輸出：只含未過中氣的輸入，沒有身宮古法。
- 節氣時刻取自 `solar_terms.csv` 與 `zhongqi_1996_guyu_shouxing.csv`，不取自受測系統。
  捨入模糊的時刻以 `T_low`、`T_high` 的外側各一分鐘檢查。
- 中氣兩側的宮位以 `_palace_hand_count`（逐宮數）推得，該模組不 import 產品程式。

已過中氣與身宮古法沒有開源實作可比對，只有素材案例與手推法（SC-022）。輸入都是合成時刻。
"""

from __future__ import annotations

import dataclasses
from collections import Counter
from collections.abc import Mapping
from datetime import datetime, timedelta
from typing import Final, NamedTuple

import pytest

from hbof.bazi import (
    AuxiliaryPillar,
    AuxiliaryPillars,
    BaziChart,
    BaziChartInput,
    BaziService,
    Palaces,
    build_bazi_service,
)
from hbof.calendar import (
    BirthMomentInput,
    CalendarRuleSettingsInput,
    CalendarService,
    GregorianDateParts,
    MinuteTime,
)
from tests.reference._fixtures import (
    ganzhi_index,
    load_provenance,
    load_rows,
    parse_bool,
    parse_utc,
)
from tests.reference.bazi_material_cases import (
    BAZI_MATERIAL_FILE,
    BAZI_MATERIAL_VERSION,
    Provenance,
    SourceKind,
)
from tests.reference.test_bazi_vs_shouxing import ELEMENTS, NAYIN
from tests.unit.bazi import _palace_hand_count as hand

pytestmark = pytest.mark.reference

FIXTURE: Final = "bazi_auxiliary_shouxing.csv"
MIN_CASES: Final = 200
MINUTE: Final = timedelta(minutes=1)
STEMS: Final = "甲乙丙丁戊己庚辛壬癸"
BRANCHES: Final = "子丑寅卯辰巳午未申酉戌亥"


@pytest.fixture(scope="module")
def service(calendar_service: CalendarService) -> BaziService:
    return build_bazi_service(calendar_service)


def _chart(
    service: BaziService,
    clock: datetime,
    *,
    timezone: str = "Asia/Taipei",
    longitude: float | None = None,
    **settings: str,
) -> BaziChart:
    chart = service.chart(
        BaziChartInput(
            moment=BirthMomentInput(
                calendar="gregorian",
                gregorian_date=GregorianDateParts(clock.year, clock.month, clock.day),
                time=MinuteTime(hour=clock.hour, minute=clock.minute),
                timezone=timezone,
                longitude=longitude,
                settings=CalendarRuleSettingsInput(**settings),
            ),
            gender="male",
        )
    ).chart
    assert chart is not None
    return chart


def _label(pillar: AuxiliaryPillar) -> str:
    ganzhi = pillar.ganzhi
    label = STEMS[ganzhi.stem] + BRANCHES[ganzhi.branch]
    assert ganzhi.index == ganzhi_index(label)
    return label


def _auxiliary(chart: BaziChart) -> AuxiliaryPillars:
    assert isinstance(chart.auxiliary_pillars, AuxiliaryPillars)
    return chart.auxiliary_pillars


def _palaces(chart: BaziChart) -> Palaces:
    palaces = _auxiliary(chart).palaces
    assert palaces is not None
    return palaces


def _palace_pillars(chart: BaziChart) -> tuple[AuxiliaryPillar, ...]:
    """命宮、身宮今法、身宮古法。"""
    palaces = _palaces(chart)
    return (palaces.ming_gong, palaces.shen_gong.modern, palaces.shen_gong.classical)


def _palace_labels(chart: BaziChart) -> tuple[str, ...]:
    return tuple(_label(pillar) for pillar in _palace_pillars(chart))


def _hand_counted(year_stem: str, palace_month: str, hour: str) -> tuple[str, ...]:
    return tuple(
        hand.palace_ganzhi(year_stem, branch(palace_month, hour))
        for branch in (
            hand.ming_gong_branch,
            hand.shen_gong_modern_branch,
            hand.shen_gong_classical_branch,
        )
    )


# --- 素材案例 P1～P6（US8 #1） --------------------------------------------------------


class MaterialCase(NamedTuple):
    """`expected` 依序為胎元、胎息、命宮、身宮今法、身宮古法的（干支, 納音代碼）。"""

    case_id: str
    clock: datetime
    pillars: str
    expected: tuple[tuple[str, str], ...]


MATERIAL_SOURCE: Final = Provenance(
    kind=SourceKind.MATERIAL,
    source_file=BAZI_MATERIAL_FILE,
    section="§19.0 胎元、胎息、命宮、身宮驗證案例（P1～P6）；納音 §5.2",
    version=BAZI_MATERIAL_VERSION,
)
MATERIAL_CASES: Final = (
    MaterialCase(
        "P1",
        datetime(1988, 4, 25, 6, 30),  # noqa: DTZ001
        "戊辰 丙辰 庚戌 己卯",
        (
            ("丁未", "tian_he_shui"),
            ("乙卯", "da_xi_shui"),
            ("辛酉", "shi_liu_mu"),
            ("辛酉", "shi_liu_mu"),
            ("乙卯", "da_xi_shui"),
        ),
    ),
    MaterialCase(
        "P2",
        datetime(1988, 4, 25, 7, 30),  # noqa: DTZ001
        "戊辰 丙辰 庚戌 庚辰",
        (
            ("丁未", "tian_he_shui"),
            ("乙卯", "da_xi_shui"),
            ("庚申", "shi_liu_mu"),
            ("壬戌", "da_hai_shui"),
            ("甲寅", "da_xi_shui"),
        ),
    ),
    MaterialCase(
        "P3",
        datetime(1991, 2, 10, 10, 0),  # noqa: DTZ001
        "辛未 庚寅 辛亥 癸巳",
        (
            ("辛巳", "bai_la_jin"),
            ("丙寅", "lu_zhong_huo"),
            ("戊戌", "ping_di_mu"),
            ("丙申", "shan_xia_huo"),
            ("壬辰", "chang_liu_shui"),
        ),
    ),
    MaterialCase(
        "P4",
        datetime(1967, 1, 25, 16, 0),  # noqa: DTZ001
        "丙午 辛丑 己丑 壬申",
        (
            ("壬辰", "chang_liu_shui"),
            ("甲子", "hai_zhong_jin"),
            ("乙未", "sha_zhong_jin"),
            ("己亥", "ping_di_mu"),
            ("辛丑", "bi_shang_tu"),
        ),
    ),
    MaterialCase(
        "P5",
        datetime(1984, 2, 10, 6, 0),  # noqa: DTZ001
        "甲子 丙寅 甲戌 丁卯",
        (
            ("丁巳", "sha_zhong_tu"),
            ("己卯", "cheng_tou_tu"),
            ("丙子", "jian_xia_shui"),
            ("庚午", "lu_pang_tu"),
            ("庚午", "lu_pang_tu"),
        ),
    ),
    MaterialCase(
        "P6",
        datetime(1984, 2, 10, 4, 0),  # noqa: DTZ001
        "甲子 丙寅 甲戌 丙寅",
        (
            ("丁巳", "sha_zhong_tu"),
            ("己卯", "cheng_tou_tu"),
            ("丁丑", "jian_xia_shui"),
            ("己巳", "da_lin_mu"),
            ("辛未", "lu_pang_tu"),
        ),
    ),
)


@pytest.mark.parametrize("case", MATERIAL_CASES, ids=lambda case: case.case_id)
def test_material_cases(service: BaziService, case: MaterialCase) -> None:
    chart = _chart(service, case.clock)
    pillars = chart.pillars
    assert [
        detail and detail.ganzhi.index
        for detail in (pillars.year, pillars.month, pillars.day, pillars.hour)
    ] == [ganzhi_index(label) for label in case.pillars.split()], MATERIAL_SOURCE
    auxiliary = _auxiliary(chart)
    assert auxiliary.tai_yuan is not None and auxiliary.tai_xi is not None
    found = (auxiliary.tai_yuan, auxiliary.tai_xi, *_palace_pillars(chart))
    assert tuple((_label(p), p.nayin.code.value) for p in found) == case.expected, (
        MATERIAL_SOURCE
    )


# --- 寿星交叉核對（SC-022） -----------------------------------------------------------


def _fixture_clock(row: Mapping[str, str]) -> datetime:
    moment = datetime.fromisoformat(row["local_datetime"])
    assert moment.utcoffset() == timedelta(hours=8)
    return moment.replace(tzinfo=None)


def test_shouxing_cases_cover_the_sc022_input_space() -> None:
    rows = load_rows(FIXTURE)
    clocks = [_fixture_clock(row) for row in rows]
    assert len(set(clocks)) == len(rows) >= MIN_CASES
    assert (min(clocks).year, max(clocks).year) == (1900, 2100)
    combinations = Counter(
        (row["month_pillar"][1], row["hour_pillar"][1]) for row in rows
    )
    assert len(combinations) == 12 * 12
    # 晚子時不收；距節與中氣都超過 30 分鐘，且未過中氣。
    assert all(clock.hour != 23 for clock in clocks)
    assert all(int(row["minutes_after_jie"]) >= 30 for row in rows)
    assert all(int(row["minutes_before_zhongqi"]) >= 30 for row in rows)

    provenance = load_provenance(FIXTURE)
    assert provenance["query_params"]["package_version"] == "1.5.0"
    selection = provenance["input_selection"]
    assert selection["seed"]
    assert set(selection["redraws"]) == {
        "within_30_minutes_of_jie",
        "before_the_jie_of_the_month",
        "after_zhongqi",
        "within_30_minutes_of_zhongqi",
    }
    assert selection["excluded_after_comparison"] == 0


def test_every_shouxing_case_matches(service: BaziService) -> None:
    """四柱、四項（身宮取今法）與納音；任何一筆不同都列出，不排除。"""
    compared = 0
    mismatches: list[str] = []
    for row in load_rows(FIXTURE):
        chart = _chart(service, _fixture_clock(row), timezone=row["timezone"])
        pillars = chart.pillars
        details = (pillars.year, pillars.month, pillars.day, pillars.hour)
        auxiliary = _auxiliary(chart)
        assert auxiliary.tai_yuan is not None and auxiliary.tai_xi is not None
        palaces = _palaces(chart)
        found = {
            "tai_yuan": auxiliary.tai_yuan,
            "tai_xi": auxiliary.tai_xi,
            "ming_gong": palaces.ming_gong,
            "shen_gong_modern": palaces.shen_gong.modern,
        }
        actual = (
            *(detail and detail.ganzhi.index for detail in details),
            *(
                (p.ganzhi.index, p.nayin.code.value, p.nayin.element)
                for p in found.values()
            ),
        )
        expected = (
            *(
                ganzhi_index(row[f"{position}_pillar"])
                for position in ("year", "month", "day", "hour")
            ),
            *(
                (
                    ganzhi_index(row[name]),
                    NAYIN[row[f"{name}_nayin"]],
                    ELEMENTS[row[f"{name}_nayin"][-1]],
                )
                for name in found
            ),
        )
        assert palaces.basis.is_after_zhongqi is False, row["case_id"]
        compared += 1
        if actual != expected:
            mismatches.append(f"{row['case_id']}: {expected!r} != {actual!r}")
    assert mismatches == [], "\n".join(mismatches)
    assert compared == load_provenance(FIXTURE)["fixture"]["rows"] >= MIN_CASES


# --- 節氣交接前後各一分鐘 -------------------------------------------------------------


class TermSides(NamedTuple):
    """交接前一分鐘與後一分鐘（UTC 鐘面）；捨入模糊時取 T_low、T_high 的外側。"""

    before: datetime
    after: datetime


def _term_sides(fixture: str, year: int, term_code: str) -> TermSides:
    row = next(
        row
        for row in load_rows(fixture)
        if row["year"] == str(year) and row["term_code"] == term_code
    )
    if parse_bool(row["rounding_ambiguous"]):
        low, high = parse_utc(row["T_low"]), parse_utc(row["T_high"])
    else:
        low = high = parse_utc(row["rounded_minute_utc"])
    return TermSides(
        (low - MINUTE).replace(tzinfo=None), (high + MINUTE).replace(tzinfo=None)
    )


# 原局欄位：`pillars` 到 `geju`。`dayun`、`liunian` 依絕對時刻計算，不在相等比對內。
_CHART_FIELDS: Final = tuple(field.name for field in dataclasses.fields(BaziChart))
NATAL_FIELDS: Final = _CHART_FIELDS[
    _CHART_FIELDS.index("pillars") : _CHART_FIELDS.index("geju") + 1
]


def _assert_only_the_palaces_differ(
    before: BaziChart, after: BaziChart, elapsed: timedelta
) -> None:
    assert len(NATAL_FIELDS) == 10
    for name in NATAL_FIELDS:
        assert getattr(before, name) == getattr(after, name), name
    assert _auxiliary(before).tai_yuan == _auxiliary(after).tai_yuan
    assert _auxiliary(before).tai_xi == _auxiliary(after).tai_xi
    # US3 #15：距同一個節的分鐘數只差這段經過時間。
    assert before.dayun is not None and after.dayun is not None
    assert before.dayun.qiyun.jie_code is after.dayun.qiyun.jie_code
    shift = (
        before.dayun.qiyun.minutes_diff.earliest
        - after.dayun.qiyun.minutes_diff.earliest
    )
    assert abs(shift) == elapsed // MINUTE


# （年, 中氣, 交接前的月支, 交接後的定宮月支, 立春年干, UTC 鐘面的時支）。
# 2024 年小滿為 12:59～13:00，前後一分鐘跨時辰，所以改取 2020 年。
ZHONGQI: Final = (
    (2024, "dahan", "丑", "寅", "癸", "未"),
    (2024, "yushui", "寅", "卯", "甲", "寅"),
    (2024, "chunfen", "卯", "辰", "甲", "寅"),
    (2024, "guyu", "辰", "巳", "甲", "未"),
    (2020, "xiaoman", "巳", "午", "庚", "未"),
    (2024, "xiazhi", "午", "未", "甲", "戌"),
    (2024, "dashu", "未", "申", "甲", "辰"),
    (2024, "chushu", "申", "酉", "甲", "未"),
    (2024, "qiufen", "酉", "戌", "甲", "午"),
    (2024, "shuangjiang", "戌", "亥", "甲", "亥"),
    (2024, "xiaoxue", "亥", "子", "甲", "戌"),
    (2024, "dongzhi", "子", "丑", "甲", "巳"),
)


@pytest.mark.parametrize(
    ("year", "term_code", "month", "next_month", "year_stem", "hour"), ZHONGQI
)
def test_palaces_change_at_every_zhongqi(
    service: BaziService,
    year: int,
    term_code: str,
    month: str,
    next_month: str,
    year_stem: str,
    hour: str,
) -> None:
    sides = _term_sides("solar_terms.csv", year, term_code)
    before = _chart(service, sides.before, timezone="UTC")
    after = _chart(service, sides.after, timezone="UTC")
    assert _palace_labels(before) == _hand_counted(year_stem, month, hour)
    assert _palace_labels(after) == _hand_counted(year_stem, next_month, hour)
    for chart, is_after in ((before, False), (after, True)):
        basis = _palaces(chart).basis
        assert basis.zhongqi.code.value == term_code
        assert basis.is_after_zhongqi is is_after
        assert basis.is_near_zhongqi is True
    _assert_only_the_palaces_differ(before, after, sides.after - sides.before)


def test_1996_guyu_matches_the_material(service: BaziService) -> None:
    """US8 #2；六個結果抄自素材 §19.0「中氣邊界」。"""
    sides = _term_sides("zhongqi_1996_guyu_shouxing.csv", 1996, "guyu")
    taipei = timedelta(hours=8)
    before = _chart(service, sides.before + taipei)
    after = _chart(service, sides.after + taipei)
    assert _palace_labels(before) == ("己亥", "乙未", "癸巳")
    assert _palace_labels(after) == ("戊戌", "丙申", "壬辰")
    _assert_only_the_palaces_differ(before, after, sides.after - sides.before)


# （年, 節, 交接前的中氣, 交接後的中氣）。2024 年寒露為 19:00，前後一分鐘跨時辰，改取
# 2020 年；立春另測。
JIE: Final = (
    (2024, "xiaohan", "dongzhi", "dahan"),
    (2024, "jingzhe", "yushui", "chunfen"),
    (2024, "qingming", "chunfen", "guyu"),
    (2024, "lixia", "guyu", "xiaoman"),
    (2024, "mangzhong", "xiaoman", "xiazhi"),
    (2024, "xiaoshu", "xiazhi", "dashu"),
    (2024, "liqiu", "dashu", "chushu"),
    (2024, "bailu", "chushu", "qiufen"),
    (2020, "hanlu", "qiufen", "shuangjiang"),
    (2024, "lidong", "shuangjiang", "xiaoxue"),
    (2024, "daxue", "xiaoxue", "dongzhi"),
)


@pytest.mark.parametrize(("year", "term_code", "zhongqi", "next_zhongqi"), JIE)
def test_palaces_do_not_change_at_a_jie(
    service: BaziService, year: int, term_code: str, zhongqi: str, next_zhongqi: str
) -> None:
    sides = _term_sides("solar_terms.csv", year, term_code)
    before = _chart(service, sides.before, timezone="UTC")
    after = _chart(service, sides.after, timezone="UTC")
    assert before.pillars.month.ganzhi != after.pillars.month.ganzhi
    assert _palace_pillars(before) == _palace_pillars(after)
    old, new = _palaces(before).basis, _palaces(after).basis
    assert old.palace_month_branch == new.palace_month_branch
    assert (old.zhongqi.code.value, old.is_after_zhongqi) == (zhongqi, True)
    assert (new.zhongqi.code.value, new.is_after_zhongqi) == (next_zhongqi, False)


@pytest.mark.parametrize("year_boundary", ["lichun", "lunar_new_year"])
def test_palace_stems_change_at_lichun(
    service: BaziService, year_boundary: str
) -> None:
    """2024 年立春 08:27Z（辰時）：宮支不變，宮干由癸年改為甲年，不隨年界設定。"""
    sides = _term_sides("solar_terms.csv", 2024, "lichun")
    before = _chart(service, sides.before, timezone="UTC", year_boundary=year_boundary)
    after = _chart(service, sides.after, timezone="UTC", year_boundary=year_boundary)
    assert _palace_labels(before) == _hand_counted("癸", "寅", "辰")
    assert _palace_labels(after) == _hand_counted("甲", "寅", "辰")
    assert (
        _palaces(before).basis.year_stem,
        _palaces(after).basis.year_stem,
    ) == (9, 0)


@pytest.mark.parametrize("year_boundary", ["lichun", "lunar_new_year"])
def test_palaces_do_not_follow_the_year_boundary(
    service: BaziService, year_boundary: str
) -> None:
    """US8 #3；1967-01-25 16:00。"""
    clock = datetime(1967, 1, 25, 16, 0)  # noqa: DTZ001
    chart = _chart(service, clock, year_boundary=year_boundary)
    assert _palace_labels(chart)[0] == "乙未"


def test_palaces_follow_the_true_solar_hour_but_the_zhongqi_does_not(
    service: BaziService,
) -> None:
    """2024 年夏至 20:51Z 後 9 分鐘；東經 87.6 度的太陽時約早 2 小時 11 分。

    鐘面 05:00（卯時）在夏至之後，校正後約 02:49（丑時）看似在前；是否已過中氣只比
    絕對時刻，所以兩者都已過。
    """
    clock = datetime(2024, 6, 21, 5, 0)  # noqa: DTZ001
    off, on = (
        _chart(
            service,
            clock,
            timezone="Asia/Shanghai",
            longitude=87.6,
            true_solar_time=setting,
        )
        for setting in ("off", "on")
    )
    assert _palace_labels(off) == _hand_counted("甲", "未", "卯")
    assert _palace_labels(on) == _hand_counted("甲", "未", "丑")
    assert _palaces(off).basis.is_after_zhongqi is True
    assert _palaces(on).basis.is_after_zhongqi is True
