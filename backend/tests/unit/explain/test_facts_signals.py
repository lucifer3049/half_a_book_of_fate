"""T059: the readings on the fact sheet (FR-034, FR-035; data-model §1.3).

`test_reading.py` covers the rules. Here: which params leave, the prefix of a candidate
chart, the undetermined items and the terms a signal takes over from its evidence. The
expected values follow from the ten gods in the comments, derived by hand as there.
"""

from __future__ import annotations

import datetime as dt
from collections.abc import Callable
from typing import Final

import pytest

from hbof.bazi import BaziChartResult, BaziService
from hbof.calendar import CalendarService
from hbof.explain.domain.facts import Fact, FactSheet, build_fact_sheet, lichun_of
from hbof.explain.domain.reading import READING_VERSION
from tests.unit.explain._charts import TAIPEI, cast
from tests.unit.explain._reading_charts import BIRTHS, result_of

WINTER: Final = dt.datetime(2026, 12, 25, 4, tzinfo=dt.UTC)
HOUR: Final = "HOUR_PILLAR_UNDETERMINED"

type Build = Callable[..., FactSheet]


@pytest.fixture(scope="module")
def build(bazi_service: BaziService, calendar_service: CalendarService) -> Build:
    def _build(birth: str | BaziChartResult, now: dt.datetime = WINTER) -> FactSheet:
        result = result_of(bazi_service, birth) if isinstance(birth, str) else birth
        return build_fact_sheet(
            result, now=now, timezone=TAIPEI, lichun_at=lichun_of(calendar_service)
        )

    return _build


@pytest.fixture(scope="module")
def candidates(bazi_service: BaziService) -> BaziChartResult:
    """癸卯 乙丑 戊戌 before 立春 2024 and 甲辰 丙寅 戊戌 after, without an hour."""
    return cast(bazi_service, (2024, 2, 4), None)


def _signals(sheet: FactSheet) -> dict[str, Fact]:
    return {fact.id: fact for fact in sheet.facts if fact.category == "signal"}


# 己: 正官 正財 正財; 偏印 傷官 正印 傷官. 申 of month and hour is the 驛馬 of 午.
FULL: Final = "甲午 壬申 己巳 壬申"


@pytest.mark.parametrize(
    ("pillars", "fact_id", "params"),
    [
        (
            FULL,
            "signal.work.hurting_officer",
            {
                "direction": "unfavorable",
                "origin": "traditional",
                "relief": ("zhengcai",),
                "evidence": (
                    "pillar.year.stem",
                    "pillar.month.hidden.benqi",
                    "pillar.hour.hidden.benqi",
                ),
            },
        ),
        (
            FULL,
            "signal.y2026.work.officer_seal",
            {
                "direction": "favorable",
                "origin": "traditional",
                "value": "officer",
                "year": 2026,
                "evidence": ("pillar.year.stem",),
            },
        ),
        # 甲: 正官 傷官 劫財; metal in 辛 and 酉.
        (
            "辛亥 丁酉 甲辰 乙亥",
            "signal.health.controlled",
            {
                "direction": "unfavorable",
                "origin": "traditional",
                "level": "slight",
                "value": "wood",
                "evidence": ("pillar.year.stem", "pillar.month.hidden.zhuanqi"),
            },
        ),
        # The same chart without the hour.
        (
            "辛亥 丁酉 甲辰 ?",
            "signal.health.controlled",
            {
                "direction": "unfavorable",
                "origin": "traditional",
                "level": "slight",
                "value": "wood",
                "evidence": ("pillar.year.stem", "pillar.month.hidden.zhuanqi"),
                "partial": True,
            },
        ),
        # No source: nobody says anything here.
        ("壬子 癸卯 甲寅 甲子", "signal.work.natal.none", {"direction": "neutral"}),
        (
            "丁卯 壬子 己酉 ?",
            "signal.health.natal.none",
            {"direction": "neutral", "partial": True},
        ),
    ],
)
def test_only_what_has_a_value_is_sent(
    build: Build, pillars: str, fact_id: str, params: dict[str, object]
) -> None:
    fact = _signals(build(pillars))[fact_id]
    assert dict(fact.params) == params
    assert fact.candidate is None


@pytest.mark.parametrize("birth", BIRTHS)
def test_no_signal_carries_an_empty_param(build: Build, birth: str) -> None:
    for pillars in (birth, birth.rsplit(" ", 1)[0] + " ?"):
        signals = _signals(build(pillars))
        assert signals
        for fact in signals.values():
            assert "direction" in fact.params, fact.id
            empty = [n for n, v in fact.params.items() if v in (None, (), False)]
            assert empty == [], fact.id


def test_the_sheet_names_the_version_of_the_rules(build: Build) -> None:
    assert build(FULL).reading_version == READING_VERSION


def test_what_the_hour_leaves_open_is_undetermined(build: Build) -> None:
    # 甲: 偏印 正印; 正印 劫財 比肩. Nothing matches so far.
    sheet = build("壬子 癸卯 甲寅 ?")
    reasons = {entry.item: entry.reason for entry in sheet.undetermined}
    assert reasons["pillar.hour"] == HOUR
    assert reasons["signal.work.officer_seal"] == HOUR
    assert reasons["signal.money.years"] == HOUR
    assert all(
        entry.candidate is None
        for entry in sheet.undetermined
        if entry.item.startswith("signal.")
    )
    assert not set(_signals(sheet)) & set(reasons)


def test_a_candidate_prefixes_its_ids_and_its_evidence(
    build: Build, candidates: BaziChartResult
) -> None:
    sheet = build(candidates)
    # 戊: 戌 of the day combines with 卯 before; 甲 七殺 meets 丙 偏印 after.
    signals = _signals(sheet)
    combine = signals["before.signal.love.day_combine"]
    assert combine.candidate == "before"
    assert combine.params["evidence"] == (
        "before.relation.year_day.branch_six_combination",
    )
    seal = signals["after.signal.work.officer_seal"]
    assert seal.candidate == "after"
    evidence = seal.params["evidence"]
    assert isinstance(evidence, tuple)
    assert {"after.pillar.year.stem", "after.pillar.month.stem"} <= set(evidence)
    entries = {
        entry.item: entry.candidate
        for entry in sheet.undetermined
        if ".signal." in entry.item
    }
    assert entries["after.signal.love.day_combine"] == "after"
    assert entries["before.signal.love.day_clash"] == "before"
    assert all(item.startswith(f"{entries[item]}.") for item in entries)


# --- the terms a signal lets the text explain (data-model §1.3 `evidence`)


@pytest.mark.parametrize(
    ("pillars", "fact_id", "terms"),
    [
        # 傷官 申 申 meets 正官 甲. 正財 is no evidence, but named as the relief.
        (
            FULL,
            "signal.work.hurting_officer",
            {"zhengguan", "shangguan", "hidden_stems", "zhengcai"},
        ),
        # 巳申 combine, punish and break each other.
        (
            FULL,
            "signal.love.day_combine_mixed",
            {"BRANCH_SIX_COMBINATION", "BRANCH_PUNISHMENT_PAIR", "BRANCH_DESTRUCTION"},
        ),
        # 寅 of the year clashes with 申 of month and hour, both 驛馬.
        (FULL, "signal.y2034.work.clash_month", {"yima", "shensha"}),
        # The half in the chart, 甲; the 正印 that the year brings is not in it.
        (FULL, "signal.y2026.work.officer_seal", {"zhengguan"}),
        # 正印 in 巳, which is also the value of the signal.
        (FULL, "signal.love.partner_type", {"zhengyin", "hidden_stems"}),
        ("壬子 癸卯 甲寅 甲子", "signal.work.natal.none", set[str]()),
    ],
)
def test_a_signal_grants_the_terms_of_its_evidence_and_relief(
    build: Build, pillars: str, fact_id: str, terms: set[str]
) -> None:
    found = build(pillars).terms_by_fact()[fact_id]
    # A yang stem or branch also grants `yang`, the growth stage 養: the two codes are
    # spelled alike. Not a matter of the signals.
    assert found - {"yang"} == terms


def test_a_candidate_takes_over_the_terms_of_its_own_chart(
    build: Build, candidates: BaziChartResult
) -> None:
    terms = build(candidates).terms_by_fact()
    assert terms["before.signal.love.day_combine"] == {"BRANCH_SIX_COMBINATION"}
    # 戌 is punished by 丑 before and clashes with 辰 after.
    assert terms["before.signal.love.day_friction"] == {"BRANCH_PUNISHMENT_PAIR"}
    assert terms["after.signal.love.day_clash"] == {"BRANCH_CLASH"}


def test_the_other_facts_keep_their_terms(build: Build) -> None:
    sheet = build(FULL)
    by_fact = sheet.terms_by_fact()
    for fact in sheet.facts:
        if fact.category != "signal":
            assert by_fact[fact.id] == fact.terms
