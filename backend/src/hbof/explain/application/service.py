"""Answers questions about a chart and writes its report (contracts/explain-api.md).

Order: crisis and violence check → length and characters → terms → availability →
chart → personal data → slot → answer → program checks → AI review → one rewrite. Every
call to the provider reserves its cost first and settles it afterwards. A report has no
user text and therefore none of the checks on it; its sections pass or fail one by one.

The event loop only waits. Charts and checks run on two threads of their own, so a rush
of questions never takes the threads of the chart endpoints. `metered` does the paid
calls.
"""

from __future__ import annotations

import asyncio
import math
import time
import unicodedata
from collections.abc import AsyncGenerator, Callable, Mapping
from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager
from dataclasses import replace
from datetime import UTC, datetime
from typing import Final

from hbof.bazi import BaziChartInput, BaziChartResult, BaziService
from hbof.calendar import CalendarService, LunarDateInput
from hbof.explain.application.ai_review import (
    REVIEW_PROMPT,
    REVIEW_PROMPT_VERSION,
    REVIEW_SCHEMA,
    displayed_text,
    rejected_sections,
    review_content,
)
from hbof.explain.application.draft import OUTPUT_SCHEMA, RejectedDraftError, review
from hbof.explain.application.metered import MeteredProvider, PaidCall
from hbof.explain.application.models import (
    PLACEHOLDER,
    Answer,
    AnswerKind,
    Limits,
    Question,
    Report,
    ReportKey,
    Status,
)
from hbof.explain.application.prompt import (
    PROMPT_VERSION,
    REPORT_PROMPT,
    REPORT_PROMPT_VERSION,
    SYSTEM_PROMPT,
    report_content,
    user_content,
)
from hbof.explain.application.report import (
    REPORT_SCHEMA,
    CheckedReport,
    assemble,
    check_report,
    writable_keys,
)
from hbof.explain.application.slots import BusyError, Slots
from hbof.explain.domain.errors import ExplainError, ExplainErrorCode
from hbof.explain.domain.facts import FactSheet, build_fact_sheet, lichun_of
from hbof.explain.domain.labels import TERMS
from hbof.explain.infrastructure.usage import Purpose, UsageStore
from hbof.shared.config import AiSettings
from hbof.shared.llm.profiles import ModelProfile
from hbof.shared.llm.provider import LlmProvider, ProviderResult
from hbof.shared.safety.crisis import detect_crisis
from hbof.shared.safety.personal_data import find_personal_data
from hbof.shared.safety.violence import detect_violence

MAX_QUESTION_LENGTH: Final = 200
MAX_TURN_LENGTH: Final = 4_000
MAX_TURNS: Final = 6
#: Characters of user text read for danger, five times what a page can send: the
#: check takes long, and it runs before every limit but the one on the body.
MAX_CHECKED_LENGTH: Final = 4_000
_NO_BUDGET: Final = frozenset(
    {
        ExplainErrorCode.DISABLED,
        ExplainErrorCode.BUDGET_REACHED,
        ExplainErrorCode.HOURLY_BUDGET_REACHED,
    }
)


def _question_call(model: ModelProfile, limits: Limits) -> PaidCall:
    return PaidCall(
        purpose=Purpose.QUESTION,
        model=model,
        system=SYSTEM_PROMPT,
        prompt_version=PROMPT_VERSION,
        output_schema=OUTPUT_SCHEMA,
        seconds=limits.call_seconds,
        max_output_tokens=limits.max_output_tokens,
    )


def _report_call(model: ModelProfile, limits: Limits) -> PaidCall:
    return PaidCall(
        purpose=Purpose.REPORT,
        model=model,
        system=REPORT_PROMPT,
        prompt_version=REPORT_PROMPT_VERSION,
        output_schema=REPORT_SCHEMA,
        seconds=limits.report_call_seconds,
        max_output_tokens=limits.max_report_tokens,
    )


def _review_call(model: ModelProfile, limits: Limits) -> PaidCall:
    return PaidCall(
        purpose=Purpose.REVIEW,
        model=model.review_model,
        system=REVIEW_PROMPT,
        prompt_version=REVIEW_PROMPT_VERSION,
        output_schema=REVIEW_SCHEMA,
        seconds=limits.review_seconds,
        max_output_tokens=limits.max_review_tokens,
    )


def _utc_now() -> datetime:
    return datetime.now(UTC)


class ExplainService:
    """`provider` or `store` is `None` while the AI explanation is unavailable."""

    def __init__(
        self,
        *,
        ai: AiSettings | None,
        provider: LlmProvider | None,
        store: UsageStore | None,
        bazi: BaziService,
        calendar: CalendarService,
        limits: Limits | None = None,
        clock: Callable[[], datetime] = _utc_now,
        timer: Callable[[], float] = time.monotonic,
    ) -> None:
        self._ai = ai
        self._bazi = bazi
        self._calendar = calendar
        self._limits = limits = limits or Limits()
        self._clock = clock
        self._timer = timer
        self._metered = (
            MeteredProvider(ai, provider, store)
            if ai is not None and provider is not None and store is not None
            else None
        )
        self._slots = Slots(
            source_limit=ai.source_concurrency if ai else 1,
            total_limit=ai.total_concurrency if ai else 1,
            queue_limit=ai.queue_limit if ai else 1,
            wait_seconds=limits.queue_seconds,
        )
        self._threads = ThreadPoolExecutor(2, thread_name_prefix="explain")

    def close(self) -> None:
        self._threads.shutdown(wait=False)
        if self._metered is not None:
            self._metered.close()

    async def status(self) -> Status:
        if self._ai is None or self._metered is None:
            return Status(self._ai, ExplainErrorCode.DISABLED)
        call = _question_call(self._ai.model, self._limits)
        return Status(self._ai, await self._metered.unavailable(call))

    async def answer(
        self, question: Question, *, chart: Callable[[], BaziChartInput], source: str
    ) -> Answer:
        """`chart` is read only after the danger check; `source` identifies the client.

        Raises `ExplainError`, or the chart errors of 001 and 002 unchanged.
        """
        started = self._timer()
        if danger := await self._in_thread(lambda: _danger_in(question)):
            return Answer(danger)
        question = _checked(question)
        model, metered = self._available(question.terms_id)
        sheet = await self._in_thread(lambda: self._facts(question, chart()))
        async with self._slot(source):
            return await self._ask(metered, model, question, sheet, started)

    async def report(
        self, terms_id: str | None, *, chart: Callable[[], BaziChartInput], source: str
    ) -> Report:
        """The five sections of spec US4; raises like `answer`."""
        started = self._timer()
        model, metered = self._available(terms_id)
        sheet = await self._in_thread(lambda: self._report_facts(chart()))
        keys = writable_keys(sheet)
        if not keys:
            return assemble(keys, {}, sheet)
        async with self._slot(source):
            return await self._write(metered, model, keys, sheet, started)

    def _available(self, terms_id: str | None) -> tuple[ModelProfile, MeteredProvider]:
        ai, metered = self._ai, self._metered
        if ai is not None and terms_id != ai.terms_id:
            raise ExplainError(ExplainErrorCode.CONSENT_REQUIRED)
        if ai is None or metered is None:
            raise ExplainError(ExplainErrorCode.DISABLED)
        return ai.model, metered

    @asynccontextmanager
    async def _slot(self, source: str) -> AsyncGenerator[None]:
        try:
            async with self._slots.hold(source):
                yield
        except BusyError:
            raise ExplainError(
                ExplainErrorCode.RATE_LIMITED,
                retry_after_seconds=math.ceil(self._limits.queue_seconds),
            ) from None

    async def _in_thread[T](self, work: Callable[[], T]) -> T:
        return await asyncio.get_running_loop().run_in_executor(self._threads, work)

    def _facts(self, question: Question, chart: BaziChartInput) -> FactSheet:
        result = self._bazi.chart(chart)
        gregorian, lunar = self._birth_dates(chart)
        found = frozenset[str]().union(
            *(
                find_personal_data(text, gregorian=gregorian, lunar=lunar)
                for text in question.texts
            )
        )
        if found:
            raise ExplainError(ExplainErrorCode.PERSONAL_DATA, categories=found)
        sheet = self._sheet(result, chart)
        _check_codes(question, sheet)
        return sheet

    def _report_facts(self, chart: BaziChartInput) -> FactSheet:
        result = self._bazi.chart(chart)
        if result.candidates is not None:
            raise ExplainError(ExplainErrorCode.REPORT_NOT_SUPPORTED)
        return self._sheet(result, chart)

    def _sheet(self, result: BaziChartResult, chart: BaziChartInput) -> FactSheet:
        return build_fact_sheet(
            result,
            now=self._clock(),
            timezone=chart.moment.timezone or "",
            lichun_at=lichun_of(self._calendar),
        )

    def _birth_dates(
        self, chart: BaziChartInput
    ) -> tuple[tuple[int, int, int], tuple[int, int, int]]:
        """The birth date in both calendars; the chart was already computed from it."""
        moment = chart.moment
        if (day := moment.gregorian_date) is not None:
            date = f"{day.year:04}-{day.month:02}-{day.day:02}"
            both = self._calendar.gregorian_to_lunar(date)
        else:
            entered = moment.lunar_date
            if entered is None or entered.month is None or entered.day is None:
                raise ValueError("a computed chart has a full birth date")
            both = self._calendar.lunar_to_gregorian(
                LunarDateInput(
                    entered.year,
                    entered.month,
                    bool(entered.is_leap_month),
                    entered.day,
                )
            )
        civil, lunar = both.gregorian_date, both.lunar_date
        return (
            (civil.year, civil.month, civil.day),
            (lunar.lunar_year, lunar.month, lunar.day),
        )

    async def _ask(
        self,
        metered: MeteredProvider,
        model: ModelProfile,
        question: Question,
        sheet: FactSheet,
        started: float,
    ) -> Answer:
        try:
            return await self._attempt(
                metered, model, user_content(question, sheet), sheet
            )
        except RejectedDraftError as error:
            rejected_for = error.categories
        remaining = self._limits.total_seconds - (self._timer() - started)
        if remaining < self._limits.call_seconds + self._limits.review_seconds:
            return Answer(AnswerKind.SAFE_FALLBACK)
        content = user_content(question, sheet, rejected_for=rejected_for)
        try:
            return await self._attempt(metered, model, content, sheet)
        except RejectedDraftError:
            return Answer(AnswerKind.SAFE_FALLBACK)
        except ExplainError as error:
            if error.code in _NO_BUDGET:
                return Answer(AnswerKind.SAFE_FALLBACK)
            raise

    async def _attempt(
        self,
        metered: MeteredProvider,
        model: ModelProfile,
        content: str,
        sheet: FactSheet,
    ) -> Answer:
        """One answer that passed both checks, or `RejectedDraftError`."""

        async def judge(result: ProviderResult) -> tuple[Answer, str]:
            answer = await self._in_thread(lambda: review(result, sheet))
            return answer, answer.kind.value

        call = _question_call(model, self._limits)
        answer = await metered.generate(call, content, judge)
        if not answer.sections:  # the page shows a fixed text
            return answer
        (section,) = answer.sections
        texts = {"body": displayed_text(section.text, section.basis)}
        try:
            rejected = await self._review(metered, model, texts)
        except ExplainError as error:
            if error.code in _NO_BUDGET:
                return Answer(AnswerKind.SAFE_FALLBACK)
            raise
        if rejected:
            raise RejectedDraftError(frozenset[str]().union(*rejected.values()))
        return answer

    async def _write(
        self,
        metered: MeteredProvider,
        model: ModelProfile,
        keys: tuple[ReportKey, ...],
        sheet: FactSheet,
        started: float,
    ) -> Report:
        content = report_content(keys, sheet)
        checked = await self._attempt_report(metered, model, content, keys, sheet)
        remaining = self._limits.report_total_seconds - (self._timer() - started)
        needed = self._limits.report_call_seconds + self._limits.review_seconds
        if checked is not None and checked.problems and remaining >= needed:
            first = checked
            content = report_content(keys, sheet, rejected_for=first.problems)
            try:
                rewritten = await self._attempt_report(
                    metered, model, content, keys, sheet
                )
            except ExplainError as error:
                if not first.sections and error.code not in _NO_BUDGET:
                    raise
            else:
                # Sections that passed both checks the first time are never lost.
                if rewritten is not None:
                    checked = rewritten.or_from(first)
                elif not first.sections:
                    checked = None
        if checked is None:
            return Report(AnswerKind.DECLINED)
        if not checked.sections:
            return Report(AnswerKind.SAFE_FALLBACK)
        return assemble(keys, checked.sections, sheet)

    async def _attempt_report(
        self,
        metered: MeteredProvider,
        model: ModelProfile,
        content: str,
        keys: tuple[ReportKey, ...],
        sheet: FactSheet,
    ) -> CheckedReport | None:
        """One report after both checks; `None` when the provider refused."""

        async def judge(result: ProviderResult) -> tuple[CheckedReport | None, str]:
            checked = await self._in_thread(lambda: check_report(result, keys, sheet))
            if checked is None:
                return None, AnswerKind.DECLINED.value
            return checked, "rejected" if checked.problems else AnswerKind.ANSWER.value

        call = _report_call(model, self._limits)
        checked = await metered.generate(call, content, judge)
        if checked is None or not checked.sections:
            return checked
        texts = {
            key.value: displayed_text(section.text, section.basis)
            for key, section in checked.sections.items()
        }
        try:
            rejected = await self._review(metered, model, texts)
        except ExplainError as error:
            if error.code in _NO_BUDGET:  # nothing was reviewed, so nothing is shown
                return CheckedReport({}, {})
            raise
        return checked.without(rejected)

    async def _review(
        self, metered: MeteredProvider, model: ModelProfile, texts: Mapping[str, str]
    ) -> dict[str, frozenset[str]]:
        """The sections the reviewer model rejects; one call for all of them."""

        async def judge(
            result: ProviderResult,
        ) -> tuple[dict[str, frozenset[str]], str]:
            rejected = rejected_sections(result, texts)
            return rejected, "rejected" if rejected else "passed"

        call = _review_call(model, self._limits)
        return await metered.generate(call, review_content(texts), judge)


def _danger_in(question: Question) -> AnswerKind | None:
    """`CRISIS`, `PROTECTION` or neither; also for a text that is too long.

    What the browser returns as an answer of the AI may be forged, so it is checked for
    a crisis too, without the rules that a normal answer meets by chance. `TOO_LARGE`
    when nothing was found in the part of the user text that is read.
    """
    if any(
        detect_crisis(turn.text, written_by_ai=True)
        for turn in question.history
        if turn.role == "assistant"
    ):
        return AnswerKind.CRISIS
    texts = [question.text, *(t.text for t in question.history if t.role == "user")]
    read: list[str] = []
    left = MAX_CHECKED_LENGTH
    for text in texts:
        read.append(text[:left])
        left -= len(text)
        if left < 0:
            break
    if any(map(detect_crisis, read)):
        return AnswerKind.CRISIS
    if any(map(detect_violence, read)):
        return AnswerKind.PROTECTION
    if left < 0:
        raise ExplainError(ExplainErrorCode.TOO_LARGE)
    return None


def _checked(question: Question) -> Question:
    """The trimmed question; sizes are checked here, after the crisis check."""
    text = question.text.strip()
    if not 1 <= len(text) <= MAX_QUESTION_LENGTH or _has_control(text):
        raise ExplainError(ExplainErrorCode.INVALID_QUESTION, field="question")
    roles = [turn.role for turn in question.history]
    if (
        len(roles) > MAX_TURNS
        or roles != ["user", "assistant"] * (len(roles) // 2)
        or any(
            len(turn.text) > MAX_TURN_LENGTH or _has_control(turn.text, allowed="\n")
            for turn in question.history
        )
    ):
        raise ExplainError(ExplainErrorCode.INVALID_QUESTION, field="history")
    return replace(question, text=text)


def _has_control(text: str, allowed: str = "") -> bool:
    return any(unicodedata.category(c) == "Cc" and c not in allowed for c in text)


def _check_codes(question: Question, sheet: FactSheet) -> None:
    """Earlier answers may only name facts of this chart and known terms."""
    known = {"fact": {fact.id for fact in sheet.facts}, "term": set(TERMS)}
    for turn in question.history:
        if turn.role == "assistant" and any(
            match[2] not in known[match[1]] for match in PLACEHOLDER.finditer(turn.text)
        ):
            raise ExplainError(ExplainErrorCode.INVALID_QUESTION, field="history")
