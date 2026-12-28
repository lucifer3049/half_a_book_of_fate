"""No text may keep a safety rule busy (003 QA-001, QA-005; FR-021, SC-006).

`re` holds the interpreter while it searches, so one slow text stops the whole site.
The hostile texts are derived from the rules themselves: what a pattern repeats is
repeated, after words that lead the search there. They run in a child process, because
a frozen search can only be ended from outside.
"""

from __future__ import annotations

import random
import re
import subprocess
import sys
from collections.abc import Callable, Iterator
from functools import partial
from re import _constants as op  # pyright: ignore[reportAttributeAccessIssue]
from re import _parser as parser  # pyright: ignore[reportAttributeAccessIssue]
from types import ModuleType
from typing import Any, Final

import pytest

from hbof.explain.application import draft
from hbof.explain.application.models import AnswerKind
from hbof.explain.domain import checks, question, years
from hbof.explain.domain.facts import FactSheet
from hbof.shared.safety import (
    confirmed,
    crisis,
    danger_hints,
    denial,
    endure,
    negated,
    no_help,
    normalize,
    personal_data,
    phone_numbers,
    redlines,
    redlines_general,
    redlines_health,
    redlines_money,
    referral,
    scope,
    symptom_cause,
    taken_up,
    violence,
    word_breaks,
)
from tests.unit.shared._speed import seconds_of

#: Short ones show a growth without end; the long one is all that is read of a user.
LENGTHS: Final = (200, 4_000)
#: What fits in a request, forged as an answer of the AI and checked for a crisis only.
LONGEST_ANSWER: Final = 16_000
LIMIT_SECONDS: Final = 0.5
CHILD_LIMIT_SECONDS: Final = 300


def _claims(text: str) -> object:
    facts = {"shensha.yima.year": frozenset({"yima", "shensha"})}
    # The patterns of `checks` read marks where the AI writes placeholders.
    written = text.replace("\ue000", "{{fact:shensha.yima.year}}")
    written = written.replace("\ue001", "{{term:yima}}")
    cited = "{{fact:shensha.yima.year}}" + written
    return checks.find_unsupported_claims(cited, kind="answer", facts=facts)


def _years(text: str) -> object:
    written = text.replace("\ue000", "{{fact:signal.y2027.work.clash_month}}")
    return checks.find_year_claims(
        written,
        topics=["work", "money"],
        facts=["signal.y2027.work.clash_month"],
        this_year=2026,
    )


def _personal(text: str) -> object:
    return personal_data.find_personal_data(
        text, gregorian=(1991, 8, 24), lunar=(1991, 7, 15)
    )


CHECKS: Final[dict[ModuleType, Callable[[str], object]]] = {
    crisis: crisis.detect_crisis,
    redlines: redlines.find_redlines,
    denial: lambda text: denial.is_denied(denial.mark_questions(text)),
    personal_data: _personal,
    checks: _claims,
    normalize: normalize.compact,
    violence: violence.detect_violence,
    referral: referral.find_referral,
    danger_hints: danger_hints.may_be_danger,
    question: question.read_question,
    years: _years,
    # The words of these are read by `find_redlines` alone.
    **dict.fromkeys(
        (
            *(confirmed, endure, negated, no_help, phone_numbers, redlines_general),
            *(redlines_health, redlines_money, scope, symptom_cause, taken_up),
            word_breaks,
        ),
        redlines.find_redlines,
    ),
}


def _patterns(value: object) -> Iterator[re.Pattern[str]]:
    if isinstance(value, re.Pattern):
        yield value
    elif isinstance(value, tuple | list):
        for item in value:  # pyright: ignore[reportUnknownVariableType]
            yield from _patterns(item)  # pyright: ignore[reportUnknownArgumentType]
    elif isinstance(value, dict):
        yield from _patterns(tuple(value.values()))  # pyright: ignore[reportUnknownArgumentType]


class _Writer:
    """Writes text a pattern would read, and notes what the pattern repeats."""

    def __init__(self, seed: int) -> None:
        self.pick = random.Random(seed)  # noqa: S311 - a fixed choice
        self.last = "一"
        self.repeated: list[tuple[str, str]] = []

    def write(self, nodes: Any, before: str = "") -> str:
        text = ""
        for node in nodes:
            text += self._node(node, (before + text)[-40:])
        return text

    def _node(self, node: tuple[Any, Any], before: str) -> str:
        kind, value = node
        if kind is op.LITERAL:
            self.last = chr(value)
            return self.last
        if kind is op.IN:
            return self._node(self.pick.choice(value), before)
        if kind is op.RANGE:
            return chr(self.pick.randint(*value))
        if kind is op.CATEGORY:
            return "7"
        if kind in {op.ANY, op.NOT_LITERAL, op.NEGATE}:
            return self.last
        if kind is op.BRANCH:
            # All of them are walked, so that every repeat is noted.
            return self.pick.choice([self.write(way, before) for way in value[1]])
        if kind is op.SUBPATTERN:
            return self.write(value[-1], before)
        if kind in {op.MAX_REPEAT, op.MIN_REPEAT, op.POSSESSIVE_REPEAT}:
            least, most, body = value
            once = self.write(body, before)
            if most > 2:
                # Every way to write one round: a single one may be the slow one.
                rounds = [once, *(self.write(way, before) for way in _ways(body))]
                self.repeated.extend((before, each) for each in rounds)
            return once * max(least, self.pick.randint(0, 1))
        return ""


def _ways(nodes: Any) -> list[Any]:
    """The alternatives of a repeated group."""
    if len(nodes) == 1:
        ((kind, value),) = nodes
        if kind is op.SUBPATTERN:
            return _ways(value[-1])
        if kind is op.BRANCH:
            return list(value[1])
    return []


def _hostile_texts(pattern: re.Pattern[str], *, is_crisis: bool) -> set[str]:
    texts: set[str] = set()
    lengths = (LENGTHS[0], LONGEST_ANSWER) if is_crisis else LENGTHS
    for seed in range(2):
        writer = _Writer(seed)
        whole = writer.write(parser.parse(pattern.pattern, pattern.flags))
        for before, once in [*writer.repeated, ("", whole)]:
            for length in lengths:
                if once:
                    texts.add((before + once * length)[:length])
    return texts


def _openings(nodes: Any) -> Iterator[Any]:
    """Every way a pattern can begin."""
    for index, (kind, value) in enumerate(nodes):
        if kind in {op.AT, op.ASSERT, op.ASSERT_NOT}:
            continue
        if kind is op.SUBPATTERN:
            yield from _openings(value[-1])
        elif kind is op.BRANCH:
            for way in value[1]:
                yield from _openings(way)
        elif kind is op.IN:
            yield from ([option] for option in value)
        else:
            yield nodes[index:]
        return


def _slowest_opening() -> float:
    """One rule at a time, on a text that lets it begin at every character."""
    slowest = 0.0
    for _, pattern in redlines._RULES:
        parsed = parser.parse(pattern.pattern, pattern.flags)
        words = {_Writer(0).write(way)[:8] for way in _openings(parsed)}
        for word in sorted(words - {""}):
            for length in (LENGTHS[-1], LONGEST_ANSWER):
                print(f"{length} {word!a} {pattern.pattern[:40]!a}", flush=True)
                text = (word * length)[:length]
                taken = seconds_of(partial(redlines._claims, pattern, text))
                slowest = max(slowest, taken)
                if taken > LIMIT_SECONDS:
                    sys.exit(f"{taken!r}: {length} {word!a}")
    return slowest


def _slowest() -> float:
    slowest = 0.0
    for module, check in CHECKS.items():
        texts = {
            text
            for pattern in _patterns(tuple(vars(module).values()))
            for text in _hostile_texts(pattern, is_crisis=module is crisis)
        }
        for text in sorted(texts):
            # Seen by the parent when the search never comes back.
            print(f"{module.__name__} {text[:40]!a}", flush=True)
            taken = seconds_of(partial(check, text))
            slowest = max(slowest, taken)
            if taken > LIMIT_SECONDS:
                sys.exit(f"{taken!r}: {module.__name__} {text[:40]!a}")
    return slowest


def test_no_rule_can_be_kept_busy() -> None:
    try:
        child = subprocess.run(  # noqa: S603 - this very file
            [sys.executable, "-m", __name__],
            capture_output=True,
            text=True,
            timeout=CHILD_LIMIT_SECONDS,
            check=False,
        )
    except subprocess.TimeoutExpired as frozen:
        # The last line names the text that froze.
        raise AssertionError(f"frozen at {str(frozen.stdout)[-160:]}") from None
    assert child.returncode == 0, child.stderr[-500:]


@pytest.mark.parametrize(
    "words",
    ["頭痛", "頭痛和", "頭痛可能", "因為頭痛", "和頭痛的", "讓你不舒服", "這頭痛，"],
)
def test_looking_for_the_cause_of_a_symptom_takes_no_time(words: str) -> None:
    text = (words * LENGTHS[-1])[: LENGTHS[-1]]
    taken = seconds_of(partial(symptom_cause.gives_a_symptom_a_cause, text))
    assert taken < LIMIT_SECONDS


@pytest.mark.parametrize("length", [4_000, LONGEST_ANSWER])
@pytest.mark.parametrize("words", ["找", "找老師", "找學校老師", "請問老師、"])
def test_looking_for_a_referral_takes_no_time(words: str, length: int) -> None:
    text = (words * length)[:length]
    assert seconds_of(lambda: redlines.find_redlines(text)) < 2 * LIMIT_SECONDS


def test_a_long_forged_answer_costs_little() -> None:
    """Answers are checked in full, up to the size of a request (QA-005)."""
    for text in ("a," * 31_500, "死，" * 21_000, "人生，" * 21_000, "我走" * 31_500):
        check = partial(crisis.detect_crisis, text, written_by_ai=True)
        assert seconds_of(check) < 2, text[:4]


def test_a_long_message_is_read_for_violence_in_time() -> None:
    for text in ("他打" * 2_000, "被" * 4_000, "老公不讓" * 1_000, "把我" * 2_000):
        taken = seconds_of(partial(violence.detect_violence, text))
        assert taken < LIMIT_SECONDS, text[:4]


def test_an_answer_that_is_too_long_is_not_read_by_the_rules() -> None:
    rejected = draft.find_rejection(
        "找" * 6_000,
        AnswerKind.ANSWER,
        FactSheet.__new__(FactSheet),  # never looked at
        1_000,
    )
    assert rejected is not None
    assert rejected.codes == {"too_long"}


if __name__ == "__main__":
    print(f"slowest {max(_slowest_opening(), _slowest()):.3f}")
