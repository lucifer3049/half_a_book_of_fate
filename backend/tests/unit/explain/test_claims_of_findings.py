"""What a finding is about when a text cites it (003 T059a; FR-003, SC-012; R-04).

The id of a finding seldom names a pillar: where it stands is told by its evidence.
"""

from __future__ import annotations

import datetime as dt
from collections.abc import Callable
from typing import Final

import pytest

from hbof.bazi import BaziService
from hbof.calendar import CalendarService
from hbof.explain.domain import checks
from hbof.explain.domain.facts import FactSheet, build_fact_sheet, lichun_of
from tests.unit.explain._charts import TAIPEI
from tests.unit.explain._reading_charts import result_of

NOW: Final = dt.datetime(2026, 12, 25, 4, tzinfo=dt.UTC)
#: 己 on 巳. 巳 combines with 申 of month and hour; 傷官 申 申 meets 正官 甲.
PILLARS: Final = "甲午 壬申 己巳 壬申"
#: 甲 on 寅, a yang stem and a yang branch.
YANG_DAY: Final = "壬子 癸卯 甲寅 甲子"

type Build = Callable[[str], FactSheet]


@pytest.fixture(scope="module")
def build(bazi_service: BaziService, calendar_service: CalendarService) -> Build:
    def _build(pillars: str) -> FactSheet:
        return build_fact_sheet(
            result_of(bazi_service, pillars),
            now=NOW,
            timezone=TAIPEI,
            lichun_at=lichun_of(calendar_service),
        )

    return _build


def _problems(text: str, sheet: FactSheet) -> frozenset[str]:
    return checks.find_unsupported_claims(
        text,
        kind="answer",
        facts=sheet.terms_by_fact(),
        pillars=checks.pillars_by_fact(sheet.facts),
    )


@pytest.mark.parametrize(
    "text",
    [
        "你的日支是{{fact:signal.love.partner_type}}，相處時可以多聽對方說。",
        "日支帶{{fact:signal.love.day_combine_mixed}}，相處時可以多聽對方說。",
        "年柱有{{fact:signal.work.hurting_officer}}，和主管談事情先寫下重點。",
        "時柱有{{fact:signal.work.hurting_officer}}，和主管談事情先寫下重點。",
    ],
)
def test_a_finding_stands_where_its_evidence_does(build: Build, text: str) -> None:
    assert "misplaced_fact" not in _problems(text, build(PILLARS))


@pytest.mark.parametrize(
    "text",
    [
        "你的年柱是{{fact:signal.love.partner_type}}，相處時可以多聽對方說。",
        "日柱有{{fact:signal.work.hurting_officer}}，和主管談事情先寫下重點。",
        "月柱有{{fact:pillar.day.stem}}，可以先從小事開始。",
    ],
)
def test_another_pillar_is_misplaced(build: Build, text: str) -> None:
    assert "misplaced_fact" in _problems(text, build(PILLARS))


def test_without_its_evidence_a_finding_is_not_said_to_be_misplaced(
    build: Build,
) -> None:
    sheet = build(PILLARS)
    text = "你的日支是{{fact:signal.love.partner_type}}，相處時可以多聽對方說。"
    found = checks.find_unsupported_claims(
        text, kind="answer", facts=sheet.terms_by_fact()
    )
    assert "misplaced_fact" not in found


@pytest.mark.parametrize("term", ["yang", "mu", "tai", "diwang"])
def test_a_yang_stem_does_not_name_a_growth_stage(build: Build, term: str) -> None:
    """The growth stage 養 and the polarity 陽 have the same code."""
    text = f"從{{{{fact:pillar.day.stem}}}}來看，{{{{term:{term}}}}}是傳統上的比喻。"
    assert "term_not_cited" in _problems(text, build(YANG_DAY))
