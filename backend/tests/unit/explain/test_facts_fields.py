"""T011: every field of the 002 result is on purpose either sent or not sent.

FR-008; SC-005; data-model §1.1. A new field in 002 fails `test_every_field_is_decided`
until somebody lists it here. `Watched` records what the builder really reads, so the
SENT list cannot drift from the code.
"""

from __future__ import annotations

import dataclasses
import datetime as dt
import typing
from collections.abc import Iterator
from typing import Any, Final

import pytest

from hbof.bazi import BaziChart, BaziChartResult, BaziService
from hbof.calendar import CalendarService
from hbof.explain.domain.facts import build_fact_sheet, lichun_of
from tests.unit.explain._charts import TAIPEI, cast

NOW: Final = dt.datetime(2026, 12, 25, 4, tzinfo=dt.UTC)

# Fields the builder reads. Some only steer it and are not copied: `path`, the label of
# an evaluation, and the change times, which decide what "now" is (data-model §1.2).
SENT: Final[dict[str, set[str]]] = {
    "BaziChartResult": {"chart", "candidates"},
    "ChartCandidate": {"chart"},
    "BaziChart": {
        "pillars",
        "day_master_roots",
        "ten_god_counts",
        "five_element_distribution",
        "void",
        "relations",
        "fuyin_marks",
        "shensha",
        "geju",
        "dayun",
        "liunian",
        "undetermined_fields",
    },
    "Pillars": {"year", "month", "day", "hour"},
    "PillarDetail": {
        "position",
        "ganzhi",
        "stem_element",
        "branch_element",
        "stem_yin_yang",
        "branch_yin_yang",
        "stem_ten_god",
        "hidden_stems",
        "growth_stage",
        "nayin",
    },
    "GanZhi": {"stem", "branch"},
    "HiddenStem": {"stem", "element", "qi_position", "ten_god"},
    "Nayin": {"code"},
    "DayMasterRoots": {"roots"},
    "RootItem": {"position", "stem", "qi_position"},
    "TenGodCounts": {"items"},
    "TenGodStatus": {"ten_god", "count"},
    "FiveElementDistribution": {"elements"},
    "ElementScore": {"element", "percent"},
    "VoidResult": {"day_xun", "year_xun"},
    "XunVoid": {"void_branches", "hit_positions"},
    "RelationsResult": {"items"},
    "Relation": {"type", "members"},
    "Member": {"position"},
    "FuyinMark": {"type", "positions"},
    "ShenshaResult": {"hits"},
    "ShenshaHit": {"code", "position"},
    "GejuResult": {
        "month_order",
        "zaqi_candidates",
        "cong_evaluations",
        "huaqi_evaluations",
    },
    "MonthOrderGeju": {"names"},
    "ZaqiCandidate": {"geju_name"},
    "CongEvaluation": {"cong_type", "label"},
    "HuaqiEvaluation": {"label"},
    "DayunTimeline": {"steps", "end_boundary"},
    "DayunStep": {"ganzhi", "stem_ten_god", "jiaoyun"},
    "LocalDateTimeRange": {"earliest", "latest"},
    "LiunianEntry": {"year", "ganzhi", "stem_ten_god", "natal_events"},
    "ChartEvent": {"type", "members"},
    "UndeterminedField": {"path", "reason"},
}

NOT_SENT: Final[dict[str, set[str]]] = {
    # Dates, times, places, settings, gender.
    "BaziChartResult": {
        "result_kind",
        "calendar",
        "meta",
        "window_end_utc_offset",
        "true_solar_time_comparison",
    },
    "ChartCandidate": {"condition", "transition"},
    "BaziChart": {
        "data_quality_grade",
        "is_partial",
        "partial_basis",
        "day_master",  # the same stem as `pillars.day`
        "auxiliary_pillars",  # narrows the birthday down
        "zodiac_branch",
        "sun_signs",
        "seasonal_states",  # easily read as strength
        "month_commander",
        "xiaoyun",
        "boundary_flag_extensions",
    },
    "PillarDetail": {
        "growth_stage_evidence",
        "own_growth_stage",
        "in_void",
        "pillar_void",  # void by its own xun; only the day and year xun are facts
    },
    "GanZhi": {"index"},
    "HiddenStem": {"weight", "rule_code"},
    "Nayin": {"element"},
    "DayMasterRoots": {"basis_positions", "evidence"},
    "RootItem": {"weight", "strength"},
    "TenGodCounts": {"basis_positions", "evidence"},
    "TenGodStatus": {
        "weighted",
        "is_transparent",
        "transparent_positions",
        "roots",
        "is_floating",
        "is_hidden_only",
    },
    "FiveElementDistribution": {
        "label_code",
        "basis_positions",
        "total",
        "month_multiplier",
        "evidence",
    },
    "ElementScore": {"score", "numerator", "denominator"},
    "XunVoid": {"xun_head_index"},
    "RelationsResult": {"basis_positions"},
    "Relation": {
        "is_adjacent",
        "adjacency_pairs",
        "transform_element_candidate",  # 002 does not decide transformations
        "transformation_status",
        "virtual_branch",
        "rule_code",
    },
    "Member": {"kind", "value"},
    "FuyinMark": {"rule_code"},
    "ShenshaResult": {
        "set",
        "basis_positions",
        "undetermined_positions",
        "self_seat_flags",  # excluded from the hits on purpose
        "label_code",
    },
    "ShenshaHit": {
        "set",
        "basis",
        "basis_position",
        "source_groups",
        "year_day_both",
        "method_version",
        "target",
        "grounds",
        "is_self_seat",
        "is_day_stem_hit",
        "note_codes",
        "rule_code",
    },
    "GejuResult": {"label_codes"},
    "MonthOrderGeju": {"kind", "category", "basis", "exception_codes", "rule_code"},
    "ZaqiCandidate": {
        "hidden_stem",
        "qi_position",
        "ten_god",
        "material_undefined_name",
        "grounds",
        "is_provisional",
        "confidence",
    },
    "CongEvaluation": {
        "followed_element",
        "main_status",
        "rank",
        "parallel_followers",
        "evidence_values",
        "gates",
        "is_yin_stem_following_trend",
        "regular_alternative",
        "is_partial",
        "label_ceiling_applied",
        "label_codes",
    },
    "HuaqiEvaluation": {
        "day_stem",
        "partner",
        "hua_element",
        "gates",
        "values",
        "regular_alternative",
        "is_partial",
        "label_ceiling_applied",
        "label_codes",
    },
    "DayunTimeline": {"direction", "direction_basis", "qiyun", "childhood"},
    "DayunStep": {
        "step",
        "hidden_stems",
        "real_age",
        "virtual_age_range",
        "year_range",
        "events",
    },
    "LocalDateTimeRange": {"is_unique"},
    "LiunianEntry": {
        "hidden_stem_ten_gods",
        "virtual_age",
        "is_change_year",
        "segments",
    },
    "ChartEvent": {"target", "upgrade_to", "rule_code"},
    "UndeterminedField": {"upstream_code"},
}


def _dataclasses_in(annotation: Any) -> Iterator[type]:
    if isinstance(annotation, type) and dataclasses.is_dataclass(annotation):
        yield annotation
    for argument in typing.get_args(annotation):
        yield from _dataclasses_in(argument)


def test_every_field_is_decided() -> None:
    undecided: dict[str, set[str]] = {}
    seen: set[type] = set()
    waiting: list[type] = [BaziChartResult]
    while waiting:
        cls = waiting.pop()
        if cls in seen:
            continue
        seen.add(cls)
        sent = SENT.get(cls.__name__, set())
        decided = sent | NOT_SENT.get(cls.__name__, set())
        fields = {field.name for field in dataclasses.fields(cls)}
        if fields != decided:
            undecided[cls.__name__] = fields ^ decided
        hints = typing.get_type_hints(cls)
        for name in sent & fields:
            waiting.extend(_dataclasses_in(hints[name]))
    assert undecided == {}
    assert {cls.__name__ for cls in seen} == set(SENT)


def test_no_field_is_both_sent_and_not_sent() -> None:
    for name, fields in NOT_SENT.items():
        assert not fields & SENT[name], name


class Watched:
    """A stand-in for a 002 object that records every field read from it."""

    def __init__(self, target: Any, read: set[tuple[str, str]]) -> None:
        self._target, self._read = target, read

    def __getattr__(self, name: str) -> Any:
        self._read.add((type(self._target).__name__, name))
        return _watch(getattr(self._target, name), self._read)


def _watch(value: Any, read: set[tuple[str, str]]) -> Any:
    if isinstance(value, tuple):
        return tuple(_watch(item, read) for item in value)
    return Watched(value, read) if dataclasses.is_dataclass(value) else value


@pytest.fixture(scope="module")
def results(bazi_service: BaziService) -> list[BaziChartResult]:
    """Full, partial and candidate charts, and enough births to meet every list."""
    births = [((1960 + 3 * i, 1 + i % 12, 1 + i), (2 * i % 24, 30)) for i in range(25)]
    return [
        cast(bazi_service),
        cast(bazi_service, time=None),
        cast(bazi_service, (2024, 2, 4), None),
        *(cast(bazi_service, date, time) for date, time in births),
    ]


def test_the_builder_reads_exactly_the_sent_fields(
    results: list[BaziChartResult], calendar_service: CalendarService
) -> None:
    read: set[tuple[str, str]] = set()
    lichun_at = lichun_of(calendar_service)
    for result in results:
        plain = build_fact_sheet(result, now=NOW, timezone=TAIPEI, lichun_at=lichun_at)
        watched: Any = Watched(result, read)
        assert plain == build_fact_sheet(
            watched, now=NOW, timezone=TAIPEI, lichun_at=lichun_at
        )
    assert read == {(name, field) for name, fields in SENT.items() for field in fields}


def test_the_round_18_fields_exist_and_stay_home() -> None:
    fields = {field.name for field in dataclasses.fields(BaziChart)}
    kept = {"zodiac_branch", "sun_signs", "seasonal_states", "month_commander"}
    assert kept | {"xiaoyun"} <= fields & NOT_SENT["BaziChart"]
