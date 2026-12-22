"""Liunian (annual fortune) timeline, segmentation & event detection (T084).

FR-034–FR-036, FR-043, FR-044; data-model §1.12–§1.14, §2.23, §3.3; research R-09, R-10.

Pure deterministic domain logic:
- Uses `hbof.calendar.year_ganzhi` for annual GanZhi (FR-033, FR-034).
- Queries the shared relation tables in `hbof.bazi.domain.tables.relations` (R-10).
- Never reads the system clock (FR-043) and never outputs fortune/auspiciousness,
  strength, or favorable-element labels (Constitution Principle VI; FR-036).
- Accepts `models.py` types (`DayunTimeline`, `LocalDateTimeRange`) without importing
  `dayun.py`.
"""

from __future__ import annotations

import datetime as dt
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from itertools import combinations
from types import MappingProxyType
from typing import Final

from hbof.bazi.domain.codes import (
    AttributionKind,
    BoundaryKind,
    EventTargetKind,
    EventType,
    PillarPosition,
    RelationType,
    SegmentCondition,
    SegmentStatus,
    UndeterminedReason,
)
from hbof.bazi.domain.models import (
    Attribution,
    BaziRuleSettings,
    ChartEvent,
    DayunTimeline,
    EventTarget,
    LiunianEntry,
    LiunianSegment,
    LocalDateTimeRange,
    Member,
    SegmentAttribution,
    SegmentBoundary,
    UndeterminedField,
)
from hbof.bazi.domain.pillars import build_hidden_stems
from hbof.bazi.domain.tables.relations import (
    branch_pair_relations,
    branch_triple_relations,
    stem_pair_relations,
)
from hbof.bazi.domain.tables.ten_gods import ten_god
from hbof.calendar import GanZhi, LimitationCode, year_ganzhi

# Event-specific rule codes, approved 2026-12-20 (data-model §2.27).
EVENT_COMPLETES_THREE_HARMONY_RULE_CODE: Final[str] = "EVENT_COMPLETES_THREE_HARMONY"
EVENT_COMPLETES_THREE_MEETING_RULE_CODE: Final[str] = "EVENT_COMPLETES_THREE_MEETING"
EVENT_ARCH_FILLED_RULE_CODE: Final[str] = "EVENT_ARCH_FILLED"
EVENT_XINGYUN_FUYIN_RULE_CODE: Final[str] = "EVENT_XINGYUN_FUYIN"
EVENT_FANYIN_RULE_CODE: Final[str] = "EVENT_FANYIN"
EVENT_SUI_KE_RI_RULE_CODE: Final[str] = "EVENT_SUI_KE_RI"
EVENT_RI_KE_SUI_RULE_CODE: Final[str] = "EVENT_RI_KE_SUI"
EVENT_SUIYUN_BINGLIN_RULE_CODE: Final[str] = "EVENT_SUIYUN_BINGLIN"

_DAYUN_STEP_COUNT: Final[int] = 10

_PILLAR_ORDER: Final[Mapping[PillarPosition, int]] = MappingProxyType(
    {
        PillarPosition.YEAR: 0,
        PillarPosition.MONTH: 1,
        PillarPosition.DAY: 2,
        PillarPosition.HOUR: 3,
    }
)
_EXTERNAL_RANK: Final[int] = len(_PILLAR_ORDER)

_EVENT_TYPE_ORDER: Final[Mapping[EventType, int]] = MappingProxyType(
    {ev_type: idx for idx, ev_type in enumerate(EventType)}
)

_PAIR_RELATION_TO_EVENT: Final[Mapping[RelationType, EventType]] = MappingProxyType(
    {
        RelationType.STEM_COMBINATION: EventType.STEM_COMBINATION,
        RelationType.STEM_CLASH: EventType.STEM_CLASH,
        RelationType.BRANCH_SIX_COMBINATION: EventType.BRANCH_SIX_COMBINATION,
        RelationType.BRANCH_SHENG_HALF_HARMONY: EventType.BRANCH_SHENG_HALF_HARMONY,
        RelationType.BRANCH_MU_HALF_HARMONY: EventType.BRANCH_MU_HALF_HARMONY,
        RelationType.BRANCH_CLASH: EventType.BRANCH_CLASH,
        RelationType.BRANCH_HARM: EventType.BRANCH_HARM,
        RelationType.BRANCH_PUNISHMENT_PAIR: EventType.BRANCH_PUNISHMENT_PAIR,
        RelationType.BRANCH_ZI_MAO_PUNISHMENT: EventType.BRANCH_ZI_MAO_PUNISHMENT,
        RelationType.BRANCH_SELF_PUNISHMENT: EventType.BRANCH_SELF_PUNISHMENT,
        RelationType.BRANCH_DESTRUCTION: EventType.BRANCH_DESTRUCTION,
    }
)

# FR-035 "對當步大運" taken literally (owner ruling 2026-12-20): stem combination
# and clash; branch six combination, clash, harm, punishment (pair and 子卯) and
# destruction. Half harmonies and self-punishment are excluded; SUIYUN_BINGLIN and
# FANYIN are detected separately. Deliberately not shared with the natal table.
_LIUNIAN_DAYUN_PAIR_RELATION_TO_EVENT: Final[Mapping[RelationType, EventType]] = (
    MappingProxyType(
        {
            RelationType.STEM_COMBINATION: EventType.STEM_COMBINATION,
            RelationType.STEM_CLASH: EventType.STEM_CLASH,
            RelationType.BRANCH_SIX_COMBINATION: EventType.BRANCH_SIX_COMBINATION,
            RelationType.BRANCH_CLASH: EventType.BRANCH_CLASH,
            RelationType.BRANCH_HARM: EventType.BRANCH_HARM,
            RelationType.BRANCH_PUNISHMENT_PAIR: EventType.BRANCH_PUNISHMENT_PAIR,
            RelationType.BRANCH_ZI_MAO_PUNISHMENT: EventType.BRANCH_ZI_MAO_PUNISHMENT,
            RelationType.BRANCH_DESTRUCTION: EventType.BRANCH_DESTRUCTION,
        }
    )
)

_SUPPRESSED_BY_COMPLETED_JU: Final[frozenset[RelationType]] = frozenset(
    {
        RelationType.BRANCH_SHENG_HALF_HARMONY,
        RelationType.BRANCH_MU_HALF_HARMONY,
    }
)


@dataclass(frozen=True, slots=True)
class _StepAttributionRef:
    attribution: Attribution
    dayun_gz: GanZhi | None


@dataclass(frozen=True, slots=True)
class _GlobalSlice:
    start: dt.datetime | None  # None means -infinity
    end: dt.datetime
    status: SegmentStatus
    boundary: SegmentBoundary | None
    undetermined_reason: UndeterminedReason | None
    branches: tuple[tuple[SegmentCondition | None, _StepAttributionRef], ...]


def _event_sort_key(event: ChartEvent) -> tuple[int, tuple[int, ...], int]:
    positions = tuple(
        _EXTERNAL_RANK if m.position is None else _PILLAR_ORDER[m.position]
        for m in event.members
    )
    step = 0 if event.target.step is None else event.target.step
    return (_EVENT_TYPE_ORDER[event.type], positions, step)


def _whole_pillar_members(
    target_position: PillarPosition | None,
    target_gz: GanZhi,
    liunian_gz: GanZhi,
) -> tuple[Member, Member, Member, Member]:
    return (
        Member(position=target_position, kind="stem", value=target_gz.stem),
        Member(position=target_position, kind="branch", value=target_gz.branch),
        Member(position=None, kind="stem", value=liunian_gz.stem),
        Member(position=None, kind="branch", value=liunian_gz.branch),
    )


def _detect_natal_triples(
    natal_pillars: tuple[tuple[PillarPosition, GanZhi], ...],
    liunian_gz: GanZhi,
    settings: BaziRuleSettings,
) -> tuple[list[ChartEvent], set[frozenset[int]]]:
    """Detect 3-branch events completed by `liunian_gz` with two natal pillars."""
    natal_branches = {gz.branch for _, gz in natal_pillars}
    if liunian_gz.branch in natal_branches:
        # Incoming branch already exists in natal; it does not complete a missing
        # third branch or fill a natal arch harmony.
        return [], set()

    events: list[ChartEvent] = []
    completed_ju_sets: set[frozenset[int]] = set()
    multi_target = EventTarget(
        kind=EventTargetKind.NATAL_PILLAR, position=None, step=None
    )

    for (pos1, gz1), (pos2, gz2) in combinations(natal_pillars, 2):
        triples = branch_triple_relations(gz1.branch, gz2.branch, liunian_gz.branch)
        if not triples:
            continue
        members = (
            Member(position=pos1, kind="branch", value=gz1.branch),
            Member(position=pos2, kind="branch", value=gz2.branch),
            Member(position=None, kind="branch", value=liunian_gz.branch),
        )
        natal_pair_entries = branch_pair_relations(
            gz1.branch, gz2.branch, settings.wu_wei_combination
        )
        fills_arch = any(
            entry.type is RelationType.BRANCH_ARCH_HARMONY
            and entry.virtual_branch == liunian_gz.branch
            for entry in natal_pair_entries
        )

        for triple in triples:
            if triple.type is RelationType.BRANCH_THREE_HARMONY:
                completed_ju_sets.add(frozenset(triple.branches))
                if fills_arch:
                    events.append(
                        ChartEvent(
                            type=EventType.ARCH_FILLED,
                            members=members,
                            target=multi_target,
                            upgrade_to=RelationType.BRANCH_THREE_HARMONY,
                            rule_code=EVENT_ARCH_FILLED_RULE_CODE,
                        )
                    )
                else:
                    events.append(
                        ChartEvent(
                            type=EventType.COMPLETES_THREE_HARMONY,
                            members=members,
                            target=multi_target,
                            upgrade_to=None,
                            rule_code=EVENT_COMPLETES_THREE_HARMONY_RULE_CODE,
                        )
                    )
            elif triple.type is RelationType.BRANCH_THREE_MEETING:
                completed_ju_sets.add(frozenset(triple.branches))
                events.append(
                    ChartEvent(
                        type=EventType.COMPLETES_THREE_MEETING,
                        members=members,
                        target=multi_target,
                        upgrade_to=None,
                        rule_code=EVENT_COMPLETES_THREE_MEETING_RULE_CODE,
                    )
                )
            elif triple.type is RelationType.BRANCH_PUNISHMENT_FULL:
                events.append(
                    ChartEvent(
                        type=EventType.BRANCH_PUNISHMENT_FULL,
                        members=members,
                        target=multi_target,
                        upgrade_to=None,
                        rule_code=triple.rule_code,
                    )
                )

    return events, completed_ju_sets


def detect_liunian_natal_events(
    *,
    liunian_gz: GanZhi,
    year: GanZhi | None,
    month: GanZhi | None,
    day: GanZhi | None,
    hour: GanZhi | None,
    settings: BaziRuleSettings,
) -> tuple[ChartEvent, ...]:
    """Detect interaction events between a Liunian GanZhi and natal pillars (FR-035)."""
    natal_pillars = tuple(
        (pos, gz)
        for pos, gz in (
            (PillarPosition.YEAR, year),
            (PillarPosition.MONTH, month),
            (PillarPosition.DAY, day),
            (PillarPosition.HOUR, hour),
        )
        if gz is not None
    )

    events, completed_ju_sets = _detect_natal_triples(
        natal_pillars, liunian_gz, settings
    )

    for pos, natal_gz in natal_pillars:
        target = EventTarget(kind=EventTargetKind.NATAL_PILLAR, position=pos, step=None)
        stem_entries = stem_pair_relations(natal_gz.stem, liunian_gz.stem)
        branch_entries = branch_pair_relations(
            natal_gz.branch, liunian_gz.branch, settings.wu_wei_combination
        )

        has_stem_clash = False
        for stem_entry in stem_entries:
            if stem_entry.type is RelationType.STEM_CLASH:
                has_stem_clash = True
            ev_type = _PAIR_RELATION_TO_EVENT.get(stem_entry.type)
            if ev_type is None:
                continue
            events.append(
                ChartEvent(
                    type=ev_type,
                    members=(
                        Member(position=pos, kind="stem", value=natal_gz.stem),
                        Member(position=None, kind="stem", value=liunian_gz.stem),
                    ),
                    target=target,
                    upgrade_to=None,
                    rule_code=stem_entry.rule_code,
                )
            )

        pair_branches = frozenset((natal_gz.branch, liunian_gz.branch))
        suppressed = any(pair_branches <= ju_set for ju_set in completed_ju_sets)
        has_branch_clash = False
        for branch_entry in branch_entries:
            if branch_entry.type is RelationType.BRANCH_CLASH:
                has_branch_clash = True
            if suppressed and branch_entry.type in _SUPPRESSED_BY_COMPLETED_JU:
                continue
            ev_type = _PAIR_RELATION_TO_EVENT.get(branch_entry.type)
            if ev_type is None:
                continue
            events.append(
                ChartEvent(
                    type=ev_type,
                    members=(
                        Member(position=pos, kind="branch", value=natal_gz.branch),
                        Member(position=None, kind="branch", value=liunian_gz.branch),
                    ),
                    target=target,
                    upgrade_to=None,
                    rule_code=branch_entry.rule_code,
                )
            )

        whole_members = _whole_pillar_members(pos, natal_gz, liunian_gz)
        if natal_gz.stem == liunian_gz.stem and natal_gz.branch == liunian_gz.branch:
            events.append(
                ChartEvent(
                    type=EventType.XINGYUN_FUYIN,
                    members=whole_members,
                    target=target,
                    upgrade_to=None,
                    rule_code=EVENT_XINGYUN_FUYIN_RULE_CODE,
                )
            )

        if has_stem_clash and has_branch_clash:
            events.append(
                ChartEvent(
                    type=EventType.FANYIN,
                    members=whole_members,
                    target=target,
                    upgrade_to=None,
                    rule_code=EVENT_FANYIN_RULE_CODE,
                )
            )

        if pos is PillarPosition.DAY and has_branch_clash:
            liunian_el = liunian_gz.stem // 2
            day_el = natal_gz.stem // 2
            if (liunian_el + 2) % 5 == day_el:
                events.append(
                    ChartEvent(
                        type=EventType.SUI_KE_RI,
                        members=whole_members,
                        target=target,
                        upgrade_to=None,
                        rule_code=EVENT_SUI_KE_RI_RULE_CODE,
                    )
                )
            elif (day_el + 2) % 5 == liunian_el:
                events.append(
                    ChartEvent(
                        type=EventType.RI_KE_SUI,
                        members=whole_members,
                        target=target,
                        upgrade_to=None,
                        rule_code=EVENT_RI_KE_SUI_RULE_CODE,
                    )
                )

    events.sort(key=_event_sort_key)
    return tuple(events)


def detect_liunian_dayun_events(
    *,
    liunian_gz: GanZhi,
    dayun_step: int,
    dayun_gz: GanZhi,
    settings: BaziRuleSettings,
) -> tuple[ChartEvent, ...]:
    """Detect interaction events between a Liunian GanZhi and a Dayun step (FR-035).

    Scope follows FR-035 "對當步大運" literally: no half harmonies or self-punishment.
    """
    if not (1 <= dayun_step <= _DAYUN_STEP_COUNT):
        raise ValueError(f"dayun_step out of range 1..10: {dayun_step!r}")

    target = EventTarget(
        kind=EventTargetKind.DAYUN_STEP, position=None, step=dayun_step
    )
    events: list[ChartEvent] = []

    stem_entries = stem_pair_relations(dayun_gz.stem, liunian_gz.stem)
    branch_entries = branch_pair_relations(
        dayun_gz.branch, liunian_gz.branch, settings.wu_wei_combination
    )

    has_stem_clash = False
    for stem_entry in stem_entries:
        if stem_entry.type is RelationType.STEM_CLASH:
            has_stem_clash = True
        ev_type = _LIUNIAN_DAYUN_PAIR_RELATION_TO_EVENT.get(stem_entry.type)
        if ev_type is None:
            continue
        events.append(
            ChartEvent(
                type=ev_type,
                members=(
                    Member(position=None, kind="stem", value=dayun_gz.stem),
                    Member(position=None, kind="stem", value=liunian_gz.stem),
                ),
                target=target,
                upgrade_to=None,
                rule_code=stem_entry.rule_code,
            )
        )

    has_branch_clash = False
    for branch_entry in branch_entries:
        if branch_entry.type is RelationType.BRANCH_CLASH:
            has_branch_clash = True
        ev_type = _LIUNIAN_DAYUN_PAIR_RELATION_TO_EVENT.get(branch_entry.type)
        if ev_type is None:
            continue
        events.append(
            ChartEvent(
                type=ev_type,
                members=(
                    Member(position=None, kind="branch", value=dayun_gz.branch),
                    Member(position=None, kind="branch", value=liunian_gz.branch),
                ),
                target=target,
                upgrade_to=None,
                rule_code=branch_entry.rule_code,
            )
        )

    whole_members = _whole_pillar_members(None, dayun_gz, liunian_gz)
    if dayun_gz.stem == liunian_gz.stem and dayun_gz.branch == liunian_gz.branch:
        events.append(
            ChartEvent(
                type=EventType.SUIYUN_BINGLIN,
                members=whole_members,
                target=target,
                upgrade_to=None,
                rule_code=EVENT_SUIYUN_BINGLIN_RULE_CODE,
            )
        )

    if has_stem_clash and has_branch_clash:
        events.append(
            ChartEvent(
                type=EventType.FANYIN,
                members=whole_members,
                target=target,
                upgrade_to=None,
                rule_code=EVENT_FANYIN_RULE_CODE,
            )
        )

    events.sort(key=_event_sort_key)
    return tuple(events)


def _validate_local_range(rng: LocalDateTimeRange, label: str) -> None:
    if rng.earliest.tzinfo is not None or rng.latest.tzinfo is not None:
        raise ValueError(f"{label} must use naive LocalDateTime values")
    if rng.earliest > rng.latest:
        raise ValueError(f"{label} earliest ({rng.earliest}) > latest ({rng.latest})")
    if rng.is_unique != (rng.earliest == rng.latest):
        raise ValueError(f"{label} is_unique flag does not match earliest == latest")


def _validate_schedule(
    step_boundaries: Sequence[tuple[int, GanZhi, LocalDateTimeRange]],
    end_boundary: LocalDateTimeRange,
) -> None:
    if not (1 <= len(step_boundaries) <= _DAYUN_STEP_COUNT):
        raise ValueError(
            f"step_boundaries must have 1..{_DAYUN_STEP_COUNT} items, "
            f"got {len(step_boundaries)}"
        )
    _validate_local_range(end_boundary, "end_boundary")

    prev_latest: dt.datetime | None = None
    for expected_step, (step_num, _gz, rng) in enumerate(step_boundaries, start=1):
        if step_num != expected_step:
            raise ValueError(
                f"expected sequential step {expected_step}, got {step_num}"
            )
        _validate_local_range(rng, f"step {step_num} jiaoyun")
        if prev_latest is not None and prev_latest > rng.earliest:
            raise ValueError(
                f"overlapping step boundaries: step {step_num - 1} latest "
                f"{prev_latest} > step {step_num} earliest {rng.earliest}"
            )
        prev_latest = rng.latest

    if prev_latest is not None and prev_latest > end_boundary.earliest:
        raise ValueError(
            f"last step latest {prev_latest} > end_boundary earliest "
            f"{end_boundary.earliest}"
        )


def _build_global_slices(
    step_boundaries: Sequence[tuple[int, GanZhi, LocalDateTimeRange]],
    end_boundary: LocalDateTimeRange,
) -> tuple[_GlobalSlice, ...]:
    """Partition `(-inf, end_boundary.latest)` into determined & undetermined slices."""
    childhood_ref = _StepAttributionRef(
        attribution=Attribution(kind=AttributionKind.CHILDHOOD, step=None),
        dayun_gz=None,
    )
    out_of_range_ref = _StepAttributionRef(
        attribution=Attribution(kind=AttributionKind.OUT_OF_RANGE, step=None),
        dayun_gz=None,
    )

    slices: list[_GlobalSlice] = [
        _GlobalSlice(
            start=None,
            end=step_boundaries[0][2].earliest,
            status=SegmentStatus.DETERMINED,
            boundary=None,
            undetermined_reason=None,
            branches=((None, childhood_ref),),
        )
    ]

    prev_ref = childhood_ref
    last_idx = len(step_boundaries) - 1
    for idx, (step_num, gz, rng) in enumerate(step_boundaries):
        curr_ref = _StepAttributionRef(
            attribution=Attribution(kind=AttributionKind.DAYUN, step=step_num),
            dayun_gz=gz,
        )
        if rng.earliest < rng.latest:
            slices.append(
                _GlobalSlice(
                    start=rng.earliest,
                    end=rng.latest,
                    status=SegmentStatus.UNDETERMINED,
                    boundary=SegmentBoundary(kind=BoundaryKind.JIAOYUN, step=step_num),
                    undetermined_reason=UndeterminedReason.JIAOYUN_INSTANT_NOT_UNIQUE,
                    branches=(
                        (SegmentCondition.NOT_YET_CHANGED, prev_ref),
                        (SegmentCondition.ALREADY_CHANGED, curr_ref),
                    ),
                )
            )
        next_lower = (
            step_boundaries[idx + 1][2].earliest
            if idx < last_idx
            else end_boundary.earliest
        )
        if rng.latest < next_lower:
            slices.append(
                _GlobalSlice(
                    start=rng.latest,
                    end=next_lower,
                    status=SegmentStatus.DETERMINED,
                    boundary=None,
                    undetermined_reason=None,
                    branches=((None, curr_ref),),
                )
            )
        prev_ref = curr_ref

    if end_boundary.earliest < end_boundary.latest:
        slices.append(
            _GlobalSlice(
                start=end_boundary.earliest,
                end=end_boundary.latest,
                status=SegmentStatus.UNDETERMINED,
                boundary=SegmentBoundary(kind=BoundaryKind.DAYUN_END, step=None),
                undetermined_reason=UndeterminedReason.DAYUN_END_NOT_UNIQUE,
                branches=(
                    (SegmentCondition.NOT_YET_CHANGED, prev_ref),
                    (SegmentCondition.ALREADY_CHANGED, out_of_range_ref),
                ),
            )
        )

    return tuple(slices)


def _clip_year_segments(
    *,
    year: int,
    liunian_gz: GanZhi,
    global_slices: tuple[_GlobalSlice, ...],
    step_boundaries: Sequence[tuple[int, GanZhi, LocalDateTimeRange]],
    settings: BaziRuleSettings,
) -> tuple[bool, tuple[LiunianSegment, ...]]:
    year_start = dt.datetime.combine(dt.date(year, 1, 1), dt.time())
    year_end = dt.datetime.combine(dt.date(year + 1, 1, 1), dt.time())

    # FR-034: step 1..10 closed [L, U] intersecting [year_start, year_end) marks a
    # change year; step 10 end boundary never marks a change year.
    is_change_year = any(
        rng.earliest < year_end and rng.latest >= year_start
        for _, _, rng in step_boundaries
    )

    event_cache: dict[int, tuple[ChartEvent, ...]] = {}

    def events_for(ref: _StepAttributionRef) -> tuple[ChartEvent, ...]:
        step = ref.attribution.step
        if (
            ref.attribution.kind is not AttributionKind.DAYUN
            or ref.dayun_gz is None
            or step is None
        ):
            return ()
        cached = event_cache.get(step)
        if cached is None:
            cached = detect_liunian_dayun_events(
                liunian_gz=liunian_gz,
                dayun_step=step,
                dayun_gz=ref.dayun_gz,
                settings=settings,
            )
            event_cache[step] = cached
        return cached

    segments: list[LiunianSegment] = []
    for sl in global_slices:
        clip_start = year_start if sl.start is None else max(sl.start, year_start)
        clip_end = min(sl.end, year_end)
        if clip_start >= clip_end:
            continue
        segments.append(
            LiunianSegment(
                start=clip_start,
                end=clip_end,
                status=sl.status,
                boundary=sl.boundary,
                undetermined_reason=sl.undetermined_reason,
                attributions=tuple(
                    SegmentAttribution(
                        condition=cond,
                        attribution=ref.attribution,
                        dayun_events=events_for(ref),
                    )
                    for cond, ref in sl.branches
                ),
            )
        )

    return is_change_year, tuple(segments)


def build_year_segments(
    *,
    year: int,
    liunian_gz: GanZhi,
    step_boundaries: Sequence[tuple[int, GanZhi, LocalDateTimeRange]],
    end_boundary: LocalDateTimeRange,
    settings: BaziRuleSettings,
) -> tuple[bool, tuple[LiunianSegment, ...]]:
    """Clip Dayun transition & end boundaries to `[Y-01-01, Y+1-01-01)` (R-09).

    Returns `(is_change_year, segments)`.
    """
    _validate_schedule(step_boundaries, end_boundary)
    global_slices = _build_global_slices(step_boundaries, end_boundary)
    return _clip_year_segments(
        year=year,
        liunian_gz=liunian_gz,
        global_slices=global_slices,
        step_boundaries=step_boundaries,
        settings=settings,
    )


def lichun_start_year(
    lichun_year_pillar: GanZhi | None, clock_year: int
) -> int | UndeterminedReason:
    """Gregorian year of the 立春 year holding the birth (FR-034; R-09).

    `lichun_year_pillar` is 001's `year_pillar_by_boundary.lichun` (a candidate's
    own value for candidate charts); it lies within one year of the birth clock
    year, and the sexagenary label does not repeat within three years. When it is
    null the start year is undetermined (`LICHUN_YEAR_UNDETERMINED`).
    """
    if lichun_year_pillar is None:
        return UndeterminedReason.LICHUN_YEAR_UNDETERMINED
    for year in (clock_year - 1, clock_year, clock_year + 1):
        if year_ganzhi(year) == lichun_year_pillar:
            return year
    raise ValueError("立春-boundary year pillar is not within one year of the birth")


def liunian_undetermined_fields(
    entries: Sequence[LiunianEntry], *, upstream_code: LimitationCode | None
) -> tuple[UndeterminedField, ...]:
    """One entry per undetermined segment, in list order (FR-034; data-model §2.25).

    Pointer `/liunian/{i}/segments/{j}` with the segment's own reason
    (`JIAOYUN_INSTANT_NOT_UNIQUE` or `DAYUN_END_NOT_UNIQUE`); `upstream_code` is the
    001 limitation that made the window span several minutes.
    """
    return tuple(
        UndeterminedField(
            f"/liunian/{i}/segments/{j}", segment.undetermined_reason, upstream_code
        )
        for i, entry in enumerate(entries)
        for j, segment in enumerate(entry.segments)
        if segment.status is SegmentStatus.UNDETERMINED
        and segment.undetermined_reason is not None
    )


def build_liunian(
    *,
    start_year: int,
    birth_gregorian_year: int,
    year: GanZhi | None,
    month: GanZhi | None,
    day: GanZhi | None,
    hour: GanZhi | None,
    dayun: DayunTimeline,
    settings: BaziRuleSettings,
) -> tuple[LiunianEntry, ...]:
    """Build full Liunian entries from Lichun birth year to step 10 end (FR-034)."""
    if len(dayun.steps) != _DAYUN_STEP_COUNT:
        raise ValueError(
            f"DayunTimeline must have {_DAYUN_STEP_COUNT} steps, got {len(dayun.steps)}"
        )

    step_boundaries = tuple((s.step, s.ganzhi, s.jiaoyun) for s in dayun.steps)
    _validate_schedule(step_boundaries, dayun.end_boundary)

    end_year = dayun.end_boundary.latest.year
    if start_year > end_year:
        raise ValueError(f"start_year ({start_year}) > end_year ({end_year})")

    global_slices = _build_global_slices(step_boundaries, dayun.end_boundary)
    day_stem = None if day is None else day.stem

    entries: list[LiunianEntry] = []
    for y in range(start_year, end_year + 1):
        gz = year_ganzhi(y)
        is_change, segments = _clip_year_segments(
            year=y,
            liunian_gz=gz,
            global_slices=global_slices,
            step_boundaries=step_boundaries,
            settings=settings,
        )
        entries.append(
            LiunianEntry(
                year=y,
                ganzhi=gz,
                stem_ten_god=None if day_stem is None else ten_god(day_stem, gz.stem),
                hidden_stem_ten_gods=build_hidden_stems(
                    gz.branch, day_stem, settings=settings
                ),
                virtual_age=y - birth_gregorian_year + 1,
                is_change_year=is_change,
                segments=segments,
                natal_events=detect_liunian_natal_events(
                    liunian_gz=gz,
                    year=year,
                    month=month,
                    day=day,
                    hour=hour,
                    settings=settings,
                ),
            )
        )

    return tuple(entries)
