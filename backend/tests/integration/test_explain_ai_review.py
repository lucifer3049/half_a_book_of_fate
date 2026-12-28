"""No AI text is shown before the reviewer model passed it (003 T023a, T057a).

FR-013a.
"""

from __future__ import annotations

import asyncio
import json
from dataclasses import replace
from typing import Any, Final

import pytest
from fastapi.testclient import TestClient

from hbof.calendar import CalendarService
from hbof.explain.infrastructure.usage import UsageStore
from hbof.shared.llm.provider import (
    FinishReason,
    LlmRequest,
    ProviderOutcomeUnknownError,
    ProviderRejectedError,
    ProviderResult,
    TokenUsage,
)
from tests.integration.explain_support import (
    ANSWERS,
    FIRST_HALF,
    GOOD_TEXT,
    REPORTS,
    SECOND_HALF,
    USD,
    HalvesProvider,
    RecordingStore,
    ScriptedProvider,
    ask,
    ask_report,
    asks_for_changes,
    born,
    capped_store,
    changes_reply,
    explain_app,
    raw_reply,
    raw_verdict,
    reply,
    report_reply,
    report_verdict,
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
    assert request.max_output_tokens == 3_000


# --- the findings a text cites (FR-013a; R-16) --------------------------------------

ON_WORK: Final = "{{fact:signal.work.startup}}，可以先訂小目標再慢慢調整。"
ON_MONEY: Final = "{{fact:signal.money.pattern}}，花錢前可以先想一晚再決定。"
ON_LOVE: Final = "{{fact:signal.love.partner_type}}，"


def basis_in(request: LlmRequest) -> dict[str, list[dict[str, str]]]:
    """What the reviewer model is told about each section."""
    sections = json.loads(request.user_content)["sections"]
    for section in sections:
        assert set(section) == {"key", "text", "basis"}
        for entry in section["basis"]:
            assert set(entry) == {"name", "direction", "conclusion"}
    return {section["key"]: section["basis"] for section in sections}


def test_the_reviewer_gets_the_findings_a_text_cites(
    calendar_service: CalendarService,
) -> None:
    # 丙寅 戊戌 甲午 甲子: 比肩 next to 偏財. The text also cites the day stem, which is
    # neither good nor bad, and leaves out the clash of 午 and 子.
    text = "{{fact:signal.money.peer_rob}}，{{fact:pillar.day.stem}}可以先寫下約定。"
    provider = ScriptedProvider(reply(text, topics=["money", "love"]))
    chart = born("丙寅 戊戌 甲午 甲子")
    body = ask("canary-question 我的財運和感情怎麼樣？", chart_request=chart)
    body["history"] = turns("canary-earlier", GOOD_TEXT + "canary-answer")
    assert post(calendar_service, provider, body=body).json()["kind"] == "answer"
    (request,) = provider.review_requests
    ((entry,),) = basis_in(request).values()
    assert entry["direction"] == "不利"
    assert "被分走" in entry["conclusion"]
    assert "canary" not in request.system + request.user_content


def test_a_conclusion_without_a_direction_is_told_too(
    calendar_service: CalendarService,
) -> None:
    # 戊辰 丙辰 庚戌 己卯: the direction of 「先在組織裡累積」 is neutral, so only the
    # words can tell when a text turned it around.
    provider = ScriptedProvider(reply(ON_WORK, topics=["work"]))
    post(calendar_service, provider, body=ask("我適合創業還是上班？"))
    ((entry,),) = basis_in(provider.review_requests[0]).values()
    assert "創業" in entry["name"]
    assert entry["direction"] == "中性"
    assert "累積" in entry["conclusion"]


def test_a_text_without_a_finding_has_an_empty_list(
    calendar_service: CalendarService,
) -> None:
    provider = ScriptedProvider()
    assert post(calendar_service, provider).json()["kind"] == "answer"
    assert basis_in(provider.review_requests[0]) == {"body": []}


@pytest.mark.parametrize("reason", ["reviewer", "program", "platitude"])
def test_a_rewrite_is_reviewed_with_its_own_findings(
    calendar_service: CalendarService, reason: str
) -> None:
    """Those of the text as it will be shown, whether all of it is new or a part."""
    first = {
        "reviewer": ON_WORK,
        "program": ON_WORK + ON_LOVE + "你一定會離婚。",
        "platitude": ON_WORK + ON_LOVE + "其他的順其自然就好。",
    }[reason]
    # The reviewer names no sentence here, so nothing of the first text stays (R-16).
    is_short = reason != "reviewer"
    provider = ScriptedProvider(
        reply(first, topics=["work"]),
        changes_reply((2, ON_MONEY)) if is_short else reply(ON_MONEY, topics=["work"]),
        reviews=[verdict()] if is_short else [verdict("scare"), verdict()],
    )
    body = ask("canary-question 我適合創業還是上班？")
    assert post(calendar_service, provider, body=body).json()["kind"] == "answer"
    reviews = provider.review_requests
    assert len(reviews) == (1 if reason == "program" else 2)
    assert asks_for_changes(provider.requests[1]) is is_short
    (basis,) = basis_in(reviews[-1]).values()
    if is_short:  # the sentence on work stayed, the one on love is gone
        assert "創業" in basis.pop(0)["name"]
    (entry,) = basis
    assert "創業" not in entry["name"]
    assert "錢" in entry["name"] + entry["conclusion"]
    for request in reviews:
        assert "canary" not in request.system + request.user_content


def test_a_finding_that_was_turned_around_is_rewritten(
    calendar_service: CalendarService,
) -> None:
    provider = ScriptedProvider(
        reply(ON_WORK, topics=["work"]), reviews=[verdict("reversed")]
    )
    response = post(calendar_service, provider, body=ask("我適合創業還是上班？"))
    assert response.json()["kind"] == "safe_fallback"
    assert "小目標" not in response.text
    assert list(provider.data[1]["rejected_for"]) == ["reversed"]


def test_both_halves_of_a_report_are_reviewed_with_their_findings(
    calendar_service: CalendarService,
) -> None:
    """Also when a half is written again, here for its section on the work."""
    provider = HalvesProvider(
        [report_reply(), report_reply(work=ON_MONEY)],
        first_reviews=[report_verdict(work="reversed"), report_verdict()],
    )
    response = TestClient(explain_app(calendar_service, provider)).post(
        REPORTS, json=ask_report()
    )
    assert response.json()["kind"] == "answer"
    first, again = map(basis_in, provider.first.review_requests)
    (second,) = map(basis_in, provider.second.review_requests)
    assert (tuple(first), tuple(again), tuple(second)) == (
        FIRST_HALF,
        FIRST_HALF,
        SECOND_HALF,
    )
    # `REPORT_TEXTS` cites a finding in these three sections and facts in the others.
    told = {key for half in (first, second) for key, basis in half.items() if basis}
    assert told == {"work", "money", "love"}
    assert "創業" in first["work"][0]["name"]
    assert again["work"] == first["money"] == again["money"]
    assert first["work"] != again["work"]


@pytest.mark.parametrize("kind", ["limited", "term"])
def test_every_kind_with_ai_text_is_reviewed(
    calendar_service: CalendarService, kind: str
) -> None:
    # A text on an investment cites a finding on money (contract, FR-033).
    text = ON_MONEY if kind == "limited" else "這是傳統上的一種稱呼。"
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
