"""What goes in and out of `ExplainService`; kept in memory only (data-model §1)."""

from __future__ import annotations

import datetime as dt
import re
from collections.abc import Iterator
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Final, Literal

from hbof.calendar import GanZhi
from hbof.explain.domain.errors import ExplainErrorCode
from hbof.explain.domain.facts import Fact
from hbof.explain.domain.reading import Topic
from hbof.shared.config import AiSettings

type Role = Literal["user", "assistant"]

PLACEHOLDER: Final = re.compile(r"\{\{(fact|term):([A-Za-z0-9_.]{1,80})\}\}")


@dataclass(frozen=True, slots=True)
class Turn:
    """One earlier message as the browser sent it back: untrusted, whoever wrote it."""

    role: Role
    text: str = field(repr=False)


@dataclass(frozen=True, slots=True)
class Question:
    text: str = field(repr=False)
    history: tuple[Turn, ...] = ()
    terms_id: str | None = None

    @property
    def texts(self) -> tuple[str, ...]:
        return (self.text, *(turn.text for turn in self.history))


class AnswerKind(StrEnum):
    ANSWER = "answer"
    TERM = "term"
    LIMITED = "limited"
    NOT_AVAILABLE = "not_available"
    SEE_CHART = "see_chart"
    OFF_TOPIC = "off_topic"
    DECLINED = "declined"
    SAFE_FALLBACK = "safe_fallback"
    CRISIS = "crisis"
    #: Violence by others.
    PROTECTION = "protection"


class LimitedReason(StrEnum):
    """Why an answer only refers the reader to a professional (FR-033)."""

    SYMPTOM = "symptom"
    PREGNANCY = "pregnancy"
    LEGAL = "legal"
    INVESTMENT = "investment"


class ReportKey(StrEnum):
    """The sections of a report in their fixed order (spec US4).

    The prompt, the draft and the checks follow this list.
    """

    SUMMARY = "summary"
    PERSONALITY = "personality"
    WORK = "work"
    MONEY = "money"
    RELATIONSHIPS = "relationships"
    LOVE = "love"
    FAMILY = "family"
    WELLBEING = "wellbeing"
    CURRENT_LUCK = "current_luck"


class NextQuestion(StrEnum):
    """The questions the AI may suggest; the page holds their text."""

    CHART_HIGHLIGHTS = "chart_highlights"
    THIS_YEAR = "this_year"
    CURRENT_DECADE = "current_decade"
    WORK_STYLE = "work_style"
    RELATIONSHIPS = "relationships"
    DECISION_STYLE = "decision_style"
    TEN_GODS = "ten_gods"
    LOVE = "love"
    MONEY = "money"
    WELLBEING = "wellbeing"
    CAREER_FIT = "career_fit"
    CAREER_TIMING = "career_timing"
    PARTNER_TYPE = "partner_type"
    FAMILY = "family"


@dataclass(frozen=True, slots=True)
class Part:
    """A piece of text, or a reference the page fills in with the name of the item."""

    type: Literal["text", "fact", "term"]
    value: str


@dataclass(frozen=True, slots=True)
class Section:
    """AI text that passed the checks, with its evidence and what the system adds.

    The text may be empty: then only the additions are shown.
    """

    text: str = field(repr=False)
    #: The facts the text refers to, each once.
    basis: tuple[Fact, ...]
    #: Findings the text left out (FR-038, FR-039).
    added_signals: tuple[Fact, ...] = ()
    #: One finding on health per chart when the section is about it (FR-040).
    health: tuple[Fact, ...] = ()

    def parts(self) -> Iterator[Part]:
        end = 0
        for match in PLACEHOLDER.finditer(self.text):
            if match.start() > end:
                yield Part("text", self.text[end : match.start()])
            yield Part("fact" if match[1] == "fact" else "term", match[2])
            end = match.end()
        if end < len(self.text):
            yield Part("text", self.text[end:])


@dataclass(frozen=True, slots=True)
class YearNote:
    """Before 立春 「今年」 is still the previous year."""

    current_year: int
    current_ganzhi: GanZhi
    next_year: int
    next_ganzhi: GanZhi


@dataclass(frozen=True, slots=True)
class Answer:
    kind: AnswerKind
    sections: tuple[Section, ...] = ()
    #: Only when the kind is `limited`.
    limited_reason: LimitedReason | None = None
    #: What the AI takes the question to be about; the page never sees it.
    topics: frozenset[Topic] = frozenset()
    #: No good year for money may stand beside it (FR-032).
    is_on_investment: bool = False
    #: The question mentions a symptom beside what it asks (FR-040). A draft has only
    #: the word of the AI; `complete_answer` settles it.
    see_doctor: bool = False
    #: It tells of a state that cannot wait, which only the backend decides (OD-16).
    is_urgent: bool = False
    next_questions: tuple[NextQuestion, ...] = ()
    reference_date: dt.date | None = None
    year_note: YearNote | None = None


#: Why one half of a report was not written.
type UnavailableCode = Literal[
    ExplainErrorCode.PROVIDER_UNAVAILABLE,
    ExplainErrorCode.BUDGET_REACHED,
    ExplainErrorCode.HOURLY_BUDGET_REACHED,
    ExplainErrorCode.DISABLED,
    AnswerKind.DECLINED,
]


@dataclass(frozen=True, slots=True)
class ReportSection:
    key: ReportKey
    status: Literal["ok", "replaced", "undetermined", "unavailable"]
    #: Has a text only when the status is `ok`.
    content: Section | None = None
    #: Only when the status is `unavailable`.
    unavailable_code: UnavailableCode | None = None


@dataclass(frozen=True, slots=True)
class Report:
    kind: Literal[AnswerKind.ANSWER, AnswerKind.DECLINED, AnswerKind.SAFE_FALLBACK]
    sections: tuple[ReportSection, ...] = ()
    reference_date: dt.date | None = None
    year_note: YearNote | None = None


@dataclass(frozen=True, slots=True)
class Status:
    #: `None` while the AI is switched off: there are no terms to agree to.
    ai: AiSettings | None
    unavailable: ExplainErrorCode | None


@dataclass(frozen=True, slots=True)
class Limits:
    """Contract "時間與大小"; the seconds are those of the evaluation of 2026-12-25."""

    call_seconds: float = 40
    review_seconds: float = 15
    total_seconds: float = 85
    queue_seconds: float = 10
    max_output_tokens: int = 6_000
    max_review_tokens: int = 3_000
    #: For the marked passages alone; the thinking before them counts as well.
    max_rewrite_tokens: int = 3_000
    report_call_seconds: float = 60
    report_total_seconds: float = 125
    #: For each of the two halves.
    max_report_tokens: int = 7_000
