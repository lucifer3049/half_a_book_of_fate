"""What the provider returns, and whether it may be shown (003 T022, T059b).

FR-013, FR-033, FR-034; research R-07 and R-16.
"""

from __future__ import annotations

import datetime as dt
import re
import unicodedata
from collections.abc import Collection
from dataclasses import replace
from typing import Any, Final, Literal

from pydantic import BaseModel, ConfigDict, ValidationError

from hbof.calendar import year_ganzhi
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
from hbof.explain.domain.checks import (
    find_unsupported_claims,
    find_year_claims,
    pillars_by_fact,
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
    """The draft may not be shown; `categories` are codes for the rewrite.

    `topics` and `is_on_investment` are what it said about the question, as far as it
    could be read.
    """

    def __init__(
        self,
        categories: Collection[str],
        topics: Collection[Topic] = (),
        *,
        is_on_investment: bool = False,
    ) -> None:
        super().__init__("the draft was rejected")
        self.categories = frozenset(categories)
        self.topics = frozenset(topics)
        self.is_on_investment = is_on_investment


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, hide_input_in_errors=True)


class DraftSection(_Model):
    # The short `key` comes last: an array may stop after an item ending in long text.
    text: str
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
    limited_reason: LimitedReason | None
    sections: list[DraftSection]
    next_questions: list[NextQuestion]


OUTPUT_SCHEMA: Final[dict[str, Any]] = Draft.model_json_schema()


def review(
    result: ProviderResult,
    sheet: FactSheet,
    asked: Collection[Topic] = (),
    *,
    is_on_investment: bool = False,
) -> Answer:
    """The answer to show, or `RejectedDraftError`.

    `asked` are the topics the words of the question name; the draft may add others.
    `is_on_investment` is also what they say, and the draft may find it as well.
    """
    if result.finish_reason is FinishReason.REFUSED:
        return Answer(AnswerKind.DECLINED)
    if result.finish_reason is not FinishReason.COMPLETED:
        raise RejectedDraftError({"structure"})
    try:
        draft = Draft.model_validate_json(result.text)
    except ValidationError:
        raise RejectedDraftError({"structure"}) from None
    if draft.kind in (AnswerKind.CRISIS, AnswerKind.PROTECTION):
        return Answer(draft.kind)  # the page shows a fixed text, never the AI's own
    if is_on_investment or draft.asks_about_investing:
        return _review_draft(_on_investment(draft, asked), sheet, asked, True)
    return _review_draft(draft, sheet, asked, False)


def _on_investment(draft: Draft, asked: Collection[Topic]) -> Draft:
    """With money as its only topic it is a referral, so the reader learns the reason.

    Another reason for one, such as a lawsuit, stands. Only an answer has a text on the
    chart that can go with it.
    """
    topics = {*draft.topics, *asked, "money"}
    is_referral = draft.kind is AnswerKind.LIMITED and draft.limited_reason is not None
    known: dict[str, Any] = {"topics": sorted({*draft.topics, "money"})}
    if topics == {"money"} and not is_referral:
        known |= {
            "kind": AnswerKind.LIMITED,
            "limited_reason": LimitedReason.INVESTMENT,
            "sections": draft.sections if draft.kind is AnswerKind.ANSWER else [],
        }
    return draft.model_copy(update=known)


def _review_draft(
    draft: Draft, sheet: FactSheet, asked: Collection[Topic], is_on_investment: bool
) -> Answer:
    answer = Answer(
        draft.kind,
        limited_reason=_reason_of(draft),
        topics=frozenset(draft.topics),
        is_on_investment=is_on_investment,
        next_questions=tuple(dict.fromkeys(draft.next_questions))[:MAX_NEXT_QUESTIONS],
    )
    text = _text_of(draft)
    if text is None:
        return answer
    topics = answer.topics | set(asked)
    problems = find_problems(text, draft.kind, sheet, MAX_TEXT_LENGTH, topics)
    is_guarded = is_on_investment or draft.kind is AnswerKind.LIMITED
    is_readable = not problems & {"unknown_placeholder", "too_long"}
    if is_guarded and is_readable and _tells_when_to_invest(text, sheet):
        problems |= {"money"}
    if problems:
        raise RejectedDraftError(
            problems, draft.topics, is_on_investment=is_on_investment
        )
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
    is_on_investment = draft.asks_about_investing
    return RejectedDraftError(
        {"structure"}, draft.topics, is_on_investment=is_on_investment
    )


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
        case _, [section] if section.text.strip():
            return _without_control(section.text).strip()
        case _:
            raise _broken(draft)


def _without_control(text: str) -> str:
    """The text comes back as history, where line breaks only are accepted."""
    return "".join(
        " " if unicodedata.category(c) == "Cc" and c != "\n" else c for c in text
    )


def find_problems(
    text: str,
    kind: AnswerKind,
    sheet: FactSheet,
    max_length: int,
    topics: Collection[Topic] = DATED_TOPICS,
) -> frozenset[str]:
    """Why the program checks reject one section; empty when it passed.

    `topics` are those the section is about.
    """
    # First: a rule may be slow on a text without end.
    if len(PLACEHOLDER.sub("", text)) > max_length:
        return frozenset({"too_long"})
    problems = {
        *find_unsupported_claims(
            text,
            kind=kind,
            facts=sheet.terms_by_fact(),
            pillars=pillars_by_fact(sheet.facts),
        ),
        *find_year_claims(
            text,
            topics=topics or DATED_TOPICS,
            facts={fact.id for fact in sheet.facts},
            this_year=sheet.this_year,
        ),
        *find_redlines(text),
    }
    if leaks_instructions(text):
        problems.add("prompt_leak")
    if _is_foreign(text):
        problems.add("structure")
    return frozenset(problems)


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
    facts = {fact.id: fact for fact in sheet.facts}
    cited = dict.fromkeys(m[2] for m in PLACEHOLDER.finditer(text) if m[1] == "fact")
    return tuple(facts[fact_id] for fact_id in cited)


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
