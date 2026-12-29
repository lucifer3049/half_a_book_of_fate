"""The fact sheet: the only chart content that leaves for the provider (003 T013).

FR-003, FR-008, FR-030; data-model §1.1 (what is sent), §1.2 (what "now" means) and
§1.3 (the readings, which `reading` works out).

Built field by field from the allow list; nothing is copied wholesale, so a field added
to 002 stays home until somebody adds it here (`test_facts_fields.py` insists on a
decision). `params` hold language-neutral codes; stems, branches and elements are the
numbers of 002. Dates, times, places, gender and ages never enter.

Fact ids are paths of lower-case words, for example `pillar.month.stem` or
`relation.year_month.branch_clash`; with two candidate charts every id starts with
`before.` or `after.`. The pillar names in an id are the pillars the fact is about, and
`checks` relies on that.
"""

from __future__ import annotations

import datetime as dt
import re
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from typing import Final, Literal, cast
from zoneinfo import ZoneInfo

from hbof.bazi import (
    BaziChart,
    BaziChartResult,
    CongLabel,
    DayunStep,
    DayunTimeline,
    HuaqiLabel,
    LiunianEntry,
    PillarDetail,
)
from hbof.calendar import CalendarService, SolarTermCode
from hbof.explain.domain.labels import TERMS
from hbof.explain.domain.reading import READING_VERSION, Signal, read_chart

type Param = str | int | bool | tuple[str, ...] | tuple[int, ...]
type Candidate = Literal["before", "after"] | None
type Now = Literal["current", "next"]

# The term each category of facts names besides its own codes.
_CATEGORY_TERM: Final[Mapping[str, str]] = {
    "hidden_stem": "hidden_stems",
    "growth_stage": "growth_stage",
    "nayin": "nayin",
    "root": "rooted",
    "void": "void",
    "shensha": "shensha",
    "geju": "geju",
    "dayun": "dayun",
    "liunian": "liunian",
    "liunian_relation": "liunian",
}
_SIGNAL_ID: Final = re.compile(r"(?:(?:before|after)\.)?signal\.(?:y\d{4}\.)?(.+)")
_FIRST_STEP: Final = 1
_LAST_STEP: Final = 10


@dataclass(frozen=True, slots=True)
class Fact:
    id: str
    category: str
    candidate: Candidate
    params: Mapping[str, Param]

    @property
    def terms(self) -> frozenset[str]:
        """The term codes this fact names (research R-04).

        A reading also grants those of its evidence and relief; see
        `FactSheet.terms_by_fact`.
        """
        named = {
            value
            for name, value in self.params.items()
            # `yang` there is no growth stage, though 養 has the same code.
            if isinstance(value, str) and name != "yin_yang"
        }
        if self.category in _CATEGORY_TERM:
            named.add(_CATEGORY_TERM[self.category])
        return frozenset(named & set(TERMS))


@dataclass(frozen=True, slots=True)
class Undetermined:
    """An item the chart cannot decide, and the reason code."""

    item: str
    reason: str
    candidate: Candidate


@dataclass(frozen=True, slots=True)
class FactSheet:
    facts: tuple[Fact, ...]
    undetermined: tuple[Undetermined, ...]
    #: The day "now" falls on in the time zone of the chart.
    reference_date: dt.date
    #: Between 1 January and 立春 「今年」 is still the previous year.
    is_before_lichun: bool
    #: The rules behind the facts of the category `signal`.
    reading_version: str

    @property
    def this_year(self) -> int:
        """The year 「今年」 stands for, from 立春 to 立春."""
        return self.reference_date.year - self.is_before_lichun

    def terms_by_fact(self) -> Mapping[str, frozenset[str]]:
        """What `checks.find_unsupported_claims` needs to know about the chart."""
        own = {fact.id: fact.terms for fact in self.facts}
        return {
            fact.id: own[fact.id].union(
                _codes(fact, "relief"), *(own[i] for i in _codes(fact, "evidence"))
            )
            for fact in self.facts
        }


def rule_of(signal_id: str) -> str:
    """`money.peer_rob` of `before.signal.y2029.money.peer_rob`; the topic is first."""
    match = _SIGNAL_ID.fullmatch(signal_id)
    if match is None:
        raise ValueError("not the id of a finding")
    return match[1]


def _codes(fact: Fact, param: Literal["evidence", "relief"]) -> tuple[str, ...]:
    """Only a reading has these params."""
    if fact.category != "signal":
        return ()
    return cast("tuple[str, ...]", fact.params.get(param, ()))


def lichun_of(calendar: CalendarService) -> Callable[[int], dt.datetime]:
    """The 立春 instant of a Gregorian year, from the shared calendar layer."""

    def instant(year: int) -> dt.datetime:
        return next(
            term.instant_utc
            for term in calendar.solar_terms(year)
            if term.code is SolarTermCode.LICHUN
        )

    return instant


def build_fact_sheet(
    result: BaziChartResult,
    *,
    now: dt.datetime,
    timezone: str,
    lichun_at: Callable[[int], dt.datetime],
) -> FactSheet:
    """`now` is an aware instant; `timezone` is the IANA zone of the chart."""
    local_now = now.astimezone(ZoneInfo(timezone)).replace(tzinfo=None)
    year = now.astimezone(dt.UTC).year
    if now < lichun_at(year):
        year -= 1

    charts: tuple[tuple[Candidate, BaziChart], ...]
    if result.candidates is not None:
        before, after = result.candidates
        charts = (("before", before.chart), ("after", after.chart))
    elif result.chart is not None:
        charts = ((None, result.chart),)
    else:
        raise ValueError("a result holds one chart or two candidates")

    facts: list[Fact] = []
    undetermined: list[Undetermined] = []
    for candidate, chart in charts:
        builder = _ChartFacts(candidate, chart)
        builder.add_natal()
        builder.add_dayun(local_now)
        builder.add_liunian(year)
        builder.add_reading(year)
        facts += builder.facts
        undetermined += dict.fromkeys(builder.undetermined)
    return FactSheet(
        facts=tuple(facts),
        undetermined=tuple(undetermined),
        reference_date=local_now.date(),
        is_before_lichun=local_now.year > year,
        reading_version=READING_VERSION,
    )


class _ChartFacts:
    """Collects the facts of one chart under one candidate prefix."""

    def __init__(self, candidate: Candidate, chart: BaziChart) -> None:
        self._candidate: Candidate = candidate
        self._prefix = "" if candidate is None else f"{candidate}."
        self._chart = chart
        self.facts: list[Fact] = []
        self.undetermined: list[Undetermined] = []

    def _add(self, fact_id: str, category: str, **params: Param) -> None:
        self.facts.append(
            Fact(self._prefix + fact_id, category, self._candidate, params)
        )

    def _add_undetermined(self, item: str, reason: str) -> None:
        self.undetermined.append(
            Undetermined(self._prefix + item, reason, self._candidate)
        )

    # --- natal chart -----------------------------------------------------------------

    def add_natal(self) -> None:
        chart = self._chart
        pillars = chart.pillars
        for pillar in (pillars.year, pillars.month, pillars.day, pillars.hour):
            if pillar is not None:
                self._add_pillar(pillar)
        if chart.day_master_roots is not None:
            for root in chart.day_master_roots.roots:
                self._add(
                    f"root.{root.position}",
                    "root",
                    pillar=root.position.value,
                    stem=root.stem,
                    qi_position=root.qi_position.value,
                )
        if chart.ten_god_counts is not None:
            for status in chart.ten_god_counts.items:
                self._add(
                    f"ten_gods.{status.ten_god}",
                    "ten_god_count",
                    ten_god=status.ten_god.value,
                    count=status.count,
                )
        self._add(
            "elements.distribution",
            "elements",
            elements=tuple(
                score.element for score in chart.five_element_distribution.elements
            ),
            percents=tuple(
                str(score.percent) for score in chart.five_element_distribution.elements
            ),
        )
        self._add_void()
        self._add_relations()
        for hit in chart.shensha.hits:
            self._add(
                f"shensha.{hit.code}.{hit.position}",
                "shensha",
                shensha=hit.code.value,
                pillar=hit.position.value,
            )
        self._add_geju()
        for field in chart.undetermined_fields:
            if item := _sent_item(field.path):
                self._add_undetermined(item, field.reason.value)

    def _add_pillar(self, pillar: PillarDetail) -> None:
        position = pillar.position.value
        name = f"pillar.{position}"
        ten_god = pillar.stem_ten_god
        self._add(
            f"{name}.stem",
            "stem",
            pillar=position,
            stem=pillar.ganzhi.stem,
            element=pillar.stem_element,
            yin_yang=pillar.stem_yin_yang.value,
            **({} if ten_god is None else {"ten_god": ten_god.value}),
        )
        self._add(
            f"{name}.branch",
            "branch",
            pillar=position,
            branch=pillar.ganzhi.branch,
            element=pillar.branch_element,
            yin_yang=pillar.branch_yin_yang.value,
        )
        for hidden in pillar.hidden_stems:
            self._add(
                f"{name}.hidden.{hidden.qi_position}",
                "hidden_stem",
                pillar=position,
                stem=hidden.stem,
                element=hidden.element,
                qi_position=hidden.qi_position.value,
                **({} if hidden.ten_god is None else {"ten_god": hidden.ten_god.value}),
            )
        if pillar.growth_stage is not None:
            self._add(
                f"{name}.growth_stage",
                "growth_stage",
                pillar=position,
                stage=pillar.growth_stage.value,
            )
        self._add(
            f"{name}.nayin", "nayin", pillar=position, nayin=pillar.nayin.code.value
        )

    def _add_void(self) -> None:
        void = self._chart.void
        if void is None:
            return
        for basis, xun in (("day_xun", void.day_xun), ("year_xun", void.year_xun)):
            if xun is not None:
                self._add(
                    f"void.{basis}",
                    "void",
                    basis=basis,
                    branches=xun.void_branches,
                    hit_pillars=_values(xun.hit_positions),
                )

    def _add_relations(self) -> None:
        for relation in self._chart.relations.items:
            positions = _values(
                member.position
                for member in relation.members
                if member.position is not None
            )
            self._add(
                f"relation.{'_'.join(positions)}.{relation.type.lower()}",
                "relation",
                relation=relation.type.value,
                pillars=positions,
            )
        for mark in self._chart.fuyin_marks:
            positions = _values(mark.positions)
            self._add(
                f"relation.{'_'.join(positions)}.{mark.type.lower()}",
                "relation",
                relation=mark.type.value,
                pillars=positions,
            )

    def _add_geju(self) -> None:
        geju = self._chart.geju
        if geju is None:
            return
        for name in geju.month_order.names:
            self._add(
                f"geju.month_order.{name}", "geju", geju=name.value, is_candidate=False
            )
        for zaqi in geju.zaqi_candidates:
            if zaqi.geju_name is not None:
                self._add_geju_candidate(zaqi.geju_name.value)
        for cong in geju.cong_evaluations:
            if cong.label is not CongLabel.NOT_CONG:
                self._add_geju_candidate(cong.cong_type.value, cong.label.value)
        for huaqi in geju.huaqi_evaluations:
            if huaqi.label is HuaqiLabel.TRUE_HUA_CANDIDATE:
                self._add_geju_candidate(huaqi.label.value)

    def _add_geju_candidate(self, name: str, label: str | None = None) -> None:
        fact_id = f"geju.candidate.{name}"
        if any(fact.id == self._prefix + fact_id for fact in self.facts):
            return
        params: dict[str, Param] = {"geju": name, "is_candidate": True}
        if label is not None:
            params["label"] = label
        self._add(fact_id, "geju", **params)

    # --- now -------------------------------------------------------------------------

    def _reason_for(self, field: str) -> str | None:
        """The reason 002 gives when a whole timeline is missing."""
        return next(
            (
                entry.reason.value
                for entry in self._chart.undetermined_fields
                if entry.path == f"/{field}"
            ),
            None,
        )

    def add_dayun(self, local_now: dt.datetime) -> None:
        dayun = self._chart.dayun
        if dayun is None:
            self._add_missing_timeline("dayun")
            return
        earliest, latest = _step_at(dayun, local_now)
        if earliest == latest:
            self._add_step(dayun, earliest, "current", "")
            self._add_step(dayun, earliest + 1, "next", "")
            return
        reason = (
            "DAYUN_END_NOT_UNIQUE"
            if latest > _LAST_STEP
            else "JIAOYUN_INSTANT_NOT_UNIQUE"
        )
        for when in ("current", "next"):
            self._add_undetermined(f"dayun.{when}", reason)
        for number, condition in (
            (earliest, "not_yet_changed"),
            (latest, "already_changed"),
        ):
            self._add_step(dayun, number, "current", condition)
            self._add_step(dayun, number + 1, "next", condition)

    def _add_step(
        self, dayun: DayunTimeline, number: int, when: Now, condition: str
    ) -> None:
        item = f"dayun.{when}" + (f".{condition}" if condition else "")
        if number < _FIRST_STEP:
            self._add_undetermined(item, "DAYUN_NOT_STARTED")
        elif number > _LAST_STEP:
            self._add_undetermined(item, "DAYUN_OUT_OF_RANGE")
        else:
            params = _luck_params(dayun.steps[number - 1])
            if condition:
                params["condition"] = condition
            self._add(item, "dayun", when=when, **params)

    def add_liunian(self, year: int) -> None:
        if self._chart.liunian is None:
            self._add_missing_timeline("liunian")
            return
        entries = {entry.year: entry for entry in self._chart.liunian}
        years: tuple[tuple[Now, int], ...] = (("current", year), ("next", year + 1))
        for when, wanted in years:
            entry = entries.get(wanted)
            if entry is None:
                self._add_undetermined(f"liunian.{when}", "LIUNIAN_OUT_OF_RANGE")
            else:
                self._add_year(entry, when)

    def _add_year(self, entry: LiunianEntry, when: Now) -> None:
        self._add(
            f"liunian.{when}",
            "liunian",
            when=when,
            year=entry.year,
            **_luck_params(entry),
        )
        for event in entry.natal_events:
            positions = _values(
                member.position
                for member in event.members
                if member.position is not None
            )
            pillars = tuple(dict.fromkeys(positions))
            self._add(
                f"liunian.{when}.relation.{'_'.join(pillars)}.{event.type.lower()}",
                "liunian_relation",
                when=when,
                year=entry.year,
                relation=event.type.value,
                pillars=pillars,
            )

    # --- readings --------------------------------------------------------------------

    def add_reading(self, year: int) -> None:
        reading = read_chart(self._chart, first_year=year)
        for signal in reading.signals:
            self._add(signal.id, "signal", **self._signal_params(signal))
        for missing in reading.undetermined:
            self._add_undetermined(missing.item, missing.reason)

    def _signal_params(self, signal: Signal) -> dict[str, Param]:
        """Only what has a value; the topic is part of the id (data-model §1.3)."""
        params: dict[str, Param | None] = {
            "direction": signal.direction,
            "origin": signal.origin,
            "level": signal.level,
            "value": signal.value,
            "relief": signal.relief or None,
            "year": signal.year,
            "evidence": tuple(self._prefix + i for i in signal.evidence) or None,
            "partial": signal.partial or None,
        }
        return {name: value for name, value in params.items() if value is not None}

    def _add_missing_timeline(self, field: str) -> None:
        reason = self._reason_for(field) or self._reason_for("dayun")
        if reason is None:
            raise ValueError(f"002 gave no reason for a missing {field}")
        for when in ("current", "next"):
            self._add_undetermined(f"{field}.{when}", reason)


def _values(codes: Iterable[str]) -> tuple[str, ...]:
    return tuple(str(code) for code in codes)


def _luck_params(luck: DayunStep | LiunianEntry) -> dict[str, Param]:
    params: dict[str, Param] = {
        "stem": luck.ganzhi.stem,
        "branch": luck.ganzhi.branch,
    }
    if luck.stem_ten_god is not None:
        params["ten_god"] = luck.stem_ten_god.value
    return params


def _step_at(dayun: DayunTimeline, local_now: dt.datetime) -> tuple[int, int]:
    """The earliest and latest step `local_now` may fall in.

    0 is before the first step and 11 after the tenth. The two differ inside the
    `[earliest, latest)` range of a change whose instant is not unique, exactly the
    undetermined segments of 002.
    """
    changes = [*(step.jiaoyun for step in dayun.steps), dayun.end_boundary]
    return (
        sum(change.latest <= local_now for change in changes),
        sum(change.earliest <= local_now for change in changes),
    )


_SENT_FIELDS: Final[Mapping[str, str]] = {
    "day_master": "pillar.day.stem",
    "day_master_roots": "root",
    "ten_god_counts": "ten_gods",
    "five_element_distribution": "elements.distribution",
    "relations": "relation",
    "fuyin_marks": "relation",
    "shensha": "shensha",
}


def _sent_item(path: str) -> str | None:
    """The item of a 002 JSON Pointer, or None when that field is not sent.

    Dayun and liunian are left out: what matters is whether *now* can be decided. The
    values inside a known pillar follow from the undetermined day master.
    """
    match path.removeprefix("/").split("/"):
        case ["pillars", position]:
            return f"pillar.{position}"
        case ["void", basis, *_]:
            return f"void.{basis}"
        case ["geju"]:
            return "geju"
        case ["geju", *_]:
            return "geju.candidate"
        case [field, *_]:
            return _SENT_FIELDS.get(field)
        case _:
            return None
