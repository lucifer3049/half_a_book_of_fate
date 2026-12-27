"""What the system adds to an AI text (003 T059b; FR-031, FR-038 to FR-040; R-16).

An AI text may leave out bad news or its conclusion, and it never writes about the parts
of the body. The system knows the findings, so it adds them itself: that costs no call,
and the reader gets them whatever the AI wrote. The page has a fixed text for each.
"""

from __future__ import annotations

from collections.abc import Collection, Iterable, Iterator
from dataclasses import replace
from typing import Final

from hbof.explain.application.draft import luck_context
from hbof.explain.application.models import (
    Answer,
    AnswerKind,
    Report,
    ReportKey,
    ReportSection,
    Section,
)
from hbof.explain.application.report import TOPIC_OF
from hbof.explain.domain.checks import (
    cites_conclusion,
    find_platitudes,
    uncited_in_answer,
    uncited_in_section,
)
from hbof.explain.domain.facts import Candidate, Fact, FactSheet, rule_of
from hbof.explain.domain.question import Asked
from hbof.explain.domain.reading import Topic

_BUSINESS: Final = "work.startup"
#: In the order of the report; what is said about health stands apart.
_TOPICS: Final[tuple[Topic, ...]] = ("work", "money", "love", "family")


def complete_answer(answer: Answer, asked: Asked, sheet: FactSheet) -> Answer:
    """`answer` with what the reader has to know besides its text.

    A fixed text stands alone, apart from the topics that are always open (contract,
    table of the kinds).
    """
    topics = _open_topics(answer, asked)
    text, basis = "", ()
    if answer.sections:
        text, basis = answer.sections[0].text, answer.sections[0].basis
    section = Section(
        text,
        basis,
        added_signals=_missing_in_answer(text, basis, topics - {"health"}, asked, sheet)
        if answer.kind not in (AnswerKind.SAFE_FALLBACK, AnswerKind.DECLINED)
        else (),
        health=health_of(sheet) if "health" in topics else (),
    )
    if not (text or section.added_signals or section.health):
        return answer
    reference_date, year_note = luck_context([section], sheet)
    return replace(
        answer, sections=(section,), reference_date=reference_date, year_note=year_note
    )


def _open_topics(answer: Answer, asked: Asked) -> frozenset[Topic]:
    match answer.kind:
        case (
            AnswerKind.ANSWER
            | AnswerKind.NOT_AVAILABLE
            | AnswerKind.SAFE_FALLBACK
            | AnswerKind.DECLINED
        ):
            # The AI cannot drop a topic that the words of the question name.
            return asked.topics | answer.topics
        case AnswerKind.LIMITED if answer.sections:
            return frozenset({"money"})
        case _:
            return frozenset()


def complete_report(report: Report, sheet: FactSheet) -> Report:
    sections = tuple(_complete_section(report, each, sheet) for each in report.sections)
    if report.kind is not AnswerKind.ANSWER:
        return replace(report, sections=sections)
    contents = [each.content for each in sections if each.content is not None]
    reference_date, year_note = luck_context(contents, sheet)
    return replace(
        report, sections=sections, reference_date=reference_date, year_note=year_note
    )


def _complete_section(
    report: Report, section: ReportSection, sheet: FactSheet
) -> ReportSection:
    content = section.content or Section("", ())
    if section.key is ReportKey.WELLBEING:
        content = replace(content, health=health_of(sheet))
    elif section.status in ("ok", "replaced") and report.kind is AnswerKind.ANSWER:
        added = _missing_in_section(section.key, content, sheet)
        content = replace(content, added_signals=added)
    if not (content.text or content.added_signals or content.health):
        return section
    return replace(section, content=content)


def health_of(sheet: FactSheet) -> tuple[Fact, ...]:
    """The finding on health of each chart, or why there is none (FR-040)."""
    return tuple(_conclusions("health", sheet))


def _missing_in_answer(
    text: str,
    basis: Collection[Fact],
    topics: Collection[Topic],
    asked: Asked,
    sheet: FactSheet,
) -> tuple[Fact, ...]:
    left_out = uncited_in_answer(
        text, topics=topics, asks_time=asked.asks_time, facts=sheet.facts
    )
    missing = [
        *_named(left_out, sheet),
        *_missing_conclusions(text, basis, topics, sheet, with_years=asked.asks_time),
    ]
    ordered = _in_order(missing, is_on_business=asked.is_on_business)
    if asked.asks_time:
        return ordered
    return (*ordered, *_years_to_watch(basis, topics, sheet))


def _missing_in_section(
    key: ReportKey, content: Section, sheet: FactSheet
) -> tuple[Fact, ...]:
    left_out = uncited_in_section(
        content.text, section=key.value, facts=sheet.facts, this_year=sheet.this_year
    )
    topics: list[Topic] = [TOPIC_OF[key]] if key in TOPIC_OF else []
    missing = [
        *_named(left_out, sheet),
        *_missing_conclusions(content.text, content.basis, topics, sheet),
    ]
    return _in_order(missing)


def _named(left_out: dict[str, tuple[str, ...]], sheet: FactSheet) -> Iterator[Fact]:
    ids = {fact_id for ids in left_out.values() for fact_id in ids}
    return (fact for fact in sheet.facts if fact.id in ids)


def _missing_conclusions(
    text: str,
    basis: Collection[Fact],
    topics: Collection[Topic],
    sheet: FactSheet,
    *,
    with_years: bool = False,
) -> Iterator[Fact]:
    """All findings of a topic without a conclusion; after a platitude, of every one."""
    is_vague = bool(find_platitudes(text))
    for topic in _TOPICS:
        if topic not in topics:
            continue
        if is_vague or not cites_conclusion(text, topic=topic):
            for fact in _conclusions(topic, sheet, with_years=with_years):
                if fact not in basis:
                    yield fact


def _conclusions(
    topic: Topic, sheet: FactSheet, *, with_years: bool = False
) -> Iterator[Fact]:
    """What the chart itself says about `topic`, or what it could not decide.

    What concerns the years as a whole is for a question about time.
    """
    for candidate in _candidates(sheet):
        found = [
            f for f in _findings(sheet, topic, candidate) if "year" not in f.params
        ]
        undecided = [
            Fact(item.item, "signal", candidate, {"reason": item.reason})
            for item in sheet.undetermined
            if item.candidate == candidate
            and "signal." in item.item
            and _is_about(item.item, topic)
        ]
        yield from filter(_is_natal, found if any(map(_is_natal, found)) else undecided)
        if with_years:
            yield from (f for f in (*found, *undecided) if not _is_natal(f))


def _is_natal(fact: Fact) -> bool:
    """`fact` has no year of its own."""
    return not fact.id.endswith((".years", ".years.none"))


def _years_to_watch(
    basis: Collection[Fact], topics: Collection[Topic], sheet: FactSheet
) -> Iterator[Fact]:
    """The years with something unfavourable, for whoever did not ask about time.

    Only the page knows this id: the AI never gets it.
    """
    dated = [f for f in basis if f.category == "signal" and "year" in f.params]
    for topic in _TOPICS:
        if topic not in topics or any(_is_about(fact.id, topic) for fact in dated):
            continue
        for candidate in _candidates(sheet):
            years = {
                year
                for fact in _findings(sheet, topic, candidate)
                if fact.params["direction"] in ("unfavorable", "mixed")
                and isinstance(year := fact.params.get("year"), int)
            }
            if years:
                prefix = f"{candidate}." if candidate else ""
                yield Fact(
                    f"{prefix}signal.{topic}.years.caution",
                    "signal",
                    candidate,
                    {"years": tuple(sorted(years))},
                )


def _candidates(sheet: FactSheet) -> tuple[Candidate, ...]:
    items = (*sheet.facts, *sheet.undetermined)
    return tuple(dict.fromkeys(item.candidate for item in items))


def _findings(sheet: FactSheet, topic: Topic, candidate: Candidate) -> Iterator[Fact]:
    return (
        fact
        for fact in sheet.facts
        if fact.category == "signal"
        and fact.candidate == candidate
        and _is_about(fact.id, topic)
    )


def _is_about(signal_id: str, topic: Topic) -> bool:
    return rule_of(signal_id).startswith(f"{topic}.")


def _in_order(
    facts: Iterable[Fact], *, is_on_business: bool = False
) -> tuple[Fact, ...]:
    """Each once: the chart before the years, and the years of one finding together."""
    unique = list({fact.id: fact for fact in facts}.values())
    order: dict[str, int] = {topic: place for place, topic in enumerate(_TOPICS)}
    first_seen: dict[tuple[Candidate, str], int] = {}
    for fact in unique:
        first_seen.setdefault((fact.candidate, rule_of(fact.id)), len(first_seen))

    def place(fact: Fact) -> tuple[bool, int, int]:
        rule = rule_of(fact.id)
        if isinstance(year := fact.params.get("year"), int):
            return (True, first_seen[fact.candidate, rule], year)
        if is_on_business and rule == _BUSINESS:
            return (False, -1, 0)
        return (False, order[rule.partition(".")[0]], 0)

    return tuple(sorted(unique, key=place))
