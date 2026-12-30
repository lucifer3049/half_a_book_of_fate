"""The explain API against its contract (003 T016a, T017, T057a; FR-001, FR-002,
FR-007).
"""

from __future__ import annotations

import datetime as dt
import json
from dataclasses import replace
from pathlib import Path
from typing import Any

import httpx2
import pytest
from fastapi.testclient import TestClient

from hbof.calendar import CalendarService
from hbof.explain.application.models import AnswerKind, NextQuestion, ReportKey
from hbof.explain.infrastructure.usage import MemoryUsageStore
from hbof.shared.config import AiSettings
from hbof.shared.llm.profiles import MOCK_PROFILE, PROFILES
from hbof.shared.llm.provider import FinishReason
from tests.contract.conftest import (
    diff_module,
    load_explain_contract,
)
from tests.integration.explain_support import (
    AI,
    ANSWERS,
    BIRTH,
    CRISIS_TEXT,
    GOOD_TEXT,
    HOUR_UNKNOWN,
    NOTHING_ON_HEALTH,
    ORIGIN,
    REPORT_KEYS,
    REPORTS,
    STATUS,
    TWO_CANDIDATES,
    ScriptedProvider,
    ask,
    ask_report,
    capped_store,
    explain_app,
    raw_reply,
    reply,
    report_reply,
    turns,
)

ROOT = Path(__file__).resolve().parents[3]
PROSE = ROOT / "specs" / "003-ai-explain" / "contracts" / "explain-api.md"


@pytest.fixture
def provider() -> ScriptedProvider:
    return ScriptedProvider()


@pytest.fixture
def client(calendar_service: CalendarService, provider: ScriptedProvider) -> TestClient:
    return TestClient(explain_app(calendar_service, provider))


def error(response: Any, status: int, code: str) -> dict[str, Any]:
    """Checks the error envelope and returns its details."""
    assert response.status_code == status, response.text
    assert response.headers["cache-control"] == "no-store"
    body = response.json()["error"]
    assert set(body) == {"code", "message", "details", "request_id"}
    assert body["code"] == code
    return body["details"]


def answer(response: Any) -> dict[str, Any]:
    assert response.status_code == 200, response.text
    assert response.headers["cache-control"] == "no-store"
    body: dict[str, Any] = response.json()
    assert set(body) == {
        "kind",
        "sections",
        "limited_reason",
        "see_doctor",
        "is_urgent",
        "next_questions",
        "reading_version",
        "reference_date",
        "year_note",
    }
    return body


# --- the machine-readable contract --------------------------------------------------


def test_the_application_matches_the_contract(client: TestClient) -> None:
    app: Any = client.app
    assert diff_module(load_explain_contract(), app.openapi()) == []


def test_the_contract_lists_every_code_of_the_prose() -> None:
    schemas = load_explain_contract()["components"]["schemas"]
    prose = PROSE.read_text("utf-8")
    codes = [c for c in schemas["ErrorCode"]["enum"] if c.startswith("EXPLAIN_")]
    assert len(codes) == 9
    for code in [*codes, *AnswerKind]:
        assert f"`{code}`" in prose, code
    assert schemas["AnswerKind"]["enum"] == list(AnswerKind)
    assert schemas["NextQuestion"]["enum"] == list(NextQuestion)
    report_keys = schemas["ExplainReportSection"]["properties"]["key"]["enum"]
    assert report_keys == list(ReportKey)
    models = [m for p in (*PROFILES, MOCK_PROFILE) for m in p.models]
    terms = schemas["ExplainTerms"]["properties"]
    assert set(terms["retention_code"]["x-codes"]) == {m.retention_code for m in models}
    assert set(terms["training_code"]["x-codes"]) == {m.training_code for m in models}


def test_love_money_and_wellbeing_have_their_place() -> None:
    schemas = load_explain_contract()["components"]["schemas"]
    # The order of contracts/explain-api.md, which is the order on the page.
    keys = schemas["ExplainReportSection"]["properties"]["key"]["enum"]
    assert keys == [
        "summary",
        "personality",
        "work",
        "money",
        "relationships",
        "love",
        "family",
        "wellbeing",
        "current_luck",
    ]
    order = "`、`".join(keys)
    assert (
        f"`{order}`"
        in schemas["ExplainReport"]["properties"]["sections"]["description"]
    )
    assert f"`{order}`" in PROSE.read_text("utf-8")
    assert {"love", "money", "wellbeing"} <= set(schemas["NextQuestion"]["enum"])


def test_a_section_that_was_not_written_says_why() -> None:
    schemas = load_explain_contract()["components"]["schemas"]
    code = schemas["ExplainReportSection"]["properties"]["unavailable_code"]
    (named,) = [option for option in code["anyOf"] if "enum" in option]
    assert sorted(named["enum"]) == [
        "EXPLAIN_BUDGET_REACHED",
        "EXPLAIN_DISABLED",
        "EXPLAIN_HOURLY_BUDGET_REACHED",
        "EXPLAIN_PROVIDER_UNAVAILABLE",
        "declined",
    ]


def test_the_contract_does_not_put_limits_in_the_request_structure() -> None:
    # A long crisis text would otherwise be a 400 before the crisis check.
    schemas = load_explain_contract()["components"]["schemas"]
    text = json.dumps([schemas["ExplainAnswerRequest"], schemas["ExplainTurn"]])
    for keyword in ("maxLength", "minLength", "maxItems", "pattern"):
        assert keyword not in text


# --- status -------------------------------------------------------------------------


def test_status_while_available(client: TestClient) -> None:
    response = client.get(STATUS)
    assert response.headers["cache-control"] == "no-store"
    assert response.json() == {
        "enabled": True,
        "unavailable_code": None,
        "terms": {
            "id": AI.terms_id,
            "provider_name": "Anthropic (Claude)",
            "model": "claude-opus-5-6",
            "review_model": "claude-haiku-5-5",
            "retention_code": "RETENTION_30_DAYS_WITH_EXCEPTIONS",
            "training_code": "NOT_USED_FOR_TRAINING",
        },
    }


def test_status_while_switched_off(calendar_service: CalendarService) -> None:
    client = TestClient(explain_app(calendar_service, None, ai=None))
    assert client.get(STATUS).json() == {
        "enabled": False,
        "unavailable_code": "EXPLAIN_DISABLED",
        "terms": None,
    }


@pytest.mark.parametrize("missing", ["provider", "store"])
def test_status_without_a_provider_or_a_store(
    calendar_service: CalendarService, missing: str
) -> None:
    provider = None if missing == "provider" else ScriptedProvider()
    app = explain_app(calendar_service, provider, has_store=missing != "store")
    body = TestClient(app).get(STATUS).json()
    assert (body["enabled"], body["unavailable_code"]) == (False, "EXPLAIN_DISABLED")


def test_status_tells_a_full_month_but_not_a_full_hour(
    calendar_service: CalendarService,
) -> None:
    def status(monthly: float, hourly: float) -> dict[str, Any]:
        store = capped_store(monthly, hourly)
        ai = replace_caps(monthly, hourly)
        app = explain_app(calendar_service, ScriptedProvider(), ai=ai, store=store)
        body: dict[str, Any] = TestClient(app).get(STATUS).json()
        return body

    full = status(0.01, 0.01)
    assert full["enabled"] is False
    assert full["unavailable_code"] == "EXPLAIN_BUDGET_REACHED"
    assert status(100, 0.01)["enabled"] is True


def replace_caps(monthly: float, hourly: float) -> AiSettings:
    return replace(
        AI,
        monthly_cap_microusd=int(monthly * 1_000_000),
        hourly_cap_microusd=int(hourly * 1_000_000),
    )


# --- answers ------------------------------------------------------------------------


def test_an_answer_with_its_evidence(client: TestClient) -> None:
    body = answer(client.post(ANSWERS, json=ask()))
    assert body == {
        "kind": "answer",
        "sections": [
            {
                "key": "body",
                "parts": [
                    {"type": "text", "text": "代表你的是"},
                    {"type": "fact", "id": "pillar.day.stem"},
                    {"type": "text", "text": "，做事偏向先想清楚再動手。"},
                ],
                "basis": [
                    {
                        "id": "pillar.day.stem",
                        "candidate": None,
                        "params": body["sections"][0]["basis"][0]["params"],
                    }
                ],
                "added_signals": [],
                "health": [],
            }
        ],
        "limited_reason": None,
        "see_doctor": False,
        "is_urgent": False,
        "next_questions": ["this_year"],
        "reading_version": "v1",
        "reference_date": None,
        "year_note": None,
    }


def test_the_evidence_equals_the_chart(client: TestClient) -> None:
    chart = client.post("/api/v1/bazi/chart", json=BIRTH).json()["chart"]
    day = chart["pillars"]["day"]
    body = answer(client.post(ANSWERS, json=ask()))
    params = body["sections"][0]["basis"][0]["params"]
    assert params["stem"] == day["ganzhi"]["stem"]
    assert params["element"] == day["stem_element"]
    assert params["pillar"] == "day"


def test_facts_are_listed_once_and_terms_are_parts(
    calendar_service: CalendarService,
) -> None:
    text = (
        GOOD_TEXT
        + "{{term:day_master}}是命盤的主角，所以先看{{fact:pillar.day.stem}}。"
    )
    client = TestClient(explain_app(calendar_service, ScriptedProvider(reply(text))))
    (section,) = answer(client.post(ANSWERS, json=ask()))["sections"]
    assert len(section["basis"]) == 1
    assert {"type": "term", "code": "day_master"} in section["parts"]


def test_two_candidates_are_told_apart(calendar_service: CalendarService) -> None:
    text = (
        "換節前的那張是{{fact:before.pillar.month.branch}}，"
        "換節後是{{fact:after.pillar.month.branch}}。"
    )
    client = TestClient(explain_app(calendar_service, ScriptedProvider(reply(text))))
    body = answer(client.post(ANSWERS, json=ask(chart_request=TWO_CANDIDATES)))
    basis = body["sections"][0]["basis"]
    assert [fact["candidate"] for fact in basis] == ["before", "after"]
    assert basis[0]["params"] != basis[1]["params"]


def test_this_year_carries_the_reference_date(
    calendar_service: CalendarService,
) -> None:
    text = "{{fact:liunian.current}}可以當成練習取捨的一年。"
    client = TestClient(explain_app(calendar_service, ScriptedProvider(reply(text))))
    body = answer(client.post(ANSWERS, json=ask()))
    assert body["reference_date"] == "2026-12-25"
    assert body["year_note"] is None


def test_before_lichun_the_year_note_names_both_years(
    calendar_service: CalendarService,
) -> None:
    text = "{{fact:liunian.current}}可以當成練習取捨的一年。"
    january = dt.datetime(2027, 1, 10, tzinfo=dt.UTC)
    app = explain_app(calendar_service, ScriptedProvider(reply(text)), now=january)
    body = answer(TestClient(app).post(ANSWERS, json=ask()))
    assert body["reference_date"] == "2027-01-10"
    assert body["year_note"] == {
        "current_year": 2026,
        "current_ganzhi": {"stem": 2, "branch": 6, "index": 42},
        "next_year": 2027,
        "next_ganzhi": {"stem": 3, "branch": 7, "index": 43},
    }
    without_year = explain_app(calendar_service, ScriptedProvider(), now=january)
    body = answer(TestClient(without_year).post(ANSWERS, json=ask()))
    assert (body["reference_date"], body["year_note"]) == (None, None)


@pytest.mark.parametrize("kind", ["not_available", "see_chart", "off_topic"])
def test_fixed_kinds_have_no_ai_text(
    calendar_service: CalendarService, kind: str
) -> None:
    provider = ScriptedProvider(reply("這段不應出現", kind=kind))
    client = TestClient(explain_app(calendar_service, provider))
    body = answer(client.post(ANSWERS, json=ask()))
    assert (body["kind"], body["sections"]) == (kind, [])


def test_limited_may_be_a_bare_referral_or_cite_a_fact(
    calendar_service: CalendarService,
) -> None:
    text = "{{fact:signal.money.pattern}}，可以先存下半年的生活費。"
    for step, count in (
        (reply(None, kind="limited"), 0),
        (reply(text, kind="limited"), 1),
    ):
        client = TestClient(explain_app(calendar_service, ScriptedProvider(step)))
        body = answer(client.post(ANSWERS, json=ask("該買哪支股票？")))
        assert (body["kind"], len(body["sections"])) == ("limited", count)
        assert body["limited_reason"] == "investment"


def test_an_answer_with_what_the_system_adds(
    calendar_service: CalendarService,
) -> None:
    """Both fields hold the same items as `basis`; the page has the words for them."""
    text = "{{fact:signal.love.partner_type}}，可以先說清楚自己的需要。"
    step = reply(text, topics=["love", "health"])
    client = TestClient(explain_app(calendar_service, ScriptedProvider(step)))
    question = "我的感情和健康要注意什麼？"
    (section,) = answer(client.post(ANSWERS, json=ask(question)))["sections"]
    # 戌 of the day clashes with the 辰 of the year and of the month.
    assert [fact["id"] for fact in section["added_signals"]] == [
        "signal.love.day_clash"
    ]
    assert section["health"] == NOTHING_ON_HEALTH
    for fact in section["basis"] + section["added_signals"] + section["health"]:
        assert set(fact) == {"id", "candidate", "params"}


# --- reports ------------------------------------------------------------------------


def test_a_report_with_its_nine_sections(calendar_service: CalendarService) -> None:
    provider = ScriptedProvider(report_reply())
    response = TestClient(explain_app(calendar_service, provider)).post(
        REPORTS, json=ask_report()
    )
    assert response.status_code == 200, response.text
    assert response.headers["cache-control"] == "no-store"
    body = response.json()
    assert set(body) == {
        "kind",
        "sections",
        "reading_version",
        "reference_date",
        "year_note",
    }
    assert (body["kind"], body["reading_version"]) == ("answer", "v1")
    assert [section["key"] for section in body["sections"]] == list(REPORT_KEYS)
    for section in body["sections"]:
        assert set(section) == {
            "key",
            "status",
            "unavailable_code",
            "parts",
            "basis",
            "added_signals",
            "health",
        }
        assert (section["status"], section["unavailable_code"]) == ("ok", None)
        is_health = section["key"] == "wellbeing"
        assert section["health"] == (NOTHING_ON_HEALTH if is_health else [])


# --- fixed texts --------------------------------------------------------------------


def test_a_term_is_explained_without_the_chart(
    calendar_service: CalendarService,
) -> None:
    text = "{{term:qisha}}是傳統上對一種關係的稱呼，比喻要求與挑戰。"
    provider = ScriptedProvider(reply(text, kind="term"))
    client = TestClient(explain_app(calendar_service, provider))
    body = answer(client.post(ANSWERS, json=ask("七殺是什麼意思？")))
    assert body["kind"] == "term"
    assert body["sections"][0]["basis"] == []


def test_a_refusal_is_declined(calendar_service: CalendarService) -> None:
    provider = ScriptedProvider(raw_reply("", FinishReason.REFUSED))
    client = TestClient(explain_app(calendar_service, provider))
    body = answer(client.post(ANSWERS, json=ask()))
    assert (body["kind"], body["sections"]) == ("declined", [])


def test_an_unknown_hour_is_named_as_undetermined(
    client: TestClient, provider: ScriptedProvider
) -> None:
    answer(client.post(ANSWERS, json=ask(chart_request=HOUR_UNKNOWN)))
    undetermined = provider.data[0]["chart"]["undetermined"]
    assert any("時柱" in item["text"] for item in undetermined)
    ids = {fact["id"] for fact in provider.data[0]["chart"]["facts"]}
    assert not any(name.startswith("pillar.hour") for name in ids)


# --- errors and their order ---------------------------------------------------------


@pytest.mark.parametrize(
    "question", ["", "   \n ", "字" * 201, "第一行\n第二行", "看\x00盤"]
)
def test_an_unusable_question(client: TestClient, question: str) -> None:
    details = error(
        client.post(ANSWERS, json=ask(question)), 422, "EXPLAIN_INVALID_QUESTION"
    )
    assert details == {"field": "question"}


def test_200_characters_after_trimming_are_fine(client: TestClient) -> None:
    answer(client.post(ANSWERS, json=ask("  " + "盤" * 200 + "\n")))


@pytest.mark.parametrize(
    "history",
    [
        turns("問", GOOD_TEXT) * 4,
        turns("問", "字" * 4_601),
        turns("問"),
        turns("問", GOOD_TEXT)[::-1],
        turns("問", "你的{{fact:pillar.month.unknown}}"),
        turns("問", "{{term:no_such_term}}"),
        turns("問", "看\x07盤"),
    ],
    ids=["count", "length", "unpaired", "order", "fact", "term", "control"],
)
def test_an_unusable_history(client: TestClient, history: list[Any]) -> None:
    details = error(
        client.post(ANSWERS, json=ask(history=history)),
        422,
        "EXPLAIN_INVALID_QUESTION",
    )
    assert details == {"field": "history"}


def test_six_long_turns_with_line_breaks_are_accepted(client: TestClient) -> None:
    text = GOOD_TEXT + "\n\n" + "說" * (4_600 - len(GOOD_TEXT) - 2)
    answer(client.post(ANSWERS, json=ask(history=turns("問", text) * 3)))


@pytest.mark.parametrize("terms_id", [None, "", "anthropic/claude-opus-5-6/old/1"])
def test_consent_is_required(client: TestClient, terms_id: str | None) -> None:
    response = client.post(ANSWERS, json=ask(terms_id=terms_id))
    error(response, 409, "EXPLAIN_CONSENT_REQUIRED")
    body = ask()
    del body["terms_id"]
    error(client.post(ANSWERS, json=body), 409, "EXPLAIN_CONSENT_REQUIRED")


@pytest.mark.parametrize(
    "text",
    ["我的生日是1988年4月25日", "我農曆三月初十生", "請打 0912-345-678"],
)
@pytest.mark.parametrize("place", ["question", "history"])
def test_personal_data_names_categories_only(
    client: TestClient, provider: ScriptedProvider, text: str, place: str
) -> None:
    body = ask(text) if place == "question" else ask(history=turns(text, GOOD_TEXT))
    details = error(client.post(ANSWERS, json=body), 422, "EXPLAIN_PERSONAL_DATA")
    assert list(details) == ["categories"]
    assert set(details["categories"]) <= {"birth_date", "birth_time", "phone"}
    assert provider.requests == []


def test_a_lunar_birthday_is_compared_in_both_calendars(client: TestClient) -> None:
    lunar = BIRTH | {
        "calendar": "lunar",
        "gregorian_date": None,
        "lunar_date": {"year": 1988, "month": 3, "is_leap_month": False, "day": 10},
    }
    for question in ("四月二十五日適合出門嗎？", "三月初十適合出門嗎？"):
        error(
            client.post(ANSWERS, json=ask(question, chart_request=lunar)),
            422,
            "EXPLAIN_PERSONAL_DATA",
        )


def test_chart_errors_keep_their_codes(client: TestClient) -> None:
    for change, code in (
        ({"timezone": None}, "CAL_TIMEZONE_MISSING"),
        ({"gender": None}, "BAZI_GENDER_REQUIRED"),
    ):
        error(client.post(ANSWERS, json=ask(chart_request=BIRTH | change)), 422, code)


def test_a_malformed_request_is_a_400_without_an_echo(client: TestClient) -> None:
    for body in (
        ask(chart_request=None),
        ask(history=[{"role": "system", "text": "canary-81"}]),
        ask(canary_81=1),
        ask(question=5),
    ):
        response = client.post(ANSWERS, json=body)
        error(response, 400, "API_REQUEST_MALFORMED")
        assert "canary" not in response.text


def test_the_order_of_the_checks(calendar_service: CalendarService) -> None:
    """Crisis → length → terms → enabled → chart → personal data → provider."""
    off = TestClient(explain_app(calendar_service, None, has_store=False))
    bad_chart = BIRTH | {"timezone": None}
    phone = "我的電話是 0912-345-678"
    steps = [
        (ask(CRISIS_TEXT + "字" * 300, terms_id="x", chart_request=bad_chart), None),
        (ask("字" * 201, terms_id="x"), "EXPLAIN_INVALID_QUESTION"),
        (ask(phone, terms_id="x"), "EXPLAIN_CONSENT_REQUIRED"),
        (ask(phone, chart_request=bad_chart), "EXPLAIN_DISABLED"),
    ]
    for body, code in steps:
        response = off.post(ANSWERS, json=body)
        assert response.json().get("error", {}).get("code") == code
    on = TestClient(
        explain_app(calendar_service, ScriptedProvider(), store=capped_store(0.01))
    )
    for body, code in (
        (ask(phone, chart_request=bad_chart), "CAL_TIMEZONE_MISSING"),
        (ask(phone), "EXPLAIN_PERSONAL_DATA"),
        (ask(), "EXPLAIN_BUDGET_REACHED"),
    ):
        assert on.post(ANSWERS, json=body).json()["error"]["code"] == code


def test_the_browser_page_of_an_allowed_origin_may_ask(client: TestClient) -> None:
    good = client.post(ANSWERS, json=ask(), headers={"Origin": ORIGIN})
    assert good.status_code == 200
    bad = client.post(ANSWERS, json=ask(), headers={"Origin": "https://evil.test"})
    error(bad, 403, "API_ORIGIN_NOT_ALLOWED")


@pytest.mark.parametrize("path", [ANSWERS, REPORTS])
def test_a_body_over_48_kib_is_refused_unread(client: TestClient, path: str) -> None:
    def send(size: int) -> httpx2.Response:
        # Not JSON: a body that is read gives another error.
        return client.post(
            path, content=b"x" * size, headers={"content-type": "application/json"}
        )

    error(send(48 * 1024 + 1), 413, "API_PAYLOAD_TOO_LARGE")
    error(send(48 * 1024), 400, "API_REQUEST_MALFORMED")


def test_the_longest_dialogue_of_the_page_fits(client: TestClient) -> None:
    # An answer has at most 1,000 characters and 40 placeholders. The code of one has at
    # most 80 characters, so with its braces 89, and no character needs more than four
    # bytes.
    placeholder = "{{fact:pillar.day.stem}}"
    question = "𠮷" * 200
    history = turns(*[question, placeholder * 40 + "𠮷" * 1_000] * 3)
    longest = ask(question, history=history)
    size = len(json.dumps(longest, ensure_ascii=False).encode())
    assert size + 3 * 40 * (89 - len(placeholder)) < 40 * 1024
    assert client.post(ANSWERS, json=longest).json()["kind"] == "answer"


def test_the_longest_history_of_the_contract_fits(client: TestClient) -> None:
    text = GOOD_TEXT + "說" * (4_600 - len(GOOD_TEXT))
    longest = ask("說" * 200, history=turns("說" * 200, text) * 3)
    size = len(json.dumps(longest, ensure_ascii=False).encode())
    assert 42 * 1024 < size < 48 * 1024
    answer(client.post(ANSWERS, json=longest))


def test_no_get_and_no_trailing_slash(client: TestClient) -> None:
    error(client.get(ANSWERS), 405, "API_METHOD_NOT_ALLOWED")
    error(client.post(ANSWERS + "/", json=ask()), 404, "API_NOT_FOUND")


def test_the_memory_store_reads_the_month(calendar_service: CalendarService) -> None:
    store = capped_store()
    assert isinstance(store, MemoryUsageStore)
    client = TestClient(explain_app(calendar_service, ScriptedProvider(), store=store))
    assert store.month_spent() == 0
    answer(client.post(ANSWERS, json=ask()))
    # 1,000 input tokens at US$4 and 500 output tokens at US$20 per million.
    # The review: 1,000 at US$0.10 and 100 at US$0.50.
    assert store.month_spent() == 4_000 + 10_000 + 100 + 50
