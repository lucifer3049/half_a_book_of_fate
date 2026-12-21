"""BaZi chart metadata, boundary-flag extensions & assembly (tasks T047, T054, T058).

FR-005, FR-041, FR-043, FR-049; data-model §2.3, §2.26; research R-22.
Dayun and Liunian sections (task T085): FR-028–FR-036; research R-07, R-09.
Single grade-A chart assembly (task T107): FR-053, FR-054; data-model §2.4, §2.5, §3.1.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator, Mapping
from datetime import datetime
from types import MappingProxyType
from typing import Final

from hbof.bazi.domain.codes import Gender, LabelCode, NoticeCode
from hbof.bazi.domain.cong_huaqi import cong_evaluations, huaqi_evaluations
from hbof.bazi.domain.dayun import build_dayun
from hbof.bazi.domain.geju import build_month_order_geju
from hbof.bazi.domain.liunian import build_liunian, detect_liunian_natal_events
from hbof.bazi.domain.models import (
    BaziChart,
    BaziChartResult,
    BaziMeta,
    BaziRuleSettings,
    BoundaryFlagExtension,
    ChartEvent,
    DayunTimeline,
    GejuResult,
    LiunianEntry,
    Pillars,
    RegularAlternative,
)
from hbof.bazi.domain.pillars import build_day_master, build_pillars, build_void
from hbof.bazi.domain.relations import build_natal_fuyin, build_natal_relations
from hbof.bazi.domain.rule_version import (
    BAZI_MATERIAL_VERSION,
    BAZI_RULE_VERSION,
    bazi_version_summary_code,
)
from hbof.bazi.domain.shensha import build_shensha
from hbof.bazi.domain.structure import (
    build_day_master_roots,
    build_five_element_distribution,
    build_ten_god_counts,
)
from hbof.calendar import (
    BirthMomentInput,
    BoundaryFlag,
    CalendarResult,
    DataQualityGrade,
    GanZhi,
    JieInterval,
    MomentInstant,
    YearBoundary,
    year_ganzhi,
)

# FR-049: fixed cultural-reference notice attached to every chart.
DEFAULT_NOTICE_CODES: Final[tuple[NoticeCode, ...]] = (
    NoticeCode.TRADITIONAL_CULTURE_REFERENCE,
)

# Closed 38-item RFC 6901 pointer vocabulary & canonical order (data-model §2.26.2).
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
_DEPS_L: Final[frozenset[str]] = frozenset({"/liunian"})
_DEPS_J: Final[frozenset[str]] = frozenset(
    {
        "/dayun/qiyun",
        "/dayun/childhood",
        "/dayun/steps",
        "/dayun/end_boundary",
        "/liunian",
    }
)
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
    | _DEPS_J
)
_DEPS_M: Final[frozenset[str]] = (
    frozenset({"/pillars/month", "/dayun/steps", "/liunian"}) | _WHOLE_CHART_DEPS
)
_DEPS_H: Final[frozenset[str]] = (
    frozenset({"/pillars/hour", "/dayun/steps", "/liunian"}) | _WHOLE_CHART_DEPS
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
    | frozenset({"/pillars/day", "/day_master", "/dayun/steps", "/liunian"})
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
        deps = _DEPS_J | _DEPS_D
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
    """Order pointers by the closed 38-item §2.26.2 vocabulary."""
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


def assemble_bazi_chart(
    *,
    calendar_result: CalendarResult,
    moment: BirthMomentInput,
    instants: tuple[MomentInstant, ...],
    gender: Gender,
    settings: BaziRuleSettings,
    jie_interval_at: Callable[[datetime], JieInterval],
) -> BaziChartResult:
    """Assemble one complete grade-A BaZi chart (T107; data-model §2.4, §2.5, §3.1).

    Owner ruling 2 (2026-12-21): only a single, complete grade-A chart is supported
    until Phase 8 (T141–T143). Any other calendar result raises
    `NotImplementedError`, which the HTTP layer answers with the existing 500
    `API_INTERNAL_ERROR` (no new error code, no input in the body).
    """
    year = calendar_result.year_pillar
    month = calendar_result.month_pillar
    day = calendar_result.day_pillar
    hour = calendar_result.hour_pillar
    if (
        calendar_result.data_quality_grade is not DataQualityGrade.A
        or calendar_result.is_partial
        or calendar_result.candidates
        or year is None
        or month is None
        or day is None
        or hour is None
        or len(instants) != 1
    ):
        raise NotImplementedError(
            "Only one complete grade-A chart is supported before Phase 8"
        )

    pillars = build_pillars(
        year=year, month=month, day=day, hour=hour, settings=settings
    )
    dayun, liunian = build_timeline(
        calendar_result=calendar_result,
        moment=moment,
        gender=gender,
        settings=settings,
        moment_instants=lambda _: instants,
        jie_interval_at=jie_interval_at,
    )
    chart = BaziChart(
        data_quality_grade=calendar_result.data_quality_grade,
        is_partial=False,
        partial_basis=(),
        pillars=pillars,
        day_master=build_day_master(day),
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
        geju=_build_geju(pillars, settings),
        dayun=dayun,
        liunian=liunian,
        boundary_flag_extensions=extend_boundary_flags(calendar_result),
        undetermined_fields=(),
    )
    return BaziChartResult(
        result_kind="chart",
        calendar=calendar_result,
        meta=build_bazi_meta(
            calendar_result=calendar_result, settings=settings, gender=gender
        ),
        chart=chart,
        candidates=None,
    )


# FR-025–FR-027 section label codes (data-model §2.16).
_GEJU_LABEL_CODES: Final[tuple[LabelCode, ...]] = (
    LabelCode.TRADITIONAL_TERM,
    LabelCode.CANDIDATE_NOT_CONCLUSION,
)


def _build_geju(pillars: Pillars, settings: BaziRuleSettings) -> GejuResult:
    """Month-order name, Zaqi candidates, Cong and Huaqi evaluations (FR-025–FR-027).

    The month-order result is kept as the regular-structure alternative of every
    Cong and Huaqi row (`regular_alternative`, data-model §2.18).
    """
    month_order_result = build_month_order_geju(pillars, settings=settings)
    if month_order_result is None:
        raise ValueError("geju requires resolved day and month pillars")
    month_order, zaqi_candidates = month_order_result
    alternative = RegularAlternative(
        names=month_order.names, zaqi=month_order.kind == "zaqi"
    )
    return GejuResult(
        month_order=month_order,
        zaqi_candidates=zaqi_candidates,
        cong_evaluations=cong_evaluations(pillars, alternative),
        huaqi_evaluations=huaqi_evaluations(pillars, alternative),
        label_codes=_GEJU_LABEL_CODES,
    )


def _lichun_year(calendar_result: CalendarResult, clock_year: int) -> int:
    """Gregorian year of the 立春 year holding the birth (FR-034).

    Read from 001's 立春-boundary year pillar, which always lies within one year of
    the local clock reading; matching the sexagenary label avoids re-deriving 001's
    立春 reference.
    """
    pillar = calendar_result.year_pillar_by_boundary.lichun
    if pillar is None:
        raise ValueError("liunian requires the 立春-boundary year pillar")
    for year in (clock_year - 1, clock_year, clock_year + 1):
        if year_ganzhi(year) == pillar:
            return year
    raise ValueError("立春-boundary year pillar is not within one year of the birth")


def build_timeline(
    *,
    calendar_result: CalendarResult,
    moment: BirthMomentInput,
    gender: Gender,
    settings: BaziRuleSettings,
    moment_instants: Callable[[BirthMomentInput], tuple[MomentInstant, ...]],
    jie_interval_at: Callable[[datetime], JieInterval],
) -> tuple[DayunTimeline, tuple[LiunianEntry, ...]]:
    """Dayun timeline and Liunian list of one chart (T085).

    The calendar arrives as callbacks (`CalendarService.moment_instants` and
    `jie_interval_at`), so the domain never imports calendar internals (T023).
    Dayun x natal events reuse the Liunian detector; `build_dayun` keeps only its
    whitelist. Grade A only, as `build_dayun` (multi-minute windows: T142).
    """
    year = calendar_result.year_pillar
    month = calendar_result.month_pillar
    day = calendar_result.day_pillar
    hour = calendar_result.hour_pillar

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
        pillars=build_pillars(
            year=year, month=month, day=day, hour=hour, settings=settings
        ),
        gender=gender,
        year_boundary=calendar_result.settings_applied.year_boundary,
        settings=settings,
        moment=moment,
        moment_instants=moment_instants,
        jie_interval_at=jie_interval_at,
        events_for_step=events_for_step,
    )
    birth_year = dayun.childhood.start_date.year
    liunian = build_liunian(
        start_year=_lichun_year(calendar_result, birth_year),
        birth_gregorian_year=birth_year,
        year=year,
        month=month,
        day=day,
        hour=hour,
        dayun=dayun,
        settings=settings,
    )
    return dayun, liunian
