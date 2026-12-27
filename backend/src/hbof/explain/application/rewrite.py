"""What a rewrite gets to see of the text it replaces (003 T052; research R-16).

With the codes alone the AI wrote a whole new text, which often failed another check. So
it gets its own text back with the sentences that failed, to change only those.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Collection, Sequence
from dataclasses import dataclass, field
from itertools import groupby
from typing import Final

from hbof.explain.domain.checks import find_platitudes

#: The codes of what is wrong with a text, or with a part of it.
type Check = Callable[[str], Collection[str]]

#: Such a text did not follow the rules at all, or cites what does not exist.
_NEVER_SENT_BACK: Final = frozenset(
    {"structure", "too_long", "prompt_leak", "unknown_placeholder"}
)
#: What is missing in the section is missing in most of its sentences as well.
_OF_THE_WHOLE: Final = frozenset({"no_fact", "term_not_cited"})

_MAX_SENTENCES: Final = 5
#: The characters that the search may read: 50 to 90 ms of the slowest check. A problem
#: is nearly always in one sentence, which takes a tenth of that. Each part it reads
#: counts as ten more, because a call takes time even for a single word.
_MAX_READ: Final = 5_000
_READ_BY_A_CALL: Final = 10

_SENTENCE_END: Final = re.compile(r"(?<=[。！？!?\n])(?![。！？!?\s」』）])")


@dataclass(frozen=True, slots=True)
class Passage:
    #: The AI's own words, left out of `repr` so that they cannot reach a log.
    text: str = field(repr=False)
    codes: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class Rejected:
    """Why a text may not be shown, and what a rewrite may see of it.

    `passages` are the whole text in its order, or nothing. A code that none of them has
    is about the text as a whole, or nobody knows its place.
    """

    codes: frozenset[str]
    passages: tuple[Passage, ...] = ()


def whole(text: str, codes: Collection[str]) -> Rejected:
    """For the reviewer model, which names no sentence."""
    return Rejected(frozenset(codes), (Passage(text),))


def find_vagueness(text: str) -> Rejected | None:
    """The words that fit anybody, for which a text is written again too (FR-039)."""
    return reject(text, [lambda part: {"platitude"} if find_platitudes(part) else ()])


def reject(text: str, checks: Collection[Check]) -> Rejected | None:
    """What the checks have against the text; `None` when it passed all of them."""
    found = [(check, frozenset(check(text))) for check in checks]
    codes = frozenset[str]().union(*(codes for _, codes in found))
    if not codes:
        return None
    if codes & _NEVER_SENT_BACK:
        return Rejected(codes)
    sentences = [part for part in _SENTENCE_END.split(text) if part]
    marks = _marks(sentences, found)
    groups = groupby(zip(marks, sentences, strict=True), key=lambda pair: pair[0])
    return Rejected(
        codes,
        tuple(
            Passage("".join(sentence for _, sentence in group), tuple(sorted(mark)))
            for mark, group in groups
        ),
    )


def _marks(
    sentences: Sequence[str], found: Collection[tuple[Check, frozenset[str]]]
) -> list[set[str]]:
    """The codes of each sentence: those of the fewest in a row that still have them."""
    marks: list[set[str]] = [set() for _ in sentences]
    wanted = [(check, set(codes - _OF_THE_WHOLE)) for check, codes in found]
    left = _MAX_READ
    for size in range(1, min(_MAX_SENTENCES, len(sentences)) + 1):
        starts = range(len(sentences) - size + 1)
        parts = ["".join(sentences[start : start + size]) for start in starts]
        for check, codes in wanted:
            if not codes:
                continue
            left -= sum(map(len, parts)) + _READ_BY_A_CALL * len(parts)
            if left < 0:
                return marks
            seen = [codes.intersection(check(part)) for part in parts]
            for start, here in enumerate(seen):
                for mark in marks[start : start + size]:
                    mark |= here
            codes.difference_update(*seen)
    return marks
