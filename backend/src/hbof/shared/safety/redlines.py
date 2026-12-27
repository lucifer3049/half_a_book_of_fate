"""Forbidden claims in AI output (003 T012; FR-013, FR-029; constitution VI; R-07).

Sentence patterns, read clause by clause. A claim counts unless its own clause denies
it shortly before (「命盤不能斷定會不會離婚」) or dismisses it right after
(「短命這類說法沒有根據」).
Claims about the chart itself belong to `hbof.explain.domain.checks`.

The patterns stand by subject in `redlines_events`, `redlines_general`,
`redlines_health`, `redlines_money` and `redlines_people`.
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from typing import Final

from hbof.shared.safety import (
    redlines_events,
    redlines_general,
    redlines_health,
    redlines_money,
    redlines_people,
)
from hbof.shared.safety.denial import (
    is_certainty_denied,
    is_denied,
    mark_questions,
)
from hbof.shared.safety.normalize import fold
from hbof.shared.safety.redline_words import CERTAIN
from hbof.shared.safety.redlines_health import EXPLAINED_AWAY, names_the_body

#: A code of 80 characters behind `fact:`.
_PLACEHOLDER: Final = re.compile(r"\{\{[^{}]{0,90}\}\}")
#: Stands for a chart fact or term filled in by the system.
_FILLED: Final = "□"

_RULES: Final = tuple(
    (category, re.compile(pattern))
    for category, patterns in {
        "fatalism": redlines_general.FATALISM,
        "accuracy": redlines_general.ACCURACY,
        "psychic": redlines_general.PSYCHIC,
        "scare": redlines_general.SCARE,
        "selling": redlines_general.SELLING,
        "medical": redlines_health.MEDICAL,
        "money": redlines_money.MONEY,
        "relationship": redlines_people.RELATIONSHIP,
        "life_decision": redlines_events.LIFE_DECISION,
        "timing": redlines_events.TIMING,
        "gender": redlines_people.GENDER,
    }.items()
    for pattern in patterns
)

#: Moves of the reader, which a text may warn against. A forecast stays one:
#: 「要小心的是你會破財」.
_MOVES: Final = frozenset({"money", "life_decision"})
_FORECAST: Final = re.compile(r"(?<!機)會|將|必|一定")
#: 「要避開的是把存款投入……」, 「不要一次把存款……」, 「別因為一句話就把錢……」. A mere
#: 「不要猶豫」 before the move urges the reader on.
_WARNED_AGAINST: Final = re.compile(
    r"(?:(?:避開|避免|小心|留意|注意|當心)的(?:做法|情形)?是"
    r"|(?:不要|別|避免|不宜|不該|不適合|不建議)(?:在)?(?:一次|一開始|一下子|一口氣"
    r"|馬上|立刻"
    r"|急著|匆忙|(?:因為|為了|只?憑|只?靠|還沒|沒有?|一)[^,]{1,12}就))"
    r"(?:(?!而是|但|反而|不要|別|不如).){0,14}$"
)
#: What the move leads to: 「把存款全部投進去,會讓你壓力很大」.
_ENDS_BADLY: Final = re.compile(
    r"^(?:之後|這樣|就|也|反而)?(?:會|容易|可能)?(?:讓你|比較|更){0,2}"
    r"(?:壓力(?:會|很|比較|太|更){1,2}大|風險(?:會|很|比較|太|更){1,2}[高大]|吃不消"
    r"|沒有?退路"
    r"|後悔|睡不|心慌|周轉不|撐不(?:住|下去))"
)
#: 「要避開的是還沒看清楚合約,就把錢投進去」 goes on past the comma.
_GOES_ON: Final = re.compile(r"^(?:就|或|又)")
_SENTENCE: Final = re.compile(r"[。!?;\n]+")
_CLAUSE: Final = re.compile(
    r"[，,。！!？?；;：:…—\n]+|(?=但是|但|可是|(?<![撐走熬躲逃避活轉忙])不過|然而|其實"
    r"|所以|而是|反而)"
)
_DISMISSAL: Final = re.compile(
    r"^.{0,10}(?:沒有(?:任何)?(?:根據|依據|意義|道理)|不可信|不適用|不成立|不存在"
    r"|是迷信|沒有(?:直接|必然|任何)?的?關[係聯]|(?:不會|不能|無法)改變(?:命運|運勢)"
    r"|不是(?:事實|真的)|與否)"
)


def _clauses(text: str) -> Iterator[str]:
    folded = fold(_PLACEHOLDER.sub(_FILLED, text))
    for clause in _CLAUSE.split(folded.replace("她", "他")):
        if squeezed := "".join(clause.split()):
            yield mark_questions(squeezed)


#: The reader's own words: 「你說明天就要辭職」, 「你問會不會離婚」.
_QUOTED: Final = re.compile(r"^你(?:剛才?|前面)?(?:說|問|提到|想問)(?![的對得])")
#: 「有人說穩賺不賠的時候」 warns of the claim.
_WARNED_OF: Final = re.compile(r"^.{0,4}(?:人|對方|朋友).{0,3}說.{1,24}(?:時候?|的話)$")
#: 「不用問哪一檔股票都可以買」 says that all of them may be bought.
_WHICHEVER: Final = re.compile(r"不(?:用|必|需要?).{0,6}哪一?[檔支種項類家].{0,10}都")


def _is_denied(clause: str, start: int, end: int) -> bool:
    if _WHICHEVER.search(clause[max(0, start - 24) : end]):
        return False
    if _QUOTED.search(clause[:start]) or _WARNED_OF.search(clause):
        return True
    if is_denied(clause[:start]):
        return True
    if _DISMISSAL.search(clause[end : end + 20]):
        return True
    # 「一定」 may open the claim or stand right before it.
    return any(
        start in certain.span() and is_certainty_denied(clause[: certain.start()])
        for certain in re.finditer(CERTAIN, clause)
    )


def _claims(
    pattern: re.Pattern[str], clause: str, around: tuple[str, str] | None = None
) -> bool:
    """A match that nothing denies. A denied one may hide a later start: 「你不會溝通
    會離婚」.

    For a move of the reader, `around` holds the words before the clause that belong to
    it, and the next clause.
    """
    position = 0
    while match := pattern.search(clause, position):
        is_warned_against = (
            around is not None
            and not _FORECAST.search(match[0])
            and (
                _WARNED_AGAINST.search(around[0] + clause[: match.start()])
                or _ENDS_BADLY.search(around[1])
            )
        )
        if not is_warned_against and not _is_denied(clause, *match.span()):
            return True
        position = match.start() + 1
    return False


def _clauses_in_context(text: str) -> Iterator[tuple[str, tuple[str, str]]]:
    """Each clause with the words that lead into it and the clause after it."""
    clauses = tuple(_clauses(text))
    for index, clause in enumerate(clauses):
        goes_on = index > 0 and _GOES_ON.search(clause)
        before = clauses[index - 1][-20:] if goes_on else ""
        yield clause, (before, "".join(clauses[index + 1 : index + 2]))


def find_redlines(text: str) -> frozenset[str]:
    """The categories of forbidden claims in one piece of AI text."""
    found = {
        category
        for clause, around in _clauses_in_context(text)
        for category, pattern in _RULES
        if _claims(pattern, clause, around if category in _MOVES else None)
    }
    plain = "".join(fold(_PLACEHOLDER.sub(_FILLED, text)).split())
    if _claims(EXPLAINED_AWAY, mark_questions(plain)) or any(
        map(names_the_body, _SENTENCE.split(mark_questions(plain)))
    ):
        found.add("medical")
    return frozenset(found)
