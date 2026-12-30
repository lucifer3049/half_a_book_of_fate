"""Response and shared request schemas (003 T022; `contracts/openapi.json`)."""

from __future__ import annotations

import datetime as dt
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

from hbof.calendar import GanZhi
from hbof.explain.application.models import (
    Answer,
    AnswerKind,
    LimitedReason,
    NextQuestion,
    Part,
    Question,
    Report,
    ReportKey,
    ReportSection,
    Section,
    Status,
    Turn,
    YearNote,
)
from hbof.explain.domain.errors import ExplainErrorCode
from hbof.explain.domain.facts import Fact
from hbof.explain.domain.reading import READING_VERSION


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class ExplainTurn(_Model):
    role: Literal["user", "assistant"]
    text: str = Field(repr=False)


class QuestionFields(_Model):
    """The request without the chart, whose schema belongs to 002 (see `hbof.main`).

    No length is declared here: a long crisis text must reach the crisis check.
    """

    question: str = Field(repr=False)
    history: list[ExplainTurn] = Field(default=[], repr=False)
    terms_id: str | None = None

    def to_question(self) -> Question:
        turns = tuple(Turn(turn.role, turn.text) for turn in self.history)
        return Question(self.question, turns, self.terms_id)


class ReportFields(_Model):
    """The request for a report without the chart."""

    terms_id: str | None = None


class ExplainTerms(_Model):
    id: str
    provider_name: str
    model: str
    review_model: str
    retention_code: str
    training_code: str


class ExplainStatus(_Model):
    enabled: bool
    unavailable_code: (
        Literal[ExplainErrorCode.DISABLED, ExplainErrorCode.BUDGET_REACHED] | None
    )
    terms: ExplainTerms | None


class ExplainTextPart(_Model):
    type: Literal["text"]
    text: str


class ExplainFactPart(_Model):
    type: Literal["fact"]
    id: str


class ExplainTermPart(_Model):
    type: Literal["term"]
    code: str


type ExplainPart = Annotated[
    ExplainTextPart | ExplainFactPart | ExplainTermPart, Field(discriminator="type")
]


class ExplainFact(_Model):
    id: str
    candidate: Literal["before", "after"] | None
    params: dict[str, str | int | bool | list[str] | list[int]]


class ExplainSection(_Model):
    key: Literal["body"]
    parts: list[ExplainPart]
    basis: list[ExplainFact]
    added_signals: list[ExplainFact]
    health: list[ExplainFact]


class ExplainGanzhi(_Model):
    stem: int
    branch: int
    index: int


class ExplainYearNote(_Model):
    current_year: int
    current_ganzhi: ExplainGanzhi
    next_year: int
    next_ganzhi: ExplainGanzhi


class ExplainAnswer(_Model):
    kind: AnswerKind
    sections: list[ExplainSection]
    limited_reason: LimitedReason | None
    see_doctor: bool
    is_urgent: bool
    next_questions: list[NextQuestion]
    reading_version: str
    reference_date: dt.date | None
    year_note: ExplainYearNote | None


class ExplainReportSection(_Model):
    # The members one by one, so that the schema has the list in this place.
    key: Literal[
        ReportKey.SUMMARY,
        ReportKey.PERSONALITY,
        ReportKey.WORK,
        ReportKey.MONEY,
        ReportKey.RELATIONSHIPS,
        ReportKey.LOVE,
        ReportKey.FAMILY,
        ReportKey.WELLBEING,
        ReportKey.CURRENT_LUCK,
    ]
    status: Literal["ok", "replaced", "undetermined", "unavailable"]
    unavailable_code: (
        Literal[
            ExplainErrorCode.PROVIDER_UNAVAILABLE,
            ExplainErrorCode.BUDGET_REACHED,
            ExplainErrorCode.HOURLY_BUDGET_REACHED,
            ExplainErrorCode.DISABLED,
            AnswerKind.DECLINED,
        ]
        | None
    )
    parts: list[ExplainPart]
    basis: list[ExplainFact]
    added_signals: list[ExplainFact]
    health: list[ExplainFact]


class ExplainReport(_Model):
    kind: Literal[AnswerKind.ANSWER, AnswerKind.DECLINED, AnswerKind.SAFE_FALLBACK]
    sections: list[ExplainReportSection]
    reading_version: str
    reference_date: dt.date | None
    year_note: ExplainYearNote | None


def status_response(status: Status) -> ExplainStatus:
    ai, unavailable = status.ai, status.unavailable
    return ExplainStatus(
        enabled=unavailable is None,
        unavailable_code=ExplainErrorCode.BUDGET_REACHED
        if unavailable is ExplainErrorCode.BUDGET_REACHED
        else unavailable and ExplainErrorCode.DISABLED,
        terms=ai
        and ExplainTerms(
            id=ai.terms_id,
            provider_name=ai.provider.display_name,
            model=ai.model.id,
            review_model=ai.model.review_model.id,
            retention_code=ai.model.retention_code,
            training_code=ai.model.training_code,
        ),
    )


def answer_response(answer: Answer) -> ExplainAnswer:
    note = answer.year_note
    return ExplainAnswer(
        kind=answer.kind,
        sections=[_section(section) for section in answer.sections],
        limited_reason=answer.limited_reason,
        see_doctor=answer.see_doctor,
        is_urgent=answer.is_urgent,
        next_questions=list(answer.next_questions),
        reading_version=READING_VERSION,
        reference_date=answer.reference_date,
        year_note=note and _year_note(note),
    )


def report_response(report: Report) -> ExplainReport:
    note = report.year_note
    return ExplainReport(
        kind=report.kind,
        sections=[_report_section(section) for section in report.sections],
        reading_version=READING_VERSION,
        reference_date=report.reference_date,
        year_note=note and _year_note(note),
    )


def _section(section: Section) -> ExplainSection:
    return ExplainSection(
        key="body",
        parts=_parts(section),
        basis=_facts(section.basis),
        added_signals=_facts(section.added_signals),
        health=_facts(section.health),
    )


def _report_section(section: ReportSection) -> ExplainReportSection:
    content = section.content
    return ExplainReportSection(
        key=section.key,
        status=section.status,
        unavailable_code=section.unavailable_code,
        parts=_parts(content) if content else [],
        basis=_facts(content.basis) if content else [],
        added_signals=_facts(content.added_signals) if content else [],
        health=_facts(content.health) if content else [],
    )


def _parts(section: Section) -> list[ExplainPart]:
    return [_part(part) for part in section.parts()]


def _facts(facts: tuple[Fact, ...]) -> list[ExplainFact]:
    return [_fact(fact) for fact in facts]


def _part(part: Part) -> ExplainPart:
    match part.type:
        case "text":
            return ExplainTextPart(type="text", text=part.value)
        case "fact":
            return ExplainFactPart(type="fact", id=part.value)
        case "term":
            return ExplainTermPart(type="term", code=part.value)


def _fact(fact: Fact) -> ExplainFact:
    params = {
        name: list(value) if isinstance(value, tuple) else value
        for name, value in fact.params.items()
    }
    return ExplainFact.model_validate(
        {"id": fact.id, "candidate": fact.candidate, "params": params}
    )


def _year_note(note: YearNote) -> ExplainYearNote:
    return ExplainYearNote(
        current_year=note.current_year,
        current_ganzhi=_ganzhi(note.current_ganzhi),
        next_year=note.next_year,
        next_ganzhi=_ganzhi(note.next_ganzhi),
    )


def _ganzhi(ganzhi: GanZhi) -> ExplainGanzhi:
    return ExplainGanzhi(stem=ganzhi.stem, branch=ganzhi.branch, index=ganzhi.index)
