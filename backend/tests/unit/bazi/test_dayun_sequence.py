"""T073, FR-028–033. ba-zi-kai-fa-zi-liao-gui-ge-shu.md 2.5.0
§4.1, §5.1, §7.1, §15.1, §18.1/18.5 and spec US3 #1–2, #6, #16.
Jie doubles use tests/reference/fixtures/solar_terms.csv rounded_minute_utc.
"""

from collections.abc import Callable
from datetime import UTC, date, datetime
from unittest.mock import Mock

import pytest

from hbof.bazi.domain.codes import (
    ChildhoodGanzhiCode,
    DayunDirection,
    EventTargetKind,
    EventType,
    Gender,
    PillarPosition,
    TenGod,
    YinYang,
)
from hbof.bazi.domain.dayun import build_dayun
from hbof.bazi.domain.models import (
    YMDH,
    ChartEvent,
    DayunTimeline,
    DirectionBasis,
    EventTarget,
    IntRange,
    Member,
)
from hbof.bazi.domain.pillars import build_pillars
from hbof.bazi.domain.settings import default_bazi_settings
from hbof.calendar import (
    BirthMomentInput,
    GanZhi,
    GregorianDateParts,
    JieInterval,
    MinuteTime,
    MomentInstant,
    SolarTerm,
    SolarTermCode,
    YearBoundary,
)

# US3 #1/#2: 辛巳 (17), then 壬午 through 辛卯 or 庚辰 through 辛未.
_FORWARD = (
    GanZhi(8, 6, 18),
    GanZhi(9, 7, 19),
    GanZhi(0, 8, 20),
    GanZhi(1, 9, 21),
    GanZhi(2, 10, 22),
    GanZhi(3, 11, 23),
    GanZhi(4, 0, 24),
    GanZhi(5, 1, 25),
    GanZhi(6, 2, 26),
    GanZhi(7, 3, 27),
)
_BACKWARD = (
    GanZhi(6, 4, 16),
    GanZhi(5, 3, 15),
    GanZhi(4, 2, 14),
    GanZhi(3, 1, 13),
    GanZhi(2, 0, 12),
    GanZhi(1, 11, 11),
    GanZhi(0, 10, 10),
    GanZhi(9, 9, 9),
    GanZhi(8, 8, 8),
    GanZhi(7, 7, 7),
)
_LIXIA = datetime(1990, 5, 5, 18, 35, tzinfo=UTC)
_MANGZHONG = datetime(1990, 6, 5, 22, 46, tzinfo=UTC)
_BIRTH = MomentInstant(
    instant_utc=datetime(1990, 5, 15, 2, 30, tzinfo=UTC),
    clock_local=datetime.fromisoformat("1990-05-15T10:30"),
)
# T084 supplies the events. A literal 午午 self-punishment tests forwarding.
_EVENT = ChartEvent(
    EventType.BRANCH_SELF_PUNISHMENT,
    (Member(None, "branch", 6), Member(PillarPosition.YEAR, "branch", 6)),
    EventTarget(EventTargetKind.NATAL_PILLAR, PillarPosition.YEAR, None),
    None,
    "REL_BRANCH_SELF_PUNISHMENT",
)


def _sample_events(gz: GanZhi) -> tuple[ChartEvent, ...]:
    return (_EVENT,) if gz == GanZhi(8, 6, 18) else ()


def _timeline(
    year: GanZhi,
    month: GanZhi,
    gender: Gender,
    birth: MomentInstant,
    start: tuple[SolarTermCode, datetime],
    end: tuple[SolarTermCode, datetime],
    events_for_step: Callable[[GanZhi], tuple[ChartEvent, ...]] = _sample_events,
) -> DayunTimeline:
    settings = default_bazi_settings()
    clock = birth.clock_local
    inp = BirthMomentInput(
        calendar="gregorian",
        gregorian_date=GregorianDateParts(clock.year, clock.month, clock.day),
        time=MinuteTime(hour=clock.hour, minute=clock.minute),
        timezone="Asia/Taipei",
    )
    instants = Mock(return_value=(birth,))
    lookup = Mock(
        return_value=Mock(
            spec=JieInterval,
            start_jie=Mock(spec=SolarTerm, code=start[0], instant_utc=start[1]),
            end_jie=Mock(spec=SolarTerm, code=end[0], instant_utc=end[1]),
        )
    )
    result = build_dayun(
        pillars=build_pillars(
            year=year,
            month=month,
            day=GanZhi(6, 4, 16),
            hour=GanZhi(7, 5, 17),
            settings=settings,
        ),
        gender=gender,
        year_boundary=YearBoundary.LICHUN,
        settings=settings,
        moment=inp,
        moment_instants=instants,
        jie_interval_at=lookup,
        events_for_step=events_for_step,
    )
    instants.assert_called_once_with(inp)
    lookup.assert_called_once_with(birth.instant_utc)
    assert isinstance(result, DayunTimeline)
    return result


@pytest.mark.parametrize(
    (
        "year",
        "polarity",
        "gender",
        "direction",
        "sequence",
        "code",
        "instant",
        "seconds",
    ),
    [
        # 21 d 20:16 = 31,456 min, 9 d 07:55 = 13,435 min.
        (
            GanZhi(6, 6, 6),
            YinYang.YANG,
            Gender.MALE,
            DayunDirection.FORWARD,
            _FORWARD,
            SolarTermCode.MANGZHONG,
            _MANGZHONG,
            1_887_360,
        ),
        (
            GanZhi(6, 6, 6),
            YinYang.YANG,
            Gender.FEMALE,
            DayunDirection.BACKWARD,
            _BACKWARD,
            SolarTermCode.LIXIA,
            _LIXIA,
            806_100,
        ),
        # Synthetic yin year, same month and instant to isolate direction.
        (
            GanZhi(7, 7, 7),
            YinYang.YIN,
            Gender.FEMALE,
            DayunDirection.FORWARD,
            _FORWARD,
            SolarTermCode.MANGZHONG,
            _MANGZHONG,
            1_887_360,
        ),
        (
            GanZhi(7, 7, 7),
            YinYang.YIN,
            Gender.MALE,
            DayunDirection.BACKWARD,
            _BACKWARD,
            SolarTermCode.LIXIA,
            _LIXIA,
            806_100,
        ),
    ],
)
def test_sequence(
    year: GanZhi,
    polarity: YinYang,
    gender: Gender,
    direction: DayunDirection,
    sequence: tuple[GanZhi, ...],
    code: SolarTermCode,
    instant: datetime,
    seconds: int,
) -> None:
    result = _timeline(
        year,
        GanZhi(7, 5, 17),
        gender,
        _BIRTH,
        (SolarTermCode.LIXIA, _LIXIA),
        (SolarTermCode.MANGZHONG, _MANGZHONG),
    )
    assert result.direction is direction
    assert result.direction_basis == DirectionBasis(
        year.stem, polarity, gender, YearBoundary.LICHUN
    )
    assert tuple(s.step for s in result.steps) == (1, 2, 3, 4, 5, 6, 7, 8, 9, 10)
    assert tuple(s.ganzhi for s in result.steps) == sequence
    assert result.childhood.ganzhi_code is ChildhoodGanzhiCode.CHILDHOOD
    assert result.childhood.start_date == date(1990, 5, 15)
    assert result.qiyun.jie_code is code
    assert result.qiyun.jie_instant_utc == instant
    assert result.qiyun.seconds_diff == IntRange(seconds, seconds, True)


def test_first_step_uses_geng_day_and_supplied_events() -> None:
    result = _timeline(
        GanZhi(6, 6, 6),
        GanZhi(7, 5, 17),
        Gender.MALE,
        _BIRTH,
        (SolarTermCode.LIXIA, _LIXIA),
        (SolarTermCode.MANGZHONG, _MANGZHONG),
    )
    first = result.steps[0]
    assert first.stem_ten_god is TenGod.SHISHEN
    assert [(h.stem, h.ten_god, h.rule_code) for h in first.hidden_stems] == [
        (3, TenGod.ZHENGGUAN, "HIDDEN_STEMS_SOFTWARE_WU"),
        (5, TenGod.ZHENGYIN, "HIDDEN_STEMS_SOFTWARE_WU"),
    ]
    assert first.events == (_EVENT,)
    assert result.steps[1].events == ()


@pytest.mark.parametrize(
    ("month", "first", "annual_type"),
    [
        (GanZhi(1, 9, 21), GanZhi(2, 10, 22), EventType.SUI_KE_RI),
        (GanZhi(9, 9, 9), GanZhi(0, 10, 10), EventType.RI_KE_SUI),
    ],
)
def test_dayun_excludes_annual_only_events(
    month: GanZhi, first: GanZhi, annual_type: EventType
) -> None:
    # US3 #11–12 projected onto synthetic steps 丙戌 / 甲戌 vs 庚辰 day.
    # data-model §1.13: retain 辰戌 clash, exclude both annual-only directions.
    target = EventTarget(EventTargetKind.NATAL_PILLAR, PillarPosition.DAY, None)
    branches = (Member(PillarPosition.DAY, "branch", 4), Member(None, "branch", 10))
    clash = ChartEvent(
        EventType.BRANCH_CLASH, branches, target, None, "REL_BRANCH_CLASH"
    )
    annual = ChartEvent(
        annual_type,
        (
            Member(PillarPosition.DAY, "stem", 6),
            Member(None, "stem", first.stem),
            *branches,
        ),
        target,
        None,
        annual_type.value,
    )
    result = _timeline(
        GanZhi(6, 6, 6),
        month,
        Gender.MALE,
        _BIRTH,
        (SolarTermCode.LIXIA, _LIXIA),
        (SolarTermCode.MANGZHONG, _MANGZHONG),
        events_for_step=lambda gz: (clash, annual) if gz == first else (),
    )
    assert result.steps[0].events == (clash,)


# 2026-12-20 負責人裁決：大運×原局事件改用白名單（spec FR-032「比照 FR-035」、
# data-model §1.13／§2.22）。§1.6 關係類型 12 種＋補成三合、補成三會、拱合填實、
# 行運伏吟、反吟保留；歲運並臨（流年×大運）與天剋地沖兩向（流年×日柱）不列。
_DAYUN_NATAL_RETAINED = (
    EventType.STEM_COMBINATION,
    EventType.STEM_CLASH,
    EventType.BRANCH_SIX_COMBINATION,
    EventType.BRANCH_SHENG_HALF_HARMONY,
    EventType.BRANCH_MU_HALF_HARMONY,
    EventType.BRANCH_CLASH,
    EventType.BRANCH_HARM,
    EventType.BRANCH_PUNISHMENT_PAIR,
    EventType.BRANCH_PUNISHMENT_FULL,
    EventType.BRANCH_ZI_MAO_PUNISHMENT,
    EventType.BRANCH_SELF_PUNISHMENT,
    EventType.BRANCH_DESTRUCTION,
    EventType.COMPLETES_THREE_HARMONY,
    EventType.COMPLETES_THREE_MEETING,
    EventType.ARCH_FILLED,
    EventType.XINGYUN_FUYIN,
    EventType.FANYIN,
)
_DAYUN_NATAL_DROPPED = (
    EventType.SUI_KE_RI,
    EventType.RI_KE_SUI,
    EventType.SUIYUN_BINGLIN,
)


def _stub_event(event_type: EventType) -> ChartEvent:
    return ChartEvent(
        event_type,
        (Member(PillarPosition.MONTH, "branch", 5), Member(None, "branch", 6)),
        EventTarget(EventTargetKind.NATAL_PILLAR, PillarPosition.MONTH, None),
        None,
        f"STUB_{event_type.value}",
    )


def _first_step_events(supplied: tuple[ChartEvent, ...]) -> tuple[ChartEvent, ...]:
    result = _timeline(
        GanZhi(6, 6, 6),
        GanZhi(7, 5, 17),
        Gender.MALE,
        _BIRTH,
        (SolarTermCode.LIXIA, _LIXIA),
        (SolarTermCode.MANGZHONG, _MANGZHONG),
        events_for_step=lambda gz: supplied if gz == GanZhi(8, 6, 18) else (),
    )
    return result.steps[0].events


def test_dayun_whitelist_retains_all_listed_event_types() -> None:
    supplied = tuple(_stub_event(t) for t in _DAYUN_NATAL_RETAINED)
    assert _first_step_events(supplied) == supplied


@pytest.mark.parametrize("dropped", _DAYUN_NATAL_DROPPED)
def test_dayun_whitelist_drops_non_dayun_natal_event_types(
    dropped: EventType,
) -> None:
    kept = _stub_event(EventType.BRANCH_SELF_PUNISHMENT)
    half = _stub_event(EventType.BRANCH_SHENG_HALF_HARMONY)
    supplied = (kept, _stub_event(dropped), half)
    assert _first_step_events(supplied) == (kept, half)


def test_dayun_whitelist_drops_suiyun_binglin_mixed_with_retained() -> None:
    # 注入的偵測器帶回歲運並臨（流年×大運專屬），大運×原局不得列出。
    binglin = _stub_event(EventType.SUIYUN_BINGLIN)
    mu_half = _stub_event(EventType.BRANCH_MU_HALF_HARMONY)
    arch = _stub_event(EventType.ARCH_FILLED)
    fanyin = _stub_event(EventType.FANYIN)
    supplied = (binglin, mu_half, arch, fanyin)
    assert _first_step_events(supplied) == (mu_half, arch, fanyin)


def test_synthetic_gui_hai_wraps_and_steps_extend_beyond_2100() -> None:
    # 5 days = 1 year 8 months. First 2102-08-31, last +90, end +100.
    result = _timeline(
        GanZhi(6, 8, 56),
        GanZhi(9, 11, 59),
        Gender.MALE,
        MomentInstant(
            instant_utc=datetime(2100, 12, 31, 13, 9, tzinfo=UTC),
            clock_local=datetime.fromisoformat("2100-12-31T21:09"),
        ),
        (SolarTermCode.DAXUE, datetime(2100, 12, 7, 1, 42, tzinfo=UTC)),
        (SolarTermCode.XIAOHAN, datetime(2101, 1, 5, 13, 9, tzinfo=UTC)),
    )
    assert result.steps[0].ganzhi == GanZhi(0, 0, 0)
    assert result.steps[9].ganzhi == GanZhi(9, 9, 9)
    assert result.steps[9].jiaoyun.earliest == datetime.fromisoformat(
        "2192-08-31T21:00"
    )
    assert result.end_boundary.latest == datetime.fromisoformat("2202-08-31T21:00")


_LICHUN = (SolarTermCode.LICHUN, datetime(2024, 2, 4, 8, 27, tzinfo=UTC))
_JINGZHE = (SolarTermCode.JINGZHE, datetime(2024, 3, 5, 2, 23, tzinfo=UTC))
_QINGMING = (SolarTermCode.QINGMING, datetime(2024, 4, 4, 7, 2, tzinfo=UTC))


@pytest.mark.parametrize(
    ("utc", "clock", "gender", "seconds"),
    [
        ("02:22:00", "10:22", Gender.MALE, 60),
        ("02:22:31", "10:23", Gender.MALE, 29),
        ("02:23:00", "10:23", Gender.FEMALE, 0),
        ("02:23:29", "10:23", Gender.FEMALE, 29),
        ("02:24:00", "10:24", Gender.FEMALE, 60),
        # At the transition, forward to Qingming: 30 days + 04:39.
        ("02:23:00", "10:23", Gender.MALE, 2_608_740),
    ],
)
def test_selection_precedes_rounding(
    utc: str, clock: str, gender: Gender, seconds: int
) -> None:
    # Synthetic offsets with seconds, US3 #16. Each lookup must get exact UTC.
    before = utc < "02:23:00"
    result = _timeline(
        GanZhi(0, 4, 40),
        GanZhi(2, 2, 2) if before else GanZhi(3, 3, 3),
        gender,
        MomentInstant(
            instant_utc=datetime.fromisoformat(f"2024-03-05T{utc}Z"),
            clock_local=datetime.fromisoformat(f"2024-03-05T{clock}"),
        ),
        _LICHUN if before else _JINGZHE,
        _JINGZHE if before else _QINGMING,
    )
    assert result.qiyun.seconds_diff == IntRange(seconds, seconds, True)
    if seconds == 60:
        assert result.qiyun.interval.earliest == YMDH(0, 0, 0, 2)
