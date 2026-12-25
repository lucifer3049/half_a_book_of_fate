"""T261：部分與候選命盤的第十八輪新項目（FR-084；US10 #5～#8；SC-007）。

追溯：spec Edge Cases「新項目無法判定時」的表；data-model §2.25、§2.33～§2.35。

預期值來源（不由受測系統產生）：
- 1988-04-20 寅時、1988-04-13 亥時：素材 §19.0.1 Q7、Q8。
- 1988-02-04 立春 22:43（台北）、小寒、驚蟄、清明：`solar_terms.csv`。
- 四柱以 1988-04-25 庚戌日（素材 Q1）往前逐日數得，時柱依五鼠遁；小運自時柱逐格數得。
- 自坐依素材 §9 查得。
"""

from __future__ import annotations

import dataclasses
from typing import Final, NamedTuple

import pytest

from hbof.bazi import BaziChart, UndeterminedField
from hbof.bazi.domain.chart import assemble_bazi_chart
from hbof.bazi.domain.codes import Gender
from hbof.bazi.domain.seasonal import build_zodiac_branch
from hbof.bazi.domain.settings import DEFAULT_BAZI_SETTINGS
from hbof.calendar import (
    BirthMomentInput,
    CalendarResult,
    CalendarRuleSettingsInput,
    CalendarService,
    GregorianDateParts,
    LunarDateParts,
    ShichenTime,
    UnknownTime,
)

STEMS: Final = "甲乙丙丁戊己庚辛壬癸"
BRANCHES: Final = "子丑寅卯辰巳午未申酉戌亥"
ZODIAC: Final = "鼠牛虎兔龍蛇馬羊猴雞狗豬"
ELEMENTS: Final = "木火土金水"
# 星座代碼：牡羊 0、金牛 1、獅子 4、水瓶 10。
ARIES: Final = 0
TAURUS: Final = 1
LEO: Final = 4
AQUARIUS: Final = 10

NEW_PATHS: Final = (
    "/zodiac_branch",
    "/sun_signs",
    "/seasonal_states",
    "/month_commander",
    "/xiaoyun",
)
NO_HOUR: Final = UndeterminedField(
    "/xiaoyun", "HOUR_PILLAR_UNDETERMINED", "HOUR_UNKNOWN"
)


def _gregorian(
    month: int,
    day: int,
    time: ShichenTime | UnknownTime,
    *,
    year: int = 1988,
    late_zi_day: str = "advance",
) -> BirthMomentInput:
    return BirthMomentInput(
        calendar="gregorian",
        gregorian_date=GregorianDateParts(year, month, day),
        time=time,
        timezone="Asia/Taipei",
        settings=CalendarRuleSettingsInput(late_zi_day=late_zi_day),
    )


def _lunar(month: int, day: int) -> BirthMomentInput:
    return BirthMomentInput(
        calendar="lunar",
        lunar_date=LunarDateParts(year=1988, month=month, is_leap_month=False, day=day),
        time=UnknownTime(),
        timezone="Asia/Taipei",
    )


def _charts(
    service: CalendarService,
    moment: BirthMomentInput,
    result: CalendarResult | None = None,
) -> tuple[BaziChart, ...]:
    assembled = assemble_bazi_chart(
        calendar_result=result or service.resolve_birth_moment(moment),
        moment=moment,
        instants=service.moment_instants(moment),
        gender=Gender.MALE,
        settings=DEFAULT_BAZI_SETTINGS,
        jie_interval_at=service.jie_interval_at,
    )
    if assembled.chart is not None:
        return (assembled.chart,)
    assert assembled.candidates is not None
    return tuple(candidate.chart for candidate in assembled.candidates)


def _new_fields(chart: BaziChart) -> tuple[UndeterminedField, ...]:
    """The round-18 items, which must be the last ones of the list."""
    items = chart.undetermined_fields
    new = tuple(item for item in items if item.path in NEW_PATHS)
    assert items[len(items) - len(new) :] == new
    return new


class Expected(NamedTuple):
    """One chart. `own_stages` are those of its known pillars, year to hour."""

    zodiac: str
    sun_signs: tuple[int, ...]
    month_element: str
    own_stages: tuple[str, ...]
    commanders: tuple[str, ...]
    xiaoyun: str | None
    new_fields: tuple[UndeterminedField, ...]


def _described(chart: BaziChart) -> Expected:
    commander, states = chart.month_commander, chart.seasonal_states
    assert chart.zodiac_branch is not None
    assert commander is not None and states is not None
    assert commander.elapsed_days is None
    pillars = chart.pillars
    return Expected(
        zodiac=ZODIAC[chart.zodiac_branch],
        sun_signs=chart.sun_signs,
        month_element=ELEMENTS[states.month_element],
        own_stages=tuple(
            pillar.own_growth_stage.value
            for pillar in (pillars.year, pillars.month, pillars.day, pillars.hour)
            if pillar is not None
        ),
        commanders=tuple(
            "".join(STEMS[stem] for stem in commander.segments[index].stems)
            for index in commander.current
        ),
        xiaoyun=(
            None
            if chart.xiaoyun is None
            else " ".join(
                STEMS[entry.ganzhi.stem] + BRANCHES[entry.ganzhi.branch]
                for entry in chart.xiaoyun
            )
        ),
        new_fields=_new_fields(chart),
    )


CASES: Final[dict[str, tuple[BirthMomentInput, tuple[Expected, ...]]]] = {
    # 只知時辰：沒有中氣、換司令，也有時柱。戊辰 丙辰 庚戌 己卯。
    "hour-known": (
        _gregorian(4, 25, ShichenTime(branch=3)),
        (
            Expected(
                "龍",
                (TAURUS,),
                "土",
                ("guandai", "guandai", "shuai", "bing"),
                ("戊",),
                "庚辰 辛巳 壬午 癸未",
                (),
            ),
        ),
    ),
    # US10 #6：寅時內有穀雨。戊辰 丙辰 乙巳 戊寅。
    "zhongqi-within-the-hour": (
        _gregorian(4, 20, ShichenTime(branch=2)),
        (
            Expected(
                "龍",
                (ARIES, TAURUS),
                "土",
                ("guandai", "guandai", "muyu", "changsheng"),
                ("戊",),
                "己卯 庚辰 辛巳 壬午 癸未 甲申",
                (
                    UndeterminedField(
                        "/sun_signs", "ZHONGQI_WITHIN_WINDOW", "MINUTE_UNKNOWN"
                    ),
                ),
            ),
        ),
    ),
    # US10 #6：亥時內滿 9 日。戊辰 丙辰 戊戌 癸亥。
    "commander-within-the-hour": (
        _gregorian(4, 13, ShichenTime(branch=11)),
        (
            Expected(
                "龍",
                (ARIES,),
                "土",
                ("guandai", "guandai", "mu", "diwang"),
                ("乙", "癸"),
                "甲子 乙丑 丙寅 丁卯 戊辰 己巳 庚午 辛未",
                (
                    UndeterminedField(
                        "/month_commander",
                        "COMMANDER_BOUNDARY_WITHIN_WINDOW",
                        "MINUTE_UNKNOWN",
                    ),
                ),
            ),
        ),
    ),
    # US10 #7：時辰不詳。
    "hour-unknown": (
        _gregorian(4, 25, UnknownTime()),
        (
            Expected(
                "龍",
                (TAURUS,),
                "土",
                ("guandai", "guandai", "shuai"),
                ("戊",),
                None,
                (NO_HOUR,),
            ),
        ),
    ),
    "zhongqi-within-the-day": (
        _gregorian(4, 20, UnknownTime()),
        (
            Expected(
                "龍",
                (ARIES, TAURUS),
                "土",
                ("guandai", "guandai", "muyu"),
                ("戊",),
                None,
                (
                    UndeterminedField(
                        "/sun_signs", "ZHONGQI_WITHIN_WINDOW", "HOUR_UNKNOWN"
                    ),
                    NO_HOUR,
                ),
            ),
        ),
    ),
    "commander-within-the-day": (
        _gregorian(4, 13, UnknownTime()),
        (
            Expected(
                "龍",
                (ARIES,),
                "土",
                ("guandai", "guandai", "mu"),
                ("乙", "癸"),
                None,
                (
                    UndeterminedField(
                        "/month_commander",
                        "COMMANDER_BOUNDARY_WITHIN_WINDOW",
                        "HOUR_UNKNOWN",
                    ),
                    NO_HOUR,
                ),
            ),
        ),
    ),
    # 等級 D：農曆三月初五即公曆 1988-04-20（三月初十為 04-25）。
    "lunar-hour-unknown": (
        _lunar(3, 5),
        (
            Expected(
                "龍",
                (ARIES, TAURUS),
                "土",
                ("guandai", "guandai", "muyu"),
                ("戊",),
                None,
                (
                    UndeterminedField(
                        "/sun_signs", "ZHONGQI_WITHIN_WINDOW", "HOUR_UNKNOWN"
                    ),
                    NO_HOUR,
                ),
            ),
        ),
    ),
    # 夏令時間：標準時跨兩日。只有己未、壬申兩柱；立秋（8 月 8 日）後 7 日。
    "date-ambiguous": (
        _gregorian(8, 15, UnknownTime(), year=1979, late_zi_day="no_advance"),
        (
            Expected(
                "羊",
                (LEO,),
                "金",
                ("guandai", "changsheng"),
                ("戊己",),
                None,
                (NO_HOUR,),
            ),
        ),
    ),
    # US10 #8：立春 22:43。丁卯 癸丑 己丑；戊辰 甲寅 己丑。
    "candidates": (
        _gregorian(2, 4, UnknownTime()),
        (
            Expected(
                "兔",
                (AQUARIUS,),
                "土",
                ("bing", "guandai", "mu"),
                ("己",),
                None,
                (NO_HOUR,),
            ),
            Expected(
                "龍",
                (AQUARIUS,),
                "木",
                ("guandai", "linguan", "mu"),
                ("戊",),
                None,
                (NO_HOUR,),
            ),
        ),
    ),
    # 亥時（乙亥）內立春：前者逆行到小寒，1997 年底交運；後者順行到驚蟄，1998 年初。
    "candidates-hour-known": (
        _gregorian(2, 4, ShichenTime(branch=11)),
        (
            Expected(
                "兔",
                (AQUARIUS,),
                "土",
                ("bing", "guandai", "mu", "si"),
                ("己",),
                "甲戌 癸酉 壬申 辛未 庚午 己巳 戊辰 丁卯 丙寅 乙丑",
                (),
            ),
            Expected(
                "龍",
                (AQUARIUS,),
                "木",
                ("guandai", "linguan", "mu", "si"),
                ("戊",),
                "丙子 丁丑 戊寅 己卯 庚辰 辛巳 壬午 癸未 甲申 乙酉 丙戌",
                (),
            ),
        ),
    ),
}


@pytest.mark.parametrize("name", CASES)
def test_every_cell_of_the_edge_case_table(
    calendar_service: CalendarService, name: str
) -> None:
    moment, expected = CASES[name]
    charts = _charts(calendar_service, moment)
    assert tuple(_described(chart) for chart in charts) == expected


def test_an_hour_pillar_unknown_under_dst_keeps_its_own_upstream_code(
    calendar_service: CalendarService,
) -> None:
    """等級 B：夏令時間使辰時跨兩個標準時辰，原因沿用時柱的代碼。"""
    moment = _gregorian(8, 15, ShichenTime(branch=4), year=1979)
    (chart,) = _charts(calendar_service, moment)
    assert chart.pillars.hour is None
    assert chart.xiaoyun is None
    assert _new_fields(chart) == (
        UndeterminedField(
            "/xiaoyun", "HOUR_PILLAR_UNDETERMINED", "HOUR_AMBIGUOUS_UNDER_DST"
        ),
    )


HOUR_KNOWN: Final = _gregorian(4, 25, ShichenTime(branch=3))


def test_without_a_direction_the_xiaoyun_takes_the_reason_of_the_dayun(
    calendar_service: CalendarService,
) -> None:
    """001 has no such case with an hour pillar, so the year is taken out by hand."""
    result = calendar_service.resolve_birth_moment(HOUR_KNOWN)
    (chart,) = _charts(
        calendar_service, HOUR_KNOWN, dataclasses.replace(result, year_pillar=None)
    )
    assert (chart.dayun, chart.liunian, chart.xiaoyun) == (None, None, None)
    assert _new_fields(chart) == (
        UndeterminedField("/xiaoyun", "DIRECTION_UNDETERMINED", None),
    )
    # 生肖取自立春年，與採用年柱無關。
    assert chart.zodiac_branch == ZODIAC.index("龍")


def test_without_a_lichun_year_zodiac_and_xiaoyun_are_unknown(
    calendar_service: CalendarService,
) -> None:
    """001 always splits a window across 立春, so the pillar is taken out by hand."""
    result = calendar_service.resolve_birth_moment(HOUR_KNOWN)
    by_boundary = dataclasses.replace(result.year_pillar_by_boundary, lichun=None)
    (chart,) = _charts(
        calendar_service,
        HOUR_KNOWN,
        dataclasses.replace(result, year_pillar_by_boundary=by_boundary),
    )
    assert chart.dayun is not None
    assert (chart.liunian, chart.xiaoyun, chart.zodiac_branch) == (None, None, None)
    assert _new_fields(chart) == (
        UndeterminedField("/zodiac_branch", "LICHUN_YEAR_UNDETERMINED", None),
        UndeterminedField("/xiaoyun", "LICHUN_YEAR_UNDETERMINED", None),
    )


def test_an_unknown_lichun_year_lists_the_zodiac() -> None:
    assert build_zodiac_branch(None) == (
        None,
        (UndeterminedField("/zodiac_branch", "LICHUN_YEAR_UNDETERMINED", None),),
    )
