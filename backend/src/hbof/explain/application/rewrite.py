"""What a rewrite gets to see of the text it replaces (003 T052; research R-16).

With the codes alone the AI wrote a whole new text, which often failed another check. So
it gets its own text back with the sentences that failed, to change only those.
"""

from __future__ import annotations

import re
from bisect import bisect_right
from collections.abc import Callable, Collection, Mapping, Sequence
from dataclasses import dataclass, field
from itertools import accumulate, groupby
from types import MappingProxyType
from typing import Final

from hbof.explain.domain.checks import find_platitudes

#: The codes of what is wrong with a text, or with a part of it.
type Check = Callable[[str], Collection[str]]
#: Whether a sentence is where a problem of the whole text can be mended.
type Place = Callable[[str], bool]

#: Such a text did not follow the rules at all, or cites what does not exist.
_NEVER_SENT_BACK: Final = frozenset(
    {"structure", "too_long", "prompt_leak", "unknown_placeholder"}
)
#: What is missing in the section is missing in most of its sentences as well, so a
#: search finds no place for it.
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

    @property
    def is_located(self) -> bool:
        """Whether every code has its passage, so that only those need new words."""
        return self.codes <= {code for part in self.passages for code in part.codes}


def find_vagueness(text: str) -> Rejected | None:
    """The words that fit anybody, for which a text is written again too (FR-039)."""
    return reject(text, [lambda part: {"platitude"} if find_platitudes(part) else ()])


def reject(
    text: str,
    checks: Collection[Check],
    places: Mapping[str, Place] = MappingProxyType({}),
) -> Rejected | None:
    """What the checks have against the text; `None` when it passed all of them.

    `places` are for codes that a search cannot place.
    """
    found = [(check, frozenset(check(text))) for check in checks]
    codes = frozenset[str]().union(*(codes for _, codes in found))
    if not codes:
        return None
    if codes & _NEVER_SENT_BACK:
        return Rejected(codes)
    sentences = sentences_of(text)
    marks = _marks(sentences, found)
    for code in codes & places.keys():
        for mark, sentence in zip(marks, sentences, strict=True):
            if places[code](sentence):
                mark.add(code)
    return Rejected(codes, _passages(sentences, marks))


def mark_quotes(
    text: str,
    quotes: Mapping[str, Collection[str]],
    show: Callable[[str], str] = str,
) -> Rejected:
    """For the reviewer model: its codes, each with the words it objects to.

    It read the text as `show` gives it, with names in place of the placeholders.
    Words that are not in the text mark nothing; the code still counts.
    """
    sentences = sentences_of(text)
    shown = [_letters(show(sentence)) for sentence in sentences]
    ends = list(accumulate(map(len, shown)))
    marks: list[set[str]] = [set() for _ in sentences]
    for code, words in quotes.items():
        for quote in filter(None, map(_letters, words)):
            for found in re.finditer(re.escape(quote), "".join(shown)):
                first = bisect_right(ends, found.start())
                last = bisect_right(ends, found.end() - 1)
                for mark in marks[first : last + 1]:
                    mark.add(code)
    return Rejected(frozenset(quotes), _passages(sentences, marks))


def _letters(text: str) -> str:
    """A copy by the model may differ in marks and spaces."""
    return re.sub(r"\W+", "", text)


def sentences_of(text: str) -> list[str]:
    """Together they are the text; a line counts as one too."""
    return [part for part in _SENTENCE_END.split(text) if part]


def _passages(
    sentences: Sequence[str], marks: Sequence[set[str]]
) -> tuple[Passage, ...]:
    """Neighbours with the same codes are one passage."""
    groups = groupby(zip(marks, sentences, strict=True), key=lambda pair: pair[0])
    return tuple(
        Passage("".join(sentence for _, sentence in group), tuple(sorted(mark)))
        for mark, group in groups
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
