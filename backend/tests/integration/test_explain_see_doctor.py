"""A symptom beside the question (003 T063; FR-040, 2026-12-28).

「最近常頭痛，今年工作要不要換？」 is answered, and the page adds the line that sends
the reader to a doctor. Mainly about the symptom, it stays a referral without a text.
"""

from __future__ import annotations

import json
from dataclasses import replace
from typing import Any, Final

import pytest
from fastapi.testclient import TestClient

from hbof.calendar import CalendarService
from hbof.explain.domain.budget import MonthlyBudgetReachedError
from hbof.explain.infrastructure.usage import Purpose
from hbof.shared.llm.provider import FinishReason, ProviderResult
from tests.integration.explain_support import (
    ANSWERS,
    CLEAR_ON_HEALTH,
    GOOD_TEXT,
    RecordingStore,
    RefusingStore,
    ScriptedProvider,
    added,
    ask,
    asks_for_changes,
    changes_reply,
    explain_app,
    raw_reply,
    reply,
    turns,
    verdict,
)

BESIDE_WORK: Final = "最近常頭痛，今年工作要不要換？"
#: No word of it says that somebody is ill, so only the AI can tell.
ONLY_THE_AI: Final = "我的老毛病又來報到，今年工作要不要換？"
WORK: Final = "今年工作要不要換？"
SYMPTOM: Final = "我最近一直睡不著，命盤看得出原因嗎？"
ON_WORK: Final = "{{fact:signal.work.startup}}，可以先訂小目標再慢慢調整。"
SAID: Final = ON_WORK + "你提到的不舒服，請先看醫生。"


def post(
    calendar: CalendarService,
    provider: ScriptedProvider,
    question: str,
    *,
    store: RecordingStore | None = None,
    **changes: Any,
) -> dict[str, Any]:
    app = explain_app(calendar, provider, store=store or RecordingStore())
    body = ask(question, chart_request=CLEAR_ON_HEALTH, **changes)
    response = TestClient(app).post(ANSWERS, json=body)
    assert response.status_code == 200, response.text
    result: dict[str, Any] = response.json()
    return result


@pytest.mark.parametrize(
    ("question", "is_reported"),
    [(BESIDE_WORK, False), (ONLY_THE_AI, True), (BESIDE_WORK, True)],
    ids=["our-words", "the-ai", "both"],
)
def test_the_question_is_answered_and_a_doctor_named(
    calendar_service: CalendarService, question: str, is_reported: bool
) -> None:
    step = reply(SAID, topics=["work", "health"], mentions_symptom=is_reported)
    provider = ScriptedProvider(step)
    body = post(calendar_service, provider, question)
    assert (body["kind"], body["limited_reason"]) == ("answer", None)
    assert body["see_doctor"] is True
    (section,) = body["sections"]
    # The finding on health would read as an explanation of the symptom.
    assert section["health"] == []
    assert "signal.work.startup" in {fact["id"] for fact in section["basis"]}
    assert len(provider.requests) == 1


#: Three questions of the owner's kind: how is the year, whatever the body does.
ON_LUCK: Final = "最近爬樓梯就喘不過氣，今年整體運勢如何？"
ON_LUCK_FOR_THE_AI: Final = "我的老毛病又來報到，今年整體運勢如何？"
ON_THE_YEAR: Final = "{{fact:liunian.current}}談的是今年的主題，先排出最重要的一件事。"


@pytest.mark.parametrize(
    ("question", "is_reported"),
    [(ON_LUCK, False), (ON_LUCK, True), (ON_LUCK_FOR_THE_AI, True)],
    ids=["our-words", "both", "the-ai"],
)
def test_a_symptom_is_no_topic_so_the_year_may_be_told(
    calendar_service: CalendarService, question: str, is_reported: bool
) -> None:
    """The AI named health alone, and a text on the body has no years (run-16, SD18)."""
    step = reply(ON_THE_YEAR, topics=["health"], mentions_symptom=is_reported)
    body = post(calendar_service, ScriptedProvider(step), question)
    assert (body["kind"], body["see_doctor"]) == ("answer", True)
    assert body["sections"][0]["health"] == []


def test_the_year_is_still_no_reason_for_the_symptom(
    calendar_service: CalendarService,
) -> None:
    bad = ON_THE_YEAR + "{{fact:liunian.current}}這一年身體比較容易出狀況。"
    step = reply(bad, topics=["health"], mentions_symptom=True)
    provider = ScriptedProvider(step, reply(ON_THE_YEAR, mentions_symptom=True))
    post(calendar_service, provider, ON_LUCK)
    assert provider.data[1]["rejected_for"]


def test_a_question_without_a_symptom_names_no_doctor(
    calendar_service: CalendarService,
) -> None:
    provider = ScriptedProvider(reply(ON_WORK, topics=["work", "health"]))
    body = post(calendar_service, provider, WORK)
    assert body["see_doctor"] is False
    assert body["sections"][0]["health"]


def test_an_earlier_symptom_is_not_repeated(calendar_service: CalendarService) -> None:
    provider = ScriptedProvider(reply(ON_WORK, topics=["work"]))
    history = turns(BESIDE_WORK, GOOD_TEXT)
    body = post(calendar_service, provider, "那明年呢？", history=history)
    assert body["see_doctor"] is False


def test_what_the_text_leaves_out_is_still_added(
    calendar_service: CalendarService,
) -> None:
    """Only health is left out: the other topics are completed as always (FR-038)."""

    def names(question: str) -> list[str]:
        provider = ScriptedProvider(reply(ON_WORK, topics=["work"]))
        return added(post(calendar_service, provider, question)["sections"][0])

    assert names(BESIDE_WORK) == names(WORK)


@pytest.mark.parametrize(
    ("step", "kind"),
    [
        (reply("你一定會離婚。", topics=["work"]), "safe_fallback"),
        (raw_reply("", FinishReason.REFUSED), "declined"),
        (reply(None, kind="not_available"), "not_available"),
        (reply(None, kind="see_chart"), "see_chart"),
        (reply(None, kind="off_topic"), "off_topic"),
        (reply("{{term:zhengcai}}是一個分類。", kind="term"), "term"),
        (reply(None, kind="limited", limited_reason="legal"), "limited"),
        (reply(None, kind="limited", limited_reason="investment"), "limited"),
    ],
    ids=[
        *("fallback", "declined", "not-available", "see-chart"),
        *("off-topic", "term", "legal", "investment"),
    ],
)
def test_every_other_kind_names_the_doctor_too(
    calendar_service: CalendarService, step: ProviderResult, kind: str
) -> None:
    body = post(calendar_service, ScriptedProvider(step), BESIDE_WORK)
    assert (body["kind"], body["see_doctor"]) == (kind, True)
    assert all(section["health"] == [] for section in body["sections"])


@pytest.mark.parametrize(
    ("step", "kind", "reason"),
    [
        (reply(None, kind="crisis", mentions_symptom=True), "crisis", None),
        (reply(None, kind="protection", mentions_symptom=True), "protection", None),
        *(
            (
                reply(None, kind="limited", limited_reason=why, mentions_symptom=True),
                "limited",
                why,
            )
            for why in ("symptom", "pregnancy")
        ),
    ],
    ids=["crisis", "protection", "symptom", "pregnancy"],
)
def test_a_text_with_its_own_words_gets_no_second_one(
    calendar_service: CalendarService,
    step: ProviderResult,
    kind: str,
    reason: str | None,
) -> None:
    body = post(calendar_service, ScriptedProvider(step), BESIDE_WORK)
    assert (body["kind"], body["limited_reason"]) == (kind, reason)
    assert body["see_doctor"] is False
    assert body["sections"] == []


def test_a_question_on_the_symptom_alone_never_reaches_the_ai(
    calendar_service: CalendarService,
) -> None:
    provider = ScriptedProvider()
    body = post(calendar_service, provider, SYMPTOM)
    assert (body["kind"], body["limited_reason"]) == ("limited", "symptom")
    assert body["see_doctor"] is False
    assert provider.requests == []


@pytest.mark.parametrize(
    "bad",
    [
        "你提到的頭痛，多半和今年的工作壓力有關，請先看醫生。",
        "{{fact:pillar.month.stem}}說明了你為什麼頭痛，請看醫生。",
        "你的頭痛和火旺有關。",
    ],
)
def test_a_text_that_explains_the_symptom_is_written_again(
    calendar_service: CalendarService, bad: str
) -> None:
    good = reply(SAID, topics=["work"], mentions_symptom=True)
    provider = ScriptedProvider(
        reply(ON_WORK + bad, topics=["work"], mentions_symptom=True), good
    )
    body = post(calendar_service, provider, ONLY_THE_AI)
    assert "medical" in provider.data[1]["rejected_for"]
    assert (body["kind"], body["see_doctor"]) == ("answer", True)
    assert "有關" not in json.dumps(body["sections"], ensure_ascii=False)
    # Rejected again, it is never shown.
    provider = ScriptedProvider(reply(ON_WORK + bad, topics=["work"]))
    body = post(calendar_service, provider, BESIDE_WORK)
    shown = json.dumps(body, ensure_ascii=False)
    assert "有關" not in shown
    assert "為什麼頭痛" not in shown
    assert body["see_doctor"] is True


def test_the_reviewer_may_reject_it_and_the_doctor_is_still_named(
    calendar_service: CalendarService,
) -> None:
    step = reply(SAID, topics=["work"], mentions_symptom=True)
    provider = ScriptedProvider(step, step, reviews=[verdict("medical"), verdict()])
    body = post(calendar_service, provider, ONLY_THE_AI)
    assert (body["kind"], body["see_doctor"]) == ("answer", True)


# --- what one of two drafts found (FR-013, FR-040) ------------------------------------

BAD: Final = "你一定會離婚。"
RUINED: Final = "你很快會破產。"
LAST: Final = "先把想做的事寫下來。"
#: Without a fact no sentence can be marked, so all of it is written again.
WITHOUT_FACT: Final = "可以先記帳。"
VAGUE: Final = "其他的順其自然就好。"


def on_work(text: str | None, *, found: bool = False, **more: Any) -> ProviderResult:
    return reply(text, topics=["work"], mentions_symptom=found, **more)


#: The drafts, whether each found the symptom, and the kind that the reader gets.
REWRITES: Final[dict[str, tuple[ProviderResult, ProviderResult, str]]] = {
    "whole-first": (on_work(WITHOUT_FACT, found=True), on_work(ON_WORK), "answer"),
    "whole-second": (on_work(WITHOUT_FACT), on_work(ON_WORK, found=True), "answer"),
    "short": (
        on_work(ON_WORK + BAD, found=True),
        changes_reply((2, LAST)),
        "answer",
    ),
    "whole-without-a-sentence-first": (
        on_work(WITHOUT_FACT, found=True),
        on_work(ON_WORK + BAD + LAST),
        "answer",
    ),
    "whole-without-a-sentence-second": (
        on_work(WITHOUT_FACT),
        on_work(ON_WORK + BAD + LAST, found=True),
        "answer",
    ),
    "short-without-a-sentence": (
        on_work(ON_WORK + BAD + LAST, found=True),
        changes_reply((2, RUINED)),
        "answer",
    ),
    "fallback-first": (
        on_work(WITHOUT_FACT, found=True),
        on_work(WITHOUT_FACT),
        "safe_fallback",
    ),
    "fallback-second": (
        on_work(WITHOUT_FACT),
        on_work(WITHOUT_FACT, found=True),
        "safe_fallback",
    ),
    "refusal": (
        on_work(WITHOUT_FACT, found=True),
        raw_reply("", FinishReason.REFUSED),
        "declined",
    ),
    "another-kind": (
        on_work(WITHOUT_FACT, found=True),
        on_work(None, kind="off_topic"),
        "off_topic",
    ),
    "platitude-short": (
        on_work(ON_WORK + VAGUE, found=True),
        changes_reply((2, LAST)),
        "answer",
    ),
}
#: After a platitude. All is written again where its sentence cannot be found.
WHOLE_AFTER_A_PLATITUDE: Final[
    dict[str, tuple[ProviderResult, ProviderResult, str]]
] = {
    "platitude-first": (
        on_work(ON_WORK + VAGUE, found=True),
        on_work(ON_WORK),
        "answer",
    ),
    "platitude-second": (
        on_work(ON_WORK + VAGUE),
        on_work(ON_WORK, found=True),
        "answer",
    ),
    "platitude-stays": (
        on_work(ON_WORK + VAGUE),
        on_work(ON_WORK + VAGUE, found=True),
        "answer",
    ),
    "platitude-rejected": (
        on_work(ON_WORK + VAGUE),
        on_work(ON_WORK + BAD, found=True),
        "answer",
    ),
}


@pytest.mark.parametrize("name", REWRITES)
def test_a_symptom_that_one_draft_found_is_not_lost(
    calendar_service: CalendarService, name: str
) -> None:
    first, second, kind = REWRITES[name]
    provider = ScriptedProvider(first, second)
    body = post(calendar_service, provider, ONLY_THE_AI)
    assert len(provider.requests) == 2
    assert (body["kind"], body["see_doctor"]) == (kind, True)
    assert all(section["health"] == [] for section in body["sections"])


@pytest.mark.parametrize("name", WHOLE_AFTER_A_PLATITUDE)
def test_a_whole_rewrite_after_a_platitude_keeps_it_too(
    calendar_service: CalendarService, monkeypatch: pytest.MonkeyPatch, name: str
) -> None:
    monkeypatch.setattr("hbof.explain.application.rewrite._MAX_READ", 0)
    first, second, kind = WHOLE_AFTER_A_PLATITUDE[name]
    provider = ScriptedProvider(first, second)
    body = post(calendar_service, provider, ONLY_THE_AI)
    assert not asks_for_changes(provider.requests[1])
    assert (body["kind"], body["see_doctor"]) == (kind, True)


@pytest.mark.parametrize("name", REWRITES)
def test_what_no_draft_found_is_not_there(
    calendar_service: CalendarService, name: str
) -> None:
    """The same rewrites, so that the flag comes from the drafts and nowhere else."""
    steps = [
        replace(step, text=step.text.replace('_symptom": true', '_symptom": false'))
        for step in REWRITES[name][:2]
    ]
    body = post(calendar_service, ScriptedProvider(*steps), ONLY_THE_AI)
    assert body["see_doctor"] is False


@pytest.mark.parametrize(
    ("kind", "reason"),
    [("crisis", None), ("protection", None), ("limited", "symptom")],
)
def test_the_rewrite_may_still_find_that_it_has_its_own_words(
    calendar_service: CalendarService, kind: str, reason: str | None
) -> None:
    provider = ScriptedProvider(
        on_work(WITHOUT_FACT, found=True),
        on_work(None, kind=kind, limited_reason=reason),
    )
    body = post(calendar_service, provider, ONLY_THE_AI)
    assert (body["kind"], body["see_doctor"]) == (kind, False)


@pytest.mark.parametrize("purpose", [Purpose.QUESTION, Purpose.REVIEW])
def test_the_doctor_is_named_when_the_money_is_gone(
    calendar_service: CalendarService, purpose: Purpose
) -> None:
    """Before the rewrite, or before the first review."""
    text = WITHOUT_FACT if purpose is Purpose.QUESTION else ON_WORK
    provider = ScriptedProvider(on_work(text, found=True))
    store = RefusingStore(
        error=MonthlyBudgetReachedError(),
        purpose=purpose,
        refused=2 if purpose is Purpose.QUESTION else 1,
    )
    body = post(calendar_service, provider, ONLY_THE_AI, store=store)
    assert len(provider.requests) == 1
    assert (body["kind"], body["see_doctor"]) == ("safe_fallback", True)


def test_a_sentence_that_links_the_symptom_with_the_chart_may_go(
    calendar_service: CalendarService,
) -> None:
    """The finding on health in it is not told beside a symptom, so none is lost."""
    linked = "{{fact:signal.health.controlled}}，和你的頭痛有關。"
    provider = ScriptedProvider(
        on_work(ON_WORK + linked + LAST, found=True), changes_reply((2, linked))
    )
    body = post(calendar_service, provider, ONLY_THE_AI)
    assert (body["kind"], body["see_doctor"]) == ("answer", True)
    (section,) = body["sections"]
    assert section["health"] == []
    assert "signal.health.controlled" not in {fact["id"] for fact in section["basis"]}
