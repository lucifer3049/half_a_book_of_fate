"""T166：至少 500 組相同完整輸入與寿星（`lunar_python`）逐欄交叉核對。

追溯：SC-003；OD-06；R-13。

- 預期值取自 `bazi_cases_shouxing.csv`（T174 工具輸出的來源原文），在此以字面量對照表
  轉成語言中立代碼；四柱以外的欄位不由四柱推算，也不以被測系統自證。
- 每個欄位都對全部案例比對，沒有排除清單；不一致時列出輸入與兩邊的值（⛔ 停止規則：
  查證並提報，不得排除欄位或修改預期值）。
- 流年年份清單不取自來源的 `Yun`：起年由 `solar_terms.csv` 的立春判定，迄年由
  `test_bazi_dayun_reference.py` 的獨立折算函式（只用標準函式庫與參考 fixture）推得；
  各年干支取自來源。
- 輸入全為固定種子的合成時刻，不含真實個資。
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any, Final

import pytest

from hbof.bazi import BaziChart, BaziChartInput, build_bazi_service
from hbof.bazi.domain.models import PillarDetail
from hbof.calendar import (
    BirthMomentInput,
    CalendarService,
    GregorianDateParts,
    MinuteTime,
)
from tests.reference._fixtures import (
    fixture_path,
    ganzhi_index,
    load_provenance,
    load_rows,
)
from tests.reference.test_bazi_dayun_reference import (
    ref_add_years,
    ref_interval,
    ref_lichun_year,
    ref_qiyun,
)

pytestmark = pytest.mark.reference

FIXTURE: Final = "bazi_cases_shouxing.csv"
MIN_CASES: Final = 500
POSITIONS: Final = ("year", "month", "day", "hour")
UTC8: Final = timedelta(hours=8)

# --- 來源原文 → 語言中立代碼（data-model §0、§1.1–§1.4） ------------------------------

STEMS: Final = "甲乙丙丁戊己庚辛壬癸"
BRANCHES: Final = "子丑寅卯辰巳午未申酉戌亥"
ELEMENTS: Final = {"木": 0, "火": 1, "土": 2, "金": 3, "水": 4}
YIN_YANG: Final = {"阳": "yang", "阴": "yin"}
TEN_GODS: Final = {
    "比肩": "bijian",
    "劫财": "jiecai",
    "食神": "shishen",
    "伤官": "shangguan",
    "偏财": "piancai",
    "正财": "zhengcai",
    "七杀": "qisha",
    "正官": "zhengguan",
    "偏印": "pianyin",
    "正印": "zhengyin",
}
DAY_MASTER: Final = {"日主": "day_master"}
GROWTH_STAGES: Final = {
    "长生": "changsheng",
    "沐浴": "muyu",
    "冠带": "guandai",
    "临官": "linguan",
    "帝旺": "diwang",
    "衰": "shuai",
    "病": "bing",
    "死": "si",
    "墓": "mu",
    "绝": "jue",
    "胎": "tai",
    "养": "yang",
}
NAYIN: Final = {
    "海中金": "hai_zhong_jin",
    "炉中火": "lu_zhong_huo",
    "大林木": "da_lin_mu",
    "路旁土": "lu_pang_tu",
    "剑锋金": "jian_feng_jin",
    "山头火": "shan_tou_huo",
    "涧下水": "jian_xia_shui",
    "城头土": "cheng_tou_tu",
    "白蜡金": "bai_la_jin",
    "杨柳木": "yang_liu_mu",
    "泉中水": "quan_zhong_shui",
    "屋上土": "wu_shang_tu",
    "霹雳火": "pi_li_huo",
    "松柏木": "song_bai_mu",
    "长流水": "chang_liu_shui",
    "沙中金": "sha_zhong_jin",
    "山下火": "shan_xia_huo",
    "平地木": "ping_di_mu",
    "壁上土": "bi_shang_tu",
    "金箔金": "jin_bo_jin",
    "覆灯火": "fu_deng_huo",
    "天河水": "tian_he_shui",
    "大驿土": "da_yi_tu",
    "钗钏金": "chai_chuan_jin",
    "桑柘木": "sang_zhe_mu",
    "大溪水": "da_xi_shui",
    "沙中土": "sha_zhong_tu",
    "天上火": "tian_shang_huo",
    "石榴木": "shi_liu_mu",
    "大海水": "da_hai_shui",
}
# 氣位依獨立藏干表的長度與位置：單一藏干為專氣，其餘依序本氣、中氣、餘氣。
QI_POSITIONS: Final = {
    1: ("zhuanqi",),
    2: ("benqi", "zhongqi"),
    3: ("benqi", "zhongqi", "yuqi"),
}


# --- 預期值（來源） ------------------------------------------------------------------


def _per_pillar(
    row: Mapping[str, str], column: str, convert: Callable[[str], object]
) -> tuple[object, ...]:
    return tuple(convert(row[f"{position}_{column}"]) for position in POSITIONS)


def _hidden(text: str) -> tuple[tuple[int, str], ...]:
    stems = text.split()
    return tuple(
        (STEMS.index(stem), qi)
        for stem, qi in zip(stems, QI_POSITIONS[len(stems)], strict=True)
    )


def _void(text: str) -> tuple[int, ...]:
    return tuple(sorted(BRANCHES.index(branch) for branch in text))


def _local(row: Mapping[str, str]) -> datetime:
    """UTC+8 鐘面（無時區標記，供折算函式使用）。"""
    moment = datetime.fromisoformat(row["local_datetime"])
    assert moment.utcoffset() == UTC8
    return moment.replace(tzinfo=None)


def expected_liunian_years(row: Mapping[str, str]) -> range:
    """FR-034：出生所屬立春年至第 10 步結束的西元年，只用獨立參考推得。"""
    clock = _local(row)
    birth_utc = (clock - UTC8).replace(tzinfo=UTC)
    start, _ = ref_interval(birth_utc)
    lichun_year = ref_lichun_year(start)
    is_yang_year = STEMS.index(row["year_pillar"][0]) % 2 == 0
    candidates = ref_qiyun(
        birth_utc=birth_utc,
        clock_local=clock,
        forward=is_yang_year == (row["gender"] == "male"),
        conversion="minute",
    )
    # 節分鐘模稜時有兩組；兩組的迄年必須相同，否則這筆輸入無法獨立判定年份清單。
    end_years = {ref_add_years(item.first_jiaoyun, 100).year for item in candidates}
    assert len(end_years) == 1, (row["case_id"], end_years)
    return range(lichun_year, end_years.pop() + 1)


def _expected_liunian(row: Mapping[str, str]) -> tuple[tuple[int, int], ...]:
    first = int(row["liunian_first_year"])
    source = {first + k: label for k, label in enumerate(row["liunian"].split())}
    return tuple(
        (year, ganzhi_index(source[year])) for year in expected_liunian_years(row)
    )


def _expected_void_hits(
    row: Mapping[str, str],
) -> tuple[tuple[bool, bool], ...]:
    day_void, year_void = row["day_xunkong"], row["year_xunkong"]
    branches = [row[f"{position}_pillar"][1] for position in POSITIONS]
    return tuple((branch in day_void, branch in year_void) for branch in branches)


# --- 系統值 --------------------------------------------------------------------------


def _pillars(chart: BaziChart) -> tuple[PillarDetail, ...]:
    found = tuple(getattr(chart.pillars, position) for position in POSITIONS)
    assert all(isinstance(pillar, PillarDetail) for pillar in found)
    return found


@dataclass(frozen=True, slots=True)
class Field:
    """一個 SC-003 欄位：來源取值、系統取值。"""

    name: str
    expected: Callable[[Mapping[str, str]], object]
    actual: Callable[[BaziChart], object]


def _actual_void(chart: BaziChart) -> object:
    void = chart.void
    assert void is not None and void.day_xun is not None and void.year_xun is not None
    return tuple(
        tuple(sorted(xun.void_branches)) for xun in (void.day_xun, void.year_xun)
    )


def _actual_dayun(chart: BaziChart) -> object:
    assert chart.dayun is not None
    return tuple(step.ganzhi.index for step in chart.dayun.steps)


def _actual_liunian(chart: BaziChart) -> object:
    assert chart.liunian is not None
    return tuple((entry.year, entry.ganzhi.index) for entry in chart.liunian)


FIELDS: Final = (
    Field(
        "pillars",
        lambda row: _per_pillar(row, "pillar", ganzhi_index),
        lambda chart: tuple(p.ganzhi.index for p in _pillars(chart)),
    ),
    Field(
        "elements",
        lambda row: _per_pillar(
            row, "wuxing", lambda text: tuple(ELEMENTS[char] for char in text)
        ),
        lambda chart: tuple(
            (p.stem_element, p.branch_element) for p in _pillars(chart)
        ),
    ),
    Field(
        "yin_yang",
        lambda row: _per_pillar(
            row, "yinyang", lambda text: tuple(YIN_YANG[char] for char in text)
        ),
        lambda chart: tuple(
            (p.stem_yin_yang.value, p.branch_yin_yang.value) for p in _pillars(chart)
        ),
    ),
    Field(
        "stem_ten_gods",
        lambda row: _per_pillar(
            row, "shishen_gan", lambda text: (TEN_GODS | DAY_MASTER)[text]
        ),
        lambda chart: tuple(
            p.stem_ten_god and p.stem_ten_god.value for p in _pillars(chart)
        ),
    ),
    Field(
        "hidden_stems",
        lambda row: _per_pillar(row, "hide_gan", _hidden),
        lambda chart: tuple(
            tuple((h.stem, h.qi_position.value) for h in p.hidden_stems)
            for p in _pillars(chart)
        ),
    ),
    Field(
        "hidden_stem_ten_gods",
        lambda row: _per_pillar(
            row,
            "shishen_zhi",
            lambda text: tuple(TEN_GODS[name] for name in text.split()),
        ),
        lambda chart: tuple(
            tuple(h.ten_god and h.ten_god.value for h in p.hidden_stems)
            for p in _pillars(chart)
        ),
    ),
    Field(
        "growth_stages",
        lambda row: _per_pillar(row, "dishi", GROWTH_STAGES.__getitem__),
        lambda chart: tuple(
            p.growth_stage and p.growth_stage.value for p in _pillars(chart)
        ),
    ),
    Field(
        "nayin",
        # 納音五行取名稱尾字。
        lambda row: _per_pillar(
            row, "nayin", lambda text: (NAYIN[text], ELEMENTS[text[-1]])
        ),
        lambda chart: tuple(
            (p.nayin.code.value, p.nayin.element) for p in _pillars(chart)
        ),
    ),
    Field(
        "void_branches",
        lambda row: (_void(row["day_xunkong"]), _void(row["year_xunkong"])),
        _actual_void,
    ),
    Field(
        "void_hits",
        _expected_void_hits,
        lambda chart: tuple(
            (p.in_void.day_xun, p.in_void.year_xun) for p in _pillars(chart)
        ),
    ),
    Field(
        "dayun",
        lambda row: tuple(ganzhi_index(label) for label in row["dayun"].split()),
        _actual_dayun,
    ),
    Field("liunian", _expected_liunian, _actual_liunian),
)
FIELD_NAMES: Final = tuple(field.name for field in FIELDS)
# 每組案例比對的值數；流年依各案例的年份清單，另行計數。
VALUES_PER_CASE: Final = {
    "pillars": 4,
    "elements": 8,
    "yin_yang": 8,
    "stem_ten_gods": 4,
    "growth_stages": 4,
    "nayin": 8,
    "void_branches": 4,
    "void_hits": 8,
    "dayun": 10,
}


@pytest.fixture(scope="module")
def cases() -> tuple[dict[str, str], ...]:
    assert fixture_path(FIXTURE).is_file(), (
        f"{FIXTURE} is missing; run "
        "tests/reference/tools/build_bazi_cases_shouxing.py (T174)"
    )
    return load_rows(FIXTURE)


@pytest.fixture(scope="module")
def charts(
    cases: tuple[dict[str, str], ...], calendar_service: CalendarService
) -> dict[str, BaziChart]:
    """每組輸入在相同口徑下的系統命盤（八字層用預設值）。"""
    service = build_bazi_service(calendar_service)
    result: dict[str, BaziChart] = {}
    for row in cases:
        clock = _local(row)
        chart = service.chart(
            BaziChartInput(
                moment=BirthMomentInput(
                    calendar="gregorian",
                    gregorian_date=GregorianDateParts(
                        clock.year, clock.month, clock.day
                    ),
                    time=MinuteTime(hour=clock.hour, minute=clock.minute),
                    timezone=row["timezone"],
                    settings={
                        "late_zi_day": row["late_zi_day"],
                        "late_zi_hour_stem_basis": row["late_zi_hour_stem_basis"],
                    },
                ),
                gender=row["gender"],
            )
        ).chart
        assert chart is not None
        assert chart.data_quality_grade.value == "A" and not chart.is_partial
        result[row["case_id"]] = chart
    return result


def test_cases_cover_the_sc003_input_space(cases: tuple[dict[str, str], ...]) -> None:
    inputs = {
        (row["local_datetime"], row["gender"], row["late_zi_day"]) for row in cases
    }
    assert len(inputs) == len(cases) >= MIN_CASES
    assert {row["timezone"] for row in cases} == {"Etc/GMT-8"}

    years = {_local(row).year for row in cases}
    assert (min(years), max(years)) == (1900, 2100)
    assert len(years) >= 180

    directions = Counter(
        (row["gender"], STEMS.index(row["year_pillar"][0]) % 2) for row in cases
    )
    assert set(directions) == {
        ("male", 0),
        ("male", 1),
        ("female", 0),
        ("female", 1),
    }
    assert min(directions.values()) >= 125

    # 早子時、丑…亥、晚子時共 13 段；晚子時兩種口徑（`setSect` 1、2）都有。
    slots = Counter((_local(row).hour + 1) // 2 for row in cases)
    assert set(slots) == set(range(13))
    assert min(slots.values()) >= 38
    assert {row["month_pillar"][1] for row in cases} == set(BRANCHES)
    late_zi = Counter(
        (row["late_zi_day"], row["late_zi_hour_stem_basis"], row["sect"])
        for row in cases
        if _local(row).hour == 23
    )
    assert set(late_zi) == {
        ("advance", "follow_day_pillar", "1"),
        ("no_advance", "next_day", "2"),
    }


def test_provenance_records_normalisation_and_counts_per_field(
    cases: tuple[dict[str, str], ...],
) -> None:
    provenance = load_provenance(FIXTURE)
    assert provenance["query_params"]["package_version"] == "1.5.0"
    assert provenance["input_selection"]["seed"]
    assert provenance["input_selection"]["minimum_minutes_from_any_jie"] == 10
    assert set(provenance["normalisation"]) == set(FIELD_NAMES)
    counts = provenance["valid_comparisons"]
    assert set(counts) == set(FIELD_NAMES)
    for name, count in counts.items():
        assert count["cases"] == len(cases) >= MIN_CASES, name
        if name in VALUES_PER_CASE:
            assert count["values"] == len(cases) * VALUES_PER_CASE[name], name


def _size(value: Any) -> int:
    """巢狀 tuple 的末端值個數。"""
    return sum(_size(item) for item in value) if isinstance(value, tuple) else 1


@pytest.mark.parametrize("field", FIELDS, ids=lambda field: field.name)
def test_every_case_matches_shouxing(
    field: Field, cases: tuple[dict[str, str], ...], charts: dict[str, BaziChart]
) -> None:
    compared = values = 0
    mismatches: list[str] = []
    for row in cases:
        expected = field.expected(row)
        actual = field.actual(charts[row["case_id"]])
        compared += 1
        values += _size(expected)
        if actual != expected:
            mismatches.append(
                f"{row['case_id']} {row['local_datetime']} {row['timezone']} "
                f"{row['gender']} sect={row['sect']}: "
                f"shouxing={expected!r} system={actual!r}"
            )
    print(f"\nSC-003 {field.name}: {compared} cases, {values} values compared")
    assert mismatches == [], "\n".join(mismatches)
    recorded = load_provenance(FIXTURE)["valid_comparisons"][field.name]
    assert compared == recorded["cases"] >= MIN_CASES
    if field.name in VALUES_PER_CASE:
        assert values == recorded["values"]


def test_pillar_void_matches_shouxing_for_all_60_ganzhi(
    cases: tuple[dict[str, str], ...], charts: dict[str, BaziChart]
) -> None:
    """T285（FR-085；SC-003、SC-030）：四柱各自的旬空對照來源的 `day_xunkong`。

    旬空只看干支，故以 520 列的日柱建立 60 甲子對照。不加入 `FIELDS`：provenance 記錄
    的是既有欄位，fixture 不重產。
    """
    reference: dict[int, tuple[int, ...]] = {}
    for row in cases:
        void = _void(row["day_xunkong"])
        assert reference.setdefault(ganzhi_index(row["day_pillar"]), void) == void
    assert sorted(reference) == list(range(60))
    compared = 0
    for row in cases:
        for pillar in _pillars(charts[row["case_id"]]):
            actual = tuple(sorted(pillar.pillar_void.void_branches))
            assert actual == reference[pillar.ganzhi.index], (
                row["case_id"],
                pillar.position,
            )
            compared += 1
    assert compared == len(cases) * len(POSITIONS)
