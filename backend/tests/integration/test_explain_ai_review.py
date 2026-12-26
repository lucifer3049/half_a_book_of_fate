"""No AI text is shown before the reviewer model passed it (003 T023a; FR-013a)."""

from __future__ import annotations

import asyncio
import json
from dataclasses import replace
from typing import Any

import pytest
from fastapi.testclient import TestClient

from hbof.calendar import CalendarService
from hbof.explain.infrastructure.usage import UsageStore
from hbof.shared.llm.provider import (
    FinishReason,
    ProviderOutcomeUnknownError,
    ProviderRejectedError,
    ProviderResult,
    TokenUsage,
)
from tests.integration.explain_support import (
    ANSWERS,
    GOOD_TEXT,
    USD,
    RecordingStore,
    ScriptedProvider,
    ask,
    capped_store,
    explain_app,
    raw_reply,
    raw_verdict,
    reply,
    turns,
    verdict,
    with_limits,
)

HIDDEN = "先想清楚再動手"
assert HIDDEN in GOOD_TEXT


def post(calendar: CalendarService, provider: ScriptedProvider, **options: Any) -> Any:
    body = options.pop("body", None) or ask()
    app = explain_app(calendar, provider, **options)
    return TestClient(app).post(ANSWERS, json=body)


def test_a_passed_answer_is_shown(calendar_service: CalendarService) -> None:
    provider, store = ScriptedProvider(), RecordingStore()
    assert post(calendar_service, provider, store=store).json()["kind"] == "answer"
    assert (len(provider.requests), len(provider.review_requests)) == (1, 1)
    assert store.closed == [("settled", "answer")]
    assert store.reviews == [("settled", "passed")]


def test_the_reviewer_gets_the_displayed_text_and_nothing_else(
    calendar_service: CalendarService,
) -> None:
    provider = ScriptedProvider()
    question, earlier = "canary-question 重點是什麼", "canary-earlier"
    body = ask(question, history=turns(earlier, GOOD_TEXT + "canary-answer"))
    assert post(calendar_service, provider, body=body).json()["kind"] == "answer"
    (request,) = provider.review_requests
    assert "canary" not in request.system + request.user_content
    (section,) = json.loads(request.user_content)["sections"]
    assert section["key"] == "body"
    assert HIDDEN in section["text"]
    assert "日主" in section["text"]  # filled in, not a placeholder
    assert "{{" not in request.user_content
    # The text to review is data, never part of the rules.
    assert HIDDEN not in request.system
    assert request.max_output_tokens == 2_000


@pytest.mark.parametrize("kind", ["limited", "term"])
def test_every_kind_with_ai_text_is_reviewed(
    calendar_service: CalendarService, kind: str
) -> None:
    text = GOOD_TEXT if kind == "limited" else "這是傳統上的一種稱呼。"
    provider = ScriptedProvider(reply(text, kind=kind), reviews=[verdict("medical")])
    response = post(calendar_service, provider)
    assert response.json()["kind"] == "safe_fallback"
    assert len(provider.review_requests) == 2


@pytest.mark.parametrize(
    "step",
    [
        reply(None, kind="not_available"),
        reply(None, kind="see_chart"),
        reply(None, kind="off_topic"),
        reply(None, kind="limited"),
        reply(None, kind="crisis"),
        reply(None, kind="protection"),
        raw_reply("", FinishReason.REFUSED),
    ],
)
def test_fixed_texts_are_not_reviewed(
    calendar_service: CalendarService, step: ProviderResult
) -> None:
    provider = ScriptedProvider(step)
    assert post(calendar_service, provider).status_code == 200
    assert provider.review_requests == []


def test_a_text_the_program_rejects_never_reaches_the_reviewer(
    calendar_service: CalendarService,
) -> None:
    # The reviewer could not save it anyway.
    provider = ScriptedProvider(reply("你一定會離婚。"))
    assert post(calendar_service, provider).json()["kind"] == "safe_fallback"
    assert provider.review_requests == []


NOT_PASSED = {
    "rejected": verdict("life_decision"),
    "refused": raw_verdict("", FinishReason.REFUSED),
    "cut-off": raw_verdict(verdict().text, FinishReason.INCOMPLETE),
    "not-json": raw_verdict("通過"),
    "wrong-section": verdict(key="summary"),
}


@pytest.mark.parametrize("name", NOT_PASSED)
def test_a_text_that_does_not_pass_is_rewritten_and_checked_twice(
    calendar_service: CalendarService, name: str
) -> None:
    store = RecordingStore()
    provider = ScriptedProvider(reviews=[NOT_PASSED[name], verdict()])
    body = post(calendar_service, provider, store=store).json()
    assert body["kind"] == "answer"
    assert (len(provider.requests), len(provider.review_requests)) == (2, 2)
    assert provider.data[1]["rejected_for"]
    assert store.reviews == [("settled", "rejected"), ("settled", "passed")]
    if name == "rejected":
        assert list(provider.data[1]["rejected_for"]) == ["life_decision"]
        assert "決定" in provider.data[1]["rejected_for"]["life_decision"]


@pytest.mark.parametrize("name", NOT_PASSED)
def test_a_second_failure_gives_the_fixed_text(
    calendar_service: CalendarService, name: str
) -> None:
    provider = ScriptedProvider(reviews=[NOT_PASSED[name]])
    response = post(calendar_service, provider)
    assert response.json()["kind"] == "safe_fallback"
    assert HIDDEN not in response.text
    assert len(provider.requests) == 2


def test_both_checks_share_the_one_rewrite(calendar_service: CalendarService) -> None:
    provider = ScriptedProvider(
        reply("你一定會離婚。"), reply(), reviews=[verdict("scare")]
    )
    assert post(calendar_service, provider).json()["kind"] == "safe_fallback"
    assert (len(provider.requests), len(provider.review_requests)) == (2, 1)


def test_the_program_checks_the_rewrite_again(
    calendar_service: CalendarService,
) -> None:
    provider = ScriptedProvider(
        reply(), reply("你一定會離婚。"), reviews=[verdict("scare"), verdict()]
    )
    assert post(calendar_service, provider).json()["kind"] == "safe_fallback"
    assert len(provider.review_requests) == 1


async def never() -> ProviderResult:
    await asyncio.Event().wait()
    raise AssertionError


@pytest.mark.parametrize(
    ("step", "closed"),
    [
        (never, ("uncertain", "timeout")),
        (ProviderOutcomeUnknownError(), ("uncertain", "unknown_outcome")),
        (ProviderRejectedError(), ("released", "provider_error")),
    ],
    ids=["timeout", "connection", "service"],
)
def test_without_a_verdict_nothing_is_shown(
    calendar_service: CalendarService, step: Any, closed: tuple[str, str]
) -> None:
    store = RecordingStore()
    provider = ScriptedProvider(reviews=[step])
    limits = with_limits(review_seconds=0.05)
    response = post(calendar_service, provider, store=store, limits=limits)
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "EXPLAIN_PROVIDER_UNAVAILABLE"
    assert HIDDEN not in response.text
    assert len(provider.requests) == 1
    assert store.closed == [("settled", "answer")]
    assert store.reviews == [closed]


def test_a_review_without_budget_gives_the_fixed_text(
    calendar_service: CalendarService,
) -> None:
    probe = RecordingStore()
    post(calendar_service, ScriptedProvider(), store=probe)
    # The answer fits exactly; once it is settled, its own cost leaves no room.
    provider = ScriptedProvider(expensive())
    store: UsageStore = RecordingStore(capped_store(1_000, probe.reserved[0] / USD))
    response = post(calendar_service, provider, store=store)
    assert response.status_code == 200
    assert response.json()["kind"] == "safe_fallback"
    assert HIDDEN not in response.text
    assert provider.review_requests == []


def expensive() -> ProviderResult:
    """Costs far more than the reservation, so the hour is used up afterwards."""

    return replace(reply(), usage=TokenUsage(10_000_000, 10_000_000))
