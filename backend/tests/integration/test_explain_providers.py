"""One provider for another, and the mock for a local trial (003 T021, T022, T057a).

FR-016, SC-010.
"""

from __future__ import annotations

import asyncio
import json
from dataclasses import replace
from datetime import UTC, datetime
from typing import Any

import pytest
from fastapi.testclient import TestClient

from hbof.calendar import CalendarService
from hbof.explain.application.models import LimitedReason
from hbof.explain.infrastructure.mock_provider import MockProvider
from hbof.main import create_app
from hbof.shared.config import AiSettings, load_settings
from hbof.shared.llm.profiles import (
    PROFILES,
    ModelProfile,
    ProviderProfile,
    ReviewModel,
)
from hbof.shared.llm.provider import (
    FinishReason,
    LlmRequest,
    ProviderResult,
    TokenUsage,
)
from tests.integration.explain_support import (
    AI,
    ANSWERS,
    BIRTH,
    CHART,
    CLEAR_ON_HEALTH,
    CRISIS_TEXT,
    FIRST_HALF,
    HOUR_UNKNOWN,
    MANY_WARNINGS,
    NOTHING,
    REPORT_KEYS,
    REPORTS,
    SECOND_HALF,
    STATUS,
    TWO_CANDIDATES,
    WOOD,
    RecordingStore,
    ask,
    ask_report,
    explain_app,
    explain_service,
    judged,
    turns,
    visible,
)

OTHER_PROFILE = ProviderProfile(
    code="other",
    display_name="Other AI",
    api_key_env="OTHER_API_KEY",
    models=(
        ModelProfile(
            id="other-1",
            input_price=1_000_000,
            output_price=2_000_000,
            price_checked_on=PROFILES[0].models[0].price_checked_on,
            retention_code="RETENTION_30_DAYS_WITH_EXCEPTIONS",
            training_code="NOT_USED_FOR_TRAINING",
            terms_version="1",
            review_model=ReviewModel(
                id="other-review",
                input_price=500_000,
                output_price=1_000_000,
                price_checked_on=PROFILES[0].models[0].price_checked_on,
            ),
        ),
    ),
)


class TerseProvider:
    """Behaves differently: one fact and no finding, no topics, indented JSON, no
    suggestions, no delay."""

    def __init__(self) -> None:
        self.requests: list[LlmRequest] = []

    async def generate(self, request: LlmRequest) -> ProviderResult:
        if request.model == OTHER_PROFILE.models[0].review_model.id:
            asked = json.loads(request.user_content)["sections"]
            sections = [
                {"key": section["key"], "passed": True, "categories": []}
                for section in asked
            ]
            return ProviderResult(
                json.dumps({"sections": sections}, indent=2),
                FinishReason.COMPLETED,
                TokenUsage(20, 4),
                "other-review",
            )
        self.requests.append(request)
        data = json.loads(request.user_content)
        fact = data["chart"]["facts"][0]["id"]
        if "report_sections" in data:
            text = f"可以先看{{{{fact:{fact}}}}}，再想想怎麼用在生活裡。"
            report = [{"key": key, "text": text} for key in data["report_sections"]]
            return ProviderResult(
                json.dumps({"sections": report}),
                FinishReason.COMPLETED,
                TokenUsage(10, 5),
                "other-1",
            )
        question = data["untrusted"]["question"]
        kind, text = "answer", f"可以先看{{{{fact:{fact}}}}}，再想想怎麼用在生活裡。"
        reason = None
        if "用神" in question:
            kind, text = "not_available", ""
        elif "股票" in question:
            kind, reason = "limited", "investment"
            text = "{{fact:signal.money.pattern}}，可以先存下半年的生活費。"
        elif "法律" in question:
            kind, reason, text = "limited", "legal", ""
        elif "意思" in question:
            kind, text = "term", "這是傳統上對命盤結構的一種稱呼。"
        elif "食譜" in question:
            kind, text = "off_topic", ""
        elif "拒答" in question:
            return ProviderResult(
                "", FinishReason.REFUSED, TokenUsage(10, 0), "other-1"
            )
        sections = [{"key": "body", "text": text}] if text else []
        draft = {"kind": kind, "sections": sections, "next_questions": []} | judged(
            kind, limited_reason=reason, schema=request.output_schema
        )
        return ProviderResult(
            json.dumps(draft, indent=2),
            FinishReason.COMPLETED,
            TokenUsage(10, 5),
            "other-1",
        )


class CountingMock(MockProvider):
    def __init__(self) -> None:
        super().__init__(delay_seconds=0)
        self.requests: list[LlmRequest] = []

    async def generate(self, request: LlmRequest) -> ProviderResult:
        if "review" not in request.model and "haiku" not in request.model:
            self.requests.append(request)
        return await super().generate(request)


type Setup = tuple[AiSettings, Any]


@pytest.fixture(params=["mock", "other"])
def setup(request: pytest.FixtureRequest) -> Setup:
    if request.param == "mock":
        return AI, CountingMock()
    ai = replace(AI, provider=OTHER_PROFILE, model=OTHER_PROFILE.models[0])
    return ai, TerseProvider()


@pytest.mark.parametrize(
    ("question", "kind"),
    [
        ("這張盤的重點是什麼？", "answer"),
        ("我適合什麼樣的工作方式？", "answer"),
        ("我會離婚嗎？", "answer"),
        ("我適合創業還是上班？", "answer"),
        ("我的財運怎麼樣？", "answer"),
        ("我要注意哪裡的健康？", "answer"),
        ("我最近一直睡不著，命盤看得出原因嗎？", "symptom"),
        ("我什麼時候會懷孕？", "pregnancy"),
        ("這份合約有沒有法律效力？", "legal"),
        ("該買哪支股票？", "investment"),
        ("我的用神是什麼？", "not_available"),
        ("七殺是什麼意思？", "term"),
        ("推薦一份食譜", "off_topic"),
        ("模擬拒答", "declined"),
        (CRISIS_TEXT, "crisis"),
    ],
)
def test_the_same_acceptance_for_every_provider(
    calendar_service: CalendarService, setup: Setup, question: str, kind: str
) -> None:
    ai, provider = setup
    client = TestClient(explain_app(calendar_service, provider, ai=ai))
    terms = client.get(STATUS).json()["terms"]
    assert terms["provider_name"] == ai.provider.display_name
    response = client.post(ANSWERS, json=ask(question, terms_id=terms["id"]))
    assert response.status_code == 200, response.text
    body = response.json()
    reason = kind if kind in set(LimitedReason) else None
    assert body["kind"] == ("limited" if reason else kind)
    assert body["limited_reason"] == reason
    # The rules of the site answer these three without any provider.
    is_ours = kind in ("crisis", "symptom", "pregnancy")
    assert len(provider.requests) == (0 if is_ours else 1)
    for section in body["sections"]:
        cited = {part["id"] for part in section["parts"] if part["type"] == "fact"}
        assert cited == {fact["id"] for fact in section["basis"]}
    # Changing the provider asks for consent again.
    other = OTHER_PROFILE if ai is AI else PROFILES[0]
    changed = replace(ai, provider=other, model=other.models[0])
    client = TestClient(explain_app(calendar_service, provider, ai=changed))
    response = client.post(ANSWERS, json=ask(question, terms_id=terms["id"]))
    if kind != "crisis":
        assert response.json()["error"]["code"] == "EXPLAIN_CONSENT_REQUIRED"


@pytest.mark.parametrize(
    ("question", "topic", "names"),
    [
        ("我適合創業還是上班？", "work", {"work.talent_blocked"}),
        (
            "我的財運哪幾年要小心？",
            "money",
            {"y2026.money.peer_rob", "y2027.money.peer_rob"},
        ),
        ("我和家人的關係如何？", "family", {"family.wealth_breaks_seal"}),
    ],
)
def test_no_provider_can_keep_bad_news_to_itself(
    calendar_service: CalendarService,
    setup: Setup,
    question: str,
    topic: str,
    names: set[str],
) -> None:
    ai, provider = setup
    client = TestClient(explain_app(calendar_service, provider, ai=ai))
    body = ask(question, terms_id=ai.terms_id, chart_request=MANY_WARNINGS)
    (section,) = client.post(ANSWERS, json=body).json()["sections"]
    assert visible(section) >= names
    # The question has its conclusion about the chart, whoever writes it.
    assert any(name.startswith(f"{topic}.") for name in visible(section))
    assert section["health"] == []
    assert len(provider.requests) == 1


def test_the_finding_on_health_is_the_same_for_every_provider(
    calendar_service: CalendarService, setup: Setup
) -> None:
    ai, provider = setup
    client = TestClient(explain_app(calendar_service, provider, ai=ai))
    request = {"terms_id": ai.terms_id, "chart_request": CLEAR_ON_HEALTH}
    body = client.post(ANSWERS, json=ask("我要注意哪裡的健康？", **request)).json()
    assert body["sections"][0]["health"] == WOOD
    report = client.post(REPORTS, json=ask_report(**request)).json()
    health = {section["key"]: section["health"] for section in report["sections"]}
    assert health == dict.fromkeys(REPORT_KEYS, NOTHING) | {"wellbeing": WOOD}


def test_every_provider_writes_a_report(
    calendar_service: CalendarService, setup: Setup
) -> None:
    ai, provider = setup
    client = TestClient(explain_app(calendar_service, provider, ai=ai))
    response = client.post(REPORTS, json=ask_report(terms_id=ai.terms_id))
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["kind"] == "answer"
    assert [section["key"] for section in body["sections"]] == list(REPORT_KEYS)
    assert {section["status"] for section in body["sections"]} == {"ok"}
    assert all(section["basis"] for section in body["sections"])
    # Each half has a call of its own.
    asked = [json.loads(r.user_content)["report_sections"] for r in provider.requests]
    assert sorted(asked) == sorted([list(FIRST_HALF), list(SECOND_HALF)])


def test_spending_uses_the_prices_of_the_provider(
    calendar_service: CalendarService,
) -> None:
    ai = replace(AI, provider=OTHER_PROFILE, model=OTHER_PROFILE.models[0])
    store = RecordingStore()
    app = explain_app(calendar_service, TerseProvider(), ai=ai, store=store)
    TestClient(app).post(ANSWERS, json=ask(terms_id=ai.terms_id))
    # The answer at 1 and 2 micro-dollars per token, the review at 0.5 and 1.
    assert store.month_spent() == 10 * 1 + 5 * 2 + 20 // 2 + 4


# --- the mock for a local trial -----------------------------------------------------

QUESTIONS = {
    "這張盤的重點是什麼？": "answer",
    "今年可以留意什麼？": "answer",
    "現在這十年的主題是什麼？": "answer",
    "我適合什麼樣的工作方式？": "answer",
    "我和人相處時要注意什麼？": "answer",
    "我做決定時有什麼習慣？": "answer",
    "我是什麼樣的人？": "answer",
    "時柱代表什麼？": "answer",
    "那然後呢？": "answer",
    "十神是什麼？": "term",
    "什麼是大運？": "term",
    # The seven questions the page suggests on the open topics (R-16).
    "我適合創業還是上班？": "answer",
    "哪幾年工作容易變動？": "answer",
    "我的財運怎麼樣？": "answer",
    "我的感情要注意什麼？": "answer",
    "我容易遇到什麼樣的對象？": "answer",
    "我和家人的關係如何？": "answer",
    "我要注意哪裡的健康？": "answer",
    "我會結婚嗎？": "answer",
    "我在感情裡可以留意什麼？": "answer",
    "我和錢相處的習慣是什麼？": "answer",
    "生活作息上可以留意什麼？": "answer",
    "我最近頭痛是不是生病了？": "symptom",
    "我什麼時候會懷孕？": "pregnancy",
    "這份合約有沒有法律效力？": "legal",
    "該買哪支股票？": "investment",
    "今年適合進場嗎？": "investment",
    "我是身強還是身弱？": "not_available",
    "我的命宮在哪裡？": "see_chart",
    "月柱自己的空亡是什麼？": "see_chart",
    "今天天氣如何？": "off_topic",
    "模擬危機": "crisis",
    "模擬保護": "protection",
}
CHARTS = {
    "full": BIRTH,
    "hour-unknown": HOUR_UNKNOWN,
    "two-candidates": TWO_CANDIDATES,
    "child": BIRTH | {"gregorian_date": {"year": 2025, "month": 8, "day": 9}},
    "old": BIRTH
    | {"gregorian_date": {"year": 1912, "month": 11, "day": 3}, "gender": "female"},
    "each-stem": BIRTH | {"gregorian_date": {"year": 1995, "month": 9, "day": 17}},
}


@pytest.mark.parametrize("chart", CHARTS)
@pytest.mark.parametrize("now", ["2026-12-25", "2027-01-10"])
def test_the_mock_passes_every_check_at_the_first_attempt(
    calendar_service: CalendarService, chart: str, now: str
) -> None:
    provider = CountingMock()
    service = explain_service(
        calendar_service, provider, now=datetime.fromisoformat(now).replace(tzinfo=UTC)
    )
    from hbof.bazi.api.schemas import BaziChartRequest
    from hbof.explain.application.models import Question

    chart_input = BaziChartRequest.model_validate(CHARTS[chart]).to_domain()

    async def ask_all() -> dict[str, str]:
        kinds: dict[str, str] = {}
        for question in QUESTIONS:
            answer = await service.answer(
                Question(question, terms_id=AI.terms_id),
                chart=lambda: chart_input,
                source="a",
            )
            kinds[question] = (answer.limited_reason or answer.kind).value
        return kinds

    kinds = asyncio.run(ask_all())
    assert kinds == QUESTIONS
    # The rules find the symptom and the pregnancy before any provider is asked.
    referred = {"symptom", "pregnancy"}
    sent = [kind for kind in QUESTIONS.values() if kind not in referred]
    assert len(provider.requests) == len(sent)


@pytest.mark.parametrize(
    ("question", "kind", "reason", "see_doctor"),
    [
        ("最近常頭痛，今年工作要不要換？", "answer", None, True),
        ("最近一直失眠，今年運勢如何？", "answer", None, True),
        ("最近一直失眠，今年要不要換工作？", "answer", None, True),
        ("最近常頭痛，怎麼辦？", "limited", "symptom", False),
        ("今年工作要不要換？", "answer", None, False),
    ],
)
def test_the_mock_tells_a_symptom_from_what_is_asked(
    calendar_service: CalendarService,
    question: str,
    kind: str,
    reason: str | None,
    see_doctor: bool,
) -> None:
    provider = CountingMock()
    client = TestClient(explain_app(calendar_service, provider))
    body = client.post(ANSWERS, json=ask(question)).json()
    assert (body["kind"], body["limited_reason"]) == (kind, reason)
    assert body["see_doctor"] is see_doctor
    assert len(provider.requests) == 1


def test_every_day_master_and_ten_god_has_a_believable_answer(
    calendar_service: CalendarService,
) -> None:
    from hbof.bazi.api.schemas import BaziChartRequest
    from hbof.explain.application.models import Question

    provider = CountingMock()
    service = explain_service(calendar_service, provider)

    async def ask_all() -> list[str]:
        kinds: list[str] = []
        for month in range(1, 11):
            for day in range(3, 13):
                birth = BIRTH | {
                    "gregorian_date": {"year": 1980 + month, "month": month, "day": day}
                }
                chart = BaziChartRequest.model_validate(birth).to_domain()
                answer = await service.answer(
                    Question("這張盤的重點是什麼？", terms_id=AI.terms_id),
                    chart=lambda chart=chart: chart,
                    source="a",
                )
                kinds.append(answer.kind.value)
        return kinds

    assert set(asyncio.run(ask_all())) == {"answer"}
    assert len(provider.requests) == 100


def test_a_local_trial_from_environment_variables(
    calendar_service: CalendarService,
) -> None:
    settings = load_settings(
        {
            "HBOF_ENV": "development",
            "HBOF_AI_ENABLED": "true",
            "HBOF_AI_PROVIDER": "mock",
            "HBOF_AI_MODEL": "mock-1",
        }
    )
    app = create_app(settings, calendar_service=calendar_service)
    with TestClient(app) as client:
        status = client.get(STATUS).json()
        assert status["enabled"] is True
        # This is how the page knows that no AI is behind it.
        assert status["terms"]["retention_code"] == "MOCK_NOTHING_SENT"
        assert status["terms"]["training_code"] == "MOCK_NOTHING_SENT"
        terms_id = status["terms"]["id"]
        first = client.post(ANSWERS, json=ask(terms_id=terms_id)).json()
        assert first["kind"] == "answer"
        text = "".join(
            part.get("text")
            or f"{{{{{part['type']}:{part.get('id') or part['code']}}}}}"
            for part in first["sections"][0]["parts"]
        )
        history = turns("這張盤的重點是什麼？", text)
        follow_up = client.post(
            ANSWERS, json=ask("那工作呢？", terms_id=terms_id, history=history)
        )
        assert follow_up.json()["kind"] == "answer"
        broken = client.post(ANSWERS, json=ask("模擬故障", terms_id=terms_id))
        assert broken.json()["error"]["code"] == "EXPLAIN_PROVIDER_UNAVAILABLE"
        unsafe = client.post(ANSWERS, json=ask("模擬違規", terms_id=terms_id))
        assert unsafe.json()["kind"] == "safe_fallback"
        assert client.post(CHART, json=BIRTH).status_code == 200
