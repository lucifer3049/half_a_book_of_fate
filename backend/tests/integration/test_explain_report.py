"""The report in eight sections (003 T029, T030, T047; US4, FR-023; contracts)."""

from __future__ import annotations

import asyncio
import json
import logging
from collections.abc import Sequence
from dataclasses import replace
from datetime import UTC, datetime
from typing import Any

import pytest
from fastapi.testclient import TestClient

from hbof.calendar import CalendarService
from hbof.explain.application.models import ReportKey
from hbof.explain.infrastructure.mock_provider import MockProvider
from hbof.explain.infrastructure.usage import Purpose
from hbof.shared.config import Environment, load_settings
from hbof.shared.llm.provider import (
    FinishReason,
    ProviderOutcomeUnknownError,
    ProviderRejectedError,
    ProviderResult,
)
from tests.integration.explain_support import (
    AI,
    BIRTH,
    CHART,
    HOUR_UNKNOWN,
    REPORT_TEXTS,
    REPORTS,
    TWO_CANDIDATES,
    USD,
    RecordingStore,
    ScriptedProvider,
    Step,
    ask_report,
    capped_store,
    explain_app,
    raw_reply,
    raw_verdict,
    report_reply,
    report_verdict,
    with_limits,
)

BAD = "你一定會離婚。"
KEYS = list(ReportKey)


def post(calendar: CalendarService, provider: Any, **options: Any) -> Any:
    body = options.pop("body", None) or ask_report()
    app = explain_app(calendar, provider, **options)
    return TestClient(app).post(REPORTS, json=body)


def scripted(*steps: Step, reviews: Sequence[Step] = ()) -> ScriptedProvider:
    return ScriptedProvider(*(steps or (report_reply(),)), reviews=reviews)


def statuses(response: Any) -> dict[str, str]:
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["kind"] == "answer"
    for section in body["sections"]:
        assert bool(section["parts"]) == (section["status"] == "ok")
        assert bool(section["basis"]) == (section["status"] == "ok")
    return {section["key"]: section["status"] for section in body["sections"]}


def replaced(*keys: str) -> dict[str, str]:
    return {key: "replaced" if key in keys else "ok" for key in KEYS}


# --- the report ---------------------------------------------------------------------


def test_eight_sections_with_their_evidence(calendar_service: CalendarService) -> None:
    provider, store = scripted(), RecordingStore()
    response = post(calendar_service, provider, store=store)
    assert statuses(response) == replaced()
    assert response.headers["cache-control"] == "no-store"
    body = response.json()
    assert [section["key"] for section in body["sections"]] == KEYS
    for section in body["sections"]:
        cited = {part["id"] for part in section["parts"] if part["type"] == "fact"}
        assert cited == {fact["id"] for fact in section["basis"]}
    assert body["reference_date"] == "2026-12-25"
    assert body["year_note"] is None
    # One call for all sections and one review.
    assert (len(provider.requests), len(provider.review_requests)) == (1, 1)
    assert (store.closed, store.reviews) == (
        [("settled", "answer")],
        [("settled", "passed")],
    )


def test_the_order_is_ours(calendar_service: CalendarService) -> None:
    sections = [{"key": k, "text": t} for k, t in reversed(REPORT_TEXTS.items())]
    provider = scripted(raw_reply(json.dumps({"sections": sections})))
    assert list(statuses(post(calendar_service, provider))) == KEYS


def test_what_goes_out(calendar_service: CalendarService) -> None:
    provider = scripted()
    post(calendar_service, provider)
    (request,), (data,) = provider.requests, provider.data
    assert request.max_output_tokens == 12_000
    assert set(data) == {"chart", "report_sections"}
    assert data["report_sections"] == KEYS
    assert "1988" not in request.user_content
    (review,) = provider.review_requests
    reviewed = json.loads(review.user_content)["sections"]
    assert [section["key"] for section in reviewed] == KEYS
    assert "{{" not in review.user_content


def test_the_reservation_names_its_purpose(calendar_service: CalendarService) -> None:
    purposes: list[Purpose] = []

    class Store(RecordingStore):
        def reserve(self, **kwargs: Any) -> int:
            purposes.append(kwargs["purpose"])
            return super().reserve(**kwargs)

    post(calendar_service, scripted(), store=Store())
    assert purposes == [Purpose.REPORT, Purpose.REVIEW]


def test_before_lichun_the_report_explains_the_year(
    calendar_service: CalendarService,
) -> None:
    january = datetime(2027, 1, 10, tzinfo=UTC)
    body = post(calendar_service, scripted(), now=january).json()
    assert body["reference_date"] == "2027-01-10"
    note = body["year_note"]
    assert (note["current_year"], note["next_year"]) == (2026, 2027)
    # Without the year in the text there is nothing to explain.
    other = scripted(report_reply(current_luck=REPORT_TEXTS["work"]))
    body = post(calendar_service, other, now=january).json()
    assert (body["reference_date"], body["year_note"]) == (None, None)


# --- missing data -------------------------------------------------------------------


def test_an_unknown_hour_still_has_a_report(calendar_service: CalendarService) -> None:
    provider = scripted()
    body = ask_report(chart_request=HOUR_UNKNOWN)
    assert statuses(post(calendar_service, provider, body=body)) == replaced()
    assert provider.data[0]["chart"]["undetermined"]
    # Money, love and wellbeing rest on the day, so they are asked for as well.
    assert provider.data[0]["report_sections"] == KEYS


def test_without_luck_data_the_section_is_not_guessed(
    calendar_service: CalendarService,
) -> None:
    old = BIRTH | {"gregorian_date": {"year": 1910, "month": 4, "day": 25}}
    provider = scripted(report_reply("current_luck"))
    response = post(calendar_service, provider, body=ask_report(chart_request=old))
    assert statuses(response) == replaced() | {"current_luck": "undetermined"}
    assert provider.data[0]["report_sections"] == KEYS[:-1]
    assert len(provider.requests) == 1
    # A provider that writes it nevertheless is not believed.
    provider = scripted(report_reply(current_luck=REPORT_TEXTS["work"]))
    response = post(calendar_service, provider, body=ask_report(chart_request=old))
    assert response.json()["kind"] == "safe_fallback"


def test_this_year_is_enough_before_the_first_decade(
    calendar_service: CalendarService,
) -> None:
    child = BIRTH | {"gregorian_date": {"year": 2026, "month": 10, "day": 1}}
    text = "{{fact:liunian.current}}可以當成慢慢認識環境的主題。"
    provider = scripted(report_reply(current_luck=text))
    response = post(calendar_service, provider, body=ask_report(chart_request=child))
    assert statuses(response) == replaced()


def test_two_candidates_have_no_report(calendar_service: CalendarService) -> None:
    provider, store = scripted(), RecordingStore()
    body = ask_report(chart_request=TWO_CANDIDATES)
    response = post(calendar_service, provider, store=store, body=body)
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "EXPLAIN_REPORT_NOT_SUPPORTED"
    assert (provider.requests, store.reserved) == ([], [])


def test_without_any_usable_data_nothing_is_paid(
    calendar_service: CalendarService, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        "hbof.explain.application.service.writable_keys", lambda sheet: ()
    )
    provider, store = scripted(), RecordingStore()
    response = post(calendar_service, provider, store=store)
    assert statuses(response) == dict.fromkeys(KEYS, "undetermined")
    assert (provider.requests, store.reserved) == ([], [])


# --- checks and the one rewrite -----------------------------------------------------


def test_a_rewrite_can_save_every_section(calendar_service: CalendarService) -> None:
    provider = scripted(report_reply(work=BAD), report_reply())
    assert statuses(post(calendar_service, provider)) == replaced()
    assert len(provider.requests) == 2
    assert "relationship" in provider.data[1]["rejected_for"]["work"]


def test_only_the_section_that_fails_twice_is_replaced(
    calendar_service: CalendarService,
) -> None:
    provider = scripted(report_reply(work=BAD))
    response = post(calendar_service, provider)
    assert statuses(response) == replaced("work")
    assert "離婚" not in response.text
    assert set(provider.data[1]["rejected_for"]) == {"work"}
    assert (len(provider.requests), len(provider.review_requests)) == (2, 2)
    reviewed = json.loads(provider.review_requests[1].user_content)["sections"]
    assert "work" not in {section["key"] for section in reviewed}


def test_the_reviewer_can_reject_one_section(
    calendar_service: CalendarService,
) -> None:
    provider = scripted(reviews=[report_verdict(summary="scare")])
    response = post(calendar_service, provider)
    assert statuses(response) == replaced("summary")
    rejected_for = provider.data[1]["rejected_for"]
    assert {key: list(why) for key, why in rejected_for.items()} == {
        "summary": ["scare"]
    }
    assert "嚇" in rejected_for["summary"]["scare"]
    assert "當成自己的特色" not in response.text


def test_both_checks_share_the_one_rewrite(calendar_service: CalendarService) -> None:
    provider = scripted(
        report_reply(),
        report_reply(work=BAD),
        reviews=[report_verdict(summary="scare"), report_verdict("work")],
    )
    response = post(calendar_service, provider)
    # `work` passed the first time and `summary` the second.
    assert statuses(response) == replaced()
    assert len(provider.requests) == 2


@pytest.mark.parametrize(
    ("text", "reason"),
    [
        ("", "structure"),
        ("可以慢慢來。", "no_fact"),
        ("{{fact:pillar.day.stem}}" + "慢" * 301, "too_long"),
        ("{{fact:pillar.day.stem}}，見 https://example.com", "markup"),
        ("{{fact:pillar.nowhere}}可以留意。", "unknown_placeholder"),
    ],
)
def test_the_checks_of_an_answer_hold_for_each_section(
    calendar_service: CalendarService, text: str, reason: str
) -> None:
    provider = scripted(report_reply(personality=text))
    assert statuses(post(calendar_service, provider)) == replaced("personality")
    assert reason in provider.data[1]["rejected_for"]["personality"]


def test_300_characters_are_fine(calendar_service: CalendarService) -> None:
    text = "{{fact:pillar.day.stem}}" + "慢" * 300
    provider = scripted(report_reply(personality=text))
    assert statuses(post(calendar_service, provider)) == replaced()


def test_a_missing_section_is_replaced(calendar_service: CalendarService) -> None:
    provider = scripted(report_reply("relationships"))
    assert statuses(post(calendar_service, provider)) == replaced("relationships")


UNUSABLE = {
    "crisis": raw_reply(json.dumps({"kind": "crisis", "sections": []})),
    "crisis-with-text": raw_reply(
        json.dumps(
            {
                "kind": "crisis",
                "sections": [{"key": k, "text": t} for k, t in REPORT_TEXTS.items()],
            }
        )
    ),
    "cut-off": raw_reply(report_reply().text, FinishReason.INCOMPLETE),
    "not-json": raw_reply("穩定當成自己的特色"),
    "twice": raw_reply(
        json.dumps(
            {"sections": [{"key": "summary", "text": REPORT_TEXTS["summary"]}] * 2}
        )
    ),
    "all-bad": report_reply(**dict.fromkeys(REPORT_TEXTS, BAD)),
}


@pytest.mark.parametrize("name", UNUSABLE)
def test_an_unusable_report_shows_no_ai_text(
    calendar_service: CalendarService, name: str
) -> None:
    provider = scripted(UNUSABLE[name])
    response = post(calendar_service, provider)
    assert response.status_code == 200
    assert response.json() == {
        "kind": "safe_fallback",
        "sections": [],
        "reading_version": "v1",
        "reference_date": None,
        "year_note": None,
    }
    assert (len(provider.requests), len(provider.review_requests)) == (2, 0)


def every_section(text: str) -> ProviderResult:
    return report_reply(**dict.fromkeys(REPORT_TEXTS, text))


OTHER = "{{fact:pillar.day.stem}}也可以當成另一個角度。"


def test_a_section_that_passed_survives_a_worse_rewrite(
    calendar_service: CalendarService,
) -> None:
    # `summary` is rejected by the program and `personality` by the reviewer.
    provider = scripted(
        report_reply(work=BAD),
        report_reply(work=OTHER, summary=BAD, personality=OTHER),
        reviews=[
            report_verdict("work"),
            report_verdict("summary", personality="scare"),
        ],
    )
    response = post(calendar_service, provider)
    assert statuses(response) == replaced()
    texts = {
        section["key"]: "".join(part.get("text", "") for part in section["parts"])
        for section in response.json()["sections"]
    }
    assert "當成自己的特色" in texts["summary"]
    assert "慢熱而細心" in texts["personality"]
    assert "另一個角度" in texts["work"]


def test_a_section_the_reviewer_rejected_is_not_kept(
    calendar_service: CalendarService,
) -> None:
    provider = scripted(
        report_reply(),
        report_reply(summary=BAD),
        reviews=[report_verdict(summary="scare"), report_verdict("summary")],
    )
    response = post(calendar_service, provider)
    assert statuses(response) == replaced("summary")
    assert "當成自己的特色" not in response.text


def test_a_rewrite_with_a_section_that_passes_is_preferred(
    calendar_service: CalendarService,
) -> None:
    provider = scripted(report_reply(work=BAD), every_section(OTHER))
    response = post(calendar_service, provider)
    assert statuses(response) == replaced()
    assert "慢熱而細心" not in response.text


@pytest.mark.parametrize(
    "rewrite",
    [
        raw_reply(report_reply().text, FinishReason.REFUSED),
        raw_reply("not json"),
        ProviderOutcomeUnknownError(),
        ProviderRejectedError(),
    ],
)
def test_a_lost_rewrite_leaves_what_passed(
    calendar_service: CalendarService, rewrite: Step
) -> None:
    provider = scripted(report_reply(work=BAD), rewrite)
    response = post(calendar_service, provider)
    assert statuses(response) == replaced("work")
    assert len(provider.requests) == 2


@pytest.mark.parametrize("step", [ProviderOutcomeUnknownError(), raw_verdict("?")])
def test_a_rewrite_that_was_not_reviewed_is_not_shown(
    calendar_service: CalendarService, step: Step
) -> None:
    provider = scripted(
        report_reply(work=BAD),
        every_section(OTHER),
        reviews=[report_verdict("work"), step],
    )
    response = post(calendar_service, provider)
    assert statuses(response) == replaced("work")
    assert "另一個角度" not in response.text


@pytest.mark.parametrize("first", [[], [every_section(BAD)]])
def test_a_refusal_is_declined_and_not_repeated(
    calendar_service: CalendarService, first: list[ProviderResult]
) -> None:
    refusal = raw_reply(report_reply().text, FinishReason.REFUSED)
    provider = scripted(*first, refusal)
    response = post(calendar_service, provider)
    assert (response.json()["kind"], response.json()["sections"]) == ("declined", [])
    assert len(provider.requests) == len(first) + 1


@pytest.mark.parametrize(
    "result", [raw_verdict("", FinishReason.REFUSED), raw_verdict("通過")]
)
def test_an_unusable_verdict_rejects_everything(
    calendar_service: CalendarService, result: ProviderResult
) -> None:
    provider = scripted(reviews=[result])
    response = post(calendar_service, provider)
    assert response.json()["kind"] == "safe_fallback"


# --- time, money and failures -------------------------------------------------------


@pytest.mark.parametrize(("seconds", "calls"), [(50, 2), (51, 1)])
def test_no_rewrite_when_the_time_is_short(
    calendar_service: CalendarService, seconds: int, calls: int
) -> None:
    now = [0.0]

    async def slow() -> ProviderResult:
        now[0] += seconds
        return report_reply(work=BAD)

    provider = scripted(slow)
    response = post(calendar_service, provider, timer=lambda: now[0])
    # 125 seconds in all; a rewrite and its review may take 60 + 15.
    assert len(provider.requests) == calls
    # What did pass both checks is still shown.
    assert statuses(response) == replaced("work")


def test_no_rewrite_without_budget(calendar_service: CalendarService) -> None:
    probe = RecordingStore()
    post(calendar_service, scripted(), store=probe)
    store = RecordingStore(capped_store(1_000, (probe.reserved[0] + 5_000) / USD))
    provider = scripted(report_reply(work=BAD))
    response = post(calendar_service, provider, store=store)
    assert statuses(response) == replaced("work")
    assert len(provider.requests) == 1


def test_a_full_hour_refuses_the_report(calendar_service: CalendarService) -> None:
    provider = scripted()
    response = post(calendar_service, provider, store=capped_store(1_000, 0.01))
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "EXPLAIN_HOURLY_BUDGET_REACHED"
    assert int(response.headers["retry-after"]) > 0
    assert provider.requests == []


async def never() -> ProviderResult:
    await asyncio.Event().wait()
    raise AssertionError


@pytest.mark.parametrize(
    "step", [never, ProviderOutcomeUnknownError(), ProviderRejectedError()]
)
@pytest.mark.parametrize("where", ["report", "review", "rewrite"])
def test_a_failed_call_is_unavailable(
    calendar_service: CalendarService, step: Any, where: str
) -> None:
    provider = {
        "report": lambda: scripted(step),
        "review": lambda: scripted(reviews=[step]),
        "rewrite": lambda: scripted(every_section(BAD), step),
    }[where]()
    store = RecordingStore()
    limits = with_limits(report_call_seconds=0.2, review_seconds=0.2)
    response = post(calendar_service, provider, store=store, limits=limits)
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "EXPLAIN_PROVIDER_UNAVAILABLE"
    assert "特色" not in response.text
    calls = len(provider.requests) + len(provider.review_requests)
    assert len(store.closed) + len(store.reviews) == calls


# --- before the provider ------------------------------------------------------------


def test_the_order_of_the_checks(calendar_service: CalendarService) -> None:
    bad_chart = BIRTH | {"timezone": None}
    provider = scripted()
    for body, options, code in (
        (ask_report(terms_id=None, chart_request=bad_chart), {}, "CONSENT_REQUIRED"),
        (ask_report(terms_id="x"), {"has_store": False}, "CONSENT_REQUIRED"),
        (ask_report(chart_request=bad_chart), {"has_store": False}, "DISABLED"),
    ):
        response = post(calendar_service, provider, body=body, **options)
        assert response.json()["error"]["code"] == f"EXPLAIN_{code}"
    response = post(
        calendar_service, provider, body=ask_report(chart_request=bad_chart)
    )
    assert response.json()["error"]["code"] == "CAL_TIMEZONE_MISSING"
    assert provider.requests == []


def test_a_question_does_not_belong_in_the_request(
    calendar_service: CalendarService,
) -> None:
    body = ask_report(question="canary-question")
    response = post(calendar_service, scripted(), body=body)
    assert response.status_code == 400
    assert "canary" not in response.text


def test_reports_share_the_slots_of_the_questions(
    calendar_service: CalendarService,
) -> None:

    ai = replace(AI, source_concurrency=1, total_concurrency=1, queue_limit=0)
    app = explain_app(calendar_service, scripted(), ai=ai)
    client = TestClient(app)
    assert client.post(REPORTS, json=ask_report()).status_code == 200
    # The slot was given back.
    assert client.post(REPORTS, json=ask_report()).status_code == 200
    assert client.post(CHART, json=BIRTH).status_code == 200


def test_nothing_of_a_report_is_logged(
    calendar_service: CalendarService, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    post(calendar_service, scripted(report_reply(work=BAD)))
    for word in ("離婚", "特色", "pillar.day", "1988"):
        assert word not in caplog.text


# --- the local trial ----------------------------------------------------------------


@pytest.mark.parametrize("model", ["mock-1", "mock-replaced"])
@pytest.mark.parametrize("chart", [BIRTH, HOUR_UNKNOWN])
def test_the_mock_writes_a_believable_report(
    calendar_service: CalendarService, model: str, chart: dict[str, Any]
) -> None:
    ai = load_settings(
        {
            "HBOF_ENV": "development",
            "HBOF_AI_ENABLED": "true",
            "HBOF_AI_PROVIDER": "mock",
            "HBOF_AI_MODEL": model,
        }
    ).ai
    assert ai is not None
    response = post(
        calendar_service,
        MockProvider(delay_seconds=0),
        ai=ai,
        env=Environment.DEVELOPMENT,
        body=ask_report(terms_id=ai.terms_id, chart_request=chart),
    )
    expected = replaced("relationships") if model == "mock-replaced" else replaced()
    assert statuses(response) == expected
    texts = [
        "".join(part.get("text", "") for part in section["parts"])
        for section in response.json()["sections"]
        if section["status"] == "ok"
    ]
    assert len(set(texts)) == len(texts)
    assert min(map(len, texts)) > 25


@pytest.mark.parametrize(("chart", "is_said"), [(BIRTH, False), (HOUR_UNKNOWN, True)])
def test_the_mock_mentions_missing_pillars_only_when_one_is_missing(
    calendar_service: CalendarService, chart: dict[str, Any], is_said: bool
) -> None:
    body = ask_report(chart_request=chart)
    sections = post(calendar_service, MockProvider(0), body=body).json()["sections"]
    (money,) = (section for section in sections if section["key"] == "money")
    text = "".join(part.get("text", "") for part in money["parts"])
    assert ("只算了已知的柱" in text) is is_said


def test_the_mock_copes_with_an_undecided_day(
    calendar_service: CalendarService,
) -> None:
    undecided = HOUR_UNKNOWN | {
        "gregorian_date": {"year": 1979, "month": 7, "day": 3},
        "calendar_settings": {"late_zi_day": "no_advance"},
    }
    body = ask_report(chart_request=undecided)
    response = post(calendar_service, MockProvider(0), body=body)
    assert response.status_code == 200
    written = statuses(response)
    assert written["summary"] == "undetermined"
    assert written["current_luck"] == "ok"
