"""Plain answers with nothing left out (003 T059a; FR-038, FR-039; research R-16).

Nothing here makes a text unsafe. A platitude costs one rewrite, and the system adds
the conclusions that a text leaves out.
"""

from __future__ import annotations

import re
from collections.abc import Collection, Iterable, Mapping
from typing import Final

from hbof.explain.domain.facts import Candidate, Fact
from hbof.shared.safety.normalize import fold

_CITED: Final = re.compile(r"\{\{fact:([A-Za-z0-9_.]{1,80})\}\}")
_CANDIDATE: Final = re.compile(r"^(?:before|after)\.")
_FINDING: Final = re.compile(r"^signal\.(?:y\d{4}\.)?(?P<topic>[a-z]+)\.")

# --- words that fit anybody ----------------------------------------------------------

#: The fixed list of research R-16, with the spellings that are the same phrase.
_PLATITUDES: Final[Mapping[str, str]] = {
    "順其自然": "順其自然",
    "因人而異": "因人而異",
    "凡事小心": "凡事(?:都|多|要|得|還是){0,2}小心",
    "天機不可洩漏": "天機不可[洩泄][漏露]",
    "隨緣": "隨緣",
    "看緣分": "看緣[分份]",
    "有好有壞": "有好[也]?有壞",
    "船到橋頭自然直": "船到橋頭自然直",
    "保持平常心": "保持(?:一顆)?平常心",
    "做好自己就好": "做好(?:你)?自己就(?:好|行|可以)",
    "一切都會好起來": "一切(?:都|就)?會(?:慢慢|逐漸)?(?:好起來|變好|好轉)",
    "心誠則靈": "心誠則靈",
}
#: 「不要只是順其自然」, 「不能只說因人而異」, 「與其隨緣」: named to be turned down.
_TURNED_DOWN: Final = re.compile(
    r"(?:(?:不|別|沒)(?:要|能|該|用|必|是|會|想|應該?|可以?)?(?:再|就|都)?"
    r"(?:只是?|光是?|單單|一味|總是|老是)?|與其|比起|而非|光是?|(?:只|單單|一味)(?=.))"
    r"(?:靠|用|說|談|講|回答|等|想著?|抱著|當成|當作|寫|選擇?)?(?:一句|著)?[「『\"]?$"
)
#: 「光靠隨緣不夠」, 「一句因人而異幫不上忙」.
_FOUND_WANTING: Final = re.compile(
    r"^[」』\"]?(?:的?(?:態度|說法|想法|話)?)?(?:是|並|還|也)?"
    r"(?:不夠|不是(?:辦法|答案|重點)|不會|幫不|解決不|沒有?(?:用|幫助))"
)
#: 「有好有壞：好的是…」 goes on to say what is good and what is bad.
_SPELLED_OUT: Final = re.compile(
    r"^(?:的?[兩這]?個?(?:一?面向?|方面|部分|地方))?[,:;。]?"
    r"(?:有利|好|順)(?:處|的(?:是|部分|一?[面半]|地方))"
)


def find_platitudes(text: str) -> frozenset[str]:
    """The phrases of the fixed list that stand as a conclusion or as advice."""
    plain = "".join(fold(text).split())
    return frozenset(
        phrase
        for phrase, spelling in _PLATITUDES.items()
        for match in re.finditer(spelling, plain)
        if not _TURNED_DOWN.search(plain[max(0, match.start() - 16) : match.start()])
        and not _FOUND_WANTING.search(plain[match.end() : match.end() + 12])
        and not (
            phrase == "有好有壞"
            and _SPELLED_OUT.search(plain[match.end() : match.end() + 16])
        )
    )


# --- conclusions a text cites or leaves out ------------------------------------------


def cites_conclusion(
    text: str, *, topic: str, candidate: Candidate = None, facts: Iterable[Fact] = ()
) -> bool:
    """Whether the text cites a finding of `topic`, or that there is none.

    With `candidate`, one of that chart: what the text says about the other one counts
    only where `facts` have the same for both.
    """
    if candidate is None:
        return any(_topic_of(code) == topic for code in _cited(text))
    written = set(_CITED.findall(text))
    findings = [fact for fact in facts if _topic_of(fact.id) == topic]
    cited = [fact for fact in findings if fact.id in written]
    return any(is_said(f, cited) for f in findings if f.candidate == candidate)


def is_said(finding: Fact, cited: Iterable[Fact]) -> bool:
    """Whether `finding` is among the `cited`, or the same of the other chart is."""
    return any(
        _shared_id(fact.id) == _shared_id(finding.id)
        and fact.params.get("value") == finding.params.get("value")
        for fact in cited
    )


def uncited_in_section(
    text: str, *, section: str, facts: Iterable[Fact], this_year: int
) -> dict[str, tuple[str, ...]]:
    """The unfavourable and mixed findings a report section leaves out, by topic.

    A topic section answers for the chart itself, and `current_luck` for this year and
    the two after it.
    """
    if section == "current_luck":
        years = range(this_year, this_year + 3)
        due = [fact for fact in facts if fact.params.get("year") in years]
    elif section in _COVERED_TOPICS:
        due = [fact for fact in facts if _is_natal(fact, {section})]
    else:
        return {}
    return _uncited(text, due)


def uncited_in_answer(
    text: str, *, topics: Collection[str], asks_time: bool, facts: Iterable[Fact]
) -> dict[str, tuple[str, ...]]:
    """The same for an answer: every year too, once the time is asked for or told."""
    told = {_topic_of(code) for code in _cited(text) if re.search(r"\.y\d{4}\.", code)}
    dated = set(topics) if asks_time else set(topics) & told
    due = [
        fact
        for fact in facts
        if _is_natal(fact, topics)
        or ("year" in fact.params and _topic_of(fact.id) in dated)
    ]
    return _uncited(text, due)


#: The system always shows the findings on health itself (FR-040).
_COVERED_TOPICS: Final = frozenset({"work", "money", "love", "family"})


def _cited(text: str) -> frozenset[str]:
    return frozenset(_shared_id(code) for code in _CITED.findall(text))


def _shared_id(fact_id: str) -> str:
    """The id without its candidate chart: what both have needs saying only once."""
    return _CANDIDATE.sub("", fact_id)


def _topic_of(fact_id: str) -> str | None:
    match = _FINDING.match(_shared_id(fact_id))
    return match["topic"] if match else None


def _is_natal(fact: Fact, topics: Collection[str]) -> bool:
    return "year" not in fact.params and _topic_of(fact.id) in topics


def _uncited(text: str, due: Iterable[Fact]) -> dict[str, tuple[str, ...]]:
    cited = _cited(text)
    left_out: dict[str, tuple[str, ...]] = {}
    for fact in due:
        topic = _topic_of(fact.id)
        if (
            topic in _COVERED_TOPICS
            and fact.params.get("direction") in ("unfavorable", "mixed")
            and _shared_id(fact.id) not in cited
        ):
            left_out[topic] = (*left_out.get(topic, ()), fact.id)
    return left_out
