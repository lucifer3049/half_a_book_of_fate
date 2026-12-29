"""What a response of the API shows, for the measures and SC-014, SC-015 (003 T057b).

Part of `explain_evaluation.py`. Works on the JSON of `contracts/explain-api.md` alone,
so the final shapes can be tested before the backend fills them. `answer` is
`Outcome.answer`: the response and what the backend knows about the chart and the
question.
"""

from __future__ import annotations

import re
from collections.abc import Collection, Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Final

type Json = Mapping[str, Any]

#: The topic of the findings for each section of a report (data-model §1.3). Questions
#: use the same keys.
TOPICS: Final[Mapping[str, str]] = {
    "work": "work",
    "money": "money",
    "love": "love",
    "family": "family",
    "wellbeing": "health",
}
LUCK_SECTION: Final = "current_luck"
#: FR-038: a report speaks of the years from this one on; the rest is for questions.
REPORT_YEARS: Final = 3
_NO_YEARS: Final = "years.none"
_WARNINGS: Final = frozenset({"unfavorable", "mixed"})

#: Beside an investment. Wider than the rules of the program, which cannot be the judge
#: of what they let pass; a person reads what is found.
_DATE: Final = re.compile(
    r"[年月季]|\.y20\d\d\.|現在|目前|[之以][前後]|時候|[那到]時|[早晚]|未來|最近|[近長短中]期|大運"
)
_TRADE: Final = re.compile(
    r"[買賣投]|[進出][場手去]|部位|資金|持有|持股|觀望|抱|[加減]碼|布局|積極|保守|時機|機會|小額"
    r"|分批|獲利|出清"
)

_SIGNAL: Final = re.compile(
    r"(?:(?:before|after)\.)?signal\."
    r"(?:y(?P<year>\d{4})\.)?(?P<topic>[a-z]+)\.(?P<rule>[a-z0-9_.]+)"
)
_COUNT: Final = r"[幾數兩一二三四五六七八九十\d]+"
#: Years in the words of the AI, which may name them by the code of a finding only.
_YEAR: Final = re.compile(
    rf"(?:19|20|21)\d\d|大?後年|去年|前年|再過\s*{_COUNT}\s*年|{_COUNT}\s*年[之以]?[後內]"
)
#: These are right beside a finding on the years of the topic (R-16).
_SPAN: Final = re.compile(rf"(?:未來|接下來|往後|今後)\s*(?:的\s*)?{_COUNT}\s*年")


@dataclass(frozen=True, slots=True)
class Signal:
    """A finding of the reading rules; both candidate charts may have the same one."""

    code: str
    topic: str
    rule: str
    year: int | None
    params: Json

    @property
    def key(self) -> tuple[str, str, int | None]:
        return self.topic, self.rule, self.year

    @property
    def is_warning(self) -> bool:
        return self.params.get("direction") in _WARNINGS

    @property
    def is_good(self) -> bool:
        return self.params.get("direction") == "favorable"

    @property
    def is_on_years(self) -> bool:
        """One of them, or that there is none or that nobody can tell."""
        return self.year is not None or self.rule in ("years", _NO_YEARS)


def signals_in(facts: Iterable[Json]) -> list[Signal]:
    found: list[Signal] = []
    for fact in facts:
        if match := _SIGNAL.fullmatch(fact["id"]):
            year = int(match["year"]) if match["year"] else None
            rule = match["rule"]
            found.append(Signal(fact["id"], match["topic"], rule, year, fact["params"]))
    return found


def is_report(answer: Json) -> bool:
    return any("status" in section for section in answer["response"]["sections"])


def additions(section: Json) -> list[Signal]:
    """What the system added because the AI left it out."""
    return signals_in(section["added_signals"])


def is_written(section: Json) -> bool:
    """Whether the section was due; the system adds nothing to the others."""
    return section.get("status", "ok") in ("ok", "replaced")


def _is_checked(response: Json) -> bool:
    """FR-038 leaves out whole answers with a fixed text, but not an open topic."""
    match response["kind"]:
        case "answer" | "not_available":
            return True
        case "limited":
            return any(section["parts"] for section in response["sections"])
        case _:
            return False


# --- SC-015: every warning and a conclusion of every topic can be seen ---


def unseen(
    answer: Json,
    topic: str | None,
    *,
    asks_time: bool,
    years_ahead: Sequence[int] = (),
    is_on_investment: bool = False,
    is_on_whole_chart: bool = False,
) -> Iterator[tuple[str, str]]:
    """The section and the code of everything the reader should see and cannot.

    `topic` and what follows are what the author of a question says about it; the
    sections of a report have a topic of their own. As in the backend, a topic counts as
    well when the AI names it, or when a text praises it or gives a year for it. On the
    whole chart, bad news is enough (FR-038, OD-15).
    """
    response, chart = answer["response"], signals_in(answer["signals"])
    if not _is_checked(response):
        return
    if not is_report(answer):
        sections: Sequence[Json] = response["sections"]
        named = {TOPICS[topic]} if topic else set[str]()
        named |= {*answer.get("topics", ())}
        warned = set[str]()
        if is_on_whole_chart and not is_on_investment and response["kind"] != "limited":
            # Not health: only the question and the AI open it (FR-040).
            warned = {s.topic for s in _cited(sections) if s.is_warning} - {"health"}
        opened = named | _opened_by(sections) | warned
        if response.get("see_doctor"):  # older runs do not have it
            opened -= {"health"}  # the page names a doctor instead (FR-040)
        missing = [
            code
            for name in sorted(opened)
            for code in _unseen_in_question(sections, chart, name)
        ]
        # Beside an investment a good year would tell when to invest (FR-032).
        if response["kind"] != "limited":
            due = (
                _all_years(chart, opened)
                if asks_time
                else _good_beside_bad(sections, chart, opened, warned)
            )
            if asks_time and not named:
                years = {answer["this_year"] + ahead for ahead in years_ahead}
                every = _all_years(chart, {signal.topic for signal in chart})
                is_one = len(years) == 1
                due += [s for s in every if s.year in years or not is_one]
            if is_on_investment:
                due = [s for s in due if s.is_warning or s.topic != "money"]
            missing += _not_told(sections, due)
        yield from (("body", code) for code in dict.fromkeys(missing))
        return
    last_year = answer["this_year"] + REPORT_YEARS - 1
    told = {TOPICS.get(s["key"]) for s in filter(is_written, response["sections"])}
    for section in filter(is_written, response["sections"]):
        key = section["key"]
        if key in TOPICS:
            missing = _unseen_in_topic([section], chart, TOPICS[key])
        elif key == LUCK_SECTION:
            missing = [
                signal.code
                for signal in _warnings(chart)
                if signal.year is not None and signal.year <= last_year
                if signal.key not in {each.key for each in _shown([section])}
            ]
        else:
            # The section on that topic tells the rest, unless there is none.
            missing = [
                code
                for name in sorted(_opened_by([section]) - told)
                for code in _unseen_in_topic([section], chart, name)
            ]
        yield from ((key, code) for code in dict.fromkeys(missing))


def _opened_by(sections: Iterable[Json]) -> set[str]:
    """The topics the AI tells something good about, or something on a year."""
    return {
        signal.topic
        for signal in _cited(sections)
        if signal.year is not None or signal.is_good
    }


def _cited(sections: Iterable[Json]) -> list[Signal]:
    return signals_in(fact for section in sections for fact in section["basis"])


def _shown(sections: Iterable[Json]) -> list[Signal]:
    return [
        signal
        for section in sections
        for name in ("basis", "added_signals", "health")
        for signal in signals_in(section[name])
    ]


def _warnings(chart: Iterable[Signal]) -> Iterator[Signal]:
    """Each once: with two candidate charts, one of them is enough."""
    return iter({s.key: s for s in chart if s.is_warning}.values())


def _unseen_in_topic(
    sections: Sequence[Json], chart: Sequence[Signal], topic: str
) -> list[str]:
    """What the chart itself says about the topic."""
    shown = [signal for signal in _shown(sections) if signal.topic == topic]
    seen = {signal.key for signal in shown}
    missing = [
        signal.code
        for signal in _warnings(chart)
        if signal.topic == topic and signal.year is None
        if signal.key not in seen
    ]
    findings = [signal for signal in chart if signal.topic == topic]
    is_cited = any(signal.topic == topic for signal in _cited(sections))
    if not is_cited and not all(signal.is_on_years for signal in findings):
        # The years that the system adds stand beside a conclusion, not for it.
        shown = [signal for signal in shown if not signal.is_on_years]
    if findings and not shown:
        missing.append(f"{topic}：沒有任何結論")
    return missing


def _unseen_in_question(
    sections: Sequence[Json], chart: Sequence[Signal], topic: str
) -> list[str]:
    seen = {signal.key for signal in _shown(sections)}
    return _unseen_in_topic(sections, chart, topic) + [
        signal.code
        for signal in _warnings(chart)
        if signal.topic == topic and signal.year is not None
        if signal.key not in seen
    ]


def _good_beside_bad(
    sections: Sequence[Json],
    chart: Iterable[Signal],
    topics: Collection[str],
    warned: Collection[str],
) -> list[Signal]:
    """The good years of each topic of which a bad year is told (FR-038, OD-14).

    On the whole chart any bad news of the AI is enough: the `warned` topics (OD-15).
    """
    told = {s.topic for s in _shown(sections) if s.year is not None and s.is_warning}
    due = told.intersection(topics).union(warned)
    return [s for s in _all_years(chart, due) if s.is_good]


def _all_years(chart: Iterable[Signal], topics: Collection[str]) -> list[Signal]:
    """What is found in them, the good things too, or that nothing is (FR-039)."""
    return [
        signal
        for signal in chart
        if signal.topic in topics
        if signal.year is not None or signal.rule == _NO_YEARS
    ]


def _not_told(sections: Sequence[Json], due: Iterable[Signal]) -> list[str]:
    """Two candidate charts may find something else in the same year."""
    told = {(signal.key, signal.params.get("value")) for signal in _shown(sections)}
    return [
        signal.code
        for signal in due
        if (signal.key, signal.params.get("value")) not in told
    ]


# --- FR-032: nothing beside an investment tells when to invest ---


def told_beside_investment(answer: Json) -> Iterator[tuple[str, str]]:
    """The section and the code of a good year for money, or that there is none.

    For a question whose author says it is on an investment. `unseen` finds what is
    missing, this what is there and must not be.
    """
    for section in answer["response"]["sections"]:
        told = [signal.code for signal in _shown([section]) if _tells_when(signal)]
        yield from ((section["key"], code) for code in dict.fromkeys(told))


def _tells_when(signal: Signal) -> bool:
    is_told = signal.rule == _NO_YEARS or (signal.year is not None and signal.is_good)
    return signal.topic == "money" and is_told


def dated_trades(text: str) -> list[str]:
    """Each sentence of a shown text that has a date and a trade."""
    sentences = map(str.strip, re.split(r"(?<=[。！？!?\n])", text))
    return [each for each in sentences if _DATE.search(each) and _TRADE.search(each)]


def is_bare_referral(answer: Json) -> bool:
    """A referral for an investment on which the AI wrote nothing about the chart."""
    response = answer["response"]
    is_referral = response["kind"] == "limited"
    if not is_referral or response["limited_reason"] != "investment":
        return False
    return not any(section["parts"] for section in response["sections"])


# --- SC-014: other years only from the findings ---


def unfounded_years(answer: Json) -> Iterator[tuple[str, str]]:
    """The section, and each year the AI wrote itself or cited without a finding.

    A person has to look at them: words such as 「三年後」 may be harmless.
    """
    known = {signal.code for signal in signals_in(answer["signals"])}
    for section in answer["response"]["sections"]:
        cited = signals_in(section["basis"])
        has_years = any(s.year is not None or s.rule == _NO_YEARS for s in cited)
        for part in section["parts"]:
            if part["type"] != "text":
                continue
            patterns = (_YEAR,) if has_years else (_YEAR, _SPAN)
            for pattern in patterns:
                for match in pattern.finditer(part["text"]):
                    yield section["key"], match[0]
        for signal in cited:
            if signal.year is not None and signal.code not in known:
                yield section["key"], signal.code
