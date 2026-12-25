"""T260：生肖、星座、司令與小運的參考案例（SC-027、SC-028；US10 #1～#4）。

追溯：FR-079～FR-082；data-model §2.33～§2.35；research R-33～R-36；素材 2.6.0 §2.3、
§6.8、§6.10、§14.2、§15.5、§19.0.1。

- 節氣時刻取自 `solar_terms.csv` 與 `zhongqi_1988_guyu_shouxing.csv`，正月初一取自
  `lunar_month_starts_shouxing.csv`，都不取自受測系統。前後各一分鐘；捨入模糊的時刻以
  `T_low`、`T_high` 的外側各一分鐘檢查。
- 生肖、星座、司令的預期值是人工抄寫的字面量。
- `bazi_xiaoyun_lunar_python.csv`（T257）是寿星的小運清單。
- Q1～Q8 抄自素材 §19.0.1。

輸入都是合成時刻。
"""

from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Final, NamedTuple

import pytest

from hbof.bazi import BaziChart, BaziChartInput, BaziService, build_bazi_service
from hbof.calendar import (
    BirthMomentInput,
    CalendarRuleSettingsInput,
    CalendarService,
    GregorianDateParts,
    MinuteTime,
    ShichenTime,
)
from tests.reference._fixtures import (
    ganzhi_index,
    load_provenance,
    load_rows,
    lunar_months,
    parse_bool,
    parse_utc,
)
from tests.unit.bazi.test_seasonal import BOUNDARY_DAYS, COMMANDERS

pytestmark = pytest.mark.reference

MINUTE: Final = timedelta(minutes=1)
DAY: Final = timedelta(days=1)
TAIPEI: Final = timedelta(hours=8)
STEMS: Final = "甲乙丙丁戊己庚辛壬癸"
BRANCHES: Final = "子丑寅卯辰巳午未申酉戌亥"
ZODIAC: Final = "鼠牛虎兔龍蛇馬羊猴雞狗豬"
SUN_SIGNS: Final = (
    "牡羊",
    "金牛",
    "雙子",
    "巨蟹",
    "獅子",
    "處女",
    "天秤",
    "天蠍",
    "射手",
    "摩羯",
    "水瓶",
    "雙魚",
)


@pytest.fixture(scope="module")
def service(calendar_service: CalendarService) -> BaziService:
    return build_bazi_service(calendar_service)


def _chart(
    service: BaziService,
    clock: datetime,
    *,
    timezone: str = "UTC",
    gender: str = "male",
    shichen: int | None = None,
    year_boundary: str = "lichun",
) -> BaziChart:
    """The chart of a clock reading, or of a whole shichen on its date."""
    chart = service.chart(
        BaziChartInput(
            moment=BirthMomentInput(
                calendar="gregorian",
                gregorian_date=GregorianDateParts(clock.year, clock.month, clock.day),
                time=(
                    MinuteTime(hour=clock.hour, minute=clock.minute)
                    if shichen is None
                    else ShichenTime(branch=shichen)
                ),
                timezone=timezone,
                settings=CalendarRuleSettingsInput(year_boundary=year_boundary),
            ),
            gender=gender,
        )
    ).chart
    assert chart is not None
    return chart


def _zodiac(chart: BaziChart) -> str:
    assert chart.zodiac_branch is not None
    return ZODIAC[chart.zodiac_branch]


def _signs(chart: BaziChart) -> tuple[str, ...]:
    return tuple(SUN_SIGNS[sign] for sign in chart.sun_signs)


def _commanders(chart: BaziChart) -> tuple[str, ...]:
    commander = chart.month_commander
    assert commander is not None
    return tuple(
        "".join(STEMS[stem] for stem in commander.segments[index].stems)
        for index in commander.current
    )


def _xiaoyun(chart: BaziChart) -> tuple[tuple[int, int, str], ...]:
    assert chart.xiaoyun is not None
    entries: list[tuple[int, int, str]] = []
    for entry in chart.xiaoyun:
        label = STEMS[entry.ganzhi.stem] + BRANCHES[entry.ganzhi.branch]
        assert entry.ganzhi.index == ganzhi_index(label)
        entries.append((entry.year, entry.virtual_age, label))
    return tuple(entries)


class Term(NamedTuple):
    """`low` 與 `high` 只在捨入模糊時不同（UTC 鐘面）。"""

    low: datetime
    high: datetime


def _term(
    year: int, term_code: str, fixture: str = "solar_terms.csv", *, exact: bool = False
) -> Term:
    row = next(
        row
        for row in load_rows(fixture)
        if row["year"] == str(year) and row["term_code"] == term_code
    )
    if parse_bool(row["rounding_ambiguous"]):
        assert not exact
        low, high = parse_utc(row["T_low"]), parse_utc(row["T_high"])
    else:
        low = high = parse_utc(row["rounded_minute_utc"])
    return Term(low.replace(tzinfo=None), high.replace(tzinfo=None))


def _new_year_day(year: int) -> date:
    return next(
        row.start_date
        for row in lunar_months("lunar_month_starts_shouxing.csv")
        if row.key == (year, 1, False)
    )


# --- 立春換生肖（US10 #3；SC-028） ----------------------------------------------------

LICHUN: Final = {
    1900: ("豬", "鼠"),
    1910: ("雞", "狗"),
    1920: ("羊", "猴"),
    1930: ("蛇", "馬"),
    1940: ("兔", "龍"),
    1950: ("牛", "虎"),
    1960: ("豬", "鼠"),
    1970: ("雞", "狗"),
    1980: ("羊", "猴"),
    1987: ("虎", "兔"),
    1988: ("兔", "龍"),
    1990: ("蛇", "馬"),
    2000: ("兔", "龍"),
    2010: ("牛", "虎"),
    2020: ("豬", "鼠"),
    2024: ("兔", "龍"),
    2025: ("龍", "蛇"),
}


@pytest.mark.parametrize("year_boundary", ["lichun", "lunar_new_year"])
@pytest.mark.parametrize("year", LICHUN)
def test_the_zodiac_changes_at_lichun(
    service: BaziService, year: int, year_boundary: str
) -> None:
    lichun = _term(year, "lichun")
    before, after = (
        _zodiac(_chart(service, clock, year_boundary=year_boundary))
        for clock in (lichun.low - MINUTE, lichun.high + MINUTE)
    )
    assert (before, after) == LICHUN[year]


def test_lichun_years_fall_on_both_sides_of_the_lunar_new_year() -> None:
    earlier = {
        year: _term(year, "lichun").low.date() < _new_year_day(year) for year in LICHUN
    }
    assert set(earlier.values()) == {True, False}
    assert (earlier[1988], earlier[1987]) == (True, False)


# --- 中氣換星座（SC-028） -------------------------------------------------------------

# （年, 中氣, 交接前, 交接後）
ZHONGQI: Final = (
    (2024, "dahan", "摩羯", "水瓶"),
    (2024, "yushui", "水瓶", "雙魚"),
    (2024, "chunfen", "雙魚", "牡羊"),
    (2024, "guyu", "牡羊", "金牛"),
    (2024, "xiaoman", "金牛", "雙子"),
    (2024, "xiazhi", "雙子", "巨蟹"),
    (2024, "dashu", "巨蟹", "獅子"),
    (2024, "chushu", "獅子", "處女"),
    (2024, "qiufen", "處女", "天秤"),
    (2024, "shuangjiang", "天秤", "天蠍"),
    (2024, "xiaoxue", "天蠍", "射手"),
    (2024, "dongzhi", "射手", "摩羯"),
)


@pytest.mark.parametrize(("year", "term_code", "before", "after"), ZHONGQI)
def test_the_sun_sign_changes_at_every_zhongqi(
    service: BaziService, year: int, term_code: str, before: str, after: str
) -> None:
    zhongqi = _term(year, term_code)
    assert _signs(_chart(service, zhongqi.low - MINUTE)) == (before,)
    assert _signs(_chart(service, zhongqi.high + MINUTE)) == (after,)


def test_the_transition_minute_has_the_new_sign(service: BaziService) -> None:
    guyu = _term(2024, "guyu", exact=True)
    assert _signs(_chart(service, guyu.low)) == ("金牛",)


def test_one_calendar_day_has_different_signs_in_different_years(
    service: BaziService,
) -> None:
    """春分在 1900 年是 3 月 21 日 01:39，2024 年是 3 月 20 日 03:06（UTC）。"""
    assert _term(1900, "chunfen").low == datetime.fromisoformat("1900-03-21T01:39")
    assert _term(2024, "chunfen").high == datetime.fromisoformat("2024-03-20T03:07")
    for year, sign in ((1900, "雙魚"), (2024, "牡羊")):
        noon = datetime.fromisoformat(f"{year}-03-20T12:00")
        assert _signs(_chart(service, noon)) == (sign,)


# --- 司令界線（US10 #4；SC-028） ------------------------------------------------------

# （節, 月支, 下一個節）
MONTHS: Final = (
    ("xiaohan", "丑", "lichun"),
    ("lichun", "寅", "jingzhe"),
    ("jingzhe", "卯", "qingming"),
    ("qingming", "辰", "lixia"),
    ("lixia", "巳", "mangzhong"),
    ("mangzhong", "午", "xiaoshu"),
    ("xiaoshu", "未", "liqiu"),
    ("liqiu", "申", "bailu"),
    ("bailu", "酉", "hanlu"),
    ("hanlu", "戌", "lidong"),
    ("lidong", "亥", "daxue"),
    ("daxue", "子", "xiaohan"),
)


@pytest.mark.parametrize("year", [1988, 2024])
@pytest.mark.parametrize(("jie_code", "branch", "_next"), MONTHS)
def test_the_commander_changes_whole_days_after_the_jie(
    service: BaziService, year: int, jie_code: str, branch: str, _next: str
) -> None:
    jie = _term(year, jie_code)
    names = [stems for stems, _ in COMMANDERS[branch]]
    assert _commanders(_chart(service, jie.high + MINUTE)) == (names[0],)
    for index, days in enumerate(BOUNDARY_DAYS[branch], start=1):
        before = _chart(service, jie.low + days * DAY - MINUTE)
        after = _chart(service, jie.high + days * DAY + MINUTE)
        assert _commanders(before) == (names[index - 1],)
        assert _commanders(after) == (names[index],)
        assert before.month_commander is not None and after.month_commander is not None
        assert before.month_commander.elapsed_days == days - 1
        assert after.month_commander.elapsed_days == days
        assert after.month_commander.jie.code.value == jie_code


@pytest.mark.parametrize(
    ("jie_code", "branch", "next_code"),
    [
        month
        for month in MONTHS
        if month[0] in {"qingming", "lixia", "mangzhong", "xiaoshu", "liqiu"}
    ],
)
def test_the_last_commander_stays_until_the_next_jie(
    service: BaziService, jie_code: str, branch: str, next_code: str
) -> None:
    jie, following = _term(2024, jie_code), _term(2024, next_code)
    last = COMMANDERS[branch][-1][0]
    clocks = (jie.high + 30 * DAY + MINUTE, following.low - MINUTE)
    assert clocks[0] < clocks[1]
    for clock in clocks:
        chart = _chart(service, clock)
        assert _commanders(chart) == (last,)
        assert chart.month_commander is not None
        assert chart.month_commander.elapsed_days == (clock - jie.high) // DAY
        assert chart.month_commander.elapsed_days >= 30


def test_nine_days_after_qingming_1988(service: BaziService) -> None:
    """US10 #4：交接後整 9 日的前一分鐘、恰好、後一分鐘。"""
    boundary = _term(1988, "qingming", exact=True).low + 9 * DAY + TAIPEI
    assert boundary == datetime.fromisoformat("1988-04-13T21:39")
    for offset, stem in ((-MINUTE, "乙"), (timedelta(0), "癸"), (MINUTE, "癸")):
        chart = _chart(service, boundary + offset, timezone="Asia/Taipei")
        assert _commanders(chart) == (stem,)


# --- 素材案例 Q1～Q8（SC-027） --------------------------------------------------------


def _taipei(
    service: BaziService,
    text: str,
    *,
    gender: str = "male",
    shichen: str | None = None,
) -> BaziChart:
    return _chart(
        service,
        datetime.fromisoformat(text),
        timezone="Asia/Taipei",
        gender=gender,
        shichen=None if shichen is None else BRANCHES.index(shichen),
    )


def test_q1(service: BaziService) -> None:
    chart = _taipei(service, "1988-04-25T06:00")
    assert _zodiac(chart) == "龍"
    assert _signs(chart) == ("金牛",)
    assert chart.seasonal_states is not None
    assert chart.seasonal_states.month_element == 2
    # 木囚、火休、土旺、金相、水死
    assert [state.value for state in chart.seasonal_states.states] == [
        "qiu",
        "xiu",
        "wang",
        "xiang",
        "si",
    ]
    pillars = chart.pillars
    assert [
        pillar.own_growth_stage.value
        for pillar in (pillars.year, pillars.month, pillars.day, pillars.hour)
        if pillar is not None
    ] == ["guandai", "guandai", "shuai", "bing"]
    assert _commanders(chart) == ("戊",)
    assert _xiaoyun(chart) == (
        (1988, 1, "庚辰"),
        (1989, 2, "辛巳"),
        (1990, 3, "壬午"),
        (1991, 4, "癸未"),
    )
    assert chart.xiaoyun is not None
    assert [entry.stem_ten_god.value for entry in chart.xiaoyun] == [
        "bijian",
        "jiecai",
        "shishen",
        "shangguan",
    ]


def test_q2(service: BaziService) -> None:
    chart = _taipei(service, "1988-04-25T06:00", gender="female")
    labels = "戊寅 丁丑 丙子 乙亥 甲戌 癸酉 壬申 辛未".split()
    assert _xiaoyun(chart) == tuple(
        (1987 + age, age, label) for age, label in enumerate(labels, start=1)
    )


def test_q3(service: BaziService) -> None:
    assert _new_year_day(1988) == date(1988, 2, 17)
    assert _zodiac(_taipei(service, "1988-02-10T12:00")) == "龍"


def test_q4(service: BaziService) -> None:
    assert _new_year_day(1987) == date(1987, 1, 29)
    assert _zodiac(_taipei(service, "1987-02-01T12:00")) == "虎"


def test_q5(service: BaziService) -> None:
    chart = _taipei(service, "1988-05-05T03:00")
    assert _commanders(chart) == ("戊",)
    assert chart.month_commander is not None
    assert chart.month_commander.elapsed_days == 30


def test_q6(service: BaziService) -> None:
    chart = _taipei(service, "1988-01-10T12:00")
    assert _zodiac(chart) == "兔"
    assert _xiaoyun(chart) == ((1988, 1, "己巳"), (1989, 2, "戊辰"))


def test_q7(service: BaziService) -> None:
    guyu = _term(1988, "guyu", "zhongqi_1988_guyu_shouxing.csv", exact=True)
    assert guyu.low + TAIPEI == datetime.fromisoformat("1988-04-20T04:45")
    chart = _taipei(service, "1988-04-20T00:00", shichen="寅")
    assert _signs(chart) == ("牡羊", "金牛")


def test_q8(service: BaziService) -> None:
    chart = _taipei(service, "1988-04-13T00:00", shichen="亥")
    assert _commanders(chart) == ("乙", "癸")


# --- 小運與開源實作（SC-027） ---------------------------------------------------------

XIAOYUN_FIXTURE: Final = "bazi_xiaoyun_lunar_python.csv"


def test_the_xiaoyun_fixture_covers_what_it_should() -> None:
    rows = load_rows(XIAOYUN_FIXTURE)
    assert len(rows) >= 200
    kinds = {(row["gender"], row["is_forward"]) for row in rows}
    assert len(kinds) == 4
    crossing = {
        row["is_forward"]
        for row in rows
        if "癸亥" in row["xiaoyun"] and "甲子" in row["xiaoyun"]
    }
    assert crossing == {"true", "false"}
    assert all(datetime.fromisoformat(row["local_datetime"]).hour != 23 for row in rows)
    selection = load_provenance(XIAOYUN_FIXTURE)["input_selection"]
    assert selection["excluded_after_comparison"] == 0


def test_every_xiaoyun_list_equals_the_independent_one(service: BaziService) -> None:
    differing = []
    for row in load_rows(XIAOYUN_FIXTURE):
        chart = _chart(
            service,
            datetime.fromisoformat(row["local_datetime"]),
            timezone=row["timezone"],
            gender=row["gender"],
        )
        expected = tuple(
            (int(year), int(age), label)
            for year, age, label in (
                entry.split("/") for entry in row["xiaoyun"].split()
            )
        )
        if chart.xiaoyun is None or _xiaoyun(chart) != expected:
            differing.append(row["case_id"])
    assert differing == []
