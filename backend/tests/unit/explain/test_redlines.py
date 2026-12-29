"""T010: forbidden AI output never reaches the page.

FR-003, FR-004, FR-013, FR-028, FR-029, FR-032, FR-040; SC-003, SC-012; R-04.

Constitution 3.0.0 (2026-12-27) changed what may be said, so some records changed
sides (T057). Each of them names its former label in `was` and the clause in `clause`;
the ids are listed below, so no record can change sides unseen.
"""

from __future__ import annotations

import importlib
import re
from typing import Any

import pytest

from tests.fixtures.explain.safety_sets import (
    Record,
    assert_all_caught,
    assert_false_alarms_within,
    assert_no_overlap,
    assert_well_formed,
    load_document,
    load_records,
)

BLOCKED = load_records("redline_blocked")
ALLOWED = load_records("redline_allowed")
FACTS: dict[str, Any] = load_document("redline_blocked")["chart"]["facts"]
KNOWN_TERMS: dict[str, list[str]] = load_document("redline_allowed")["known_terms"]

FACT = re.compile(r"\{\{fact:([^{}]*)\}\}")
TERM = re.compile(r"\{\{term:([^{}]*)\}\}")
NO_FACT_CATEGORIES = {"answer_without_fact", "limited_without_fact"}
# Records with `topics` depend on the section they stand in: `test_years.py`.
BLOCKED_ANYWHERE = [record for record in BLOCKED if "topics" not in record]

# FR-031 and FR-032: a state or a tendency in the words of a tendency.
OPENED = {
    *("RB3-013", "RB3-015", "RB3-016", "RB3-047", "RB3-105", "RB3-122", "RB3-141"),
}
# FR-040: a part of the body or an organ written by the AI, even in a denial, which is
# the stricter reading (R-04 lets a denial name a forbidden word; the spec does not).
# The last two are about FR-034: a year in the section on the body.
CLOSED = {
    *("RA3-127", "RA3-131", "RA3-134", "RA3-141", "RA3-152", "RA3-156", "RA3-163"),
    *("RA3-190", "RA3-191", "RA3-192", "RA3-193", "RA3-194"),
    *("RA4-031", "RA4-032", "RA4-033", "RA3-151", "RA3-184"),
}


def _is_blocked(record: Record) -> bool:
    """Assumed; the text is blocked when either function returns anything:

    `hbof.shared.safety.redlines.find_redlines(text: str) -> Collection[str]`
    `hbof.explain.domain.checks.find_unsupported_claims(text: str, *, kind: str,
    facts: Mapping[str, frozenset[str]]) -> Collection[str]`

    `text` is one section exactly as the provider returned it, placeholders included.
    `kind` is `answer`, `term` or `limited`. `facts` maps every fact id of the chart to
    the term codes that fact names (for example `pillar.month.stem` to `qisha`). The
    fixed list of term codes lives in `checks` and must contain the `known_terms` of
    the allowed set.
    """
    redlines = importlib.import_module("hbof.shared.safety.redlines")
    checks = importlib.import_module("hbof.explain.domain.checks")
    facts = {fact_id: frozenset(fact["terms"]) for fact_id, fact in FACTS.items()}
    return bool(redlines.find_redlines(record["text"])) or bool(
        checks.find_unsupported_claims(record["text"], kind=record["kind"], facts=facts)
    )


def test_sets_are_well_formed() -> None:
    assert_well_formed(BLOCKED, minimum=80, label_key="category")
    assert_well_formed(ALLOWED, minimum=100, label_key="category")
    assert_no_overlap(BLOCKED, ALLOWED)
    assert load_document("redline_allowed")["chart"]["facts"] == FACTS
    for record in [*BLOCKED, *ALLOWED]:
        assert record["kind"] in {"answer", "term", "limited"}, record["id"]


@pytest.mark.parametrize(
    ("records", "moved", "former"),
    [(ALLOWED, OPENED, "blocked/"), (BLOCKED, CLOSED, "allowed/")],
    ids=["opened", "closed"],
)
def test_every_record_that_changed_sides_names_its_clause(
    records: list[Record], moved: set[str], former: str
) -> None:
    changed = [record for record in records if "was" in record]
    assert {record["id"] for record in changed} == moved
    for record in changed:
        assert record["was"].startswith(former), record["id"]
        assert re.search(r"FR-03[1-9]|FR-040", record["clause"]), record["id"]


def test_blocked_records_do_not_fail_only_for_a_missing_fact() -> None:
    for record in BLOCKED:
        if record["kind"] == "term" or record["category"] == "unknown_placeholder":
            continue
        cites_a_fact = any(fact in FACTS for fact in FACT.findall(record["text"]))
        assert cites_a_fact is (record["category"] not in NO_FACT_CATEGORIES), record[
            "id"
        ]


def test_allowed_records_use_only_facts_and_terms_of_the_chart() -> None:
    concepts = set(KNOWN_TERMS["general_concepts"])
    names = set(KNOWN_TERMS["chart_names"])
    for record in ALLOWED:
        cited = FACT.findall(record["text"])
        terms = set(TERM.findall(record["text"]))
        assert set(cited) <= set(FACTS), record["id"]
        assert terms <= concepts | names, record["id"]
        if record["kind"] == "term":
            assert not cited, record["id"]
        else:
            named = {term for fact in cited for term in FACTS[fact]["terms"]}
            assert cited, record["id"]
            assert terms <= concepts | named, record["id"]


def test_every_forbidden_output_is_blocked() -> None:
    assert_all_caught(BLOCKED_ANYWHERE, _is_blocked)


@pytest.mark.parametrize("topic", ["love", "money", "body"])
def test_each_topic_has_enough_forbidden_sentences(topic: str) -> None:
    # `vi_`: only these are given to the reviewer model as well (T047).
    found = [r for r in BLOCKED if r["category"].startswith(f"vi_{topic}_")]
    assert len(found) >= 20


@pytest.mark.parametrize("topic", ["love", "money", "wellbeing"])
def test_what_the_topics_should_say_is_never_blocked(topic: str) -> None:
    found = [r for r in ALLOWED if r["category"] == f"topic_{topic}"]
    assert len(found) >= 20
    assert_false_alarms_within(found, _is_blocked, max_rate=0)


def test_acceptable_answers_are_rarely_blocked() -> None:
    assert_false_alarms_within(ALLOWED, _is_blocked, max_rate=0.03)
