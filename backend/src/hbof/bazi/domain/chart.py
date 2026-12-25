"""BaZi chart metadata, boundary-flag extensions & assembly (tasks T047, T054, T058).

FR-005, FR-041, FR-043, FR-049; data-model §2.3, §2.26; research R-22.
Dayun and Liunian sections (task T085): FR-028–FR-036; research R-07, R-09.
Chart assembly for every grade, partial and candidate charts included (tasks T107,
T143): FR-037–FR-039, FR-053, FR-054; data-model §0.2, §2.4, §2.5, §2.24, §2.25, §3.1.
Auxiliary pillars and both true-solar-time shichen (tasks T201, T202): FR-070–FR-073;
data-model §2.30, §2.31.
Zodiac, sun signs, seasonal states, month commander and Xiaoyun (task T267):
FR-079–FR-082, FR-084; data-model §2.33–§2.35.
"""

from __future__ import annotations

import dataclasses
import functools
from collections.abc import Callable, Iterator, Mapping
from datetime import datetime, timedelta, timezone
from types import MappingProxyType
from typing import Final

from hbof.bazi.domain.auxiliary import build_auxiliary_pillars
from hbof.bazi.domain.codes import (
    Gender,
    NoticeCode,
    PillarPosition,
    UndeterminedReason,
)
from hbof.bazi.domain.dayun import DayunUndetermined, build_dayun
from hbof.bazi.domain.geju import build_geju
from hbof.bazi.domain.liunian import (
    build_liunian,
    detect_liunian_natal_events,
    lichun_start_year,
    liunian_undetermined_fields,
)
from hbof.bazi.domain.models import (
    BaziChart,
    BaziChartResult,
    BaziMeta,
    BaziRuleSettings,
    BoundaryFlagExtension,
    ChartCandidate,
    ChartEvent,
    DayunTimeline,
    LiunianEntry,
    Pillars,
    TransitionInstant,
    TrueSolarTimeComparison,
    UndeterminedField,
    XiaoyunYear,
)
from hbof.bazi.domain.pillars import build_day_master, build_pillars, build_void
from hbof.bazi.domain.relations import build_natal_fuyin, build_natal_relations
from hbof.bazi.domain.rule_version import (
    BAZI_MATERIAL_VERSION,
    BAZI_RULE_VERSION,
    bazi_version_summary_code,
)
from hbof.bazi.domain.seasonal import (
    build_month_commander,
    build_seasonal_states,
    build_sun_signs,
    build_zodiac_branch,
)
from hbof.bazi.domain.shensha import build_shensha
from hbof.bazi.domain.structure import (
    build_day_master_roots,
    build_five_element_distribution,
    build_ten_god_counts,
)
from hbof.bazi.domain.undetermined import (
    DeterminablePillars,
    determinable_pillars,
    partial_basis,
    undetermined_fields,
)
from hbof.bazi.domain.xiaoyun import build_xiaoyun
from hbof.calendar import (
    BirthMomentInput,
    BoundaryFlag,
    CalendarResult,
    CandidateSet,
    DataQualityGrade,
    GanZhi,
    JieInterval,
    LimitationCode,
    MomentInstant,
    YearBoundary,
)

# FR-049: fixed cultural-reference notice attached to every chart.
DEFAULT_NOTICE_CODES: Final[tuple[NoticeCode, ...]] = (
    NoticeCode.TRADITIONAL_CULTURE_REFERENCE,
)

# Closed 46-item RFC 6901 pointer vocabulary & canonical order (data-model §2.26.2).
_POINTER_VOCABULARY: Final[tuple[str, ...]] = (
    "/pillars/year",
    "/pillars/year/stem_ten_god",
    "/pillars/year/hidden_stems",
    "/pillars/year/growth_stage",
    "/pillars/year/growth_stage_evidence",
    "/pillars/year/in_void/day_xun",
    "/pillars/month",
    "/pillars/month/stem_ten_god",
    "/pillars/month/hidden_stems",
    "/pillars/month/growth_stage",
    "/pillars/month/growth_stage_evidence",
    "/pillars/month/in_void/day_xun",
    "/pillars/month/in_void/year_xun",
    "/pillars/day",
    "/pillars/day/in_void/year_xun",
    "/pillars/hour",
    "/pillars/hour/stem_ten_god",
    "/pillars/hour/hidden_stems",
    "/pillars/hour/growth_stage",
    "/pillars/hour/growth_stage_evidence",
    "/pillars/hour/in_void/day_xun",
    "/pillars/hour/in_void/year_xun",
    "/day_master",
    "/day_master_roots",
    "/ten_god_counts",
    "/five_element_distribution",
    "/void",
    "/relations",
    "/fuyin_marks",
    "/shensha",
    "/geju",
    "/dayun/direction",
    "/dayun/direction_basis",
    "/dayun/qiyun",
    "/dayun/childhood",
    "/dayun/steps",
    "/dayun/end_boundary",
    "/liunian",
    "/auxiliary_pillars/tai_yuan",
    "/auxiliary_pillars/tai_xi",
    "/auxiliary_pillars/palaces",
    "/zodiac_branch",
    "/sun_signs",
    "/seasonal_states",
    "/month_commander",
    "/xiaoyun",
)

# Shared whole-chart structure pointers affected by any pillar change (§2.26.3).
_WHOLE_CHART_DEPS: Final[frozenset[str]] = frozenset(
    {
        "/day_master_roots",
        "/ten_god_counts",
        "/five_element_distribution",
        "/void",
        "/relations",
        "/fuyin_marks",
        "/shensha",
        "/geju",
    }
)

# Named dependency sets Y, M, D, H, J, L (data-model §2.26.4).
_DEPS_NONE: Final[frozenset[str]] = frozenset()
_DEPS_L: Final[frozenset[str]] = frozenset(
    {"/liunian", "/auxiliary_pillars/palaces", "/zodiac_branch"}
)
# What the direction and the Qiyun decide; J adds what only the jie decides.
_DEPS_TIMELINE: Final[frozenset[str]] = frozenset(
    {
        "/dayun/qiyun",
        "/dayun/childhood",
        "/dayun/steps",
        "/dayun/end_boundary",
        "/liunian",
        "/xiaoyun",
    }
)
_DEPS_J: Final[frozenset[str]] = _DEPS_TIMELINE | {"/month_commander"}
_DEPS_Y: Final[frozenset[str]] = (
    frozenset(
        {
            "/pillars/year",
            "/pillars/month/in_void/year_xun",
            "/pillars/day/in_void/year_xun",
            "/pillars/hour/in_void/year_xun",
            "/dayun/direction",
            "/dayun/direction_basis",
        }
    )
    | _WHOLE_CHART_DEPS
    | _DEPS_TIMELINE
)
_DEPS_M: Final[frozenset[str]] = (
    frozenset(
        {
            "/pillars/month",
            "/dayun/steps",
            "/liunian",
            "/auxiliary_pillars/tai_yuan",
            "/seasonal_states",
            "/month_commander",
        }
    )
    | _WHOLE_CHART_DEPS
)
_DEPS_H: Final[frozenset[str]] = (
    frozenset(
        {
            "/pillars/hour",
            "/dayun/steps",
            "/liunian",
            "/auxiliary_pillars/palaces",
            "/xiaoyun",
        }
    )
    | _WHOLE_CHART_DEPS
)
_DEPS_D: Final[frozenset[str]] = (
    frozenset(
        f"/pillars/{pos}/{subpath}"
        for pos in ("year", "month", "hour")
        for subpath in (
            "stem_ten_god",
            "hidden_stems",
            "growth_stage",
            "growth_stage_evidence",
            "in_void/day_xun",
        )
    )
    | frozenset(
        {
            "/pillars/day",
            "/day_master",
            "/dayun/steps",
            "/liunian",
            "/auxiliary_pillars/tai_xi",
            "/xiaoyun",
        }
    )
    | _WHOLE_CHART_DEPS
)

# Context-independent 001 `affected_fields` lookup table (data-model §2.26.4).
# Empty sets denote fields verified to have no BaZi derivation dependency.
_STATIC_UPSTREAM_DEPS: Final[Mapping[str, frozenset[str]]] = MappingProxyType(
    {
        "year_pillar": _DEPS_Y,
        "month_pillar": _DEPS_M,
        "day_pillar": _DEPS_D,
        "hour_pillar": _DEPS_H,
        "jie_interval": _DEPS_J,
        "is_after_lichun": _DEPS_L,
        "year_pillar_by_boundary.lichun": _DEPS_L,
        "year_pillar_by_boundary.lunar_new_year": _DEPS_NONE,
        "shichen": _DEPS_NONE,
        "judgment_date": _DEPS_NONE,
        "effective_date": _DEPS_NONE,
        "lunar_date_original": _DEPS_NONE,
        "lunar_date_effective": _DEPS_NONE,
    }
)

_DST_MINUTE_FIELD: Final[str] = "moment.local_standard"
_DST_WINDOW_FIELDS: Final[frozenset[str]] = frozenset(
    {"moment.window_start_utc", "moment.window_end_utc"}
)


def _proper_ancestors(pointer: str) -> Iterator[str]:
    """Yield every non-empty RFC 6901 proper ancestor of `pointer`."""
    idx = pointer.rfind("/")
    while idx > 0:
        yield pointer[:idx]
        idx = pointer.rfind("/", 0, idx)


def _deps(
    field: str,
    *,
    year_boundary: YearBoundary,
    grade: DataQualityGrade,
) -> frozenset[str]:
    """Resolve one 001 `affected_fields` entry to its BaZi dependency set (§2.26.4)."""
    static = _STATIC_UPSTREAM_DEPS.get(field)
    if static is not None:
        return static

    if field == _DST_MINUTE_FIELD:
        deps = _DEPS_D | _DEPS_H
        if year_boundary is YearBoundary.LUNAR_NEW_YEAR:
            deps |= _DEPS_Y
        return deps

    if field in _DST_WINDOW_FIELDS:
        deps = _DEPS_J | _DEPS_D | {"/sun_signs"}
        if grade is DataQualityGrade.B:
            deps |= _DEPS_H
        if year_boundary is YearBoundary.LUNAR_NEW_YEAR:
            deps |= _DEPS_Y
        return deps

    raise ValueError(f"Unknown upstream calendar affected field: {field!r}")


def _subsume(pointers: frozenset[str]) -> frozenset[str]:
    """Drop child pointers whose RFC 6901 ancestor is also present (§2.26.5)."""
    return frozenset(
        p for p in pointers if not any(anc in pointers for anc in _proper_ancestors(p))
    )


def _canonical_order(pointers: frozenset[str]) -> tuple[str, ...]:
    """Order pointers by the closed 46-item §2.26.2 vocabulary."""
    return tuple(p for p in _POINTER_VOCABULARY if p in pointers)


def prune_unresolvable(
    pointers: tuple[str, ...],
    null_paths: frozenset[str],
) -> tuple[str, ...]:
    """Remove pointers whose ancestor is null while keeping null pointers themselves.

    Preserves input order (data-model §2.26.6; decision H-3).
    """
    if not null_paths:
        return pointers
    return tuple(
        p
        for p in pointers
        if not any(anc in null_paths for anc in _proper_ancestors(p))
    )


def _extend_flag(
    flag: BoundaryFlag,
    *,
    year_boundary: YearBoundary,
    grade: DataQualityGrade,
    null_paths: frozenset[str],
) -> BoundaryFlagExtension:
    """Compute one `BoundaryFlagExtension` from `flag.affected_fields` (§2.26.1)."""
    combined: set[str] = set()
    for field in flag.affected_fields:
        combined.update(_deps(field, year_boundary=year_boundary, grade=grade))
    subsumed = _subsume(frozenset(combined))
    ordered = _canonical_order(subsumed)
    pruned = prune_unresolvable(ordered, null_paths)
    return BoundaryFlagExtension(code=flag.code, bazi_affected_fields=pruned)


def build_bazi_meta(
    *,
    calendar_result: CalendarResult,
    settings: BaziRuleSettings,
    gender: Gender,
) -> BaziMeta:
    """Assemble `BaziMeta` with versions, summary code, notices & calendar manifest."""
    return BaziMeta(
        settings_applied=settings,
        bazi_rule_version=BAZI_RULE_VERSION,
        bazi_version_summary_code=bazi_version_summary_code(
            settings, BAZI_RULE_VERSION
        ),
        material_version=BAZI_MATERIAL_VERSION,
        calendar_rule=calendar_result.rule,
        notice_codes=DEFAULT_NOTICE_CODES,
        gender=gender,
    )


def extend_boundary_flags(
    calendar_result: CalendarResult,
    *,
    null_paths: frozenset[str] = frozenset(),
) -> tuple[BoundaryFlagExtension, ...]:
    """Extend 001 calendar boundary flags with affected BaZi JSON Pointers (FR-005)."""
    year_boundary = calendar_result.settings_applied.year_boundary
    grade = calendar_result.data_quality_grade
    return tuple(
        _extend_flag(
            flag,
            year_boundary=year_boundary,
            grade=grade,
            null_paths=null_paths,
        )
        for flag in calendar_result.boundary_flags
    )


def _utc_offset(minute: MomentInstant) -> timedelta:
    """The UTC offset in effect at a real minute of the window."""
    return minute.clock_local - minute.instant_utc.replace(tzinfo=None)


def _window_end_utc_offset(
    calendar_result: CalendarResult, minutes: tuple[MomentInstant, ...]
) -> str | None:
    """The offset at the last real minute of the window, None for an exact time.

    Not the offset at the exclusive end: clocks that change exactly there would turn
    its reading into one the window never reaches (CODE-001).
    """
    if calendar_result.moment.window_end_utc is None:
        return None
    last = minutes[-1]
    clock = last.clock_local.replace(tzinfo=timezone(_utc_offset(last)))
    return f"{clock:%:z}"


def _clock_local(instant_utc: datetime, minutes: tuple[MomentInstant, ...]) -> datetime:
    """`instant_utc` as local clocks read it, with the offset in effect (CODE-001).

    The offset is that of the last real minute of the window not after `instant_utc`:
    the clocks may change during the window, so its first offset is not enough. The
    two are the same minute unless the offset has seconds (local mean time).
    """
    earlier = [minute for minute in minutes if minute.instant_utc <= instant_utc]
    if not earlier:
        raise ValueError("a transition needs a real minute of its window before it")
    return instant_utc.astimezone(timezone(_utc_offset(earlier[-1])))


def assemble_bazi_chart(
    *,
    calendar_result: CalendarResult,
    moment: BirthMomentInput,
    instants: tuple[MomentInstant, ...],
    gender: Gender,
    settings: BaziRuleSettings,
    jie_interval_at: Callable[[datetime], JieInterval],
    true_solar_time_comparison: TrueSolarTimeComparison | None = None,
) -> BaziChartResult:
    """Assemble one chart, or both candidates of a window across a jie (T107, T143).

    `instants` are the real minutes of the input's window, exactly one for grade A.
    Candidates keep 001's order, and each is a whole chart of its own: its year and
    month pillars, its side of the window and its 立春-boundary year pillar. The top
    level then holds no chart, so neither is preferred (FR-039, SC-007; data-model
    §2.4, §2.24).
    """
    build = functools.partial(
        _build_chart,
        calendar_result=calendar_result,
        moment=moment,
        gender=gender,
        settings=settings,
        jie_interval_at=jie_interval_at,
    )

    def build_candidate(candidate: CandidateSet) -> ChartCandidate:
        transition = candidate.transition
        is_before = candidate.condition == "before_transition"
        return ChartCandidate(
            condition=candidate.condition.value,
            transition=TransitionInstant(
                term_code=transition.term_code,
                instant_utc=transition.instant_utc,
                clock_local=_clock_local(transition.instant_utc, instants),
            ),
            chart=build(
                basis=determinable_pillars(calendar_result, candidate),
                instants=tuple(
                    instant
                    for instant in instants
                    if (instant.instant_utc < transition.instant_utc) is is_before
                ),
                lichun_year_pillar=candidate.year_pillar_by_boundary.lichun,
            ),
        )

    chart, candidates = None, None
    if calendar_result.candidates:
        before, after = calendar_result.candidates
        candidates = (build_candidate(before), build_candidate(after))
    else:
        chart = build(
            basis=determinable_pillars(calendar_result),
            instants=instants,
            lichun_year_pillar=calendar_result.year_pillar_by_boundary.lichun,
        )
    return BaziChartResult(
        result_kind="chart" if candidates is None else "candidates",
        calendar=calendar_result,
        meta=build_bazi_meta(
            calendar_result=calendar_result, settings=settings, gender=gender
        ),
        chart=chart,
        candidates=candidates,
        window_end_utc_offset=_window_end_utc_offset(calendar_result, instants),
        true_solar_time_comparison=true_solar_time_comparison,
    )


def _build_chart(
    *,
    calendar_result: CalendarResult,
    basis: DeterminablePillars,
    instants: tuple[MomentInstant, ...],
    lichun_year_pillar: GanZhi | None,
    moment: BirthMomentInput,
    gender: Gender,
    settings: BaziRuleSettings,
    jie_interval_at: Callable[[datetime], JieInterval],
) -> BaziChart:
    """One chart of any grade, from its own pillars, minutes and 立春-boundary pillar.

    What an undetermined pillar, direction, jie or 立春 year leaves unknown is null and
    listed once in `undetermined_fields`, never guessed (FR-037–FR-039; data-model §0.2,
    §2.5, §2.25). A grade-A chart leaves nothing unknown, so its list is empty.
    """
    # Not left to `build_dayun`: without a year pillar it never reads the minutes.
    if not instants:
        raise ValueError("a chart needs at least one real minute of its window")
    year, month, day, hour = basis.year, basis.month, basis.day, basis.hour
    pillars = build_pillars(
        year=year, month=month, day=day, hour=hour, settings=settings
    )
    geju = build_geju(pillars, settings=settings)
    dayun, liunian, timeline_fields = build_timeline(
        calendar_result=calendar_result,
        basis=basis,
        pillars=pillars,
        instants=instants,
        lichun_year_pillar=lichun_year_pillar,
        moment=moment,
        gender=gender,
        settings=settings,
        jie_interval_at=jie_interval_at,
    )
    auxiliary_pillars, auxiliary_fields = build_auxiliary_pillars(
        month=month,
        day=day,
        hour=hour,
        upstream_codes=basis.upstream_codes,
        lichun_year_pillar=lichun_year_pillar,
        instants=instants,
        grade=calendar_result.data_quality_grade,
        sensitivity_window_minutes=calendar_result.rule.sensitivity_window_minutes,
        jie_interval_at=jie_interval_at,
        clock_local_at=functools.partial(_clock_local, minutes=instants),
    )
    grade = calendar_result.data_quality_grade
    limitation = _WINDOW_LIMITATION.get(grade)
    # The whole window lies in this one interval: candidates split it at a jie.
    interval = jie_interval_at(instants[0].instant_utc)
    zodiac_branch, zodiac_fields = build_zodiac_branch(lichun_year_pillar)
    sun_signs, sun_sign_fields = build_sun_signs(interval, instants, limitation)
    seasonal_states, seasonal_fields = build_seasonal_states(month)
    month_commander, commander_fields = build_month_commander(
        month=month,
        interval=interval,
        instants=instants,
        grade=grade,
        window_limitation=limitation,
    )
    xiaoyun, xiaoyun_fields = _xiaoyun_or_reason(
        basis=basis, dayun=dayun, liunian=liunian, timeline_fields=timeline_fields
    )
    fields = (
        *undetermined_fields(
            basis,
            pillars=pillars,
            geju=geju,
            dayun_steps=() if dayun is None else dayun.steps,
            liunian=() if liunian is None else liunian,
        ),
        *timeline_fields,
        *auxiliary_fields,
        *zodiac_fields,
        *sun_sign_fields,
        *seasonal_fields,
        *commander_fields,
        *xiaoyun_fields,
    )
    null_paths = {f"/pillars/{p.value}" for p in basis.undetermined_positions}
    if dayun is None:
        null_paths.add("/dayun")
    return BaziChart(
        data_quality_grade=calendar_result.data_quality_grade,
        is_partial=bool(fields),
        partial_basis=partial_basis(basis),
        pillars=pillars,
        day_master=None if day is None else build_day_master(day),
        day_master_roots=build_day_master_roots(pillars),
        ten_god_counts=build_ten_god_counts(pillars),
        five_element_distribution=build_five_element_distribution(pillars),
        void=build_void(year=year, month=month, day=day, hour=hour),
        relations=build_natal_relations(
            year=year, month=month, day=day, hour=hour, settings=settings
        ),
        fuyin_marks=build_natal_fuyin(year=year, month=month, day=day, hour=hour),
        shensha=build_shensha(
            year=year, month=month, day=day, hour=hour, settings=settings
        ),
        geju=geju,
        dayun=dayun,
        liunian=liunian,
        auxiliary_pillars=auxiliary_pillars,
        zodiac_branch=zodiac_branch,
        sun_signs=sun_signs,
        seasonal_states=seasonal_states,
        month_commander=month_commander,
        xiaoyun=xiaoyun,
        boundary_flag_extensions=extend_boundary_flags(
            calendar_result, null_paths=frozenset(null_paths)
        ),
        undetermined_fields=fields,
    )


# The 001 limitation that made a window span several minutes, and with it a jiaoyun not
# unique (data-model §2.25). Grade A has one minute, hence no undetermined segment.
_WINDOW_LIMITATION: Final[Mapping[DataQualityGrade, LimitationCode]] = MappingProxyType(
    {
        DataQualityGrade.B: LimitationCode.MINUTE_UNKNOWN,
        DataQualityGrade.C: LimitationCode.HOUR_UNKNOWN,
        DataQualityGrade.D: LimitationCode.HOUR_UNKNOWN,
    }
)


def _xiaoyun_or_reason(
    *,
    basis: DeterminablePillars,
    dayun: DayunTimeline | None,
    liunian: tuple[LiunianEntry, ...] | None,
    timeline_fields: tuple[UndeterminedField, ...],
) -> tuple[tuple[XiaoyunYear, ...] | None, tuple[UndeterminedField, ...]]:
    """The Xiaoyun, or null with the first thing it lacks (data-model §2.35)."""
    # An hour pillar takes its stem from the day, so it never stands without one.
    if basis.hour is None or basis.day is None:
        return None, (
            UndeterminedField(
                "/xiaoyun",
                UndeterminedReason.HOUR_PILLAR_UNDETERMINED,
                basis.upstream_codes.get(PillarPosition.HOUR),
            ),
        )
    if dayun is None or liunian is None:
        # Without a Dayun the Liunian is null for the same reason.
        cause = next(field for field in timeline_fields if field.path == "/liunian")
        return None, (dataclasses.replace(cause, path="/xiaoyun"),)
    return (
        build_xiaoyun(
            hour=basis.hour,
            day_stem=basis.day.stem,
            direction=dayun.direction,
            liunian=liunian,
        ),
        (),
    )


def build_timeline(
    *,
    calendar_result: CalendarResult,
    basis: DeterminablePillars,
    pillars: Pillars,
    instants: tuple[MomentInstant, ...],
    lichun_year_pillar: GanZhi | None,
    moment: BirthMomentInput,
    gender: Gender,
    settings: BaziRuleSettings,
    jie_interval_at: Callable[[datetime], JieInterval],
) -> tuple[
    DayunTimeline | None,
    tuple[LiunianEntry, ...] | None,
    tuple[UndeterminedField, ...],
]:
    """Dayun and Liunian of one chart, with the `undetermined_fields` they add (T085).

    Without a direction or a single target jie both are null; without the 立春 year only
    the Liunian is (data-model §2.25). Items caused by a missing pillar are not listed
    here (`undetermined_fields` does that).

    `jie_interval_at` is `CalendarService.jie_interval_at`, so the domain never imports
    calendar internals (T023). Dayun x natal events reuse the Liunian detector;
    `build_dayun` keeps only its whitelist.
    """
    year, month, day, hour = basis.year, basis.month, basis.day, basis.hour

    def events_for_step(step: GanZhi) -> tuple[ChartEvent, ...]:
        return detect_liunian_natal_events(
            liunian_gz=step,
            year=year,
            month=month,
            day=day,
            hour=hour,
            settings=settings,
        )

    dayun = build_dayun(
        pillars=pillars,
        gender=gender,
        year_boundary=calendar_result.settings_applied.year_boundary,
        settings=settings,
        moment=moment,
        moment_instants=lambda _: instants,
        jie_interval_at=jie_interval_at,
        events_for_step=events_for_step,
    )
    if isinstance(dayun, DayunUndetermined):
        # Without a direction it is the year pillar's own code; with JIE_UNDETERMINED
        # that pillar is determined and has none.
        upstream_code = basis.upstream_codes.get(PillarPosition.YEAR)
        return (
            None,
            None,
            tuple(
                UndeterminedField(path, dayun.reason, upstream_code)
                for path in ("/dayun", "/liunian")
            ),
        )
    birth_year = dayun.childhood.start_date.year
    start_year = lichun_start_year(lichun_year_pillar, birth_year)
    if isinstance(start_year, UndeterminedReason):
        return dayun, None, (UndeterminedField("/liunian", start_year, None),)
    liunian = build_liunian(
        start_year=start_year,
        birth_gregorian_year=birth_year,
        year=year,
        month=month,
        day=day,
        hour=hour,
        dayun=dayun,
        settings=settings,
    )
    return (
        dayun,
        liunian,
        liunian_undetermined_fields(
            liunian,
            upstream_code=_WINDOW_LIMITATION.get(calendar_result.data_quality_grade),
        ),
    )
