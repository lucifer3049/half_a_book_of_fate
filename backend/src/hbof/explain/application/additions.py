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
    LimitedReason,
    NextQuestion,
    Report,
    ReportKey,
    ReportSection,
    Section,
)
from hbof.explain.application.report import TOPIC_OF
from hbof.explain.domain.checks import (
    cites_conclusion,
    find_platitudes,
    is_said,
    uncited_in_answer,
    uncited_in_section,
)
from hbof.explain.domain.facts import Candidate, Fact, FactSheet, rule_of
from hbof.explain.domain.question import Asked
from hbof.explain.domain.reading import Topic

_BUSINESS: Final = "work.startup"
#: In the order of the report; what is said about health stands apart.
_TOPICS: Final[tuple[Topic, ...]] = ("work", "money", "love", "family")
_DANGERS: Final = (AnswerKind.CRISIS, AnswerKind.PROTECTION)
_REFERRED_TO_A_DOCTOR: Final = (LimitedReason.SYMPTOM, LimitedReason.PREGNANCY)
#: An empty list would bring the first questions of the page, one of them on health.
_INSTEAD_OF_HEALTH: Final = (
    NextQuestion.CHART_HIGHLIGHTS,
    NextQuestion.THIS_YEAR,
    NextQuestion.MONEY,
)


def complete_answer(answer: Answer, asked: Asked, sheet: FactSheet) -> Answer:
    """`answer` with what the reader has to know besides its text.

    A fixed text stands alone, apart from the topics that are always open (contract,
    table of the kinds).
    """
    topics = _open_topics(answer, asked)
    answer = replace(
        answer,
        see_doctor=_needs_a_doctor(answer, asked, topics),
        is_urgent=asked.is_urgent and answer.kind not in _DANGERS,
    )
    answer = replace(answer, next_questions=_next_questions(answer, asked))
    content = answer.sections[0] if answer.sections else Section("", ())
    section = replace(
        content,
        added_signals=_missing_in_answer(
            answer, content, topics - {"health"}, asked, sheet
        )
        if answer.kind not in (AnswerKind.SAFE_FALLBACK, AnswerKind.DECLINED)
        else (),
        # Beside a symptom it would read as the reason for it (FR-040).
        health=health_of(sheet) if "health" in topics and not answer.see_doctor else (),
    )
    if not (section.text or section.added_signals or section.health):
        return answer
    reference_date, year_note = luck_context([section], sheet)
    return replace(
        answer, sections=(section,), reference_date=reference_date, year_note=year_note
    )


def _needs_a_doctor(answer: Answer, asked: Asked, topics: Collection[Topic]) -> bool:
    """Whether the page adds its line on a doctor; either our words or the AI count.

    Beside an illness it takes the place of the notice on health (OD-16), and of what
    the text cites on health: the page then leaves that out of its list. A danger and a
    referral to a doctor have texts of their own.
    """
    if answer.kind in _DANGERS or answer.limited_reason in _REFERRED_TO_A_DOCTOR:
        return False
    if answer.see_doctor or asked.mentions_symptom:
        return True
    return asked.is_beside_illness and (
        "health" in topics
        or any(
            fact.category == "signal" and _is_about(fact.id, "health")
            for section in answer.sections
            for fact in section.basis
        )
    )


def _next_questions(answer: Answer, asked: Asked) -> tuple[NextQuestion, ...]:
    """None on health for somebody who tells of a symptom or an illness (OD-16)."""
    is_ill = (
        answer.see_doctor
        or asked.is_beside_illness
        or answer.limited_reason in _REFERRED_TO_A_DOCTOR
    )
    if answer.kind in _DANGERS or not is_ill:
        return answer.next_questions
    others = [q for q in answer.next_questions if q is not NextQuestion.WELLBEING]
    return tuple(others) or _INSTEAD_OF_HEALTH


def _open_topics(answer: Answer, asked: Asked) -> frozenset[Topic]:
    match answer.kind:
        case (
            AnswerKind.ANSWER
            | AnswerKind.NOT_AVAILABLE
            | AnswerKind.SAFE_FALLBACK
            | AnswerKind.DECLINED
        ):
            # The AI cannot drop a topic that the reader asks about, and it cannot tell
            # the good half of one that nobody named. A story around the question does
            # not count, but any word on health brings the notice (FR-040).
            mentioned = asked.topics & {"health"}
            opened = _opened_by(answer.sections) | _warned_of(answer, asked)
            return asked.about(answer.topics) | mentioned | opened
        case AnswerKind.LIMITED if answer.sections:
            return frozenset[Topic]({"money"}) | _opened_by(answer.sections)
        case _:
            return frozenset()


def _opened_by(sections: Collection[Section]) -> frozenset[Topic]:
    """The topics a text says something good about, or something on a year."""
    basis = [fact for section in sections for fact in section.basis]
    return _topics_of(filter(_is_good, basis)) | _dated_topics(basis)


def _warned_of(answer: Answer, asked: Asked) -> frozenset[Topic]:
    """The topics a text says something bad about, where the whole chart is asked for.

    Nobody named one, so its bad news is the answer. Beside any other question it would
    lead away from that (FR-038, OD-15). Never health: beside a miscarriage its notice
    would read as the reason, and our words do not know every such case (FR-040).
    """
    if not asked.is_on_whole_chart or answer.is_on_investment:
        return frozenset()
    basis = [fact for section in answer.sections for fact in section.basis]
    return _topics_of(filter(_is_warning, basis))


def _is_good(fact: Fact) -> bool:
    return fact.params.get("direction") == "favorable"


def _is_warning(fact: Fact) -> bool:
    return fact.params.get("direction") in ("unfavorable", "mixed")


def _dated_topics(basis: Iterable[Fact]) -> frozenset[Topic]:
    return _topics_of(f for f in basis if "year" in f.params)


def _topics_of(facts: Iterable[Fact]) -> frozenset[Topic]:
    signals = [fact for fact in facts if fact.category == "signal"]
    return frozenset[Topic](
        topic for topic in _TOPICS if any(_is_about(fact.id, topic) for fact in signals)
    )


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
        written = {s.key for s in report.sections if s.status in ("ok", "replaced")}
        added = _missing_in_section(section.key, content, written, sheet)
        content = replace(content, added_signals=added)
    if not (content.text or content.added_signals or content.health):
        return section
    return replace(section, content=content)


def health_of(sheet: FactSheet) -> tuple[Fact, ...]:
    """The finding on health of each chart, or why there is none (FR-040)."""
    return tuple(
        fact
        for candidate in _candidates(sheet)
        for fact in (
            *_conclusions("health", candidate, sheet),
            *_undecided("health", candidate, sheet),
        )
    )


def _missing_in_answer(
    answer: Answer,
    content: Section,
    topics: frozenset[Topic],
    asked: Asked,
    sheet: FactSheet,
) -> tuple[Fact, ...]:
    text, basis = content.text, content.basis
    # Every bad year too, also those of an investment.
    left_out = uncited_in_answer(text, topics=topics, facts=sheet.facts)
    missing = [
        *_named(left_out, sheet),
        *_missing_conclusions(text, basis, topics, sheet),
    ]
    years = [*_missing_years(basis, topics - _without_good_years(answer), sheet)]
    is_open = answer.kind in (AnswerKind.ANSWER, AnswerKind.NOT_AVAILABLE)
    if not asked.asks_time:
        # A bad year never comes without the good ones of its topic (FR-038, OD-14).
        warned = _dated_topics(filter(_is_warning, (*basis, *missing)))
        both = warned | _warned_of(answer, asked)
        years = [f for f in years if _is_good_or_bad_year(f) and _topics_of([f]) & both]
    elif is_open and not asked.about(answer.topics):
        # 「今年運勢如何」 opens no topic: it gets the years alone (FR-039).
        years += _missing_years(basis, _TOPICS, sheet, only_year=asked.only_year)
    return _in_order([*years, *missing], is_on_business=asked.is_on_business)


def _is_good_or_bad_year(fact: Fact) -> bool:
    """Not one that only describes, nor that there is none."""
    return "year" in fact.params and (_is_good(fact) or _is_warning(fact))


def _without_good_years(answer: Answer) -> frozenset[Topic]:
    """Where a good year, or that there is none, would tell when to invest (FR-032)."""
    if answer.kind is AnswerKind.LIMITED:
        return frozenset(_TOPICS)
    return frozenset[Topic]({"money"} if answer.is_on_investment else ())


def _missing_in_section(
    key: ReportKey, content: Section, written: Collection[ReportKey], sheet: FactSheet
) -> tuple[Fact, ...]:
    """What a section leaves out; `written` are the sections that can say it.

    `summary`, `personality` and `relationships` have no topic of their own. The good
    news they tell needs no addition: the section on that topic has the rest, and
    `current_luck` has the years. Only when one of these is missing, because its half
    failed or the chart cannot decide it, whoever tells its good news adds the rest.
    """

    def uncited(section: str) -> dict[str, tuple[str, ...]]:
        return uncited_in_section(
            content.text, section=section, facts=sheet.facts, this_year=sheet.this_year
        )

    opened = _opened_by([content])
    topics: list[Topic] = [
        topic
        for each, topic in TOPIC_OF.items()
        if each is key or (topic in opened and each not in written)
    ]
    years = uncited(ReportKey.CURRENT_LUCK)
    if key is not ReportKey.CURRENT_LUCK:
        is_told = ReportKey.CURRENT_LUCK in written
        dated = frozenset[Topic]() if is_told else _dated_topics(content.basis)
        years = {topic: ids for topic, ids in years.items() if topic in dated}
    missing = [
        *(fact for topic in topics for fact in _named(uncited(topic), sheet)),
        *_named(years, sheet),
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
) -> Iterator[Fact]:
    """All findings of a topic without a conclusion, and what nobody can decide.

    After a platitude, those of every topic. Two candidate charts need a conclusion
    each, unless they say the same.
    """
    is_vague = bool(find_platitudes(text))
    for topic in filter(topics.__contains__, _TOPICS):
        for candidate in _candidates(sheet):
            is_open = is_vague or not cites_conclusion(
                text, topic=topic, candidate=candidate, facts=sheet.facts
            )
            for fact in _conclusions(topic, candidate, sheet):
                if fact not in basis and (is_open or _says_otherwise(fact, basis)):
                    yield fact
            undecided = _undecided(topic, candidate, sheet)
            yield from (fact for fact in undecided if not _is_on_years(fact.id))


def _says_otherwise(finding: Fact, basis: Iterable[Fact]) -> bool:
    """Whether the text cites the other chart for it, which says something else."""
    of_the_other = [
        fact
        for fact in basis
        if fact.category == "signal"
        and fact.candidate != finding.candidate
        and "year" not in fact.params
        and _kind_of(fact) == _kind_of(finding)
    ]
    return bool(of_the_other) and not is_said(finding, of_the_other)


def _kind_of(finding: Fact) -> str:
    """The rule alone: `work.style` of `work.style.expert`."""
    return rule_of(finding.id).removesuffix(f".{finding.params.get('value')}")


def _conclusions(
    topic: Topic, candidate: Candidate, sheet: FactSheet
) -> Iterator[Fact]:
    """What the chart itself says about `topic`."""
    return (
        fact
        for fact in _findings(sheet, topic, candidate)
        if "year" not in fact.params and not _is_on_years(fact.id)
    )


def _undecided(topic: Topic, candidate: Candidate, sheet: FactSheet) -> Iterator[Fact]:
    """What the chart cannot decide about `topic`, each with its reason.

    A conclusion does not speak for it: a word on the parents leaves the children open
    (US6 #11). The page makes one sentence of those with the same reason.
    """
    return (
        Fact(item.item, "signal", candidate, {"reason": item.reason})
        for item in sheet.undetermined
        if item.candidate == candidate
        and "signal." in item.item
        and _is_about(item.item, topic)
    )


def _is_on_years(signal_id: str) -> bool:
    """Whether it is about the years as a whole, which only some questions ask for."""
    return signal_id.endswith((".years", ".years.none"))


def _missing_years(
    basis: Collection[Fact],
    topics: Collection[Topic],
    sheet: FactSheet,
    *,
    only_year: int | None = None,
) -> Iterator[Fact]:
    """Every year with a finding, the good ones too (US6 #2).

    Or that there is none, or why nobody can decide it. Of `only_year` just what was
    found in it.
    """
    for topic in filter(topics.__contains__, _TOPICS):
        for candidate in _candidates(sheet):
            found = [*_findings(sheet, topic, candidate)]
            if only_year is None:
                undecided = _undecided(topic, candidate, sheet)
                found += (fact for fact in undecided if _is_on_years(fact.id))
            for fact in found:
                is_asked_for = (
                    "year" in fact.params or _is_on_years(fact.id)
                    if only_year is None
                    else fact.params.get("year") == only_year
                )
                if is_asked_for and not is_said(fact, basis):
                    yield fact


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
        return (False, order[rule.partition(".")[0]], int(_is_on_years(fact.id)))

    return tuple(sorted(unique, key=place))
