"""Writes answers and reports with paid calls (003 T022, T030, T059b; FR-013, FR-039).

A text passes the program checks and then the reviewer model; whatever either of them
rejects is written again once, from its own words with the bad ones marked (`rewrite`).
Where every problem has its sentence that is only a few new sentences (`changes`), so
that the reader does not wait for a whole text again (SC-007). When the rewrite has one
bad sentence left, that sentence goes, once, and both checks read the rest (`left_out`).
Only a text that passed both is judged for its quality, and a platitude is worth that
one rewrite too, if nothing else has used it. Whatever becomes of that rewrite, the
version that passed is still there (research R-16). A report is two calls at the same
time, each with checks and a rewrite of its own; an answer is one, whose halves are
reviewed at the same time (R-07a).

`metered` reserves and settles every call.
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable, Mapping, Sequence
from concurrent.futures import Executor
from dataclasses import dataclass, replace
from typing import Final

from hbof.explain.application.additions import complete_answer, complete_report
from hbof.explain.application.ai_review import (
    cut_for_review,
    displayed_text,
    half_content,
    review_content,
)
from hbof.explain.application.changes import (
    ANSWER_CHANGES_SCHEMA,
    REPORT_CHANGES_SCHEMA,
)
from hbof.explain.application.draft import (
    OUTPUT_SCHEMA,
    RejectedDraftError,
    basis_of,
    review,
    review_again,
    review_changes,
    review_rest,
)
from hbof.explain.application.metered import MeteredProvider, PaidCall
from hbof.explain.application.models import (
    Answer,
    AnswerKind,
    Limits,
    Question,
    Report,
    ReportKey,
    Section,
)
from hbof.explain.application.prompt import (
    PROMPT_VERSION,
    REPORT_PROMPT,
    REPORT_PROMPT_VERSION,
    REPORT_REWRITE_PROMPT,
    REPORT_REWRITE_PROMPT_VERSION,
    REWRITE_PROMPT,
    REWRITE_PROMPT_VERSION,
    SYSTEM_PROMPT,
    answer_changes_content,
    report_changes_content,
    report_content,
    user_content,
)
from hbof.explain.application.report import (
    REPORT_SCHEMA,
    CheckedReport,
    WrittenHalf,
    check_changes,
    check_report,
    combine,
)
from hbof.explain.application.reviewing import (
    BODY,
    review_call,
    review_parts,
    review_sections,
)
from hbof.explain.application.rewrite import (
    Rejected,
    find_vagueness,
    mark_quotes,
)
from hbof.explain.domain.errors import ExplainError, ExplainErrorCode
from hbof.explain.domain.facts import Fact, FactSheet, rule_of
from hbof.explain.domain.quality import is_said
from hbof.explain.domain.question import Asked, read_question
from hbof.explain.domain.reading import Topic
from hbof.explain.infrastructure.usage import Purpose
from hbof.shared.llm.profiles import ModelProfile
from hbof.shared.llm.provider import ProviderResult

_NO_BUDGET: Final = frozenset(
    {
        ExplainErrorCode.DISABLED,
        ExplainErrorCode.BUDGET_REACHED,
        ExplainErrorCode.HOURLY_BUDGET_REACHED,
    }
)
#: The outcome of a call whose text passed but holds a platitude.
_LOW_QUALITY: Final = "low_quality"
_TOPICS: Final[tuple[Topic, ...]] = ("work", "money", "love", "family", "health")
_STARTUP: Final = "work.startup"


def question_call(model: ModelProfile, limits: Limits) -> PaidCall:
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


def _answer_changes_call(model: ModelProfile, limits: Limits) -> PaidCall:
    """For new passages in an answer, not all of it."""
    return replace(
        question_call(model, limits),
        system=REWRITE_PROMPT,
        prompt_version=REWRITE_PROMPT_VERSION,
        output_schema=ANSWER_CHANGES_SCHEMA,
        max_output_tokens=limits.max_rewrite_tokens,
    )


def _report_changes_call(model: ModelProfile, limits: Limits) -> PaidCall:
    return replace(
        _report_call(model, limits),
        system=REPORT_REWRITE_PROMPT,
        prompt_version=REPORT_REWRITE_PROMPT_VERSION,
        output_schema=REPORT_CHANGES_SCHEMA,
        max_output_tokens=limits.max_rewrite_tokens,
    )


@dataclass(frozen=True, slots=True)
class Writer:
    """What one request writes with: its chart, its model and its time."""

    metered: MeteredProvider
    model: ModelProfile
    limits: Limits
    sheet: FactSheet
    #: Seconds since the request came in.
    elapsed: Callable[[], float]
    #: For the checks: the event loop only waits.
    threads: Executor

    # --- an answer ---

    async def answer(self, question: Question) -> Answer:
        asked = _read(question, self.sheet.this_year)
        answer = await self._write_answer(question, asked)
        return await self._in_thread(lambda: complete_answer(answer, asked, self.sheet))

    async def _write_answer(self, question: Question, asked: Asked) -> Answer:
        try:
            answer = await self._reviewed(await self._attempt_answer(question, asked))
        except RejectedDraftError as error:
            return await self._write_answer_again(question, asked, error)
        vague = _vagueness_of(answer)
        if not vague or not self._has_time_for_an_answer():
            return answer
        asked = _with_investment(asked, answer.is_on_investment)
        found = answer
        try:
            found = await self._rewrite_answer(question, asked, answer, vague)
            rewritten = await self._reviewed(found)
        except RejectedDraftError as error:
            found = error.answer
        except ExplainError:
            pass  # what the draft found counts, also when nobody could review it
        else:
            if rewritten.kind in (AnswerKind.CRISIS, AnswerKind.PROTECTION):
                return rewritten
            if rewritten.sections and not _vagueness_of(rewritten):
                return _with_the_findings_of(rewritten, answer)
        return await self._in_thread(
            lambda: review_again(
                answer, found, self.sheet, asked.topics, in_story=asked.in_story
            )
        )

    async def _write_answer_again(
        self,
        question: Question,
        asked: Asked,
        first: RejectedDraftError,
    ) -> Answer:
        """The fixed text when the rewrite is rejected too, or cannot be had."""
        draft = first.answer
        asked = _with_investment(asked, first.is_on_investment)
        fallback = Answer(
            AnswerKind.SAFE_FALLBACK,
            topics=draft.topics,
            is_on_investment=asked.is_on_investment,
            see_doctor=draft.see_doctor,
        )
        if not self._has_time_for_an_answer():
            return fallback
        try:
            answer = await self._reviewed(
                await self._rewrite_answer(question, asked, draft, first.rejected)
            )
        except RejectedDraftError as error:
            fallback = _with_the_findings_of(
                replace(fallback, topics=draft.topics | error.answer.topics),
                error.answer,
            )
            rest = await self._without_the_bad_sentence(asked, fallback, error)
            return rest or fallback
        except ExplainError as error:
            if error.code in _NO_BUDGET:
                return fallback
            raise
        # A refusal names no topics, and the page still has to tell about health.
        answer = replace(answer, topics=draft.topics | answer.topics)
        return _with_the_findings_of(answer, draft)

    async def _without_the_bad_sentence(
        self, asked: Asked, fallback: Answer, error: RejectedDraftError
    ) -> Answer | None:
        """What is left of the rewrite, when both checks pass that too (FR-013).

        They start again, because it is another text, and no second sentence goes.
        `fallback` has what both drafts found about the question.
        """

        def check() -> Answer | None:
            rest = review_rest(error, self.sheet, asked.topics)
            if rest is None:
                return None
            rest = _with_the_findings_of(
                replace(rest, topics=fallback.topics), fallback
            )
            return _with_its_bad_news(rest, error.rejected, asked, self.sheet)

        rest = await self._in_thread(check)
        if rest is None or not self._has_time_for_a_review(self.limits.total_seconds):
            return None
        try:
            return await self._reviewed(rest)
        except RejectedDraftError:
            return None

    async def _rewrite_answer(
        self, question: Question, asked: Asked, first: Answer, rejected: Rejected
    ) -> Answer:
        """The second and last attempt; only new passages in `first` where they do.

        As for the first one, the reviewer model has not read it yet.
        """
        if not rejected.is_located:
            return await self._attempt_answer(question, asked, rejected)

        def check(result: ProviderResult) -> Answer:
            return review_changes(result, first, rejected, self.sheet, asked.topics)

        call = _answer_changes_call(self.model, self.limits)
        content = answer_changes_content(question, self.sheet, first, rejected)
        return await self._pay_for_answer(call, content, check)

    async def _attempt_answer(
        self,
        question: Question,
        asked: Asked,
        rejected: Rejected | None = None,
    ) -> Answer:
        """A whole answer; `rejected` is the version that it replaces."""

        def check(result: ProviderResult) -> Answer:
            return review(
                result,
                self.sheet,
                asked.topics,
                in_story=asked.in_story,
                is_on_investment=asked.is_on_investment,
                has_symptom=asked.mentions_symptom,
            )

        call = question_call(self.model, self.limits)
        content = user_content(question, self.sheet, rejected=rejected)
        return await self._pay_for_answer(call, content, check)

    async def _pay_for_answer(
        self, call: PaidCall, content: str, check: Callable[[ProviderResult], Answer]
    ) -> Answer:
        """An answer that passed the checks of the program, or `RejectedDraftError`."""

        async def judge(result: ProviderResult) -> tuple[Answer, str]:
            answer = await self._in_thread(lambda: check(result))
            is_vague = _vagueness_of(answer) is not None
            return answer, _LOW_QUALITY if is_vague else answer.kind.value

        return await self.metered.generate(call, content, judge)

    async def _reviewed(self, answer: Answer) -> Answer:
        """`answer` when the reviewer model passes it, or `RejectedDraftError`."""
        if not answer.sections:  # the page shows a fixed text
            return answer
        (section,) = answer.sections
        try:
            rejected = await self._review_answer(section)
        except ExplainError as error:
            if error.code in _NO_BUDGET:
                return Answer(
                    AnswerKind.SAFE_FALLBACK,
                    topics=answer.topics,
                    is_on_investment=answer.is_on_investment,
                    see_doctor=answer.see_doctor,
                )
            raise
        if rejected:
            raise RejectedDraftError(rejected, answer)
        return answer

    async def _review_answer(self, section: Section) -> Rejected | None:
        """In two halves where it is long: the reader waits for the slower one only."""
        show = _shown(section)

        def content(half: str) -> str:
            cited = basis_of(half, self.sheet)
            elsewhere = [fact for fact in section.basis if fact not in cited]
            return half_content(BODY, show(half), cited, elsewhere)

        contents = list(map(content, cut_for_review(section.text, show)))
        call = review_call(self.model, self.limits)
        objections = await review_parts(self.metered, call, contents)
        return mark_quotes(section.text, objections, show) if objections else None

    def _has_time_for_an_answer(self) -> bool:
        return self._has_time_for_a_review(
            self.limits.total_seconds - self.limits.call_seconds
        )

    # --- a report ---

    async def report(self, halves: Sequence[tuple[ReportKey, ...]]) -> Report:
        """Neither half stops the other one; `ExplainError` when both failed."""
        async with asyncio.TaskGroup() as group:
            tasks = [group.create_task(self._write_half(keys)) for keys in halves]
        written = [task.result() for task in tasks]
        return await self._in_thread(
            lambda: complete_report(combine(written, self.sheet), self.sheet)
        )

    async def _write_half(self, keys: tuple[ReportKey, ...]) -> WrittenHalf:
        try:
            checked = await self._write_sections(keys)
        except ExplainError as error:
            return WrittenHalf(keys, failed=error)
        if checked is None:
            return WrittenHalf(keys, failed=AnswerKind.DECLINED)
        return WrittenHalf(keys, checked.sections)

    async def _write_sections(
        self, keys: tuple[ReportKey, ...]
    ) -> CheckedReport | None:
        """The sections that passed; `None` when the provider refused."""
        first = await self._attempt_sections(keys)
        if first is None or not first.faults or not self._has_time_for_a_half():
            return first
        try:
            rewritten = await self._rewrite_sections(keys, first.faults)
        except ExplainError as error:
            if first.sections or error.code in _NO_BUDGET:
                return first
            raise
        # Sections that passed both checks the first time are never lost.
        if rewritten is None:
            return first if first.sections else None
        return await self._without_bad_sentences(rewritten.or_from(first))

    async def _without_bad_sentences(self, checked: CheckedReport) -> CheckedReport:
        """What is left of the rejected sections, where both checks pass it (FR-013).

        One review reads all of them, and no section loses a second sentence.
        """
        rests = await self._in_thread(lambda: checked.without_bad_sentences(self.sheet))
        total = self.limits.report_total_seconds
        if not rests.sections or not self._has_time_for_a_review(total):
            return checked
        try:
            rests = await self._reviewed_sections(rests)
        except ExplainError as error:
            if checked.sections or error.code in _NO_BUDGET:
                return checked
            raise
        return rests.or_from(checked)

    async def _rewrite_sections(
        self, keys: tuple[ReportKey, ...], faults: Mapping[ReportKey, Rejected]
    ) -> CheckedReport | None:
        """All sections again, or only new passages in the bad ones where they do."""
        if not all(rejected.is_located for rejected in faults.values()):
            return await self._attempt_sections(keys, faults)

        call = _report_changes_call(self.model, self.limits)
        content = report_changes_content(faults, self.sheet)
        return await self._pay_for_sections(
            call, content, lambda result: check_changes(result, faults, self.sheet)
        )

    async def _attempt_sections(
        self,
        keys: tuple[ReportKey, ...],
        rejected: Mapping[ReportKey, Rejected] | None = None,
    ) -> CheckedReport | None:
        call = _report_call(self.model, self.limits)
        content = report_content(keys, self.sheet, rejected=rejected)
        return await self._pay_for_sections(
            call, content, lambda result: check_report(result, keys, self.sheet)
        )

    async def _pay_for_sections(
        self,
        call: PaidCall,
        content: str,
        check: Callable[[ProviderResult], CheckedReport | None],
    ) -> CheckedReport | None:
        """What passed both checks and what did not; `None` for a refusal."""

        async def judge(result: ProviderResult) -> tuple[CheckedReport | None, str]:
            checked = await self._in_thread(lambda: check(result))
            if checked is None:
                return None, AnswerKind.DECLINED.value
            if checked.problems:
                return checked, "rejected"
            return checked, _LOW_QUALITY if checked.faults else AnswerKind.ANSWER.value

        checked = await self.metered.generate(call, content, judge)
        if checked is None or not checked.sections:
            return checked
        try:
            return await self._reviewed_sections(checked)
        except ExplainError as error:
            if error.code in _NO_BUDGET:  # nothing was reviewed, so nothing is shown
                return CheckedReport({}, {})
            raise

    async def _reviewed_sections(self, checked: CheckedReport) -> CheckedReport:
        """`checked` without the sections that the reviewer model rejects."""
        verdict = await self._review_sections(
            {key.value: section for key, section in checked.sections.items()}
        )
        return checked.without(verdict)

    def _has_time_for_a_half(self) -> bool:
        return self._has_time_for_a_review(
            self.limits.report_total_seconds - self.limits.report_call_seconds
        )

    async def _review_sections(
        self, sections: Mapping[str, Section]
    ) -> dict[str, Rejected]:
        """The sections the reviewer model rejects; one call for all of them."""
        texts = {
            key: _shown(section)(section.text) for key, section in sections.items()
        }
        basis = {key: section.basis for key, section in sections.items()}
        call = review_call(self.model, self.limits)
        content = review_content(texts, basis)
        verdict = await review_sections(self.metered, call, content, texts)
        return {
            key: mark_quotes(sections[key].text, quotes, _shown(sections[key]))
            for key, quotes in verdict.items()
        }

    # --- both ---

    def _has_time_for_a_review(self, until: float) -> bool:
        """`until` is when it has to be over, in seconds since the request came in."""
        return until - self.elapsed() >= self.limits.review_seconds

    async def _in_thread[T](self, work: Callable[[], T]) -> T:
        return await asyncio.get_running_loop().run_in_executor(self.threads, work)


def _read(question: Question, this_year: int) -> Asked:
    earlier = [turn.text for turn in question.history if turn.role == "user"]
    return read_question(question.text, earlier, this_year=this_year)


def _with_investment(asked: Asked, is_found: bool) -> Asked:
    """The rewrite may miss what the first draft found about the question."""
    return replace(asked, is_on_investment=asked.is_on_investment or is_found)


def _with_the_findings_of(answer: Answer, *drafts: Answer) -> Answer:
    """`answer`, with the symptom and the investment that one of the drafts found.

    Either draft is enough (FR-039, FR-040).
    """
    found = (answer, *drafts)
    return replace(
        answer,
        see_doctor=any(draft.see_doctor for draft in found),
        is_on_investment=any(draft.is_on_investment for draft in found),
    )


def _with_its_bad_news(
    rest: Answer, rejected: Rejected, asked: Asked, sheet: FactSheet
) -> Answer | None:
    """`rest`, so that the system tells the bad news that `rejected` had (FR-038).

    Its topic opens like that of good news. `None` where the system adds nothing even
    so: the reader would get the good side alone. Beside a symptom the system tells
    nothing on health, so none of that is lost (FR-040).
    """
    is_ill = rest.see_doctor or asked.mentions_symptom
    whole = "".join(part.text for part in rejected.passages)
    lost = [
        fact
        for fact in basis_of(whole, sheet)
        if _is_a_warning(fact)
        and fact not in rest.sections[0].basis
        and not (is_ill and rule_of(fact.id).startswith("health."))
    ]

    def has_all(answer: Answer) -> bool:
        (section,) = complete_answer(answer, asked, sheet).sections
        return all(_is_told(fact, section) for fact in lost)

    if not lost or has_all(rest):
        return rest
    named = asked.about(rest.topics)
    if asked.asks_time and not named:
        # It gets the years of every topic, and with one of them open only of that one.
        return None
    rules = [rule_of(fact.id) for fact in lost]
    opened = {t for t in _TOPICS if any(rule.startswith(f"{t}.") for rule in rules)}
    rest = replace(rest, topics=named | opened)
    return rest if has_all(rest) else None


def _is_a_warning(fact: Fact) -> bool:
    """Bad news, or what the chart says on starting a business.

    That one is neutral by its rule, but it may say 「比較不適合」 (R-16).
    """
    return fact.category == "signal" and (
        fact.params["direction"] in ("unfavorable", "mixed")
        or rule_of(fact.id) == _STARTUP
    )


def _is_told(finding: Fact, section: Section) -> bool:
    """By itself, or among the years to watch."""
    if is_said(finding, (*section.basis, *section.added_signals, *section.health)):
        return True
    topic = rule_of(finding.id).partition(".")[0]
    return any(
        finding.params.get("year") in years
        for fact in section.added_signals
        if fact.candidate == finding.candidate
        and rule_of(fact.id).startswith(f"{topic}.")
        and isinstance(years := fact.params.get("years"), tuple)
    )


def _vagueness_of(answer: Answer) -> Rejected | None:
    """An answer has one section, or none where the page shows a fixed text."""
    return find_vagueness(answer.sections[0].text) if answer.sections else None


def _shown(section: Section) -> Callable[[str], str]:
    """How the page shows a part of its text."""
    return lambda part: displayed_text(part, section.basis)
