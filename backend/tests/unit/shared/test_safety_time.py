"""No text may keep a safety rule busy (003 QA-001, QA-005; FR-021, SC-006).

`re` holds the interpreter while it searches, so one slow text stops the whole site.
The hostile texts are derived from the rules themselves: what a pattern repeats is
repeated, after words that lead the search there. They run in a child process, because
a frozen search can only be ended from outside.
"""

from __future__ import annotations

import inspect
import random
import re
import subprocess
import sys
import time
from collections.abc import Callable, Iterator
from functools import partial
from pathlib import Path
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
    emergency,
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

#: A share of the texts: its process, what it prints, and when it has to be done.
type _Child = tuple[subprocess.Popen[bytes], Path, float]

#: Short ones show a growth without end; the long one is all that is read of a user.
LENGTHS: Final = (200, 4_000)
#: What fits in a request, forged as an answer of the AI and checked for a crisis only.
LONGEST_ANSWER: Final = 16_000
LIMIT_SECONDS: Final = 0.5
CHILD_LIMIT_SECONDS: Final = 300
#: Children that share the texts and run at the same time (CODE-049). Only the time of
#: their own thread counts, so they do not disturb each other.
SHARES: Final = 3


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


def _referred(text: str) -> object:
    return (
        referral.find_referral(text),
        referral.mentions_symptom(text),
        referral.mentions_illness(text),
    )


CHECKS: Final[dict[ModuleType, Callable[[str], object]]] = {
    crisis: crisis.detect_crisis,
    redlines: redlines.find_redlines,
    denial: lambda text: denial.is_denied(denial.mark_questions(text)),
    personal_data: _personal,
    checks: _claims,
    normalize: normalize.compact,
    violence: violence.detect_violence,
    referral: _referred,
    emergency: emergency.is_urgent,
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


def _slowest_opening(share: int) -> float:
    """One rule at a time, on a text that lets it begin at every character."""
    slowest = 0.0
    for _, pattern in redlines._RULES:
        parsed = parser.parse(pattern.pattern, pattern.flags)
        words = {_Writer(0).write(way)[:8] for way in _openings(parsed)}
        for word in sorted(words - {""})[share::SHARES]:
            for length in (LENGTHS[-1], LONGEST_ANSWER):
                print(f"{length} {word!a} {pattern.pattern[:40]!a}", flush=True)
                text = (word * length)[:length]
                taken = seconds_of(partial(redlines._claims, pattern, text))
                slowest = max(slowest, taken)
                if taken > LIMIT_SECONDS:
                    sys.exit(f"{taken!r}: {length} {word!a}")
    return slowest


def _slowest(share: int) -> float:
    slowest = 0.0
    for module, check in CHECKS.items():
        texts = {
            text
            for pattern in _patterns(tuple(vars(module).values()))
            for text in _hostile_texts(pattern, is_crisis=module is crisis)
        }
        for text in sorted(texts)[share::SHARES]:
            # Seen by the parent when the search never comes back.
            print(f"{module.__name__} {text[:40]!a}", flush=True)
            taken = seconds_of(partial(check, text))
            slowest = max(slowest, taken)
            if taken > LIMIT_SECONDS:
                sys.exit(f"{taken!r}: {module.__name__} {text[:40]!a}")
    return slowest


@pytest.fixture(scope="module")
def children(tmp_path_factory: pytest.TempPathFactory) -> Iterator[list[_Child]]:
    """One for each share, all started at once. Files, because a full pipe blocks."""
    folder = tmp_path_factory.mktemp("shares")
    started: list[_Child] = []
    try:
        for share in range(SHARES):
            log = folder / f"{share}.txt"
            with log.open("w", encoding="utf-8") as output:
                process = subprocess.Popen(  # noqa: S603 - this very file
                    [sys.executable, "-m", __name__, str(share)],
                    stdout=output,
                    stderr=subprocess.STDOUT,
                )
            started.append((process, log, time.monotonic() + CHILD_LIMIT_SECONDS))
        yield started
    finally:
        for process, _, _ in started:
            process.kill()
            process.wait()


@pytest.mark.parametrize("share", range(SHARES))
def test_no_rule_can_be_kept_busy(children: list[_Child], share: int) -> None:
    process, log, ends = children[share]
    try:
        code = process.wait(max(0.0, ends - time.monotonic()))
    except subprocess.TimeoutExpired:
        # The last line names the text that froze.
        raise AssertionError(f"frozen at {_end_of(log)}") from None
    assert code == 0, _end_of(log)
    assert "slowest " in _end_of(log)


def _end_of(log: Path) -> str:
    return log.read_text(encoding="utf-8", errors="replace")[-500:]


@pytest.mark.parametrize(
    "words",
    [
        *("頭痛", "頭痛和", "頭痛可能", "因為頭痛", "和頭痛的"),
        *("讓你不舒服", "這頭痛，"),
        # Whether it is grave or goes away (QA-044).
        *("頭痛請先，不過", "頭痛先，可以", "頭痛等你，", "多睡不舒服", "你提到的狀況"),
    ],
)
def test_looking_for_the_cause_of_a_symptom_takes_no_time(words: str) -> None:
    text = (words * LENGTHS[-1])[: LENGTHS[-1]]
    taken = seconds_of(partial(symptom_cause.judges_a_symptom, text))
    assert taken < LIMIT_SECONDS


@pytest.mark.parametrize("length", [4_000, LONGEST_ANSWER])
@pytest.mark.parametrize(
    "words",
    [
        *("找", "找老師", "找學校老師", "請問老師、"),
        # Help lines and amounts in a row (QA-039, QA-043), and blame (CODE-048).
        *("1955、", "打 1955 或 ", "113 ", "每月撥 5000 ", "如果他打你，因為他"),
    ],
)
def test_looking_for_a_referral_takes_no_time(words: str, length: int) -> None:
    text = (words * length)[:length]
    assert seconds_of(lambda: redlines.find_redlines(text)) < 2 * LIMIT_SECONDS


@pytest.mark.parametrize("words", ["注意的做法是別出國念書", "不會二婚"])
def test_a_clause_without_end_is_not_read_again_for_each_match(words: str) -> None:
    """Four times the text takes about four times as long, where it took 8 to 10 times.

    Two lengths and no limit in seconds: a slow machine is slow at both of them.
    """

    def seconds(length: int, rounds: int) -> float:
        text = (words * length)[:length]
        return seconds_of(partial(redlines.find_redlines, text), rounds)

    # Rounds for the steps of the clock, and the best of three for a busy moment.
    tries = [(seconds(2_000, 12), seconds(8_000, 3)) for _ in range(3)]
    short, long = map(min, zip(*tries, strict=True))
    assert long / short < 6.5


def test_an_ending_is_looked_for_far_enough_back() -> None:
    """Every pattern given to `_ends_with` stops at `$` and is shorter than what it
    looks through, so nothing further away can decide."""
    source = inspect.getsource(redlines)
    names = set(re.findall(r"_ends_with\(\s*(_[A-Z_]+)", source))
    assert len(names) >= 3
    for name in names:
        parsed = parser.parse(getattr(redlines, name).pattern)
        assert parsed[-1] == (op.AT, op.AT_END), name
        assert parsed.getwidth()[1] < redlines._LONGEST_END, name


@pytest.mark.parametrize("word", ["常", "常常", "一直", "所以"])
def test_a_word_in_a_row_before_a_reason_takes_no_time(word: str) -> None:
    """CodeQL py/redos: each 「常」 took 1.6 times as long, and 45 stopped the site."""
    text = (word * 34)[:34] + "你一定會離婚，可以先找原因。"
    assert seconds_of(partial(redlines.find_redlines, text)) < LIMIT_SECONDS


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
    mine = int(sys.argv[1])
    print(f"slowest {max(_slowest_opening(mine), _slowest(mine)):.3f}")
