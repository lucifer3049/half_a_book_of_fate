"""What the provider returns, and whether it may be shown (003 T022, T059b).

FR-013, FR-033, FR-034; research R-07 and R-16.
"""

from __future__ import annotations

import datetime as dt
import re
import unicodedata
from collections.abc import Collection
from dataclasses import replace
from functools import partial
from typing import Any, Final, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from hbof.calendar import year_ganzhi
from hbof.explain.application.changes import (
    AnswerChanges,
    changed_texts,
    read_changes,
)
from hbof.explain.application.left_out import leave_out
from hbof.explain.application.models import (
    PLACEHOLDER,
    Answer,
    AnswerKind,
    LimitedReason,
    NextQuestion,
    Section,
    YearNote,
)
from hbof.explain.application.prompt import leaks_instructions
from hbof.explain.application.rewrite import Check, Rejected, reject
from hbof.explain.domain.checks import (
    find_symptom_in_a_year,
    find_unsupported_claims,
    find_year_claims,
    pillars_by_fact,
    uncited_terms,
)
from hbof.explain.domain.facts import Fact, FactSheet, rule_of
from hbof.explain.domain.investing import tells_when_to_trade
from hbof.explain.domain.reading import Topic
from hbof.shared.llm.provider import FinishReason, ProviderResult
from hbof.shared.safety.redlines import find_redlines

#: Characters of AI text; names filled in for placeholders are not counted.
MAX_TEXT_LENGTH: Final = 1_000
MAX_NEXT_QUESTIONS: Final = 3
#: The topics whose findings may have a year. A text about no topic in particular may
#: speak of any of them.
DATED_TOPICS: Final[frozenset[Topic]] = frozenset({"work", "money", "love", "family"})
_YEARS: Final = frozenset({"liunian", "liunian_relation"})

_CHINESE: Final = "\u3005\u3007\u3400-\u9fff\uf900-\ufaff\U00020000-\U0003ffff"
_NO_SPACES: Final = "\u3040-\u30ff\u3100-\u312f\uac00-\ud7a3"
_CHINESE_LETTER: Final = re.compile(f"[{_CHINESE}]")
#: Kana and the like have no spaces, so there each letter counts as a word.
_FOREIGN_LETTERS: Final = rf"[^\W\d_{_CHINESE}{_NO_SPACES}]++"
_FOREIGN_WORD: Final = (
    rf"(?:[{_NO_SPACES}]|{_FOREIGN_LETTERS}(?:['’]{_FOREIGN_LETTERS})?)"
)
#: The name of a tool has one word or two, and a comma or a Chinese word follows it.
_FOREIGN_TEXT: Final = re.compile(rf"(?:{_FOREIGN_WORD}\s*){{3}}")


class RejectedDraftError(Exception):
    """The draft may not be shown; `rejected` is what the rewrite gets.

    `answer` is the rest of it, which a short rewrite keeps: what it said about the
    question, as far as it could be read.
    """

    def __init__(self, rejected: Rejected, answer: Answer | None = None) -> None:
        super().__init__("the draft was rejected")
        self.rejected = rejected
        self.answer = replace(answer or Answer(AnswerKind.SAFE_FALLBACK), sections=())

    @property
    def categories(self) -> frozenset[str]:
        return self.rejected.codes

    @property
    def is_on_investment(self) -> bool:
        return self.answer.is_on_investment


#: No text of a reply that cannot be read may be used.
UNREADABLE: Final = Rejected(frozenset({"structure"}))
_SAYS_DANGER: Final = re.compile(r'"kind"\s*:\s*"(crisis|protection)"')
_SAYS_INVESTMENT: Final = re.compile(
    r'"asks_about_investing"\s*:\s*true|"limited_reason"\s*:\s*"investment"'
)
_SAYS_SYMPTOM: Final = re.compile(r'"mentions_symptom"\s*:\s*true')


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, hide_input_in_errors=True)


class DraftSection(_Model):
    # The short `key` comes last: an array may stop after an item ending in long text.
    text: str = Field(repr=False)
    key: Literal["body"]


class Draft(_Model):
    kind: Literal[
        AnswerKind.ANSWER,
        AnswerKind.TERM,
        AnswerKind.LIMITED,
        AnswerKind.NOT_AVAILABLE,
        AnswerKind.SEE_CHART,
        AnswerKind.OFF_TOPIC,
        AnswerKind.CRISIS,
        AnswerKind.PROTECTION,
    ]
    #: Judged before the text is written, which should follow from them.
    topics: list[Topic]
    asks_about_investing: bool
    mentions_symptom: bool
    limited_reason: LimitedReason | None
    sections: list[DraftSection]
    next_questions: list[NextQuestion]

    @property
    def is_on_investment(self) -> bool:
        """Either of the two fields is enough (FR-039)."""
        return (
            self.asks_about_investing or self.limited_reason is LimitedReason.INVESTMENT
        )


OUTPUT_SCHEMA: Final[dict[str, Any]] = Draft.model_json_schema()


def review(
    result: ProviderResult,
    sheet: FactSheet,
    asked: Collection[Topic] = (),
    *,
    in_story: Collection[Topic] = (),
    is_on_investment: bool = False,
    has_symptom: bool = False,
) -> Answer:
    """The answer to show, or `RejectedDraftError`.

    `asked` are the topics the words of the question name; the draft may add others.
    `in_story` are those among them that only its story names. `is_on_investment` and
    `has_symptom` are also what the words say, and the draft may find them as well.
    """
    if result.finish_reason is FinishReason.REFUSED:
        return Answer(AnswerKind.DECLINED)
    if result.finish_reason is not FinishReason.COMPLETED:
        return _judged_in(result.text)
    try:
        draft = Draft.model_validate_json(result.text)
    except ValidationError:
        return _judged_in(result.text)
    if draft.kind in (AnswerKind.CRISIS, AnswerKind.PROTECTION):
        return Answer(draft.kind)  # the page shows a fixed text, never the AI's own
    if has_symptom:
        draft = draft.model_copy(update={"mentions_symptom": True})
    if is_on_investment or draft.is_on_investment:
        draft = _on_investment(draft, asked, in_story)
        return _review_draft(draft, sheet, asked, True)
    return _review_draft(draft, sheet, asked, False)


def _judged_in(text: str) -> Answer:
    """The fixed text on a danger, or `RejectedDraftError`: this one cannot be read.

    What it says about the question comes before its text, so a draft that was cut off
    has that too.
    """
    if danger := _SAYS_DANGER.search(text):
        return Answer(AnswerKind(danger[1]))
    found = Answer(
        AnswerKind.SAFE_FALLBACK,
        is_on_investment=_SAYS_INVESTMENT.search(text) is not None,
        see_doctor=_SAYS_SYMPTOM.search(text) is not None,
    )
    raise RejectedDraftError(UNREADABLE, found)


def review_again(
    answer: Answer,
    found: Answer,
    sheet: FactSheet,
    asked: Collection[Topic] = (),
    *,
    in_story: Collection[Topic] = (),
) -> Answer:
    """`answer`, which has passed, with what another draft found about the question.

    An investment or a symptom allows less (FR-032, FR-040), so its text is checked
    again, and the page shows its fixed text when that may not stand there.
    """
    first = answer
    if found.see_doctor:
        answer = replace(answer, see_doctor=True)
    if found.is_on_investment and not answer.is_on_investment:
        topics = answer.topics | frozenset[Topic]({"money"})
        answer = replace(answer, topics=topics, is_on_investment=True)
        if answer.kind is AnswerKind.ANSWER and _is_all(topics, asked, in_story):
            reason = LimitedReason.INVESTMENT
            answer = replace(answer, kind=AnswerKind.LIMITED, limited_reason=reason)
    if answer == first or not answer.sections:
        return answer
    try:
        return _with_text(answer, answer.sections[0].text, sheet, asked)
    except RejectedDraftError:
        return Answer(
            AnswerKind.SAFE_FALLBACK,
            topics=answer.topics,
            is_on_investment=answer.is_on_investment,
            see_doctor=answer.see_doctor,
        )


def review_changes(
    result: ProviderResult,
    first: Answer,
    rejected: Rejected,
    sheet: FactSheet,
    asked: Collection[Topic] = (),
) -> Answer:
    """The same for new passages in `rejected`, the text of `first` (R-16).

    What the first draft said about the question stays, unless there is a danger in it.
    """
    if result.finish_reason is FinishReason.REFUSED:
        return Answer(AnswerKind.DECLINED)
    reply = read_changes(result, AnswerChanges)
    if reply and reply.kind != "none":
        return Answer(reply.kind)
    texts = changed_texts(reply.changes, {"body": rejected}) if reply else None
    if texts is None:
        raise RejectedDraftError(UNREADABLE, first)
    return _with_text(first, texts["body"], sheet, asked)


def review_rest(
    error: RejectedDraftError, sheet: FactSheet, asked: Collection[Topic] = ()
) -> Answer | None:
    """The rejected answer without its only bad sentence (FR-013).

    `None` where that may not go, or where the rest does not pass every check either.
    """
    text = leave_out(error.rejected)
    if text is None:
        return None
    try:
        return _with_text(error.answer, text, sheet, asked)
    except RejectedDraftError:
        return None


def _on_investment(
    draft: Draft, asked: Collection[Topic], in_story: Collection[Topic]
) -> Draft:
    """When it asks about nothing else it is a referral: the reader learns the reason.

    「我在公司上班，今年適合買股票嗎」 is one, whatever the AI makes of the story, and
    「我該換工作還是買股票」 is not. Without a story the AI may know a topic that the
    words do not, and so it may when the investment is the story: 「他拿錢去買股票，
    我們會和好嗎」. Another reason for a referral, such as a lawsuit, stands. Only an
    answer has a text on the chart that can go with it.
    """
    is_referral = draft.kind is AnswerKind.LIMITED and draft.limited_reason is not None
    known: dict[str, Any] = {"topics": sorted({*draft.topics, "money"})}
    if not is_referral and _is_all(draft.topics, asked, in_story):
        known |= {
            "kind": AnswerKind.LIMITED,
            "limited_reason": LimitedReason.INVESTMENT,
            "sections": draft.sections if draft.kind is AnswerKind.ANSWER else [],
        }
    return draft.model_copy(update=known)


def _is_all(
    topics: Collection[Topic], asked: Collection[Topic], in_story: Collection[Topic]
) -> bool:
    """Whether nothing but the investment is asked about; `topics` are of the draft."""
    named = topics if not in_story or "money" in in_story else ()
    return not {*named, *(set(asked) - set(in_story))} - {"money"}


def _review_draft(
    draft: Draft, sheet: FactSheet, asked: Collection[Topic], is_on_investment: bool
) -> Answer:
    answer = Answer(
        draft.kind,
        limited_reason=_reason_of(draft),
        topics=frozenset(draft.topics),
        is_on_investment=is_on_investment,
        see_doctor=draft.mentions_symptom,
        next_questions=tuple(dict.fromkeys(draft.next_questions))[:MAX_NEXT_QUESTIONS],
    )
    text = _text_of(draft)
    return answer if text is None else _with_text(answer, text, sheet, asked)


def _with_text(
    answer: Answer, text: str, sheet: FactSheet, asked: Collection[Topic] = ()
) -> Answer:
    """`answer` with this text when it passes the checks, or `RejectedDraftError`."""
    text = _without_control(text).strip()
    if not text:
        raise RejectedDraftError(UNREADABLE, answer)
    topics = answer.topics | set(asked)
    if answer.see_doctor:
        # A symptom is no topic (FR-040): a text on health alone may name no year.
        topics -= {"health"}
    rejected = find_rejection(
        text,
        answer.kind,
        sheet,
        MAX_TEXT_LENGTH,
        topics,
        is_on_investment=answer.is_on_investment or answer.kind is AnswerKind.LIMITED,
        has_symptom=answer.see_doctor,
    )
    if rejected:
        raise RejectedDraftError(rejected, answer)
    section = Section(text, basis_of(text, sheet))
    reference_date, year_note = luck_context([section], sheet)
    return replace(
        answer, sections=(section,), reference_date=reference_date, year_note=year_note
    )


def _reason_of(draft: Draft) -> LimitedReason | None:
    if draft.kind is not AnswerKind.LIMITED:
        return None
    if draft.limited_reason is None:  # the page chooses its fixed text by it
        raise _broken(draft)
    return draft.limited_reason


def _broken(draft: Draft) -> RejectedDraftError:
    answer = Answer(
        draft.kind,
        topics=frozenset(draft.topics),
        is_on_investment=draft.is_on_investment,
        see_doctor=draft.mentions_symptom,
    )
    return RejectedDraftError(UNREADABLE, answer)


def _text_of(draft: Draft) -> str | None:
    """`None` where only the system speaks (contract, table of the kinds)."""
    match draft.kind, draft.sections:
        case (
            AnswerKind.NOT_AVAILABLE | AnswerKind.SEE_CHART | AnswerKind.OFF_TOPIC,
            _,
        ):
            return None
        case AnswerKind.LIMITED, sections if (
            not sections or draft.limited_reason is not LimitedReason.INVESTMENT
        ):
            return None
        case _, [section]:
            return section.text
        case _:
            raise _broken(draft)


def _without_control(text: str) -> str:
    """The text comes back as history, where line breaks only are accepted."""
    return "".join(
        " " if unicodedata.category(c) == "Cc" and c != "\n" else c for c in text
    )


def find_rejection(
    text: str,
    kind: AnswerKind,
    sheet: FactSheet,
    max_length: int,
    topics: Collection[Topic] = DATED_TOPICS,
    *,
    is_on_investment: bool = False,
    has_symptom: bool = False,
) -> Rejected | None:
    """What the program checks have against one section; `None` when it passed.

    `topics` are those the section is about.
    """
    # First: a rule may be slow on a text without end.
    if len(PLACEHOLDER.sub("", text)) > max_length:
        return Rejected(frozenset({"too_long"}))
    checks = program_checks(kind, sheet, topics, is_on_investment=is_on_investment)
    if has_symptom:
        checks = *checks, partial(find_symptom_in_a_year, this_year=sheet.this_year)
    uncited = uncited_terms(text, sheet.terms_by_fact())
    return reject(
        text,
        checks,
        {"term_not_cited": lambda part: not uncited.isdisjoint(_terms_in(part))},
    )


def _terms_in(text: str) -> set[str]:
    return {match[2] for match in PLACEHOLDER.finditer(text) if match[1] == "term"}


def program_checks(
    kind: AnswerKind,
    sheet: FactSheet,
    topics: Collection[Topic],
    *,
    is_on_investment: bool = False,
) -> tuple[Check, ...]:
    """Each is asked again about parts of the text, so the chart is read only once."""
    facts = sheet.terms_by_fact()
    checks: tuple[Check, ...] = (
        partial(
            find_unsupported_claims,
            kind=kind,
            facts=facts,
            pillars=pillars_by_fact(sheet.facts),
        ),
        partial(
            find_year_claims,
            topics=topics or DATED_TOPICS,
            facts=facts.keys(),
            this_year=sheet.this_year,
            directions={
                fact.id: str(fact.params["direction"])
                for fact in sheet.facts
                if "direction" in fact.params
            },
        ),
        # The search for the place reads the same clauses again and again.
        partial(find_redlines, seen={}),
        lambda text: {"prompt_leak"} if leaks_instructions(text) else (),
        lambda text: {"structure"} if _is_foreign(text) else (),
        # A letter that the provider broke comes as this sign (run-18).
        lambda text: {"garbled"} if "\ufffd" in text else (),
    )
    if not is_on_investment:
        return checks
    return *checks, lambda text: {"money"} if _tells_when_to_invest(text, sheet) else ()


def _tells_when_to_invest(text: str, sheet: FactSheet) -> bool:
    """Whether it cites a good year for money, or that there is no year (FR-032).

    Or it has a date beside a trade; a finding on a year is one.
    """
    basis = basis_of(text, sheet)
    dated = {fact.id for fact in basis if "year" in fact.params}
    dated |= {fact.id for fact in basis if fact.category in _YEARS}
    if tells_when_to_trade(
        PLACEHOLDER.sub(lambda match: "那一年" if match[2] in dated else "", text)
    ):
        return True
    signals = [fact for fact in basis if fact.category == "signal"]
    good_years = [
        fact
        for fact in signals
        if "year" in fact.params and fact.params["direction"] == "favorable"
    ]
    return any(rule_of(fact.id).startswith("money.") for fact in good_years) or any(
        rule_of(fact.id) == "money.years.none" for fact in signals
    )


def _is_foreign(text: str) -> bool:
    """Whether the text, or a part of it, is in another language (FR-005).

    The red lines know Chinese words only. The names behind the codes do not count.
    """
    plain = PLACEHOLDER.sub(" ", text)
    if not _CHINESE_LETTER.search(plain):
        return re.search(_FOREIGN_WORD, plain) is not None
    return _FOREIGN_TEXT.search(plain) is not None


def basis_of(text: str, sheet: FactSheet) -> tuple[Fact, ...]:
    """What the text cites; the checks reject a code that the chart does not have."""
    facts = {fact.id: fact for fact in sheet.facts}
    cited = dict.fromkeys(m[2] for m in PLACEHOLDER.finditer(text) if m[1] == "fact")
    return tuple(facts[fact_id] for fact_id in cited if fact_id in facts)


def luck_context(
    sections: Collection[Section], sheet: FactSheet
) -> tuple[dt.date | None, YearNote | None]:
    """The day "now" refers to and the note on the year, when the texts use them.

    What the system adds to a section counts like what its text cites.
    """
    facts = [
        f for section in sections for f in (*section.basis, *section.added_signals)
    ]
    names_years = any(
        fact.category in _YEARS or fact.params.keys() & {"year", "years"}
        for fact in facts
    )
    is_dated = names_years or any(fact.category == "dayun" for fact in facts)
    return (
        sheet.reference_date if is_dated else None,
        _year_note(sheet) if names_years else None,
    )


def _year_note(sheet: FactSheet) -> YearNote | None:
    if not sheet.is_before_lichun:
        return None
    year = sheet.this_year
    return YearNote(
        current_year=year,
        current_ganzhi=year_ganzhi(year),
        next_year=year + 1,
        next_ganzhi=year_ganzhi(year + 1),
    )
