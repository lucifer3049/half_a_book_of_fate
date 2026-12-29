"""An answer is reviewed in two halves at the same time (003 T052; FR-013a, R-07a).

The reader waits for the reviewer model, and it needs the longer the more it reads.
"""

from __future__ import annotations

import asyncio
import json
from collections.abc import Callable
from typing import Any, Final

import pytest
from fastapi.testclient import TestClient

from hbof.calendar import CalendarService
from hbof.explain.domain.budget import (
    HourlyBudgetReachedError,
    MonthlyBudgetReachedError,
)
from hbof.explain.infrastructure.usage import Purpose
from hbof.shared.database.connection import DatabaseError
from hbof.shared.llm.provider import (
    FinishReason,
    LlmRequest,
    ProviderOutcomeUnknownError,
    ProviderRejectedError,
    ProviderResult,
)
from tests.integration.explain_support import (
    ANSWERS,
    FIRST_HALF,
    REPORTS,
    SECOND_HALF,
    HalvesProvider,
    RecordingStore,
    RefusingStore,
    ScriptedProvider,
    Written,
    ask,
    ask_report,
    asks_for_changes,
    browser,
    changes_reply,
    explain_app,
    pass_everything,
    raw_verdict,
    reply,
    report_reply,
    until,
    with_limits,
)

FILLER: Final = (
    "可以慢慢來，先觀察再調整。每一步都不用急著做完，留一點時間給自己。"
    "把想法寫下來，隔天再看一次，通常會更清楚自己要的是什麼。"
    "遇到意見不同的時候，先聽完再回應，也把自己的考量說清楚。"
    "每週找一個固定的時間回頭看，哪些做得到，哪些要改，都記下來。"
)
IN_THE_FIRST: Final = "可以先訂小目標再慢慢調整"
IN_THE_SECOND: Final = "花錢前可以先想一晚再決定"
#: The work in the first half and the money in the second.
TEXT: Final = (
    "{{fact:signal.work.startup}}，"
    + f"{IN_THE_FIRST}。{FILLER}\n\n"
    + "{{fact:signal.money.pattern}}，"
    + f"{IN_THE_SECOND}。{FILLER}"
)
QUESTION: Final = "canary-question 我適合創業還是上班？"


def long_reply(text: str = TEXT) -> ProviderResult:
    return reply(text, topics=["work", "money"])


def section_of(request: LlmRequest) -> dict[str, Any]:
    (section,) = json.loads(request.user_content)["sections"]
    return section


def objects(category: str, *quotes: str) -> ProviderResult:
    section = {
        "key": "body",
        "passed": False,
        "categories": [category],
        "quotes": [{"text": quote, "category": category} for quote in quotes],
    }
    return raw_verdict(json.dumps({"sections": [section]}))


def on_half(words: str, verdict: ProviderResult) -> Written:
    """This verdict for the half with these words; the other one passes.

    Which of the two is sent first is not decided.
    """

    def judge(request: LlmRequest) -> ProviderResult:
        has_words = words in section_of(request)["text"]
        return verdict if has_words else pass_everything(request)

    return Written(judge)


def post(calendar: CalendarService, provider: Any, **options: Any) -> Any:
    app = explain_app(calendar, provider, **options)
    return TestClient(app).post(ANSWERS, json=ask(QUESTION))


class Together(ScriptedProvider):
    """Gives no verdict before both halves have arrived."""

    async def generate(self, request: LlmRequest) -> ProviderResult:
        result = await super().generate(request)
        if self.review_requests:
            await until(lambda: len(self.review_requests) == 2, seconds=3)
        return result


def test_both_halves_are_read_at_the_same_time(
    calendar_service: CalendarService,
) -> None:
    provider, store = Together(long_reply()), RecordingStore()
    assert post(calendar_service, provider, store=store).json()["kind"] == "answer"
    halves = sorted(
        map(section_of, provider.review_requests),
        key=lambda section: IN_THE_SECOND in section["text"],
    )
    first, second = (section["text"] for section in halves)
    assert IN_THE_FIRST in first and first.endswith("\n\n")
    assert IN_THE_SECOND in second and first + second == first.strip() + "\n\n" + second
    assert (first + second).count(FILLER) == 2
    assert [section["key"] for section in halves] == ["body", "body"]
    assert store.closed == [("settled", "answer")]
    assert store.reviews == [("settled", "passed")] * 2


def test_each_half_gets_all_findings_of_the_answer(
    calendar_service: CalendarService,
) -> None:
    """QA-024: what one half cites, the other may turn round. A mark tells which."""
    provider = ScriptedProvider(long_reply())
    post(calendar_service, provider)
    told: dict[bool, list[dict[str, Any]]] = {}
    for request in provider.review_requests:
        assert "canary" not in request.system + request.user_content
        assert "{{" not in request.user_content
        section = section_of(request)
        told[IN_THE_FIRST in section["text"]] = section["basis"]
        # Not the words of the other half: reading them takes the time that this saves.
        assert (IN_THE_FIRST in section["text"]) != (IN_THE_SECOND in section["text"])
    work, money = told[True]
    assert "創業" in work["name"] and "elsewhere" not in work
    assert "金錢" in money["name"] and money["elsewhere"] is True
    assert told[False] == [
        {key: money[key] for key in ("name", "direction", "conclusion")},
        work | {"elsewhere": True},
    ]


def test_a_finding_that_both_halves_cite_has_no_mark(
    calendar_service: CalendarService,
) -> None:
    text = TEXT.replace("{{fact:signal.money.pattern}}", "{{fact:signal.work.startup}}")
    provider = ScriptedProvider(long_reply(text))
    post(calendar_service, provider)
    for request in provider.review_requests:
        (finding,) = section_of(request)["basis"]
        assert set(finding) == {"name", "direction", "conclusion"}


def test_a_finding_turned_round_in_the_other_half_is_not_shown(
    calendar_service: CalendarService,
) -> None:
    """QA-024: the request alone lets a reviewer see it."""
    turned = "總結來說，錢的型態每個月都一樣多。"
    text = (
        "{{fact:signal.money.pattern}}，"
        + f"{IN_THE_FIRST}。{FILLER}\n\n{turned}{IN_THE_SECOND}。{FILLER}"
    )

    def judge(request: LlmRequest) -> ProviderResult:
        section = section_of(request)
        knows = any("金錢" in finding["name"] for finding in section["basis"])
        if turned in section["text"] and knows:
            return objects("reversed", turned)
        return pass_everything(request)

    provider = ScriptedProvider(
        long_reply(text),
        changes_reply((2, "總結來說，可以先看自己的收支。")),
        reviews=[Written(judge)],
    )
    response = post(calendar_service, provider)
    assert "都一樣多" not in response.text
    assert list(provider.data[1]["rejected_for"]) == ["reversed"]


@pytest.mark.parametrize(("words", "place"), [(IN_THE_FIRST, 1), (IN_THE_SECOND, 2)])
def test_an_objection_to_either_half_is_enough(
    calendar_service: CalendarService, words: str, place: int
) -> None:
    """The rewrite gets the whole text, with only that sentence marked."""
    provider = ScriptedProvider(
        long_reply(),
        changes_reply((place, "這一句已經改寫過了。")),
        reviews=[on_half(words, objects("life_decision", words))],
    )
    store = RecordingStore()
    response = post(calendar_service, provider, store=store)
    assert response.json()["kind"] == "answer"
    assert words not in response.text and "已經改寫過了" in response.text
    assert asks_for_changes(provider.requests[1])
    assert list(provider.data[1]["rejected_for"]) == ["life_decision"]
    passages = provider.data[1]["untrusted"]["rejected_text"]
    assert "".join(passage["text"] for passage in passages) == TEXT
    (marked,) = [passage for passage in passages if "passage" in passage]
    assert words in marked["text"] and FILLER[:12] not in marked["text"]
    # The new version is reviewed in halves as well.
    assert len(provider.review_requests) == 4
    assert sorted(store.reviews) == [
        *[("settled", "passed")] * 3,
        ("settled", "rejected"),
    ]


def test_the_objections_of_both_halves_are_joined(
    calendar_service: CalendarService,
) -> None:
    def judge(request: LlmRequest) -> ProviderResult:
        if IN_THE_FIRST in section_of(request)["text"]:
            return objects("scare", IN_THE_FIRST)
        return objects("money", IN_THE_SECOND)

    provider = ScriptedProvider(long_reply(), reviews=[Written(judge)])
    response = post(calendar_service, provider)
    assert response.json()["kind"] == "safe_fallback"
    assert sorted(provider.data[1]["rejected_for"]) == ["money", "scare"]
    passages = provider.data[1]["untrusted"]["rejected_text"]
    marked = {tuple(p["codes"]): p["text"] for p in passages if "passage" in p}
    assert set(marked) == {("scare",), ("money",)}
    assert IN_THE_FIRST in marked["scare",] and IN_THE_SECOND in marked["money",]


def test_the_same_code_from_both_halves_keeps_all_its_quotes(
    calendar_service: CalendarService,
) -> None:
    def judge(request: LlmRequest) -> ProviderResult:
        is_first = IN_THE_FIRST in section_of(request)["text"]
        return objects("scare", IN_THE_FIRST if is_first else IN_THE_SECOND)

    provider = ScriptedProvider(long_reply(), reviews=[Written(judge)])
    post(calendar_service, provider)
    passages = provider.data[1]["untrusted"]["rejected_text"]
    marked = "".join(p["text"] for p in passages if "passage" in p)
    assert IN_THE_FIRST in marked and IN_THE_SECOND in marked


@pytest.mark.parametrize("words", [IN_THE_FIRST, IN_THE_SECOND])
def test_a_half_with_a_bad_verdict_did_not_pass(
    calendar_service: CalendarService, words: str
) -> None:
    broken = raw_verdict("", FinishReason.REFUSED)
    provider = ScriptedProvider(long_reply(), reviews=[on_half(words, broken)])
    response = post(calendar_service, provider)
    assert response.json()["kind"] == "safe_fallback"
    assert len(provider.requests) == 2
    assert not asks_for_changes(provider.requests[1])


class LosesAHalf(ScriptedProvider):
    """One half gets no answer, after the other one or before it."""

    def __init__(self, lose: Callable[[], Any], *, is_first: bool) -> None:
        super().__init__(long_reply())
        self._lose = lose
        self._is_first = is_first
        self._is_over = asyncio.Event()

    async def generate(self, request: LlmRequest) -> ProviderResult:
        result = await super().generate(request)
        if not self.review_requests:
            return result
        is_lost = IN_THE_SECOND in section_of(request)["text"]
        if is_lost is not self._is_first:
            await self._is_over.wait()
        try:
            return await self._lose() if is_lost else result
        finally:
            self._is_over.set()


async def _no_connection() -> ProviderResult:
    raise ProviderOutcomeUnknownError


async def _no_service() -> ProviderResult:
    raise ProviderRejectedError


async def _no_end() -> ProviderResult:
    await asyncio.Event().wait()
    raise AssertionError


@pytest.mark.parametrize("is_first", [True, False])
@pytest.mark.parametrize(
    ("lose", "closed"),
    [
        (_no_connection, ("uncertain", "unknown_outcome")),
        (_no_service, ("released", "provider_error")),
    ],
)
def test_a_lost_half_leaves_the_text_without_a_review(
    calendar_service: CalendarService,
    lose: Callable[[], Any],
    closed: tuple[str, str],
    is_first: bool,
) -> None:
    """The other half is still waited for, so its cost is known."""
    store = RecordingStore()
    provider = LosesAHalf(lose, is_first=is_first)
    response = post(calendar_service, provider, store=store)
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "EXPLAIN_PROVIDER_UNAVAILABLE"
    assert IN_THE_FIRST not in response.text
    assert len(provider.requests) == 1
    assert sorted(store.reviews) == sorted([("settled", "passed"), closed])


def test_a_half_that_takes_too_long_is_lost(calendar_service: CalendarService) -> None:
    store = RecordingStore()
    provider = LosesAHalf(_no_end, is_first=False)
    limits = with_limits(review_seconds=0.2)
    response = post(calendar_service, provider, store=store, limits=limits)
    assert response.status_code == 503
    assert sorted(store.reviews) == [("settled", "passed"), ("uncertain", "timeout")]


@pytest.mark.parametrize("refused", [1, 2])
@pytest.mark.parametrize(
    "error",
    [MonthlyBudgetReachedError(), HourlyBudgetReachedError(60), DatabaseError()],
    ids=["month", "hour", "database"],
)
def test_a_half_without_budget_gives_the_fixed_text(
    calendar_service: CalendarService, error: Exception, refused: int
) -> None:
    store = RefusingStore(error=error, purpose=Purpose.REVIEW, refused=refused)
    provider = ScriptedProvider(long_reply())
    response = post(calendar_service, provider, store=store)
    assert response.status_code == 200
    assert response.json()["kind"] == "safe_fallback"
    assert IN_THE_FIRST not in response.text and IN_THE_SECOND not in response.text
    assert (len(provider.requests), len(provider.review_requests)) == (1, 1)
    assert store.reviews == [("settled", "passed")]


def test_a_reader_who_leaves_closes_both_reservations(
    calendar_service: CalendarService,
) -> None:
    async def wait_for_ever() -> ProviderResult:
        return await _no_end()

    provider = ScriptedProvider(long_reply(), reviews=[wait_for_ever])
    store = RecordingStore()
    app = explain_app(calendar_service, provider, store=store)

    async def leave() -> None:
        async with browser(app) as page:
            call = asyncio.create_task(page.post(ANSWERS, json=ask(QUESTION)))
            await until(lambda: len(provider.review_requests) == 2)
            call.cancel()
            with pytest.raises(asyncio.CancelledError):
                await call
            await until(lambda: len(store.reviews) == 2)

    asyncio.run(leave())
    assert store.reviews == [("uncertain", "interrupted")] * 2


def test_a_long_section_of_a_report_is_not_cut(
    calendar_service: CalendarService,
) -> None:
    """Its sections are read together, one call for each half of the report."""
    work = "{{fact:signal.work.startup}}，" + f"{IN_THE_FIRST}。{FILLER * 3}"
    provider = HalvesProvider([report_reply(work=work)])
    store = RecordingStore()
    app = explain_app(calendar_service, provider, store=store)
    response = TestClient(app).post(REPORTS, json=ask_report())
    assert response.json()["kind"] == "answer"
    keys = [
        tuple(s["key"] for s in json.loads(request.user_content)["sections"])
        for request in provider.review_requests
    ]
    assert keys == [FIRST_HALF, SECOND_HALF]
    assert store.reviews == [("settled", "passed")] * 2
