"""Grade A Dayun (FR-028–033, FR-044, research R-07/08)."""

from calendar import monthrange
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Final, assert_never

from hbof.bazi.domain.codes import (
    AgeNoteCode,
    ChildhoodGanzhiCode,
    DayunDirection,
    EventType,
    Gender,
    QiyunConversion,
    QiyunDisplay,
    YinYang,
)
from hbof.bazi.domain.models import (
    YMD,
    YMDH,
    BaziEvidence,
    BaziRuleSettings,
    ChartEvent,
    ChildhoodRow,
    DayunStep,
    DayunTimeline,
    DirectionBasis,
    IntegerSpan,
    IntRange,
    LocalDateTimeRange,
    Pillars,
    QiyunDetail,
    RealAgeSpan,
    ShorthandLabel,
    VirtualAge,
    YMDHRange,
    YMDRange,
)
from hbof.bazi.domain.pillars import build_hidden_stems
from hbof.bazi.domain.tables.ten_gods import ten_god
from hbof.calendar import (
    BirthMomentInput,
    GanZhi,
    JieInterval,
    MomentInstant,
    SolarTermCode,
    YearBoundary,
    ganzhi_offset,
)

# Dayun x natal event whitelist (owner ruling 2026-12-20). Basis: data-model §1.13
# plus spec FR-032 / data-model §2.22. The §1.6 relation types come from FR-032
# ("比照 FR-035", whose natal scope includes self-punishment and half harmonies);
# the five non-relation types are those §1.13 marks as applying to 大運×原局.
# Anything else (SUIYUN_BINGLIN, SUI_KE_RI, RI_KE_SUI) is dropped even when the
# bound T084 detector returns it.
_DAYUN_NATAL_EVENTS: Final = frozenset(
    {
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
    }
)


def _add_months(clock: datetime, months: int) -> datetime:
    carry, month0 = divmod(clock.month - 1 + months, 12)
    year, month = clock.year + carry, month0 + 1
    day = min(clock.day, monthrange(year, month)[1])
    return clock.replace(year=year, month=month, day=day)


def jiaoyun_at(clock_local: datetime, interval: YMDH) -> datetime:
    """Add years, calendar months, days and hours to the naive clock (OD-05)."""
    if clock_local.tzinfo is not None:
        raise ValueError("clock_local must be a naive reading")
    # Clamp after each operation: Feb 29 + 1 year + 1 month lands on March 28.
    after_years = _add_months(clock_local, 12 * interval.years)
    after_months = _add_months(after_years, interval.months)
    result = after_months + timedelta(days=interval.days, hours=interval.hours)
    return result.replace(minute=0, second=0, microsecond=0)


def _convert(seconds: int, method: QiyunConversion) -> tuple[int, YMDH]:
    """Return display minutes and the independently specified interval (FR-029)."""
    if method is QiyunConversion.MINUTE:
        minutes = (seconds + 30) // 60
        years, remainder = divmod(minutes, 4320)
        months, remainder = divmod(remainder, 360)
        days, remainder = divmod(remainder, 12)
        return minutes, YMDH(years, months, days, remainder * 2)
    if method is QiyunConversion.SHICHEN:
        total_days = (seconds // 7200) * 10
        total_months, days = divmod(total_days, 30)
        years, months = divmod(total_months, 12)
        return seconds // 60, YMDH(years, months, days, 0)
    assert_never(method)


def _integer(value: int) -> IntRange:
    return IntRange(value, value, True)


def _age(value: YMD) -> YMDRange:
    return YMDRange(value, value, True)


def _hour(value: datetime) -> LocalDateTimeRange:
    return LocalDateTimeRange(value, value, True)


def _shorthand(seconds: int, display: QiyunDisplay) -> ShorthandLabel | None:
    if display is QiyunDisplay.EXACT_WITH_VIRTUAL_AGE:
        return None
    if display is QiyunDisplay.WITH_WHOLE_YEAR_SHORTHAND:
        years, remainder = divmod(seconds // 86400, 3)
        virtual = years + (1 if remainder == 2 else 0) + 1
        return ShorthandLabel(_integer(virtual), AgeNoteCode.WHOLE_YEAR_SHORTHAND)
    assert_never(display)


def qiyun_from_seconds(
    *,
    seconds_diff: int,
    jie_code: SolarTermCode,
    jie_instant_utc: datetime,
    clock_local: datetime,
    settings: BaziRuleSettings,
) -> QiyunDetail:
    """Convert one selected jie distance, keeping the raw seconds for FR-031."""
    if seconds_diff < 0:
        raise ValueError("jie distance must be nonnegative")
    method = settings.qiyun_conversion
    minutes, interval = _convert(seconds_diff, method)
    first = jiaoyun_at(clock_local, interval)
    virtual = first.year - clock_local.year + 1
    return QiyunDetail(
        jie_code=jie_code,
        jie_instant_utc=jie_instant_utc,
        seconds_diff=_integer(seconds_diff),
        minutes_diff=_integer(minutes),
        conversion=method,
        interval=YMDHRange(interval, interval, True),
        first_jiaoyun=_hour(first),
        age_label=_age(YMD(interval.years, interval.months, interval.days)),
        virtual_age=VirtualAge(
            virtual, virtual, True, AgeNoteCode.VIRTUAL_AGE_BY_GREGORIAN_YEAR
        ),
        shorthand_label=_shorthand(seconds_diff, settings.qiyun_display),
        evidence=BaziEvidence(
            rule_code=f"QIYUN_{method.value.upper()}",
            positions=(),
            stems=(),
            branches=(),
            values={
                "jie_code": jie_code.value,
                "jie_instant_utc": jie_instant_utc.isoformat(
                    timespec="seconds"
                ).replace("+00:00", "Z"),
                "seconds_diff": seconds_diff,
                "minutes_diff": minutes,
                "conversion": method.value,
            },
        ),
    )


@dataclass(frozen=True, slots=True)
class _Boundary:
    """One transition shared by two rows, or the final exclusive end."""

    instant: LocalDateTimeRange
    age: YMDRange
    virtual: IntRange
    year: IntRange


def _boundary(qiyun: QiyunDetail, birth_year: int, years: int) -> _Boundary:
    # Always offset the first transition directly to preserve later leap days.
    clock = _add_months(qiyun.first_jiaoyun.earliest, 12 * years)
    age = qiyun.age_label.earliest
    return _Boundary(
        instant=_hour(clock),
        age=_age(YMD(age.years + years, age.months, age.days)),
        virtual=_integer(clock.year - birth_year + 1),
        year=_integer(clock.year),
    )


def build_dayun(
    *,
    pillars: Pillars,
    gender: Gender,
    year_boundary: YearBoundary,
    settings: BaziRuleSettings,
    moment: BirthMomentInput,
    moment_instants: Callable[[BirthMomentInput], tuple[MomentInstant, ...]],
    jie_interval_at: Callable[[datetime], JieInterval],
    events_for_step: Callable[[GanZhi], tuple[ChartEvent, ...]],
) -> DayunTimeline:
    """Build the grade A timeline from resolved pillars and calendar callbacks.

    The caller binds the natal chart to the T084 event detector; only event types
    in the Dayun x natal whitelist are kept (data-model §1.13 plus spec FR-032 /
    data-model §2.22). Multi-minute
    windows need per-field bounds (T142) and must never use just the first minute.
    """
    if pillars.year is None or pillars.month is None:
        raise ValueError("dayun requires resolved year and month pillars")
    basis = DirectionBasis(
        pillars.year.ganzhi.stem, pillars.year.stem_yin_yang, gender, year_boundary
    )
    forward = (basis.year_stem_yin_yang is YinYang.YANG) == (gender is Gender.MALE)
    direction = DayunDirection.FORWARD if forward else DayunDirection.BACKWARD
    (birth,) = moment_instants(moment)
    clock = birth.clock_local
    interval = jie_interval_at(birth.instant_utc)
    jie = interval.end_jie if forward else interval.start_jie
    distance = (
        jie.instant_utc - birth.instant_utc
        if forward
        else birth.instant_utc - jie.instant_utc
    )
    qiyun = qiyun_from_seconds(
        seconds_diff=distance // timedelta(seconds=1),
        jie_code=jie.code,
        jie_instant_utc=jie.instant_utc,
        clock_local=clock,
        settings=settings,
    )
    start = _boundary(qiyun, clock.year, 0)
    childhood = ChildhoodRow(
        ganzhi_code=ChildhoodGanzhiCode.CHILDHOOD,
        real_age=RealAgeSpan(_age(YMD(0, 0, 0)), start.age),
        virtual_age_range=IntegerSpan(_integer(1), start.virtual),
        year_range=IntegerSpan(_integer(clock.year), start.year),
        start_date=clock.date(),
        end=start.instant,
    )
    day_stem = pillars.day.ganzhi.stem if pillars.day is not None else None
    steps: list[DayunStep] = []
    for step in range(1, 11):
        gz = ganzhi_offset(pillars.month.ganzhi, step if forward else -step)
        end = _boundary(qiyun, clock.year, 10 * step)
        steps.append(
            DayunStep(
                step=step,
                ganzhi=gz,
                stem_ten_god=None if day_stem is None else ten_god(day_stem, gz.stem),
                hidden_stems=build_hidden_stems(gz.branch, day_stem, settings=settings),
                real_age=RealAgeSpan(start.age, end.age),
                virtual_age_range=IntegerSpan(start.virtual, end.virtual),
                year_range=IntegerSpan(start.year, end.year),
                jiaoyun=start.instant,
                events=tuple(
                    event
                    for event in events_for_step(gz)
                    if event.type in _DAYUN_NATAL_EVENTS
                ),
            )
        )
        start = end
    return DayunTimeline(
        direction, basis, qiyun, childhood, tuple(steps), start.instant
    )
