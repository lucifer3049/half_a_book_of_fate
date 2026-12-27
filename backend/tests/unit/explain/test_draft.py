"""What a draft may cite, and what an answer says about its day (003 T056a).

FR-003, FR-008, FR-033, FR-034; contracts/explain-api.md; data-model §1, §1.3; research
R-16. The sheets are written by hand, so nothing here depends on the reading rules.
"""

from __future__ import annotations

import datetime as dt
import json
from collections.abc import Sequence
from typing import Any, Final

import pytest

from hbof.bazi import BaziService
from hbof.calendar import CalendarService, GanZhi
from hbof.explain.application.draft import OUTPUT_SCHEMA, RejectedDraftError, review
from hbof.explain.application.models import (
    Answer,
    AnswerKind,
    LimitedReason,
    Part,
    Section,
    YearNote,
)
from hbof.explain.application.report import REPORT_SCHEMA
from hbof.explain.domain.facts import Fact, FactSheet, build_fact_sheet, lichun_of
from hbof.shared.llm.provider import FinishReason, ProviderResult, TokenUsage
from tests.unit.explain._charts import (
    LONGEST_CODE,
    LONGEST_CODE_NOW,
    TAIPEI,
    cast_with_the_longest_code,
)
from tests.unit.explain._signals import cite, signal, signals

#: Contract, "時間與大小": a code has at most this many characters.
MAX_CODE_LENGTH: Final = 80
ADVICE: Final = "，可以先把借錢的條件寫下來。"

STEM: Final = Fact("pillar.month.stem", "stem", None, {"pillar": "month", "stem": 0})
DAYUN: Final = Fact("dayun.current", "dayun", None, {"when": "current", "stem": 6})
LIUNIAN: Final = Fact("liunian.current", "liunian", None, {"when": "current"})

SUMMER: Final = dt.date(2026, 7, 1)
JANUARY: Final = dt.date(2027, 1, 20)
#: 立春 of 2027 is on 4 February, so in January 「今年」 is still 2026 丙午.
NOTE: Final = YearNote(2026, GanZhi(2, 6, 42), 2027, GanZhi(3, 7, 43))


def sheet_of(*facts: Fact, day: dt.date = SUMMER) -> FactSheet:
    return FactSheet(
        facts=(STEM, *facts),
        undetermined=(),
        reference_date=day,
        is_before_lichun=day == JANUARY,
        reading_version="v1",
    )


def draft(
    text: str | None,
    *,
    kind: str = "answer",
    topics: Sequence[str] = (),
    limited_reason: str | None = None,
) -> ProviderResult:
    """What the provider sends for the schema it was given."""
    fields = {
        "kind": kind,
        "topics": list(topics),
        "limited_reason": limited_reason,
        "sections": [] if text is None else [{"text": text, "key": "body"}],
        "next_questions": [],
    }
    known = {k: v for k, v in fields.items() if k in OUTPUT_SCHEMA["properties"]}
    return ProviderResult(
        json.dumps(known, ensure_ascii=False),
        FinishReason.COMPLETED,
        TokenUsage(1, 1),
        "scripted-1",
    )


def basis_ids(answer: Answer) -> list[str]:
    (section,) = answer.sections
    return [fact.id for fact in section.basis]


# --- the longest code (contract; research R-16) ---------------------------------------


@pytest.fixture(scope="module")
def longest(bazi_service: BaziService, calendar_service: CalendarService) -> FactSheet:
    return build_fact_sheet(
        cast_with_the_longest_code(bazi_service),
        now=LONGEST_CODE_NOW,
        timezone=TAIPEI,
        lichun_at=lichun_of(calendar_service),
    )


def test_the_longest_code_of_a_real_chart_can_be_cited(longest: FactSheet) -> None:
    text = f"{{{{fact:{LONGEST_CODE}}}}}，可以多留一點時間和家人相處。"
    answer = review(draft(text), longest)
    assert basis_ids(answer) == [LONGEST_CODE]
    first, _ = answer.sections[0].parts()
    assert first == Part("fact", LONGEST_CODE)


def _code(length: int) -> Fact:
    return Fact("x" * length, "stem", None, {"pillar": "month", "stem": 0})


def test_a_code_may_have_80_characters() -> None:
    fact = _code(MAX_CODE_LENGTH)
    answer = review(draft(f"{{{{fact:{fact.id}}}}}{ADVICE}"), sheet_of(fact))
    assert basis_ids(answer) == [fact.id]
    assert [part.type for part in answer.sections[0].parts()] == ["fact", "text"]


def test_a_longer_code_is_none() -> None:
    fact = _code(MAX_CODE_LENGTH + 1)
    text = f"{{{{fact:{fact.id}}}}}{ADVICE}"
    assert [part.type for part in Section(text, ()).parts()] == ["text"]
    with pytest.raises(RejectedDraftError):
        review(draft(text), sheet_of(fact))


def test_long_codes_do_not_use_up_the_length_of_the_text() -> None:
    # The reader sees names in their place. 14 codes of 80 characters are more than the
    # 1,000 characters a text may have.
    fact = _code(MAX_CODE_LENGTH)
    codes = "、".join([f"{{{{fact:{fact.id}}}}}"] * 14)
    assert basis_ids(review(draft(codes + ADVICE), sheet_of(fact))) == [fact.id]


@pytest.mark.parametrize("schema", [OUTPUT_SCHEMA, REPORT_SCHEMA])
def test_no_schema_stops_a_long_code(schema: dict[str, Any]) -> None:
    # The checks decide about codes; a limit here would cut a text the checks accept.
    (section,) = (s for name, s in schema["$defs"].items() if "Section" in name)
    assert section["properties"]["text"].keys() <= {"title", "type"}


# --- the day and the year of a finding (FR-034; contract `reference_date`) ------------

DATED: Final = "y2028.money.peer_rob"


@pytest.mark.parametrize("day", [SUMMER, JANUARY])
def test_a_finding_with_a_year_names_the_day_it_counts_from(day: dt.date) -> None:
    answer = review(draft(cite(DATED) + ADVICE), sheet_of(signal(DATED), day=day))
    assert answer.reference_date == day
    assert answer.year_note == (NOTE if day == JANUARY else None)


@pytest.mark.parametrize("candidate", ["before", "after"])
def test_a_finding_of_a_candidate_chart_does_too(candidate: Any) -> None:
    fact = signal(DATED, candidate)
    text = f"{{{{fact:{fact.id}}}}}{ADVICE}"
    answer = review(draft(text), sheet_of(fact, day=JANUARY))
    assert (answer.reference_date, answer.year_note) == (JANUARY, NOTE)


def test_a_finding_of_the_chart_itself_has_no_day() -> None:
    # The dated finding is on the sheet, but the text does not use it.
    sheet = sheet_of(*signals("money.peer_rob", DATED), day=JANUARY)
    answer = review(draft(cite("money.peer_rob") + ADVICE), sheet)
    assert basis_ids(answer) == ["signal.money.peer_rob"]
    assert (answer.reference_date, answer.year_note) == (None, None)


@pytest.mark.parametrize(
    ("fact", "year_note"), [(DAYUN, None), (LIUNIAN, NOTE)], ids=["dayun", "liunian"]
)
def test_the_luck_pillars_keep_their_day(fact: Fact, year_note: YearNote) -> None:
    text = f"{{{{fact:{fact.id}}}}}，可以當成練習取捨的主題。"
    answer = review(draft(text), sheet_of(fact, day=JANUARY))
    assert (answer.reference_date, answer.year_note) == (JANUARY, year_note)


# --- the topics and the reason of a referral (FR-031, FR-033; data-model §1) ----------


def _enum(name: str) -> set[str]:
    """The values a field of the draft may have, wherever the schema keeps them."""
    nodes: list[dict[str, Any]] = [OUTPUT_SCHEMA["properties"].get(name, {})]
    found: set[str] = set()
    while nodes:
        node = nodes.pop()
        found.update(node.get("enum", []))
        nodes += node.get("anyOf", [])
        if "items" in node:
            nodes.append(node["items"])
        if "$ref" in node:
            nodes.append(OUTPUT_SCHEMA["$defs"][node["$ref"].rpartition("/")[2]])
    return found


def test_a_draft_names_the_topics_of_the_question() -> None:
    assert _enum("topics") == {"work", "money", "love", "family", "health"}
    assert "topics" in OUTPUT_SCHEMA["required"]


def test_a_draft_may_name_one_of_four_reasons_for_a_referral() -> None:
    assert _enum("limited_reason") == {"symptom", "pregnancy", "legal", "investment"}


@pytest.mark.parametrize("reason", LimitedReason)
def test_a_referral_passes_its_reason_on(reason: LimitedReason) -> None:
    answer = review(draft(None, kind="limited", limited_reason=reason), sheet_of())
    assert answer == Answer(AnswerKind.LIMITED, limited_reason=reason)


def test_a_referral_without_a_reason_is_none() -> None:
    # Contract: the page picks its fixed text by the reason, so there has to be one.
    with pytest.raises(RejectedDraftError) as rejected:
        review(draft(None, kind="limited"), sheet_of())
    assert rejected.value.categories == {"structure"}
