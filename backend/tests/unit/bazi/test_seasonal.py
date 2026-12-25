"""T258：旺相休囚死、司令、自坐（FR-080、FR-081；SC-027）。

追溯：US10 #1、#4；data-model §2.7、§2.34；research R-33、R-34。

預期值由素材人工抄成字面量，不由程式推出：
- 旺相休囚死抄自 §2.3，司令的天干與日數抄自 §14.2。
- 自坐依 §9 的表逐一查得，水土同宮只改戊、己兩干的十二柱。

界線以合成的「節」時刻與固定秒數檢查；實際節氣時刻由 T260 檢查。
"""

from __future__ import annotations

import dataclasses
from datetime import UTC, datetime, timedelta
from typing import Final

import pytest

from hbof.bazi.domain.codes import EarthGrowth
from hbof.bazi.domain.models import MonthCommander, UndeterminedField
from hbof.bazi.domain.pillars import build_pillars
from hbof.bazi.domain.seasonal import build_month_commander, build_seasonal_states
from hbof.bazi.domain.settings import DEFAULT_BAZI_SETTINGS
from hbof.calendar import (
    DataQualityGrade,
    GanZhi,
    JieInterval,
    LimitationCode,
    MomentInstant,
    SolarTerm,
    SolarTermCode,
    ganzhi_of,
)
from hbof.calendar.domain.models import SolarTermKind
from tests.reference._fixtures import ganzhi_index

STEMS: Final = "甲乙丙丁戊己庚辛壬癸"
BRANCHES: Final = "子丑寅卯辰巳午未申酉戌亥"
ELEMENTS: Final = "木火土金水"


def _ganzhi(label: str) -> GanZhi:
    return GanZhi(
        stem=STEMS.index(label[0]),
        branch=BRANCHES.index(label[1]),
        index=ganzhi_index(label),
    )


def _month(branch: str) -> GanZhi:
    """A pillar on the branch; its stem has no part in either rule."""
    index = BRANCHES.index(branch)
    return ganzhi_of(index % 2, index)


# --- 旺相休囚死（素材 §2.3） ----------------------------------------------------------

# 月支 → 當令五行；木、火、土、金、水各自的狀態。
SEASONAL: Final = {
    "寅": ("木", "旺相死囚休"),
    "卯": ("木", "旺相死囚休"),
    "辰": ("土", "囚休旺相死"),
    "巳": ("火", "休旺相死囚"),
    "午": ("火", "休旺相死囚"),
    "未": ("土", "囚休旺相死"),
    "申": ("金", "死囚休旺相"),
    "酉": ("金", "死囚休旺相"),
    "戌": ("土", "囚休旺相死"),
    "亥": ("水", "相死囚休旺"),
    "子": ("水", "相死囚休旺"),
    "丑": ("土", "囚休旺相死"),
}
STATE_CODES: Final = {
    "旺": "wang",
    "相": "xiang",
    "休": "xiu",
    "囚": "qiu",
    "死": "si",
}


@pytest.mark.parametrize("branch", SEASONAL)
def test_seasonal_states_of_every_month(branch: str) -> None:
    element, states = SEASONAL[branch]
    actual, fields = build_seasonal_states(_month(branch))
    assert fields == ()
    assert actual is not None
    assert actual.month_element == ELEMENTS.index(element)
    assert actual.states == tuple(STATE_CODES[state] for state in states)
    assert actual.rule_code == "SEASONAL_STATES_MONTH_BRANCH"


def test_seasonal_states_have_no_score_or_order() -> None:
    actual, _ = build_seasonal_states(_month("辰"))
    assert actual is not None
    assert {field.name for field in dataclasses.fields(actual)} == {
        "month_element",
        "states",
        "rule_code",
    }


def test_seasonal_states_need_a_month_pillar() -> None:
    actual, fields = build_seasonal_states(None)
    assert actual is None
    assert fields == (UndeterminedField("/seasonal_states", "JIE_UNDETERMINED", None),)


# --- 司令（素材 §14.2） ---------------------------------------------------------------

# 月支 → 各段（天干, 日數）。申月第一段原文為「戊己土十日」，不拆開。
COMMANDERS: Final = {
    "寅": (("戊", 7), ("丙", 7), ("甲", 16)),
    "卯": (("甲", 10), ("乙", 20)),
    "辰": (("乙", 9), ("癸", 3), ("戊", 18)),
    "巳": (("戊", 5), ("庚", 9), ("丙", 16)),
    "午": (("丙", 10), ("己", 9), ("丁", 11)),
    "未": (("丁", 9), ("乙", 3), ("己", 18)),
    "申": (("戊己", 10), ("壬", 3), ("庚", 17)),
    "酉": (("庚", 10), ("辛", 20)),
    "戌": (("辛", 9), ("丁", 3), ("戊", 18)),
    "亥": (("戊", 7), ("甲", 5), ("壬", 18)),
    "子": (("壬", 10), ("癸", 20)),
    "丑": (("癸", 9), ("辛", 3), ("己", 18)),
}
# 月支 → 第二段起，各段開始前已過的整日數。
BOUNDARY_DAYS: Final = {
    "寅": (7, 14),
    "卯": (10,),
    "辰": (9, 12),
    "巳": (5, 14),
    "午": (10, 19),
    "未": (9, 12),
    "申": (10, 13),
    "酉": (10,),
    "戌": (9, 12),
    "亥": (7, 12),
    "子": (10,),
    "丑": (9, 12),
}
JIE_INSTANT: Final = datetime(2001, 3, 5, 10, 20, tzinfo=UTC)
SECOND: Final = timedelta(seconds=1)
DAY: Final = timedelta(days=1)


def _term(code: SolarTermCode, kind: SolarTermKind, instant: datetime) -> SolarTerm:
    return SolarTerm(
        code=code,
        kind=kind,
        longitude_deg=0,
        instant_utc=instant,
        instant_utc_exact=instant,
    )


def _interval(branch: str) -> JieInterval:
    """An interval of 32 days; only its start and month branch matter here."""
    return JieInterval(
        start_jie=_term(SolarTermCode.JINGZHE, SolarTermKind.JIE, JIE_INSTANT),
        end_jie=_term(
            SolarTermCode.QINGMING, SolarTermKind.JIE, JIE_INSTANT + 32 * DAY
        ),
        month_branch=BRANCHES.index(branch),
        zhongqi=_term(
            SolarTermCode.CHUNFEN, SolarTermKind.ZHONGQI, JIE_INSTANT + 15 * DAY
        ),
    )


def _minute(elapsed: timedelta) -> MomentInstant:
    instant = JIE_INSTANT + elapsed
    return MomentInstant(instant_utc=instant, clock_local=instant.replace(tzinfo=None))


def _commander(
    branch: str,
    *elapsed: timedelta,
    grade: DataQualityGrade = DataQualityGrade.A,
    window_limitation: LimitationCode | None = None,
) -> tuple[MonthCommander, tuple[UndeterminedField, ...]]:
    commander, fields = build_month_commander(
        month=_month(branch),
        interval=_interval(branch),
        instants=tuple(_minute(value) for value in elapsed),
        grade=grade,
        window_limitation=window_limitation,
    )
    assert commander is not None
    return commander, fields


@pytest.mark.parametrize("branch", COMMANDERS)
def test_commander_segments_of_every_month(branch: str) -> None:
    commander, fields = _commander(branch, timedelta(0))
    assert fields == ()
    segments = tuple(
        ("".join(STEMS[stem] for stem in segment.stems), segment.days)
        for segment in commander.segments
    )
    assert segments == COMMANDERS[branch]
    assert sum(segment.days for segment in commander.segments) == 30
    assert commander.current == (0,)
    assert commander.elapsed_days == 0
    assert commander.jie == _interval(branch).start_jie
    assert commander.rule_code == "MONTH_COMMANDER_XU_LEWU"


@pytest.mark.parametrize(
    ("branch", "segment", "days"),
    [
        (branch, segment, days)
        for branch, boundaries in BOUNDARY_DAYS.items()
        for segment, days in enumerate(boundaries, start=1)
    ],
)
def test_commander_changes_exactly_at_the_boundary(
    branch: str, segment: int, days: int
) -> None:
    for offset, current, elapsed_days in (
        (-SECOND, segment - 1, days - 1),
        (timedelta(0), segment, days),
        (SECOND, segment, days),
    ):
        commander, fields = _commander(branch, days * DAY + offset)
        assert fields == ()
        assert commander.current == (current,)
        assert commander.elapsed_days == elapsed_days


@pytest.mark.parametrize("branch", COMMANDERS)
@pytest.mark.parametrize("days", [30, 31])
def test_the_last_commander_stays_after_thirty_days(branch: str, days: int) -> None:
    last = len(COMMANDERS[branch]) - 1
    for offset, elapsed_days in (
        (-SECOND, days - 1),
        (timedelta(0), days),
        (SECOND, days),
    ):
        commander, _ = _commander(branch, days * DAY + offset)
        assert commander.current == (last,)
        assert commander.elapsed_days == elapsed_days


@pytest.mark.parametrize(
    ("grade", "limitation"),
    [
        (DataQualityGrade.B, LimitationCode.MINUTE_UNKNOWN),
        (DataQualityGrade.C, LimitationCode.HOUR_UNKNOWN),
        (DataQualityGrade.D, LimitationCode.HOUR_UNKNOWN),
    ],
)
def test_a_window_across_a_boundary_lists_both(
    grade: DataQualityGrade, limitation: LimitationCode
) -> None:
    hour = timedelta(hours=1)
    commander, fields = _commander(
        "辰",
        9 * DAY - hour,
        9 * DAY,
        9 * DAY + hour,
        grade=grade,
        window_limitation=limitation,
    )
    assert commander.current == (0, 1)
    assert commander.elapsed_days is None
    assert fields == (
        UndeterminedField(
            "/month_commander", "COMMANDER_BOUNDARY_WITHIN_WINDOW", limitation
        ),
    )


@pytest.mark.parametrize(
    ("first", "last", "current"),
    [
        (9 * DAY - timedelta(hours=2), 9 * DAY - timedelta(minutes=1), 0),
        (9 * DAY, 9 * DAY + timedelta(hours=2), 1),
    ],
    ids=["ends-just-before", "starts-exactly-at"],
)
def test_a_window_beside_a_boundary_lists_one(
    first: timedelta, last: timedelta, current: int
) -> None:
    commander, fields = _commander(
        "辰",
        first,
        last,
        grade=DataQualityGrade.B,
        window_limitation=LimitationCode.MINUTE_UNKNOWN,
    )
    assert commander.current == (current,)
    assert commander.elapsed_days is None
    assert fields == ()


def test_commander_needs_a_month_pillar() -> None:
    commander, fields = build_month_commander(
        month=None,
        interval=_interval("辰"),
        instants=(_minute(timedelta(0)),),
        grade=DataQualityGrade.A,
        window_limitation=None,
    )
    assert commander is None
    assert fields == (UndeterminedField("/month_commander", "JIE_UNDETERMINED", None),)


# --- 自坐（素材 §9） ------------------------------------------------------------------

STAGE_CODES: Final = {
    "長生": "changsheng",
    "沐浴": "muyu",
    "冠帶": "guandai",
    "臨官": "linguan",
    "帝旺": "diwang",
    "衰": "shuai",
    "病": "bing",
    "死": "si",
    "墓": "mu",
    "絕": "jue",
    "胎": "tai",
    "養": "yang",
}
OWN_FIRE_EARTH: Final = {
    "甲子": "沐浴",
    "乙丑": "衰",
    "丙寅": "長生",
    "丁卯": "病",
    "戊辰": "冠帶",
    "己巳": "帝旺",
    "庚午": "沐浴",
    "辛未": "衰",
    "壬申": "長生",
    "癸酉": "病",
    "甲戌": "養",
    "乙亥": "死",
    "丙子": "胎",
    "丁丑": "墓",
    "戊寅": "長生",
    "己卯": "病",
    "庚辰": "養",
    "辛巳": "死",
    "壬午": "胎",
    "癸未": "墓",
    "甲申": "絕",
    "乙酉": "絕",
    "丙戌": "墓",
    "丁亥": "胎",
    "戊子": "胎",
    "己丑": "墓",
    "庚寅": "絕",
    "辛卯": "絕",
    "壬辰": "墓",
    "癸巳": "胎",
    "甲午": "死",
    "乙未": "養",
    "丙申": "病",
    "丁酉": "長生",
    "戊戌": "墓",
    "己亥": "胎",
    "庚子": "死",
    "辛丑": "養",
    "壬寅": "病",
    "癸卯": "長生",
    "甲辰": "衰",
    "乙巳": "沐浴",
    "丙午": "帝旺",
    "丁未": "冠帶",
    "戊申": "病",
    "己酉": "長生",
    "庚戌": "衰",
    "辛亥": "沐浴",
    "壬子": "帝旺",
    "癸丑": "冠帶",
    "甲寅": "臨官",
    "乙卯": "臨官",
    "丙辰": "冠帶",
    "丁巳": "帝旺",
    "戊午": "帝旺",
    "己未": "冠帶",
    "庚申": "臨官",
    "辛酉": "臨官",
    "壬戌": "冠帶",
    "癸亥": "帝旺",
}
# 水土同宮時不同的十二柱；其餘四十八柱與上表相同。
OWN_WATER_EARTH: Final = OWN_FIRE_EARTH | {
    "戊辰": "墓",
    "己巳": "胎",
    "戊寅": "病",
    "己卯": "長生",
    "戊子": "帝旺",
    "己丑": "冠帶",
    "戊戌": "冠帶",
    "己亥": "帝旺",
    "戊申": "長生",
    "己酉": "病",
    "戊午": "胎",
    "己未": "墓",
}


@pytest.mark.parametrize(
    ("earth_growth", "table"),
    [
        (EarthGrowth.FIRE_EARTH, OWN_FIRE_EARTH),
        (EarthGrowth.WATER_EARTH, OWN_WATER_EARTH),
    ],
)
def test_own_growth_stage_of_all_sixty_pillars(
    earth_growth: EarthGrowth, table: dict[str, str]
) -> None:
    """The day master has no part in it: the day pillar is another one, or unknown."""
    settings = dataclasses.replace(DEFAULT_BAZI_SETTINGS, earth_growth=earth_growth)
    assert len(table) == 60
    for day in (None, _ganzhi("壬午")):
        actual = {}
        for label in table:
            pillars = build_pillars(
                year=_ganzhi(label), month=None, day=day, hour=None, settings=settings
            )
            assert pillars.year is not None
            actual[label] = pillars.year.own_growth_stage
        assert actual == {label: STAGE_CODES[stage] for label, stage in table.items()}


@pytest.mark.parametrize("earth_growth", list(EarthGrowth))
def test_own_stage_of_the_day_pillar_is_its_growth_stage(
    earth_growth: EarthGrowth,
) -> None:
    settings = dataclasses.replace(DEFAULT_BAZI_SETTINGS, earth_growth=earth_growth)
    for label in OWN_FIRE_EARTH:
        day = build_pillars(
            year=None, month=None, day=_ganzhi(label), hour=None, settings=settings
        ).day
        assert day is not None
        assert day.own_growth_stage == day.growth_stage
