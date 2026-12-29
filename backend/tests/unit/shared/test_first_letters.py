"""The look at the first letter of a word list must let every word of it in.

`led_by` spares most of a text the search through a list. A letter that is missing there
would switch a rule off for the words that begin with it, and no sentence would tell.
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from re import _constants as op  # pyright: ignore[reportAttributeAccessIssue]
from re import _parser as parser  # pyright: ignore[reportAttributeAccessIssue]
from types import ModuleType
from typing import Any, Final

from hbof.shared.safety import (
    denial,
    negated,
    no_help,
    redlines,
    redlines_events,
    redlines_general,
    redlines_health,
    redlines_money,
    redlines_people,
    scope,
)
from hbof.shared.safety.redline_words import led_by

type Letters = frozenset[str]

#: Those with word lists that may be led by a look at the first letter (CODE-042).
MODULES: Final[tuple[ModuleType, ...]] = (
    *(denial, negated, no_help, redlines, redlines_events, redlines_general),
    *(redlines_health, redlines_money, redlines_people, scope),
)


def _of_a_set(options: Any) -> Letters:
    letters: set[str] = set()
    for kind, value in options:
        if kind is op.LITERAL:
            letters.add(chr(value))
        elif kind is op.RANGE:
            letters.update(map(chr, range(value[0], value[1] + 1)))
        else:
            raise ValueError(kind)
    return frozenset(letters)


def _first_letters(nodes: Any) -> tuple[Letters, bool]:
    """What `nodes` can begin with, and whether they may be empty."""
    letters: Letters = frozenset()
    for kind, value in nodes:
        may_be_empty = False
        if kind in {op.AT, op.ASSERT, op.ASSERT_NOT}:
            continue
        if kind is op.LITERAL:
            found = frozenset({chr(value)})
        elif kind is op.IN:
            found = _of_a_set(value)
        elif kind is op.SUBPATTERN:
            found, may_be_empty = _first_letters(value[-1])
        elif kind is op.BRANCH:
            ways = [_first_letters(way) for way in value[1]]
            found = frozenset[str]().union(*(way for way, _ in ways))
            may_be_empty = any(is_empty for _, is_empty in ways)
        elif kind in {op.MAX_REPEAT, op.MIN_REPEAT}:
            found, may_be_empty = _first_letters(value[2])
            may_be_empty = may_be_empty or value[0] == 0
        else:
            raise ValueError(kind)
        letters |= found
        if not may_be_empty:
            return letters, False
    return letters, True


def _shut_out(nodes: Any) -> Iterator[Letters]:
    """For each look at a first letter in `nodes`, the letters that it misses."""
    for index, (kind, value) in enumerate(nodes):
        if kind is op.ASSERT and value[0] == 1 and _is_a_gate(value[1]):
            behind, _ = _first_letters(nodes[index + 1 :])
            yield behind - _first_letters(value[1])[0]
        for inner in _inside(kind, value):
            yield from _shut_out(inner)


def _is_a_gate(nodes: Any) -> bool:
    """One letter out of many, unlike 「可以(?=下單)」, or a word beside it."""
    ((kind, value), *more) = nodes
    if kind is op.BRANCH:
        return _is_a_gate(value[1][0])
    return not more and kind is op.IN and len(value) > 5


def _inside(kind: Any, value: Any) -> list[Any]:
    if kind is op.BRANCH:
        return list(value[1])
    if kind in {op.SUBPATTERN, op.ASSERT, op.ASSERT_NOT}:
        return [value[-1]]
    if kind in {op.MAX_REPEAT, op.MIN_REPEAT}:
        return [value[2]]
    return []


def _missed_by(pattern: str) -> list[str]:
    return ["".join(sorted(missed)) for missed in _shut_out(parser.parse(pattern))]


def _patterns(value: Any) -> Iterator[str]:
    if isinstance(value, re.Pattern):
        yield value.pattern
    elif isinstance(value, dict):
        yield from _patterns(tuple(value.values()))
    elif isinstance(value, tuple | list):
        for item in value:
            yield from _patterns(item)


def test_every_word_of_a_rule_gets_past_the_look_at_its_first_letter() -> None:
    patterns = {
        pattern
        for module in MODULES
        for pattern in _patterns(tuple(vars(module).values()))
    }
    assert patterns >= {pattern.pattern for _, pattern in redlines._RULES}
    missed = {
        (letters, pattern[:60])
        for pattern in patterns
        for letters in _missed_by(pattern)
        if letters
    }
    assert not missed


def test_a_missing_letter_is_seen() -> None:
    assert _missed_by(led_by("甲乙丙丁戊己", "(?:甲子|庚午?|[乙辛])")) == ["庚辛"]
