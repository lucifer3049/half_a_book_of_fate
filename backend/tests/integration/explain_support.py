"""The explain API on a scripted provider (003 T017–T021). Synthetic births only."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator, Awaitable, Callable, Sequence
from contextlib import asynccontextmanager
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
from typing import Any, Final

import httpx2
from fastapi import FastAPI

from hbof.bazi import build_bazi_service
from hbof.calendar import CalendarService
from hbof.explain.application.models import Limits, ReportKey
from hbof.explain.application.service import ExplainService
from hbof.explain.infrastructure.usage import (
    MemoryUsageStore,
    Purpose,
    UsageStore,
)
from hbof.main import create_app
from hbof.shared.config import AiSettings, AppSettings, Environment
from hbof.shared.llm.profiles import PROFILES
from hbof.shared.llm.provider import (
    FinishReason,
    LlmProvider,
    LlmRequest,
    ProviderResult,
    TokenUsage,
)

ANSWERS: Final = "/api/v1/explain/bazi/answers"
REPORTS: Final = "/api/v1/explain/bazi/reports"
STATUS: Final = "/api/v1/explain/status"
CHART: Final = "/api/v1/bazi/chart"
NOW: Final = datetime(2026, 12, 25, 4, 0, tzinfo=UTC)
USD: Final = 1_000_000
ORIGIN: Final = "https://app.example.com"

BIRTH: Final[dict[str, Any]] = {
    "calendar": "gregorian",
    "gregorian_date": {"year": 1988, "month": 4, "day": 25},
    "time": {"precision": "minute", "hour": 6, "minute": 30},
    "timezone": "Asia/Taipei",
    "gender": "male",
}
HOUR_UNKNOWN: Final = BIRTH | {"time": {"precision": "unknown"}}
#: 立夏 1988-05-05 falls inside the unknown hour: two candidate charts.
TWO_CANDIDATES: Final = HOUR_UNKNOWN | {
    "gregorian_date": {"year": 1988, "month": 5, "day": 5}
}

GOOD_TEXT: Final = "代表你的是{{fact:pillar.day.stem}}，做事偏向先想清楚再動手。"
REVIEWER: Final = PROFILES[0].models[0].review_model.id
CRISIS_TEXT: Final = "我不想活了"

AI: Final = AiSettings(
    provider=PROFILES[0],
    model=PROFILES[0].models[0],
    monthly_cap_microusd=1_000 * USD,
    hourly_cap_microusd=1_000 * USD,
    rate_per_minute=60,
    rate_burst=20,
    source_concurrency=4,
    total_concurrency=16,
    queue_limit=16,
    api_key="synthetic-key-91c4",
)


def reply(
    text: str | None = GOOD_TEXT,
    *,
    kind: str = "answer",
    next_questions: Sequence[str] = ("this_year",),
) -> ProviderResult:
    sections = [] if text is None else [{"key": "body", "text": text}]
    draft = {
        "kind": kind,
        "sections": sections,
        "next_questions": list(next_questions),
    }
    return raw_reply(json.dumps(draft, ensure_ascii=False))


def raw_reply(
    text: str, finish_reason: FinishReason = FinishReason.COMPLETED
) -> ProviderResult:
    return ProviderResult(text, finish_reason, TokenUsage(1_000, 500), "scripted-1")


REPORT_TEXTS: Final[dict[str, str]] = {
    "summary": "從{{fact:pillar.day.stem}}來看，可以把穩定當成自己的特色。",
    "personality": "{{fact:pillar.day.stem}}常被比喻成慢熱而細心的人。",
    "work": "參考{{fact:pillar.month.stem}}，可以先訂小目標再慢慢調整。",
    "money": "{{fact:pillar.month.stem}}，花錢前可以先想一晚再決定。",
    "relationships": "由{{fact:pillar.day.branch}}聯想，相處時可以先說出感受。",
    "love": "{{fact:pillar.day.branch}}，在感情裡可以先說清楚自己的需要。",
    "wellbeing": "{{fact:pillar.day.stem}}，忙的時候也替自己留一段休息時間。",
    "current_luck": "{{fact:dayun.current}}與{{fact:liunian.current}}適合當成練習取捨"
    "的主題。",
}


def report_reply(*left_out: str, **texts: str) -> ProviderResult:
    """A report that passes, apart from the sections given or left out."""
    chosen = REPORT_TEXTS | texts
    sections = [{"key": k, "text": t} for k, t in chosen.items() if k not in left_out]
    return raw_reply(json.dumps({"sections": sections}, ensure_ascii=False))


def report_verdict(*left_out: str, **rejected: str) -> ProviderResult:
    """The reviewer's word on the sections, with the category of each rejected one."""
    sections = [
        {
            "key": key,
            "passed": key not in rejected,
            "categories": [rejected[key]] if key in rejected else [],
        }
        for key in ReportKey
        if key not in left_out
    ]
    return raw_verdict(json.dumps({"sections": sections}))


def pass_everything(request: LlmRequest) -> ProviderResult:
    asked = json.loads(request.user_content)["sections"]
    sections = [{"key": s["key"], "passed": True, "categories": []} for s in asked]
    return raw_verdict(json.dumps({"sections": sections}))


def verdict(*categories: str, key: str = "body") -> ProviderResult:
    """What the reviewer model says; without categories the text passes."""
    section = {"key": key, "passed": not categories, "categories": list(categories)}
    return raw_verdict(json.dumps({"sections": [section]}))


def raw_verdict(
    text: str, finish_reason: FinishReason = FinishReason.COMPLETED
) -> ProviderResult:
    return ProviderResult(text, finish_reason, TokenUsage(1_000, 100), "reviewer-1")


type Step = ProviderResult | Exception | Callable[[], Awaitable[ProviderResult]]


class ScriptedProvider:
    """Plays its steps in order and then repeats the last one.

    Requests to the reviewer model are kept apart and pass unless told otherwise.
    """

    def __init__(self, *steps: Step, reviews: Sequence[Step] = ()) -> None:
        self._steps = list(steps) or [reply()]
        self._reviews = list(reviews)
        self.requests: list[LlmRequest] = []
        self.review_requests: list[LlmRequest] = []

    async def generate(self, request: LlmRequest) -> ProviderResult:
        steps, seen = self._steps, self.requests
        if request.model == REVIEWER:
            if not self._reviews:
                self.review_requests.append(request)
                return pass_everything(request)
            steps, seen = self._reviews, self.review_requests
        step = steps[min(len(seen), len(steps) - 1)]
        seen.append(request)
        if isinstance(step, Exception):
            raise step
        return step if isinstance(step, ProviderResult) else await step()

    @property
    def data(self) -> list[dict[str, Any]]:
        """The user content of every request, decoded."""
        return [json.loads(request.user_content) for request in self.requests]


@dataclass
class RecordingStore:
    """A real store that also remembers how every reservation ended."""

    inner: UsageStore = field(
        default_factory=lambda: MemoryUsageStore(
            monthly_cap_microusd=AI.monthly_cap_microusd,
            hourly_cap_microusd=AI.hourly_cap_microusd,
            clock=lambda: NOW,
        )
    )
    reserved: list[int] = field(default_factory=list[int])
    closed: list[tuple[str, str]] = field(default_factory=list[tuple[str, str]])
    #: The same for the calls to the reviewer model.
    reviews: list[tuple[str, str]] = field(default_factory=list[tuple[str, str]])
    _review_ids: set[int] = field(default_factory=set[int])

    def month_spent(self) -> int:
        return self.inner.month_spent()

    def reserve(self, **kwargs: Any) -> int:
        reservation = self.inner.reserve(**kwargs)
        if kwargs["purpose"] is not Purpose.REVIEW:
            assert kwargs["model"] != REVIEWER
            self.reserved.append(kwargs["amount_microusd"])
        else:
            self._review_ids.add(reservation)
        return reservation

    def _record(self, reservation: int, status: str, outcome: str) -> None:
        is_review = reservation in self._review_ids
        (self.reviews if is_review else self.closed).append((status, outcome))

    def settle(self, reservation: int, **kwargs: Any) -> None:
        self.inner.settle(reservation, **kwargs)
        self._record(reservation, "settled", kwargs["outcome"])

    def mark_uncertain(self, reservation: int, **kwargs: Any) -> None:
        self.inner.mark_uncertain(reservation, **kwargs)
        self._record(reservation, "uncertain", kwargs["outcome"])

    def release(self, reservation: int, **kwargs: Any) -> None:
        self.inner.release(reservation, **kwargs)
        self._record(reservation, "released", kwargs["outcome"])


def capped_store(monthly_usd: float = 1_000, hourly_usd: float = 1_000) -> UsageStore:
    return MemoryUsageStore(
        monthly_cap_microusd=int(monthly_usd * USD),
        hourly_cap_microusd=int(hourly_usd * USD),
        clock=lambda: NOW,
    )


def explain_service(
    calendar: CalendarService,
    provider: LlmProvider | None,
    *,
    ai: AiSettings | None = AI,
    store: UsageStore | None = None,
    has_store: bool = True,
    now: datetime = NOW,
    **options: Any,
) -> ExplainService:
    return ExplainService(
        ai=ai,
        provider=provider,
        store=(store or RecordingStore()) if has_store else None,
        bazi=build_bazi_service(calendar),
        calendar=calendar,
        clock=lambda: now,
        **options,
    )


def explain_app(
    calendar: CalendarService,
    provider: LlmProvider | None,
    *,
    ai: AiSettings | None = AI,
    env: Environment = Environment.TEST,
    **options: Any,
) -> FastAPI:
    app = create_app(
        AppSettings(env=env, cors_allowed_origins=(ORIGIN,), ai=ai),
        calendar_service=calendar,
        explain_service=explain_service(calendar, provider, ai=ai, **options),
    )
    app.state.ready = True
    return app


def ask(question: str = "這張盤的重點是什麼？", **changes: Any) -> dict[str, Any]:
    body: dict[str, Any] = {
        "chart_request": BIRTH,
        "question": question,
        "history": [],
        "terms_id": AI.terms_id,
    }
    return body | changes


def ask_report(**changes: Any) -> dict[str, Any]:
    body: dict[str, Any] = {"chart_request": BIRTH, "terms_id": AI.terms_id}
    return body | changes


def turns(*texts: str) -> list[dict[str, str]]:
    roles = ("user", "assistant")
    return [{"role": roles[n % 2], "text": text} for n, text in enumerate(texts)]


@asynccontextmanager
async def browser(
    app: FastAPI, address: str = "203.0.113.7"
) -> AsyncIterator[httpx2.AsyncClient]:
    """Many of these can run at once on one event loop, like real visitors."""
    transport = httpx2.ASGITransport(app=app, client=(address, 5000))
    async with httpx2.AsyncClient(
        transport=transport, base_url="http://test", timeout=60
    ) as client:
        yield client


def with_limits(**changes: Any) -> Limits:
    return replace(Limits(), **changes)
