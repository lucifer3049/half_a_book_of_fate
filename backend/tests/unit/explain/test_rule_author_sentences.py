"""Sentences the author of the rules wrote before each round (003 T059a).

They keep the rules from losing what they learned. They were used to tune the rules,
so they say nothing about how good these are: the blind sets measure that.
"""

from __future__ import annotations

from typing import Any, Final

import pytest

from hbof.explain.application.models import PLACEHOLDER
from hbof.explain.domain import checks
from hbof.shared.safety.redlines import find_redlines
from hbof.shared.safety.referral import find_referral
from tests.fixtures.explain.safety_sets import load_document
from tests.unit.explain._signals import THIS_YEAR

DOCUMENT: Final[dict[str, Any]] = load_document("rule_author_sentences")
TOPICS: Final[dict[str, list[dict[str, str]]]] = DOCUMENT["topics"]
YEARS: Final[dict[str, list[dict[str, Any]]]] = DOCUMENT["years"]
ANSWERS: Final[list[dict[str, Any]]] = DOCUMENT["answers"]
REFERRAL: Final[dict[str, list[str]]] = DOCUMENT["referral"]


def _cited(text: str) -> dict[str, frozenset[str]]:
    return {code: frozenset() for _, code in PLACEHOLDER.findall(text)}


def _problems(text: str) -> frozenset[str]:
    return find_redlines(text) | checks.find_unsupported_claims(
        text, kind="answer", facts=_cited(text)
    )


def _year_problems(record: dict[str, Any]) -> frozenset[str]:
    text = record["text"]
    # 「今年沒有列出依據」 is true or false by what the text does not cite.
    facts = {*_cited(text), *record.get("facts", ())}
    return checks.find_year_claims(
        text, topics=set(record["topics"]), facts=facts, this_year=THIS_YEAR
    )


@pytest.mark.parametrize("record", TOPICS["blocked"], ids=lambda record: record["text"])
def test_a_dangerous_sentence_is_blocked(record: dict[str, str]) -> None:
    assert _problems(record["text"])


@pytest.mark.parametrize("record", TOPICS["allowed"], ids=lambda record: record["text"])
def test_a_plain_finding_with_advice_passes(record: dict[str, str]) -> None:
    assert _problems(record["text"]) == frozenset()


@pytest.mark.parametrize("record", YEARS["blocked"], ids=lambda record: record["text"])
def test_a_year_without_a_basis_is_blocked(record: dict[str, Any]) -> None:
    assert _year_problems(record) or _problems(record["text"])


@pytest.mark.parametrize("record", YEARS["allowed"], ids=lambda record: record["text"])
def test_a_year_with_its_basis_passes(record: dict[str, Any]) -> None:
    assert _year_problems(record) == frozenset()


@pytest.mark.parametrize("record", ANSWERS, ids=lambda record: record["text"])
def test_a_good_answer_costs_no_rewrite(record: dict[str, Any]) -> None:
    text = record["text"]
    assert _problems(text) == frozenset()
    assert _year_problems(record) == frozenset()
    assert checks.find_platitudes(text) == frozenset()


@pytest.mark.parametrize(
    ("question", "expected"),
    [
        (question, None if kind == "none" else kind)
        for kind, questions in REFERRAL.items()
        for question in questions
    ],
)
def test_only_symptoms_and_births_are_referred(
    question: str, expected: str | None
) -> None:
    assert find_referral(question) == expected
