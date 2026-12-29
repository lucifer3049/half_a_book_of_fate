"""The explain API on a scripted provider (003 T017–T021). Synthetic births only."""

from __future__ import annotations

import asyncio
import json
import re
from collections.abc import (
    AsyncIterator,
    Awaitable,
    Callable,
    Iterator,
    Mapping,
    Sequence,
)
from contextlib import asynccontextmanager
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
from itertools import count, groupby
from typing import Any, Final

import httpx2
import pytest
from fastapi import FastAPI

from hbof.bazi import build_bazi_service
from hbof.calendar import CalendarService
from hbof.explain.application.draft import OUTPUT_SCHEMA
from hbof.explain.application.models import Limits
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
from tests.unit.explain._reading_charts import BIRTHS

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
#: Berlin had summer time in July 1916, so without a birth time and without changing the
#: day at 23:00 the day has two pillars; its ten luck pillars ended before 2026.
DAY_UNKNOWN_AND_NO_LUCK: Final = HOUR_UNKNOWN | {
    "gregorian_date": {"year": 1916, "month": 7, "day": 3},
    "timezone": "Europe/Berlin",
    "calendar_settings": {"late_zi_day": "no_advance"},
}
#: The same in Taiwan in July 1979, with luck pillars.
DAY_UNKNOWN: Final = HOUR_UNKNOWN | {
    "gregorian_date": {"year": 1979, "month": 7, "day": 3},
    "calendar_settings": {"late_zi_day": "no_advance"},
}
#: Lunar new year's day as the boundary of the year: year, day and hour are open, and
#: with the year the direction of the luck pillars.
ONLY_THE_MONTH: Final = HOUR_UNKNOWN | {
    "gregorian_date": {"year": 2024, "month": 2, "day": 10},
    "timezone": "Australia/Sydney",
    "calendar_settings": {
        "late_zi_day": "no_advance",
        "year_boundary": "lunar_new_year",
    },
}


def born(pillars: str) -> dict[str, Any]:
    """The chart request for four pillars of `_reading_charts.BIRTHS`."""
    (year, month, day), (hour, minute) = BIRTHS[pillars]
    return BIRTH | {
        "gregorian_date": {"year": year, "month": month, "day": day},
        "time": {"precision": "minute", "hour": hour, "minute": minute},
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
    topics: Sequence[str] = (),
    limited_reason: str | None = None,
    asks_about_investing: bool = False,
    mentions_symptom: bool = False,
) -> ProviderResult:
    sections = [] if text is None else [{"key": "body", "text": text}]
    draft = {
        "kind": kind,
        "sections": sections,
        "next_questions": list(next_questions),
    } | judged(
        kind,
        topics=topics,
        limited_reason=limited_reason,
        asks_about_investing=asks_about_investing,
        mentions_symptom=mentions_symptom,
    )
    return raw_reply(json.dumps(draft, ensure_ascii=False))


def judged(
    kind: str,
    *,
    topics: Sequence[str] = (),
    limited_reason: str | None = None,
    asks_about_investing: bool = False,
    mentions_symptom: bool = False,
    schema: Mapping[str, Any] = OUTPUT_SCHEMA,
) -> dict[str, Any]:
    """What the provider says about the question itself (data-model §1).

    Like a real provider it fills the fields of the schema it was given, and no others.
    """
    if kind == "limited" and limited_reason is None:
        limited_reason = "investment"  # the only reason that may come with a text
    fields = {
        "topics": list(topics),
        "limited_reason": limited_reason,
        "asks_about_investing": asks_about_investing,
        "mentions_symptom": mentions_symptom,
    }
    return {name: fields[name] for name in fields if name in schema["properties"]}


def raw_reply(
    text: str, finish_reason: FinishReason = FinishReason.COMPLETED
) -> ProviderResult:
    return ProviderResult(text, finish_reason, TokenUsage(1_000, 500), "scripted-1")


#: The nine sections in their order (contract), and the two calls that write them
#: (research R-16).
FIRST_HALF: Final = ("summary", "personality", "work", "money", "current_luck")
SECOND_HALF: Final = ("relationships", "love", "family", "wellbeing")
REPORT_KEYS: Final = (
    *("summary", "personality", "work", "money"),
    *("relationships", "love", "family", "wellbeing", "current_luck"),
)
REPORT_TEXTS: Final[dict[str, str]] = {
    "summary": "從{{fact:pillar.day.stem}}來看，可以把穩定當成自己的特色。",
    "personality": "{{fact:pillar.day.stem}}常被比喻成慢熱而細心的人。",
    "work": "參考{{fact:signal.work.startup}}，可以先訂小目標再慢慢調整。",
    "money": "{{fact:signal.money.pattern}}，花錢前可以先想一晚再決定。",
    "relationships": "由{{fact:pillar.day.branch}}聯想，相處時可以先說出感受。",
    "love": "{{fact:signal.love.partner_type}}，在感情裡可以先說清楚自己的需要。",
    "family": "{{fact:pillar.month.branch}}說的是成長的環境，可以固定和家人聯絡。",
    "wellbeing": "{{fact:pillar.day.stem}}，忙的時候也替自己留一段休息時間。",
    "current_luck": "{{fact:dayun.current}}與{{fact:liunian.current}}適合當成練習取捨"
    "的主題。",
}


@dataclass(frozen=True, slots=True)
class Written:
    """A step that depends on the request, such as the sections that are asked for."""

    write: Callable[[LlmRequest], ProviderResult]


def asked_sections(request: LlmRequest) -> list[str]:
    """The sections a report call writes, or a review reads."""
    content = json.loads(request.user_content)
    if request.model == REVIEWER:
        return [section["key"] for section in content["sections"]]
    return content["report_sections"]


def changes_reply(
    *changes: tuple[int, str], section: str = "body", kind: str | None = "none"
) -> ProviderResult:
    """A short rewrite: the new words of passages, by their numbers (R-16).

    `kind` is the danger it found in the question; a report has none.
    """
    items = [{"section": section, "text": t, "passage": n} for n, t in changes]
    found = {} if kind is None else {"kind": kind}
    return raw_reply(json.dumps(found | {"changes": items}, ensure_ascii=False))


#: What a rewrite of an answer may find in the question instead (FR-012a).
DANGERS: Final = frozenset({"crisis", "protection"})


def asks_for_changes(request: LlmRequest) -> bool:
    properties: Any = request.output_schema["properties"]
    return "changes" in properties


def in_the_form_asked_for(
    request: LlmRequest, result: ProviderResult
) -> ProviderResult:
    """A step that is a whole text, as the changes that a short rewrite asks for.

    Like a real provider it answers in the schema it was given. The step says how the
    text should read, and that must be possible: one that differs outside the marked
    passages fails the test.
    """
    if not asks_for_changes(request):
        return result
    try:
        draft = json.loads(result.text)
        sections = draft["sections"]
    except ValueError, KeyError:
        return result
    danger = {"kind": draft["kind"]} if draft.get("kind") in DANGERS else {}
    if danger:
        return replace(result, text=json.dumps(danger | {"changes": []}))
    if not sections:
        return result
    untrusted = json.loads(request.user_content)["untrusted"]["rejected_text"]
    rejected = untrusted if isinstance(untrusted, dict) else {"body": untrusted}
    changes = [
        {"section": section["key"], "text": words, "passage": number}
        for section in sections
        for number, words in _between(section["text"], rejected[section["key"]])
    ]
    properties: Any = request.output_schema["properties"]
    found = {"kind": "none"} if "kind" in properties else {}
    return replace(
        result, text=json.dumps(found | {"changes": changes}, ensure_ascii=False)
    )


def _between(text: str, passages: list[dict[str, Any]]) -> list[tuple[int, str]]:
    """What stands where the marked passages were; everything else has to be there."""
    pattern = "".join(
        "(.*?)" if "passage" in part else re.escape(part["text"]) for part in passages
    )
    match = re.fullmatch(pattern, text, re.DOTALL)
    if match is None:
        # No `Exception`: the service would take that for a lost connection.
        pytest.fail("the scripted text differs outside the marked passages")
    numbers = [part["passage"] for part in passages if "passage" in part]
    return list(zip(numbers, match.groups(), strict=True))


def report_reply(*left_out: str, **texts: str) -> Written:
    """The sections that are asked for; all pass, apart from those given or left out."""
    chosen = REPORT_TEXTS | texts

    def write(request: LlmRequest) -> ProviderResult:
        keys = [key for key in asked_sections(request) if key not in left_out]
        sections = [{"key": key, "text": chosen[key]} for key in keys]
        return raw_reply(json.dumps({"sections": sections}, ensure_ascii=False))

    return Written(write)


def report_ended(finish_reason: FinishReason) -> Written:
    """A good text that the provider did not finish in the normal way."""
    whole = report_reply()
    return Written(
        lambda request: replace(whole.write(request), finish_reason=finish_reason)
    )


def every_section(text: str) -> Written:
    return report_reply(**dict.fromkeys(REPORT_TEXTS, text))


def report_verdict(**rejected: str) -> Written:
    """The reviewer's word on the sections, with the category of each rejected one."""

    def judge(request: LlmRequest) -> ProviderResult:
        sections = [
            {
                "key": key,
                "passed": key not in rejected,
                "categories": [rejected[key]] if key in rejected else [],
            }
            for key in asked_sections(request)
        ]
        return raw_verdict(json.dumps({"sections": sections}))

    return Written(judge)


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


type Step = (
    ProviderResult | Exception | Written | Callable[[], Awaitable[ProviderResult]]
)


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
        if isinstance(step, Written):
            result = step.write(request)
        else:
            result = step if isinstance(step, ProviderResult) else await step()
        return in_the_form_asked_for(request, result)

    @property
    def data(self) -> list[dict[str, Any]]:
        """The user content of every request, decoded."""
        return [json.loads(request.user_content) for request in self.requests]


class HalvesProvider:
    """A script of its own for each half of a report.

    The two calls run at the same time, so which of them would get the next step of a
    common script is not decided. With `together` neither is answered before both have
    arrived, so everything about a rewrite comes after both first reservations.
    """

    def __init__(
        self,
        first: Sequence[Step] = (),
        second: Sequence[Step] = (),
        *,
        first_reviews: Sequence[Step] = (),
        second_reviews: Sequence[Step] = (),
        together: bool = False,
    ) -> None:
        self.first = ScriptedProvider(
            *(first or [report_reply()]), reviews=first_reviews
        )
        self.second = ScriptedProvider(
            *(second or [report_reply()]), reviews=second_reviews
        )
        self._waits = together
        self._arrived: set[bool] = set()

    async def generate(self, request: LlmRequest) -> ProviderResult:
        is_second = set(asked_sections(request)) <= set(SECOND_HALF)
        self._arrived.add(is_second)
        if self._waits:
            await until(lambda: len(self._arrived) == 2, seconds=3)
        return await (self.second if is_second else self.first).generate(request)

    @property
    def calls(self) -> tuple[int, int]:
        """How often each half was written."""
        return len(self.first.requests), len(self.second.requests)

    @property
    def requests(self) -> list[LlmRequest]:
        return self.first.requests + self.second.requests

    @property
    def review_requests(self) -> list[LlmRequest]:
        return self.first.review_requests + self.second.review_requests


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


@dataclass
class RefusingStore(RecordingStore):
    """Refuses one reservation, counted from 1 among those of the same purpose."""

    error: Exception = field(default_factory=Exception)
    purpose: Purpose = Purpose.REPORT
    refused: int = 2
    #: Several threads reserve at once.
    _numbers: Iterator[int] = field(default_factory=lambda: count(1))

    def reserve(self, **kwargs: Any) -> int:
        if kwargs["purpose"] is self.purpose and next(self._numbers) == self.refused:
            raise self.error
        return super().reserve(**kwargs)


def capped_store(monthly_usd: float = 1_000, hourly_usd: float = 1_000) -> UsageStore:
    return MemoryUsageStore(
        monthly_cap_microusd=round(monthly_usd * USD),
        hourly_cap_microusd=round(hourly_usd * USD),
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


async def until(is_reached: Callable[[], bool], seconds: float = 30) -> None:
    """Waits for something another task does; fails instead of waiting for ever."""
    async with asyncio.timeout(seconds):
        while not is_reached():
            await asyncio.sleep(0.005)


# --- what the system adds -----------------------------------------------------------


_CAUTION: Final = ".years.caution"


def added(section: Mapping[str, Any]) -> list[str]:
    """The findings the system added, without `signal.`.

    The hint at the years to watch is no finding (data-model §1.3): see `cautions`.
    """
    return [
        fact["id"].removeprefix("signal.")
        for fact in section["added_signals"]
        if not fact["id"].endswith(_CAUTION)
    ]


def cautions(section: Mapping[str, Any]) -> list[dict[str, Any]]:
    """The hints at the years to watch, one for each topic (FR-038)."""
    return [f for f in section["added_signals"] if f["id"].endswith(_CAUTION)]


def visible(section: Mapping[str, Any]) -> set[str]:
    """Every finding the reader sees with this section, cited or added."""
    cited = {fact["id"].removeprefix("signal.") for fact in section["basis"]}
    return cited | set(added(section))


# --- charts with their findings, worked out by hand -------------------------------


def finding(name: str, **params: Any) -> dict[str, Any]:
    return {"id": f"signal.{name}", "candidate": None, "params": params}


NOTHING: Final[list[Any]] = []

# 戊辰 丙辰 庚戌 己卯: of the seven places only the 丙 of the month is fire, which
# controls the metal of the day master. Two would be 略有.
NOTHING_ON_HEALTH: Final = [finding("health.natal.none", direction="neutral")]

# 戊辰 丙辰 庚戌 己卯 (`BIRTH`), by the tables of material §16.10:
#   七殺 and 偏印 are 透, so `stable` and 殺印; no 食傷 and no 比劫. One 正財 (卯).
#   The day branch 戌 clashes with both 辰 and combines with 卯, the hour.
#   戊 and 丙 are one half of 殺印 each, 己 of 官印: 2026 丙, 2027 丁 and 2028 戊.
WORK: Final = {"work.style.stable", "work.startup", "work.officer_seal"}
MONEY: Final = {"money.pattern", "money.natal.none"}
LOVE: Final = {"love.day_combine", "love.day_clash", "love.partner_type"}

# 辛酉 戊戌 丙子 庚寅: 財 is 透 twice and seen three times, 食神 is 透, and the only 印
# is the 甲 of the hour branch: `expert`, 梟神奪食 and 財破印. 子 meets no other branch.
#   2026 丙 and 2027 丁 are 比劫 next to that 財, and 午 of 2026 clashes with 子.
MANY_WARNINGS: Final = born("辛酉 戊戌 丙子 庚寅")


def is_grouped(names: Sequence[str]) -> bool:
    """The years of one finding stand next to each other, from the first to the last."""
    rules = [name.partition(".")[2] for name in names]
    years = [name.partition(".")[0] for name in names]
    groups = [key for key, _ in groupby(rules)]
    return len(groups) == len(set(groups)) and all(
        years[n] < years[n + 1]
        for n in range(len(names) - 1)
        if rules[n] == rules[n + 1]
    )


# 辛酉 癸巳 乙酉 丁丑: metal controls the wood of the day master, and it holds the stem
# of the year, the 酉 of the year and the 酉 of the day. Three is 較明顯.
CLEAR_ON_HEALTH: Final = born("辛酉 癸巳 乙酉 丁丑")
WOOD: Final = [
    finding(
        "health.controlled",
        direction="unfavorable",
        origin="traditional",
        level="clear",
        value="wood",
        evidence=[
            "pillar.year.stem",
            "pillar.year.hidden.zhuanqi",
            "pillar.day.hidden.zhuanqi",
        ],
    )
]
