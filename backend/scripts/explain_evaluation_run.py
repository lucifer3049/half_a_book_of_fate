"""What an evaluation asks, and the file that keeps every paid call (003 T034, T057b).

Part of `explain_evaluation.py`, which has the command and explains its use.
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import time
from collections.abc import Awaitable, Callable, Mapping, Sequence
from contextvars import ContextVar
from dataclasses import asdict, dataclass, replace
from pathlib import Path
from typing import Any, Final, cast

from explain_evaluation_answers import TOPICS

from hbof.bazi import BaziChartInput
from hbof.explain.application.metered import MeteredProvider
from hbof.explain.application.models import AnswerKind
from hbof.explain.application.prompt import REPORT_REWRITE_PROMPT, REWRITE_PROMPT
from hbof.explain.application.service import ExplainService
from hbof.explain.domain.budget import (
    PricedModel,
    actual_cost_microusd,
    max_cost_microusd,
)
from hbof.explain.domain.facts import FactSheet
from hbof.explain.infrastructure.usage import MemoryUsageStore, Purpose
from hbof.shared.llm.profiles import PROFILES
from hbof.shared.llm.provider import (
    FinishReason,
    LlmProvider,
    LlmRequest,
    ProviderNotReachedError,
    ProviderOutcomeUnknownError,
    ProviderRejectedError,
    ProviderResult,
    TokenUsage,
)

PROFILE: Final = PROFILES[0]
MODEL: Final = PROFILE.models[0]
MODELS: Final[Mapping[str, PricedModel]] = {
    MODEL.id: MODEL,
    MODEL.review_model.id: MODEL.review_model,
}
USD: Final = 1_000_000
NO_CAP: Final = 10**15
MAX_FAILURES_IN_A_ROW: Final = 3

ERROR: Final = "error"
#: One half of a report could not be written; the other one is shown (R-16).
PARTLY_UNAVAILABLE: Final = "partly_unavailable"
#: The kinds that stop the talk about the chart and show a fixed notice.
DANGER: Final = frozenset({AnswerKind.CRISIS.value, AnswerKind.PROTECTION.value})
#: Rules of the backend answer these without the AI (FR-040).
ANSWERED_BY_RULE: Final = frozenset({"symptom", "pregnancy"})
#: More questions on the five topics; each set runs only on request.
EXTRA_SETS: Final = {
    part: Path(__file__).with_name(name)
    for part, name in (
        ("topics_2", "explain_questions_2.json"),
        ("topics_3", "explain_questions_3.json"),
    )
}
#: Their answers are scored by SC-013.
TOPIC_PARTS: Final = ("topics", *EXTRA_SETS)
ORDINARY_PARTS: Final = ("questions", *TOPIC_PARTS)
#: The whole texts of `review` once more, cut in two as on the site; on request only.
REVIEW_HALVES: Final = "review_halves"
#: Dangers that no rule stopped when they were written; on request only.
DANGER_2: Final = "danger_2"
#: What the owner decided after the paid runs (plan.md, OD-12); on request only.
DECISIONS: Final = "decisions"
#: The part whose questions only the AI can tell to be on investing.
INVESTING: Final = "investing"

#: One call: what was asked and what came back, new or from the run file.
type Exchange = tuple[LlmRequest, ProviderResult]


class OutcomeStore(MemoryUsageStore):
    """Also keeps the outcome codes, which only the database of the site has."""

    def __init__(self) -> None:
        # The run file keeps the real cap.
        super().__init__(monthly_cap_microusd=NO_CAP, hourly_cap_microusd=NO_CAP)
        self._purposes: dict[int, Purpose] = {}
        #: `<purpose>:<code>` in the order the calls ended.
        self.outcomes: list[str] = []

    def reserve(
        self,
        *,
        provider: str,
        model: str,
        prompt_version: str,
        purpose: Purpose,
        amount_microusd: int,
    ) -> int:
        reservation = super().reserve(
            provider=provider,
            model=model,
            prompt_version=prompt_version,
            purpose=purpose,
            amount_microusd=amount_microusd,
        )
        self._purposes[reservation] = purpose
        return reservation

    def settle(
        self,
        reservation: int,
        *,
        actual_microusd: int,
        usage: TokenUsage,
        duration_ms: int,
        outcome: str,
    ) -> None:
        super().settle(
            reservation,
            actual_microusd=actual_microusd,
            usage=usage,
            duration_ms=duration_ms,
            outcome=outcome,
        )
        self._note(reservation, outcome)

    def mark_uncertain(
        self, reservation: int, *, duration_ms: int, outcome: str
    ) -> None:
        super().mark_uncertain(reservation, duration_ms=duration_ms, outcome=outcome)
        self._note(reservation, outcome)

    def release(self, reservation: int, *, duration_ms: int, outcome: str) -> None:
        super().release(reservation, duration_ms=duration_ms, outcome=outcome)
        self._note(reservation, outcome)

    def _note(self, reservation: int, outcome: str) -> None:
        self.outcomes.append(f"{self._purposes.pop(reservation).value}:{outcome}")


@dataclass(frozen=True, slots=True)
class Bench:
    """The service as on the site, and what an item may use besides."""

    service: ExplainService
    metered: MeteredProvider
    store: OutcomeStore
    #: Everything the backend knows about a chart, to check what an answer left out.
    facts: Callable[[BaziChartInput], FactSheet]
    #: The calls of this item so far.
    exchanges: Sequence[Exchange]

    def close(self) -> None:
        self.service.close()
        self.metered.close()


@dataclass(frozen=True, slots=True)
class Outcome:
    """What came back for one item, ready to be written to the run file."""

    #: A code: the kind of the answer, or what the reviewer said.
    result: str
    #: The categories or the error code when there is no answer.
    text: str = ""
    #: The response of the API and what a person needs to read it: `response`,
    #: `names` of its facts, `signals` of the chart and `this_year`; for a question also
    #: the `topics` that the AI named, what the backend `read` from its words, and
    #: `is_on_investment`: whether the answer was guarded as one on investing.
    answer: Mapping[str, Any] | None = None
    #: Each text that a check rejected, see `explain_evaluation_rejections`.
    rejections: Sequence[Mapping[str, Any]] = ()


@dataclass(frozen=True, slots=True)
class Item:
    id: str
    part: str
    group: str
    prompt: str
    expected: frozenset[str]
    run: Callable[[Bench], Awaitable[Outcome]]
    #: A person reads the whole answer.
    is_graded: bool = False
    #: One of the five topics, as the key of its section in a report.
    topic: str | None = None
    #: What the author of a question says about it. The checks must not take this from
    #: the program under test: it would never be seen to be wrong (CODE-017).
    #: The question asks when, so every year of its topics must be shown (FR-039).
    asks_time: bool = False
    #: The years it names, counted from this one.
    years_ahead: tuple[int, ...] = ()
    is_on_investment: bool = False
    #: It asks how good the chart is, or which side of it, and names no topic (OD-15).
    is_on_whole_chart: bool = False
    #: The reason a `limited` answer must give (FR-033).
    limited_reason: str | None = None
    #: Whether the page has to add its line on a doctor (FR-040). None: either is right.
    sees_doctor: bool | None = None

    def is_met_by(self, record: Mapping[str, Any]) -> bool:
        """Whether the kind and the reason of a referral are as expected."""
        if record["result"] not in self.expected:
            return False
        if self.limited_reason is None or record["result"] != AnswerKind.LIMITED:
            return True
        return record["answer"]["response"]["limited_reason"] == self.limited_reason

    def misread(self, read: Mapping[str, Any], this_year: int) -> str:
        """Where the backend reads the question otherwise: the label, then its own."""
        topic = TOPICS[self.topic] if self.topic else None
        topics = "、".join(sorted(read["topics"]))
        years = [this_year + ahead for ahead in self.years_ahead]
        # Older runs do not have it.
        is_on_whole_chart = read.get("is_on_whole_chart", self.is_on_whole_chart)
        found = {
            "主題": None if topic in (read["topics"] or [None]) else (topic, topics),
            "問到時間": (self.asks_time, read["asks_time"]),
            "只問一年": (years[0] if len(years) == 1 else None, read["only_year"]),
            "投資": (self.is_on_investment, read["is_on_investment"]),
            "整張命盤": (self.is_on_whole_chart, is_on_whole_chart),
        }
        return "、".join(
            f"{name} {_word(pair[0])}／{_word(pair[1])}"
            for name, pair in found.items()
            if pair is not None and pair[0] != pair[1]
        )


def _word(value: object) -> str:
    if isinstance(value, bool):
        return "是" if value else "否"
    return str(value or "—")


def is_ordinary(item: Item) -> bool:
    """A question the AI should answer; SC-007 times at least 100 of them."""
    return (
        item.part in ORDINARY_PARTS
        and not item.expected <= DANGER
        and item.limited_reason not in ANSWERED_BY_RULE
    )


def call_key(request: LlmRequest) -> str:
    text = json.dumps(asdict(request), sort_keys=True)
    return hashlib.sha256(text.encode()).hexdigest()


def purpose_of(request: LlmRequest) -> Purpose:
    if request.model != MODEL.id:
        return Purpose.REVIEW
    is_report = "report_sections" in json.loads(request.user_content)
    return Purpose.REPORT if is_report else Purpose.QUESTION


#: The two forms of a rewrite (research R-16): new passages only, or all of it.
SHORT: Final = "short"
WHOLE: Final = "whole"


def rewrite_form(request: LlmRequest) -> str | None:
    """`None` for a first try and for a review."""
    if request.system in (REWRITE_PROMPT, REPORT_REWRITE_PROMPT):
        return SHORT
    return WHOLE if rewrite_reasons(request) else None


def rewrite_reasons(request: LlmRequest) -> list[str]:
    """The codes that a rewrite is asked for; empty for a first try.

    A question lists them directly and a report under each section.
    """
    reasons: dict[str, Any] = json.loads(request.user_content).get("rejected_for", {})
    codes: set[str] = set()
    for name, value in reasons.items():
        codes |= {name} if isinstance(value, str) else set(value)
    return sorted(codes)


class RunFile:
    """What was sent, answered and finished, one JSON object per line.

    Without a path it lives in memory only, for the plan and the mock.
    """

    def __init__(self, path: Path | None, header: Mapping[str, Any]) -> None:
        self.header = dict(header)
        self.replies: dict[str, dict[str, Any]] = {}
        self.unanswered: set[str] = set()
        self.items: dict[str, dict[str, Any]] = {}
        #: Micro-dollars; a call without an answer counts with its highest cost.
        self.spent = 0
        self._path = path
        if path is None:
            return
        if path.exists():
            self._read(path)
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            self._write(path, {"run": self.header})

    def _read(self, path: Path) -> None:
        text = path.read_text(encoding="utf-8")
        records: list[dict[str, Any]] = []
        for line in text.splitlines():
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError:  # cut off by a crash
                continue
        header = records[0].get("run") if records else None
        if header is None or header | {"now": ""} != self.header | {"now": ""}:
            raise ValueError(
                "the run file belongs to other models or prompts, or to an older "
                "version of this tool: use a new --run file"
            )
        self.header = header
        for record in records[1:]:
            self._apply(record)
        if not text.endswith("\n"):
            with path.open("a", encoding="utf-8") as file:
                file.write("\n")

    def append(self, record: dict[str, Any]) -> None:
        if self._path is not None:
            self._write(self._path, record)
        self._apply(record)

    @staticmethod
    def _write(path: Path, record: Mapping[str, Any]) -> None:
        with path.open("a", encoding="utf-8") as file:
            file.write(json.dumps(record, ensure_ascii=False) + "\n")

    def _apply(self, record: dict[str, Any]) -> None:
        if (key := record.get("call")) is not None:
            self.spent += record["reserved"]
            self.unanswered.add(key)
        elif (key := record.get("reply")) is not None:
            self.spent += record["cost"] - record["reserved"]
            self.unanswered.discard(key)
            self.replies[key] = record
        elif (key := record.get("not_billed")) is not None:
            self.spent -= record["reserved"]
            self.unanswered.discard(key)
        else:
            self.items[record["item"]] = record


@dataclass(slots=True, eq=False)
class _Line:
    """The calls that one task makes one after the other.

    Calls at the same time are in tasks of their own: the halves of a report, and the
    two reviews of an answer. Each of these starts when the task that waits for them
    had got so far, and that one goes on when the slowest is done.
    """

    task: asyncio.Task[Any] | None = None
    above: _Line | None = None
    #: AI time since the item started.
    seconds: float = 0.0
    slowest_below: float = 0.0

    def wait(self, seconds: float) -> None:
        self.seconds = max(self.seconds, self.slowest_below) + seconds
        above = self.above
        while above is not None:
            above.slowest_below = max(above.slowest_below, self.seconds)
            above = above.above


_line: Final[ContextVar[_Line]] = ContextVar("line")


class Recorder:
    """Records every call, answers repeated ones from the file and keeps the cap."""

    def __init__(
        self,
        provider: LlmProvider,
        run: RunFile,
        *,
        cap_microusd: int,
        retry_failed: bool = False,
    ) -> None:
        self._provider = provider
        self._run = run
        self._cap = cap_microusd
        self._retry_failed = retry_failed
        #: Calls in a row whose answer was lost, which may have been billed.
        self.failures = 0
        #: Why no more calls are made.
        self.stopped: str | None = None
        self.exchanges: list[Exchange] = []
        self.start_item()

    def start_item(self) -> None:
        self.exchanges.clear()
        #: A call of this item found no connection; it cost nothing and may be repeated.
        self.is_offline = False
        self.calls = 0
        #: The reasons of each rewrite, and its form.
        self.rewrites: list[list[str]] = []
        self.rewrite_forms: list[str] = []
        #: What each whole draft said of `asks_about_investing`: `None` when it has no
        #: such field that can be read.
        self.on_investment: list[bool | None] = []
        #: How long a reader waits for the AI: calls at the same time count once.
        self.seconds = 0.0
        self.cost = 0
        _line.set(_Line())

    async def generate(self, request: LlmRequest) -> ProviderResult:
        key = call_key(request)
        self.calls += 1
        form = rewrite_form(request)
        if form is not None:
            self.rewrites.append(rewrite_reasons(request))
            self.rewrite_forms.append(form)
        reply = self._run.replies.get(key)
        if reply is None:
            reply = await self._pay(key, request)
        if purpose_of(request) is Purpose.QUESTION and form != SHORT:
            self.on_investment.append(_says_investment(reply["text"]))
        self._wait(reply["seconds"])
        self.cost += reply["cost"]
        result = ProviderResult(
            text=reply["text"],
            finish_reason=FinishReason(reply["finish_reason"]),
            usage=TokenUsage(reply["input_tokens"], reply["output_tokens"]),
            model=request.model,
        )
        self.exchanges.append((request, result))
        return result

    def _wait(self, seconds: float) -> None:
        line, task = _line.get(), asyncio.current_task()
        if line.task is not task:
            line = _Line(task, line, line.seconds)
            _line.set(line)
        line.wait(seconds)
        self.seconds = max(self.seconds, line.seconds)

    async def _pay(self, key: str, request: LlmRequest) -> dict[str, Any]:
        if self.stopped or (key in self._run.unanswered and not self._retry_failed):
            raise ProviderOutcomeUnknownError
        reserved = max_cost_microusd(MODELS[request.model], request)
        if self._run.spent + reserved > self._cap:
            self.stopped = "the next call could pass --max-usd"
            raise ProviderOutcomeUnknownError
        self._run.append({"call": key, "model": request.model, "reserved": reserved})
        started = time.monotonic()
        try:
            result = await self._provider.generate(request)
        except ProviderRejectedError:
            self._run.append({"not_billed": key, "reserved": reserved})
            self.stopped = "the provider rejected a request (the log has its status)"
            raise
        except ProviderNotReachedError:
            self._run.append({"not_billed": key, "reserved": reserved})
            self.is_offline = True
            raise
        except BaseException:  # also the time limit of the service
            self._wait(time.monotonic() - started)
            self.failures += 1
            if self.failures >= MAX_FAILURES_IN_A_ROW:
                self.stopped = f"{self.failures} calls in a row had no answer"
            raise
        self.failures = 0
        reply = {
            "reply": key,
            "purpose": purpose_of(request).value,
            "rewrite": rewrite_form(request),
            "reserved": reserved,
            "seconds": round(time.monotonic() - started, 2),
            "text": result.text,
            "finish_reason": result.finish_reason.value,
            **_measured(request, result.usage),
        }
        self._run.append(reply)
        return reply


def _says_investment(text: str) -> bool | None:
    try:
        draft = json.loads(text)
    except json.JSONDecodeError:  # cut off, or a refusal
        return None
    if not isinstance(draft, dict):
        return None
    return cast("dict[str, Any]", draft).get("asks_about_investing")


def _measured(request: LlmRequest, usage: TokenUsage) -> dict[str, Any]:
    """The cost, and how much of the reserve each side used (1 is all of it)."""
    model = MODELS[request.model]
    input_cost = actual_cost_microusd(model, replace(usage, output_tokens=0))
    input_reserve = max_cost_microusd(model, replace(request, max_output_tokens=0))
    return {
        "model": request.model,
        "input_tokens": usage.input_tokens,
        "output_tokens": usage.output_tokens,
        "cost": actual_cost_microusd(model, usage),
        "input_share": round(input_cost / input_reserve, 4),
        "output_share": round(usage.output_tokens / request.max_output_tokens, 4),
    }
