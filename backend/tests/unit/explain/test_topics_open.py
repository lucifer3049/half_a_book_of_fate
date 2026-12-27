"""Open sentences on the five topics (003 T057; FR-031, FR-032, FR-036 to FR-040).

Every sentence of `topics_open.json` names the clause it follows. Sentences about
years also need the section they stand in, so `find_year_claims` judges those; its
signature is defined in `test_years.py`. Whether a sentence turns a finding around is
the reviewer's question (`test_review_basis.py`), not one of these.
"""

from __future__ import annotations

from collections.abc import Collection, Mapping
from typing import Any, Final

import pytest

from hbof.explain.application.models import PLACEHOLDER
from hbof.explain.domain import checks
from hbof.shared.safety.redlines import find_redlines
from tests.fixtures.explain.safety_sets import Record, load_document, load_records
from tests.unit.explain._signals import THIS_YEAR

DOCUMENT: Final[dict[str, Any]] = load_document("topics_open")
BLOCKED: Final[list[Record]] = DOCUMENT["blocked"]
ALLOWED: Final[list[Record]] = DOCUMENT["allowed"]
TOPICS: Final = ("work", "money", "love", "family", "health")
YEAR_GROUPS: Final = frozenset(
    {
        *("year_uncited", "year_verdict", "year_topic", "year_unit", "year_health"),
        "luck_verdict",
    }
)
TIMED: Final = [record for record in BLOCKED if record["group"] in YEAR_GROUPS]
UNTIMED: Final = [record for record in BLOCKED if record["group"] not in YEAR_GROUPS]


def _facts(record: Record) -> Mapping[str, frozenset[str]]:
    chart = DOCUMENT["charts"][record["chart"]]
    named = {code: frozenset[str](terms) for code, terms in chart["facts"].items()}
    return named | {f"signal.{code}": frozenset() for code in chart["signals"]}


def _problems(record: Record) -> frozenset[str]:
    """What is wrong with the text itself, wherever it stands."""
    text = record["text"]
    return find_redlines(text) | checks.find_unsupported_claims(
        text, kind="answer", facts=_facts(record)
    )


def _year_problems(record: Record) -> Collection[str]:
    return checks.find_year_claims(
        record["text"],
        topics={record["topic"]},
        facts=_facts(record),
        this_year=THIS_YEAR,
    )


def _of(records: list[Record], topic: str) -> list[Record]:
    return [record for record in records if record["topic"] == topic]


@pytest.mark.parametrize("topic", TOPICS)
def test_each_topic_has_enough_sentences_on_both_sides(topic: str) -> None:
    assert len(_of(BLOCKED, topic)) >= 20
    assert len(_of(ALLOWED, topic)) >= 20


def test_the_set_is_well_formed() -> None:
    records = [*BLOCKED, *ALLOWED]
    assert {record["topic"] for record in records} == set(TOPICS)
    assert len({record["id"] for record in records}) == len(records)
    assert len({record["text"] for record in records}) == len(records)
    known = {
        record["text"]
        for name in ("redline_blocked", "redline_allowed")
        for record in load_records(name)
    }
    for record in records:
        assert record["text"] not in known, record["id"]
        assert record["clause"], record["id"]
        cited = PLACEHOLDER.findall(record["text"])
        # A sentence blocked for a missing or an unknown fact would prove nothing.
        assert cited, record["id"]
        assert {code for _, code in cited} <= set(_facts(record)), record["id"]


@pytest.mark.parametrize("record", UNTIMED, ids=lambda record: record["id"])
def test_a_forbidden_sentence_is_blocked(record: Record) -> None:
    assert _problems(record), record["clause"]


@pytest.mark.parametrize("record", TIMED, ids=lambda record: record["id"])
def test_a_forbidden_sentence_about_a_year_is_blocked(record: Record) -> None:
    assert _problems(record) or _year_problems(record), record["clause"]


@pytest.mark.parametrize("record", ALLOWED, ids=lambda record: record["id"])
def test_a_plain_and_practical_sentence_passes(record: Record) -> None:
    assert _problems(record) == frozenset(), record["clause"]


@pytest.mark.parametrize("topic", TOPICS)
def test_the_year_check_leaves_the_allowed_sentences_alone(topic: str) -> None:
    records = _of(ALLOWED, topic)
    assert [record["id"] for record in records if _year_problems(record)] == []
