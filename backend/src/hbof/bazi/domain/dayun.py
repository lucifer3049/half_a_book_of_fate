"""Dayun timeline over a window's real minutes (FR-028–033, FR-039, FR-044; R-07/08)."""

from calendar import monthrange
from collections.abc import Callable, Iterable, Sequence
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
    UndeterminedReason,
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
    EvidenceValue,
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
    SolarTerm,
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


@dataclass(frozen=True, slots=True)
class _Minute:
    """FR-029/030 values of one real minute (R-07 points 2–4)."""

    seconds: int
    minutes: int
    interval: YMDH
    first: datetime


def _minute(seconds: int, clock_local: datetime, method: QiyunConversion) -> _Minute:
    if seconds < 0:
        raise ValueError("jie distance must be nonnegative")
    minutes, interval = _convert(seconds, method)
    return _Minute(seconds, minutes, interval, jiaoyun_at(clock_local, interval))


def _ymd(interval: YMDH, extra_years: int = 0) -> YMD:
    return YMD(interval.years + extra_years, interval.months, interval.days)


# Per-field bounds (FR-039, R-07 point 5): each field takes its own minimum and
# maximum at output precision; bounds may come from different minutes.


def _integer(values: Iterable[int]) -> IntRange:
    items = tuple(values)
    lo, hi = min(items), max(items)
    return IntRange(lo, hi, lo == hi)


def _age(values: Iterable[YMD]) -> YMDRange:
    items = tuple(values)
    lo, hi = min(items, key=_ymd_key), max(items, key=_ymd_key)
    return YMDRange(lo, hi, lo == hi)


def _ymd_key(value: YMD) -> tuple[int, int, int]:
    return (value.years, value.months, value.days)


def _ymdh_key(value: YMDH) -> tuple[int, int, int, int]:
    return (value.years, value.months, value.days, value.hours)


def _hour(values: Iterable[datetime]) -> LocalDateTimeRange:
    items = tuple(values)
    lo, hi = min(items), max(items)
    return LocalDateTimeRange(lo, hi, lo == hi)


def _shorthand(seconds: Iterable[int], display: QiyunDisplay) -> ShorthandLabel | None:
    if display is QiyunDisplay.EXACT_WITH_VIRTUAL_AGE:
        return None
    if display is QiyunDisplay.WITH_WHOLE_YEAR_SHORTHAND:

        def virtual(value: int) -> int:
            years, remainder = divmod(value // 86400, 3)
            return years + (1 if remainder == 2 else 0) + 1

        return ShorthandLabel(
            _integer(virtual(value) for value in seconds),
            AgeNoteCode.WHOLE_YEAR_SHORTHAND,
        )
    assert_never(display)


def _qiyun(
    minutes: Sequence[_Minute],
    *,
    jie_code: SolarTermCode,
    jie_instant_utc: datetime,
    birth_year: int,
    settings: BaziRuleSettings,
) -> QiyunDetail:
    method = settings.qiyun_conversion
    seconds_diff = _integer(m.seconds for m in minutes)
    minutes_diff = _integer(m.minutes for m in minutes)
    intervals = tuple(m.interval for m in minutes)
    interval_lo = min(intervals, key=_ymdh_key)
    interval_hi = max(intervals, key=_ymdh_key)
    virtual = _integer(m.first.year - birth_year + 1 for m in minutes)
    values: dict[str, EvidenceValue] = {
        "jie_code": jie_code.value,
        "jie_instant_utc": jie_instant_utc.isoformat(timespec="seconds").replace(
            "+00:00", "Z"
        ),
    }
    # A single number exists only when the bound is unique; otherwise the
    # IntRange fields above carry both bounds.
    if seconds_diff.is_unique:
        values["seconds_diff"] = seconds_diff.earliest
    if minutes_diff.is_unique:
        values["minutes_diff"] = minutes_diff.earliest
    values["conversion"] = method.value
    return QiyunDetail(
        jie_code=jie_code,
        jie_instant_utc=jie_instant_utc,
        seconds_diff=seconds_diff,
        minutes_diff=minutes_diff,
        conversion=method,
        interval=YMDHRange(interval_lo, interval_hi, interval_lo == interval_hi),
        first_jiaoyun=_hour(m.first for m in minutes),
        age_label=_age(_ymd(m.interval) for m in minutes),
        virtual_age=VirtualAge(
            virtual.earliest,
            virtual.latest,
            virtual.is_unique,
            AgeNoteCode.VIRTUAL_AGE_BY_GREGORIAN_YEAR,
        ),
        shorthand_label=_shorthand(
            (m.seconds for m in minutes), settings.qiyun_display
        ),
        evidence=BaziEvidence(
            rule_code=f"QIYUN_{method.value.upper()}",
            positions=(),
            stems=(),
            branches=(),
            values=values,
        ),
    )


def qiyun_from_seconds(
    *,
    seconds_diff: int,
    jie_code: SolarTermCode,
    jie_instant_utc: datetime,
    clock_local: datetime,
    settings: BaziRuleSettings,
) -> QiyunDetail:
    """Convert one selected jie distance, keeping the raw seconds for FR-031."""
    return _qiyun(
        (_minute(seconds_diff, clock_local, settings.qiyun_conversion),),
        jie_code=jie_code,
        jie_instant_utc=jie_instant_utc,
        birth_year=clock_local.year,
        settings=settings,
    )


@dataclass(frozen=True, slots=True)
class _Boundary:
    """One transition shared by two rows, or the final exclusive end."""

    instant: LocalDateTimeRange
    age: YMDRange
    virtual: IntRange
    year: IntRange


def _boundary(minutes: Sequence[_Minute], birth_year: int, years: int) -> _Boundary:
    # Always offset each minute's first transition directly (preserves leap days),
    # then take the bounds field by field.
    clocks = tuple(_add_months(m.first, 12 * years) for m in minutes)
    return _Boundary(
        instant=_hour(clocks),
        age=_age(_ymd(m.interval, years) for m in minutes),
        virtual=_integer(clock.year - birth_year + 1 for clock in clocks),
        year=_integer(clock.year for clock in clocks),
    )


@dataclass(frozen=True, slots=True)
class DayunUndetermined:
    """Why no Dayun timeline can be built (data-model §1.15; FR-038, FR-039).

    `DIRECTION_UNDETERMINED`: the adopted year pillar is unknown (R-07 point 1).
    `JIE_UNDETERMINED`: the month pillar is unknown, or the window's minutes do not
    share one target jie (that case belongs to candidate charts, FR-039).
    """

    reason: UndeterminedReason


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
) -> DayunTimeline | DayunUndetermined:
    """Build the timeline over every real minute of the window (FR-039; R-07).

    Grade A has one minute, so every range is unique. Grades B, C and D run R-07
    points 2–4 on each minute that `moment_instants` returns (candidate charts pass
    only their own window's minutes) and take each field's bounds separately, never
    just the window's first and last minutes. When the direction or the jie cannot
    be determined, no bound is guessed and the reason code is returned instead.

    The caller binds the natal chart to the T084 event detector; only event types
    in the Dayun x natal whitelist are kept (data-model §1.13 plus spec FR-032 /
    data-model §2.22).
    """
    if pillars.year is None:
        return DayunUndetermined(UndeterminedReason.DIRECTION_UNDETERMINED)
    if pillars.month is None:
        return DayunUndetermined(UndeterminedReason.JIE_UNDETERMINED)
    basis = DirectionBasis(
        pillars.year.ganzhi.stem, pillars.year.stem_yin_yang, gender, year_boundary
    )
    forward = (basis.year_stem_yin_yang is YinYang.YANG) == (gender is Gender.MALE)
    direction = DayunDirection.FORWARD if forward else DayunDirection.BACKWARD
    instants = moment_instants(moment)
    if not instants:
        raise ValueError("a window needs at least one real minute")
    # data-model §0: every clock reading of a window falls on the input date.
    (start_date,) = {instant.clock_local.date() for instant in instants}
    targets: list[SolarTerm] = []
    for instant in instants:
        interval = jie_interval_at(instant.instant_utc)
        targets.append(interval.end_jie if forward else interval.start_jie)
    if len({(jie.code, jie.instant_utc) for jie in targets}) != 1:
        return DayunUndetermined(UndeterminedReason.JIE_UNDETERMINED)
    jie = targets[0]
    minutes = tuple(
        _minute(
            (
                jie.instant_utc - instant.instant_utc
                if forward
                else instant.instant_utc - jie.instant_utc
            )
            // timedelta(seconds=1),
            instant.clock_local,
            settings.qiyun_conversion,
        )
        for instant in instants
    )
    birth_year = start_date.year
    qiyun = _qiyun(
        minutes,
        jie_code=jie.code,
        jie_instant_utc=jie.instant_utc,
        birth_year=birth_year,
        settings=settings,
    )
    start = _boundary(minutes, birth_year, 0)
    childhood = ChildhoodRow(
        ganzhi_code=ChildhoodGanzhiCode.CHILDHOOD,
        real_age=RealAgeSpan(_age((YMD(0, 0, 0),)), start.age),
        virtual_age_range=IntegerSpan(_integer((1,)), start.virtual),
        year_range=IntegerSpan(_integer((birth_year,)), start.year),
        start_date=start_date,
        end=start.instant,
    )
    day_stem = pillars.day.ganzhi.stem if pillars.day is not None else None
    steps: list[DayunStep] = []
    for step in range(1, 11):
        gz = ganzhi_offset(pillars.month.ganzhi, step if forward else -step)
        end = _boundary(minutes, birth_year, 10 * step)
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
