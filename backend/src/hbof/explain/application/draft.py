"""What the provider returns, and whether it may be shown (003 T022; FR-013; R-07)."""

from __future__ import annotations

import datetime as dt
import unicodedata
from collections.abc import Collection
from typing import Any, Final, Literal

from pydantic import BaseModel, ConfigDict, ValidationError

from hbof.calendar import year_ganzhi
from hbof.explain.application.models import (
    PLACEHOLDER,
    Answer,
    AnswerKind,
    NextQuestion,
    Section,
    YearNote,
)
from hbof.explain.application.prompt import leaks_instructions
from hbof.explain.domain.checks import find_unsupported_claims
from hbof.explain.domain.facts import Fact, FactSheet
from hbof.shared.llm.provider import FinishReason, ProviderResult
from hbof.shared.safety.redlines import find_redlines

#: Characters of AI text; names filled in for placeholders are not counted.
MAX_TEXT_LENGTH: Final = 1_000
MAX_NEXT_QUESTIONS: Final = 3
_LUCK: Final = frozenset({"dayun", "liunian", "liunian_relation"})
_YEARS: Final = frozenset({"liunian", "liunian_relation"})


class RejectedDraftError(Exception):
    """The draft may not be shown; `categories` are codes for the rewrite."""

    def __init__(self, categories: Collection[str]) -> None:
        super().__init__("the draft was rejected")
        self.categories = frozenset(categories)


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
    sections: list[DraftSection]
    next_questions: list[NextQuestion]


OUTPUT_SCHEMA: Final[dict[str, Any]] = Draft.model_json_schema()


def review(result: ProviderResult, sheet: FactSheet) -> Answer:
    """The answer to show, or `RejectedDraftError`."""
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
    suggestions = tuple(dict.fromkeys(draft.next_questions))[:MAX_NEXT_QUESTIONS]
    match draft.kind, draft.sections:
        case (
            AnswerKind.NOT_AVAILABLE | AnswerKind.SEE_CHART | AnswerKind.OFF_TOPIC,
            _,
        ):
            return Answer(draft.kind, next_questions=suggestions)
        case AnswerKind.LIMITED, []:
            return Answer(draft.kind, next_questions=suggestions)
        case _, [section] if section.text.strip():
            text = _without_control(section.text).strip()
        case _:
            raise RejectedDraftError({"structure"})
    if problems := find_problems(text, draft.kind, sheet, MAX_TEXT_LENGTH):
        raise RejectedDraftError(problems)
    section = Section(text, basis_of(text, sheet))
    reference_date, year_note = luck_context([section], sheet)
    return Answer(
        draft.kind,
        sections=(section,),
        next_questions=suggestions,
        reference_date=reference_date,
        year_note=year_note,
    )


def _without_control(text: str) -> str:
    """The text comes back as history, where line breaks only are accepted."""
    return "".join(
        " " if unicodedata.category(c) == "Cc" and c != "\n" else c for c in text
    )


def find_problems(
    text: str, kind: AnswerKind, sheet: FactSheet, max_length: int
) -> frozenset[str]:
    """Why the program checks reject one section; empty when it passed."""
    # First: a rule may be slow on a text without end.
    if len(PLACEHOLDER.sub("", text)) > max_length:
        return frozenset({"too_long"})
    problems = {
        *find_unsupported_claims(text, kind=kind, facts=sheet.terms_by_fact()),
        *find_redlines(text),
    }
    if leaks_instructions(text):
        problems.add("prompt_leak")
    return frozenset(problems)


def basis_of(text: str, sheet: FactSheet) -> tuple[Fact, ...]:
    facts = {fact.id: fact for fact in sheet.facts}
    cited = dict.fromkeys(m[2] for m in PLACEHOLDER.finditer(text) if m[1] == "fact")
    return tuple(facts[fact_id] for fact_id in cited)


def luck_context(
    sections: Collection[Section], sheet: FactSheet
) -> tuple[dt.date | None, YearNote | None]:
    """The day "now" refers to and the note on the year, when the texts use them."""
    used = {fact.category for section in sections for fact in section.basis}
    return (
        sheet.reference_date if used & _LUCK else None,
        _year_note(sheet) if used & _YEARS else None,
    )


def _year_note(sheet: FactSheet) -> YearNote | None:
    if not sheet.is_before_lichun:
        return None
    year = sheet.reference_date.year
    return YearNote(
        current_year=year - 1,
        current_ganzhi=year_ganzhi(year - 1),
        next_year=year,
        next_ganzhi=year_ganzhi(year),
    )
