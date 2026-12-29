"""The nine sections of a report and the two calls that write them (003 T056a).

US4, FR-023, FR-034; contracts/explain-api.md; data-model §1.3; research R-16.
"""

from __future__ import annotations

import datetime as dt
import json
from typing import Final

import pytest

from hbof.bazi import BaziService
from hbof.calendar import CalendarService, GanZhi
from hbof.explain.application import report
from hbof.explain.application.models import Limits, ReportKey, YearNote
from hbof.explain.domain.facts import Fact, FactSheet, build_fact_sheet, lichun_of
from hbof.shared.llm.provider import FinishReason, ProviderResult, TokenUsage
from tests.unit.explain._charts import TAIPEI
from tests.unit.explain._reading_charts import result_of
from tests.unit.explain._signals import cite, signal, signals

SECTIONS: Final = (
    *("summary", "personality", "work", "money"),
    *("relationships", "love", "family", "wellbeing", "current_luck"),
)
FIRST_CALL: Final = ("summary", "personality", "work", "money", "current_luck")
SECOND_CALL: Final = ("relationships", "love", "family", "wellbeing")

ADVICE: Final = "，可以先把想做的事寫下來。"


def sheet_of(*facts: Fact, day: dt.date = dt.date(2026, 7, 1)) -> FactSheet:
    return FactSheet(
        facts=facts,
        undetermined=(),
        reference_date=day,
        is_before_lichun=day.month == 1,
        reading_version="v1",
    )


def pillars(*names: str) -> tuple[Fact, ...]:
    return tuple(
        Fact(f"pillar.{name}.{part}", part, None, {"pillar": name, part: 0})
        for name in names
        for part in ("stem", "branch")
    )


def checked(texts: dict[str, str], sheet: FactSheet) -> report.CheckedReport:
    """The draft of one call for exactly these sections, after the program checks."""
    drafts = [{"text": text, "key": key} for key, text in texts.items()]
    result = ProviderResult(
        json.dumps({"sections": drafts}, ensure_ascii=False),
        FinishReason.COMPLETED,
        TokenUsage(1, 1),
        "scripted-1",
    )
    found = report.check_report(result, [ReportKey(key) for key in texts], sheet)
    assert found is not None
    return found


# --- the sections and the calls -------------------------------------------------------


def test_the_nine_sections_in_their_order() -> None:
    assert tuple(ReportKey) == SECTIONS


def test_two_calls_write_the_report() -> None:
    assert report.REPORT_HALVES == (FIRST_CALL, SECOND_CALL)
    assert sorted(FIRST_CALL + SECOND_CALL) == sorted(ReportKey)


def test_each_call_may_write_7000_tokens() -> None:
    assert Limits().max_report_tokens == 7_000


def test_the_second_call_may_write_about_the_family() -> None:
    sheet = sheet_of(*pillars("month", "day"), signal("family.early_combine"))
    texts = {key: f"{{{{fact:pillar.day.stem}}}}{ADVICE}" for key in SECOND_CALL}
    texts["family"] = cite("family.early_combine") + ADVICE
    found = checked(texts, sheet)
    assert found.problems == {}
    assert tuple(found.sections) == SECOND_CALL


# --- the length of a section ----------------------------------------------------------


def text_of(length: int) -> str:
    """This many characters besides the code, which a reader sees as a name."""
    filler = "，可以先把想做的事一件一件寫下來"
    body = (filler * (length // len(filler) + 1))[: length - 1]
    return f"{{{{fact:pillar.day.stem}}}}{body}。"


@pytest.mark.parametrize(
    ("length", "problems"), [(400, {}), (401, {"work": {"too_long"}})]
)
def test_a_section_has_at_most_400_characters(
    length: int, problems: dict[str, set[str]]
) -> None:
    found = checked({"work": text_of(length)}, sheet_of(*pillars("day")))
    assert found.problems == problems


# --- what a chart has data for (data-model §1.3) --------------------------------------

LIUNIAN: Final = Fact("liunian.current", "liunian", None, {"when": "current"})


@pytest.mark.parametrize(
    ("known", "expected"),
    [
        (("year", "month", "day", "hour"), SECTIONS),
        (("year", "month", "day"), SECTIONS),
        # 早年的家庭 rests on the pillars of the year and the month alone.
        (("year", "month"), ("family", "current_luck")),
        (("year",), ("current_luck",)),
        (("month",), ("current_luck",)),
    ],
    ids=["full", "no-hour", "no-day", "only-year", "only-month"],
)
def test_the_family_needs_the_year_and_the_month(
    known: tuple[str, ...], expected: tuple[str, ...]
) -> None:
    assert report.writable_keys(sheet_of(*pillars(*known), LIUNIAN)) == expected


def test_a_real_chart_without_an_hour_has_all_nine(
    bazi_service: BaziService, calendar_service: CalendarService
) -> None:
    sheet = build_fact_sheet(
        result_of(bazi_service, "甲午 壬申 己巳 ?"),
        now=dt.datetime(2026, 12, 25, 4, tzinfo=dt.UTC),
        timezone=TAIPEI,
        lichun_at=lichun_of(calendar_service),
    )
    assert report.writable_keys(sheet) == SECTIONS


# --- the day and the year of a finding (FR-034; contract `reference_date`) ------------


@pytest.mark.parametrize(
    ("code", "reference_date", "year_note"),
    [
        (
            "y2028.money.peer_rob",
            dt.date(2027, 1, 20),
            # 立春 of 2027 is on 4 February: until then it is still 2026 丙午.
            YearNote(2026, GanZhi(2, 6, 42), 2027, GanZhi(3, 7, 43)),
        ),
        ("money.peer_rob", None, None),
    ],
    ids=["dated", "chart"],
)
def test_a_report_that_only_cites_a_dated_finding_names_its_day(
    code: str, reference_date: dt.date | None, year_note: YearNote | None
) -> None:
    findings = signals("money.peer_rob", "y2028.money.peer_rob")
    sheet = sheet_of(*pillars("month"), *findings, day=dt.date(2027, 1, 20))
    passed = checked({"current_luck": cite(code) + ADVICE}, sheet).sections
    result = report.assemble(list(passed), passed, sheet)
    assert (result.reference_date, result.year_note) == (reference_date, year_note)
