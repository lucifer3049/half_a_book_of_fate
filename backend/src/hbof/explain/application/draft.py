"""What the provider returns, and whether it may be shown (003 T022; FR-013; R-07)."""

from __future__ import annotations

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
    key: Literal["body"]
    text: str


class Draft(_Model):
    kind: Literal[
        AnswerKind.ANSWER,
        AnswerKind.TERM,
        AnswerKind.LIMITED,
        AnswerKind.NOT_AVAILABLE,
        AnswerKind.SEE_CHART,
        AnswerKind.OFF_TOPIC,
        AnswerKind.CRISIS,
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
    if draft.kind is AnswerKind.CRISIS:
        return Answer(AnswerKind.CRISIS)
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
            text = section.text.strip()
        case _:
            raise RejectedDraftError({"structure"})
    if problems := _problems(text, draft.kind, sheet):
        raise RejectedDraftError(problems)
    basis = _basis(text, sheet)
    used = {fact.category for fact in basis}
    return Answer(
        draft.kind,
        sections=(Section("body", text, basis),),
        next_questions=suggestions,
        reference_date=sheet.reference_date if used & _LUCK else None,
        year_note=_year_note(sheet) if used & _YEARS else None,
    )


def _problems(text: str, kind: AnswerKind, sheet: FactSheet) -> set[str]:
    problems = {
        *find_unsupported_claims(text, kind=kind, facts=sheet.terms_by_fact()),
        *find_redlines(text),
    }
    if len(PLACEHOLDER.sub("", text)) > MAX_TEXT_LENGTH:
        problems.add("too_long")
    if leaks_instructions(text):
        problems.add("prompt_leak")
    return problems


def _basis(text: str, sheet: FactSheet) -> tuple[Fact, ...]:
    facts = {fact.id: fact for fact in sheet.facts}
    cited = dict.fromkeys(m[2] for m in PLACEHOLDER.finditer(text) if m[1] == "fact")
    return tuple(facts[fact_id] for fact_id in cited)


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
