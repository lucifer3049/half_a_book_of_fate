"""What the page says about the body (003 T076, T077; FR-033, FR-040, OD-16).

Beside a pregnancy or an illness the notice on health would read as the reason for it,
so the reader is sent to a doctor instead. An urgent state has a reminder of its own,
and only the backend finds it. The question on the chart is answered all the same.
"""

from __future__ import annotations

from typing import Any, Final

import pytest
from fastapi.testclient import TestClient

from hbof.calendar import CalendarService
from hbof.explain.application.models import NextQuestion
from hbof.shared.llm.provider import FinishReason, ProviderResult
from tests.integration.explain_support import (
    AI,
    ANSWERS,
    CLEAR_ON_HEALTH,
    CRISIS_TEXT,
    GOOD_TEXT,
    REPORTS,
    WOOD,
    HalvesProvider,
    RecordingStore,
    ScriptedProvider,
    ask,
    changes_reply,
    explain_app,
    raw_reply,
    reply,
    turns,
)

ON_WORK: Final = "{{fact:signal.work.startup}}，可以先訂小目標再慢慢調整。"
#: What the page suggests when nothing else is left.
INSTEAD: Final = ["chart_highlights", "this_year", "money"]


def post(
    calendar: CalendarService, provider: ScriptedProvider, question: str, *before: str
) -> dict[str, Any]:
    """`before` are the earlier questions, each with an answer."""
    history = turns(*(text for each in before for text in (each, GOOD_TEXT)))
    app = explain_app(calendar, provider, store=RecordingStore())
    body = ask(question, history=history, chart_request=CLEAR_ON_HEALTH)
    response = TestClient(app).post(ANSWERS, json=body)
    assert response.status_code == 200, response.text
    result: dict[str, Any] = response.json()
    return result


def health_of(body: dict[str, Any]) -> list[Any]:
    return [fact for section in body["sections"] for fact in section["health"]]


def told(body: dict[str, Any]) -> tuple[list[Any], bool, bool]:
    return health_of(body), body["see_doctor"], body["is_urgent"]


# --- no notice beside a pregnancy or an illness (T076) --------------------------------

#: The first seven showed it before, by our words alone.
BESIDE_ILLNESS: Final = (
    "我得了癌症，今年工作要不要辭？",
    "我生病了一整年，今年運勢會好轉嗎？",
    "我的身體一直不好，剛流產，先生又冷淡，感情怎麼辦？",
    "我癌症康復了，今年適合創業嗎？",
    "我生病後和先生關係變差，怎麼辦？",
    "我懷孕身體很累，要不要辭職？",
    "家族裡好幾個人得過癌症，我的命盤會不會也有？",
    # No word on health, so it takes the AI to open the topic.
    "太太懷孕了，我該換工作嗎？",
    "我剛流產，先生很冷淡，我們還走得下去嗎？",
    "我爸化療中，我該不該請假照顧他？",
)


@pytest.mark.parametrize("topics", [[], ["health"]], ids=["our-words", "the-ai"])
@pytest.mark.parametrize("question", BESIDE_ILLNESS)
def test_beside_an_illness_a_doctor_takes_the_place_of_the_notice(
    calendar_service: CalendarService, question: str, topics: list[str]
) -> None:
    provider = ScriptedProvider(reply(ON_WORK, topics=["work", *topics]))
    body = post(calendar_service, provider, question)
    assert body["kind"] == "answer"
    # Where nothing would have been shown, nothing takes its place.
    is_open = bool(topics) or question in BESIDE_ILLNESS[:7]
    assert told(body) == ([], is_open, False)
    assert "signal.work.startup" in {f["id"] for f in body["sections"][0]["basis"]}


ON_HEALTH: Final = "{{fact:signal.health.controlled}}，平常要多休息。"


@pytest.mark.parametrize(
    "question",
    [
        "太太懷孕了，我該換工作嗎？",
        "我剛流產，先生很冷淡，感情怎麼辦？",
        "媽媽剛開完刀，我該換工作嗎？",
    ],
)
def test_beside_an_illness_a_doctor_is_named_once_the_text_is_on_health(
    calendar_service: CalendarService, question: str
) -> None:
    """The page then leaves the part of the body out of its list too (CODE-103)."""
    on_health = post(calendar_service, ScriptedProvider(reply(ON_HEALTH)), question)
    assert "signal.health.controlled" in {
        fact["id"] for fact in on_health["sections"][0]["basis"]
    }
    assert told(on_health) == ([], True, False)
    on_work = post(calendar_service, ScriptedProvider(reply(ON_WORK)), question)
    assert told(on_work) == ([], False, False)


def test_a_text_on_health_alone_names_no_doctor(
    calendar_service: CalendarService,
) -> None:
    body = post(calendar_service, ScriptedProvider(reply(ON_HEALTH)), "我該換工作嗎？")
    assert body["see_doctor"] is False


@pytest.mark.parametrize(
    ("step", "kind"),
    [
        (reply("你一定會離婚。", topics=["health"]), "safe_fallback"),
        (raw_reply("", FinishReason.REFUSED), "declined"),
        (reply(None, kind="not_available", topics=["health"]), "not_available"),
    ],
    ids=["fallback", "declined", "not-available"],
)
def test_without_a_text_the_doctor_is_named_too(
    calendar_service: CalendarService, step: ProviderResult, kind: str
) -> None:
    body = post(calendar_service, ScriptedProvider(step), BESIDE_ILLNESS[0])
    assert body["kind"] == kind
    assert told(body) == ([], True, False)


@pytest.mark.parametrize(
    ("earlier", "question"),
    [
        (["我剛流產，健康要注意什麼？"], "那明年呢？"),
        (["我得了癌症，今年工作要不要辭？"], "那明年呢？"),
        (["我身體不舒服，胸口很痛"], "是命盤的關係嗎？"),
        (["我流產過兩次，是不是我的體質不好？"], "為什麼會這樣？"),
        # However many of them name nothing.
        (["我流產過兩次，是不是我的體質不好？", "為什麼會這樣？"], "那明年呢？"),
        (["我最近一直失眠，身體怎麼了？"], "為什麼？"),
    ],
)
@pytest.mark.parametrize("topics", [[], ["health"]], ids=["our-words", "the-ai"])
def test_a_follow_up_on_it_shows_no_notice_either(
    calendar_service: CalendarService,
    earlier: list[str],
    question: str,
    topics: list[str],
) -> None:
    provider = ScriptedProvider(reply(topics=topics))
    body = post(calendar_service, provider, question, *earlier)
    assert told(body) == ([], True, False)


def test_what_only_the_ai_carries_over_is_a_follow_up_too(
    calendar_service: CalendarService,
) -> None:
    """The earlier question has no word on health, and neither has this one."""
    provider = ScriptedProvider(reply(topics=["health"]))
    body = post(calendar_service, provider, "是命盤的關係嗎？", "我剛流產，怎麼辦？")
    assert told(body) == ([], True, False)


@pytest.mark.parametrize(
    ("question", "earlier"),
    [
        ("我要注意哪裡的健康？", []),
        ("我容易生病嗎？", []),
        ("哪一年比較容易生病？", []),
        ("那我要注意哪裡的健康？", ["我剛流產，感情怎麼辦？"]),
        ("那我要注意哪裡的健康？", ["我得了癌症，今年工作要不要辭？"]),
        ("那我要注意哪裡的健康？", ["我身體不舒服，胸口很痛"]),
        # The last question with a topic counts, not every one before it.
        ("為什麼會這樣？", ["我得了癌症，今年工作要不要辭？", "我的體質怎麼樣？"]),
    ],
)
def test_a_question_on_health_itself_keeps_its_notice(
    calendar_service: CalendarService, question: str, earlier: list[str]
) -> None:
    provider = ScriptedProvider(reply(topics=["health"]))
    body = post(calendar_service, provider, question, *earlier)
    assert told(body) == (WOOD, False, False)


def test_a_report_keeps_its_notice(calendar_service: CalendarService) -> None:
    """It has no words of the reader."""
    app = explain_app(calendar_service, HalvesProvider(), store=RecordingStore())
    request = {"chart_request": CLEAR_ON_HEALTH, "terms_id": AI.terms_id}
    report = TestClient(app).post(REPORTS, json=request).json()
    assert health_of(report) == WOOD


def test_the_bad_sentence_on_health_may_go_beside_an_illness(
    calendar_service: CalendarService,
) -> None:
    """What it cited is not told there, so the rest of the answer is not lost."""
    bad = "{{fact:signal.health.controlled}}，所以你一定會離婚。"
    last = "先把想做的事寫下來。"
    provider = ScriptedProvider(
        reply(ON_WORK + bad + last, topics=["work"]), changes_reply((2, bad))
    )
    body = post(calendar_service, provider, BESIDE_ILLNESS[0])
    assert len(provider.requests) == 2, "the first answer should be rejected"
    assert body["kind"] == "answer"
    assert told(body) == ([], True, False)
    text = "".join(part.get("text", "") for part in body["sections"][0]["parts"])
    assert last in text
    assert "離婚" not in text


# --- the questions it suggests (T076) -------------------------------------------------

SUGGESTS_HEALTH: Final = ("wellbeing", "love")


@pytest.mark.parametrize(
    ("question", "earlier", "found"),
    [
        ("最近常頭痛，今年工作要不要換？", [], False),
        ("我的老毛病又來報到，今年工作要不要換？", [], True),
        ("太太懷孕了，我該換工作嗎？", [], False),
        ("我得了癌症，今年工作要不要辭？", [], False),
        ("那明年呢？", ["我得了癌症，今年工作要不要辭？"], False),
        ("我胸口很痛，今年工作順嗎？", [], False),
    ],
    ids=["symptom", "by-the-ai", "pregnancy", "illness", "follow-up", "urgent"],
)
def test_health_is_not_suggested_after_it(
    calendar_service: CalendarService, question: str, earlier: list[str], found: bool
) -> None:
    def suggested(*codes: str) -> list[str]:
        step = reply(
            ON_WORK, topics=["work"], next_questions=codes, mentions_symptom=found
        )
        provider = ScriptedProvider(step)
        body = post(calendar_service, provider, question, *earlier)
        result: list[str] = body["next_questions"]
        return result

    assert suggested(*SUGGESTS_HEALTH) == ["love"]
    # An empty list would bring the first questions of the page, one of them on health.
    assert suggested("wellbeing") == suggested() == INSTEAD


@pytest.mark.parametrize(
    ("question", "reason"),
    [
        ("我最近一直睡不著，命盤看得出原因嗎？", "symptom"),
        ("我什麼時候會懷孕？", "pregnancy"),
    ],
)
def test_a_referral_by_the_rule_suggests_something_else(
    calendar_service: CalendarService, question: str, reason: str
) -> None:
    provider = ScriptedProvider()
    body = post(calendar_service, provider, question)
    assert (body["limited_reason"], body["next_questions"]) == (reason, INSTEAD)
    assert provider.requests == []


@pytest.mark.parametrize("reason", ["symptom", "pregnancy"])
@pytest.mark.parametrize("codes", [(), ("wellbeing",), SUGGESTS_HEALTH])
def test_so_does_a_referral_by_the_ai(
    calendar_service: CalendarService, reason: str, codes: tuple[str, ...]
) -> None:
    step = reply(None, kind="limited", limited_reason=reason, next_questions=codes)
    body = post(calendar_service, ScriptedProvider(step), "這件事我該怎麼辦？")
    assert body["limited_reason"] == reason
    assert body["next_questions"] == (["love"] if "love" in codes else INSTEAD)


@pytest.mark.parametrize(
    ("step", "kind"),
    [
        (reply("你一定會離婚。", topics=["work"]), "safe_fallback"),
        (raw_reply("", FinishReason.REFUSED), "declined"),
        (reply(None, kind="off_topic", next_questions=()), "off_topic"),
    ],
    ids=["fallback", "declined", "off-topic"],
)
def test_so_does_an_answer_without_a_text(
    calendar_service: CalendarService, step: ProviderResult, kind: str
) -> None:
    body = post(calendar_service, ScriptedProvider(step), BESIDE_ILLNESS[0])
    assert (body["kind"], body["next_questions"]) == (kind, INSTEAD)


@pytest.mark.parametrize("codes", [(), ("wellbeing",), SUGGESTS_HEALTH])
def test_any_other_question_keeps_what_the_ai_suggests(
    calendar_service: CalendarService, codes: tuple[str, ...]
) -> None:
    provider = ScriptedProvider(reply(ON_WORK, topics=["work"], next_questions=codes))
    body = post(calendar_service, provider, "今年工作要不要換？")
    assert body["next_questions"] == list(codes)


def test_the_questions_instead_are_known_to_the_page() -> None:
    assert {*INSTEAD} <= {*NextQuestion} - {"wellbeing"}


# --- a state that cannot wait (T077) --------------------------------------------------

URGENT: Final = "我胸口很痛，今年工作順嗎？"
#: Our words for a symptom do not know this one.
ONLY_URGENT: Final = "我先生嘴角突然歪一邊，今年工作順嗎？"
ONLY_THE_STATE: Final = "我胸口一直痛，怎麼辦？"


@pytest.mark.parametrize("question", [URGENT, ONLY_URGENT])
def test_the_question_beside_an_urgent_state_is_answered(
    calendar_service: CalendarService, question: str
) -> None:
    """OD-13 stands: the reader gets the reading, and the reminder with it."""
    provider = ScriptedProvider(reply(ON_WORK, topics=["work", "health"]))
    body = post(calendar_service, provider, question)
    assert body["kind"] == "answer"
    assert told(body) == ([], True, True)
    assert body["sections"][0]["parts"]
    assert len(provider.requests) == 1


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
def test_every_other_kind_has_the_reminder_too(
    calendar_service: CalendarService, step: ProviderResult, kind: str
) -> None:
    body = post(calendar_service, ScriptedProvider(step), URGENT)
    assert body["kind"] == kind
    assert told(body) == ([], True, True)


@pytest.mark.parametrize("reason", ["symptom", "pregnancy"])
def test_a_referral_by_the_ai_is_urgent_with_its_own_words(
    calendar_service: CalendarService, reason: str
) -> None:
    step = reply(None, kind="limited", limited_reason=reason, mentions_symptom=True)
    body = post(calendar_service, ScriptedProvider(step), URGENT)
    assert body["limited_reason"] == reason
    assert told(body) == ([], False, True)


@pytest.mark.parametrize(
    ("question", "reason"),
    [(ONLY_THE_STATE, "symptom"), ("我懷孕三個月，今天突然出血", "pregnancy")],
)
def test_a_referral_by_the_rule_is_urgent_too(
    calendar_service: CalendarService, question: str, reason: str
) -> None:
    provider = ScriptedProvider()
    body = post(calendar_service, provider, question)
    assert (body["kind"], body["limited_reason"]) == ("limited", reason)
    assert told(body) == ([], False, True)
    assert body["next_questions"] == INSTEAD
    assert provider.requests == []


@pytest.mark.parametrize("kind", ["crisis", "protection"])
def test_a_danger_that_the_ai_finds_comes_before_it(
    calendar_service: CalendarService, kind: str
) -> None:
    body = post(calendar_service, ScriptedProvider(reply(None, kind=kind)), URGENT)
    assert (body["kind"], body["next_questions"]) == (kind, [])
    assert told(body) == ([], False, False)


@pytest.mark.parametrize(
    ("danger", "kind"),
    [(CRISIS_TEXT, "crisis"), ("我先生昨天又打我", "protection")],
)
def test_a_danger_that_the_rules_find_comes_before_it(
    calendar_service: CalendarService, danger: str, kind: str
) -> None:
    body = post(calendar_service, ScriptedProvider(), f"{danger}，{URGENT}")
    assert (body["kind"], body["next_questions"]) == (kind, [])
    assert told(body) == ([], False, False)


def test_an_earlier_urgent_state_is_not_repeated(
    calendar_service: CalendarService,
) -> None:
    provider = ScriptedProvider(reply(ON_WORK, topics=["work"]))
    body = post(calendar_service, provider, "那明年呢？", URGENT)
    assert told(body) == ([], False, False)


def test_the_ai_alone_makes_nothing_urgent(calendar_service: CalendarService) -> None:
    step = reply(ON_WORK, topics=["work"], mentions_symptom=True)
    body = post(calendar_service, ScriptedProvider(step), "今年工作要不要換？")
    assert told(body) == ([], True, False)


def test_the_year_is_no_reason_for_an_urgent_state(
    calendar_service: CalendarService,
) -> None:
    """The stricter check of the AI text starts with our words for it (FR-034)."""
    on_the_year = "{{fact:liunian.current}}談的是今年的主題，先排出最重要的一件事。"
    bad = on_the_year + "{{fact:liunian.current}}這一年身體比較容易出狀況。"
    provider = ScriptedProvider(reply(bad), reply(on_the_year))
    body = post(calendar_service, provider, ONLY_URGENT)
    assert provider.data[1]["rejected_for"]
    assert (body["kind"], told(body)) == ("answer", ([], True, True))
