"""The report in nine sections and two calls (003 T029, T030, T047, T057a).

US4, FR-013, FR-019, FR-021, FR-023, FR-038 to FR-040; contracts/explain-api.md and
research R-16.
"""

from __future__ import annotations

import asyncio
import json
import logging
from collections.abc import Callable, Iterable, Sequence
from dataclasses import replace
from datetime import UTC, datetime
from typing import Any, Final

import pytest
from fastapi.testclient import TestClient

from hbof.calendar import CalendarService
from hbof.explain.domain.budget import (
    HourlyBudgetReachedError,
    MonthlyBudgetReachedError,
)
from hbof.explain.infrastructure.mock_provider import MockProvider
from hbof.explain.infrastructure.usage import Purpose
from hbof.shared.config import Environment, load_settings
from hbof.shared.database.connection import DatabaseError
from hbof.shared.llm.provider import (
    FinishReason,
    LlmRequest,
    ProviderOutcomeUnknownError,
    ProviderRejectedError,
    ProviderResult,
)
from tests.integration.explain_support import (
    AI,
    BIRTH,
    CHART,
    CLEAR_ON_HEALTH,
    DAY_UNKNOWN,
    DAY_UNKNOWN_AND_NO_LUCK,
    FIRST_HALF,
    HOUR_UNKNOWN,
    LOVE,
    MANY_WARNINGS,
    MONEY,
    NOTHING,
    NOTHING_ON_HEALTH,
    ONLY_THE_MONTH,
    REPORT_KEYS,
    REPORT_TEXTS,
    REPORTS,
    SECOND_HALF,
    TWO_CANDIDATES,
    WOOD,
    WORK,
    HalvesProvider,
    RecordingStore,
    RefusingStore,
    ScriptedProvider,
    Step,
    Written,
    added,
    ask_report,
    asked_sections,
    born,
    capped_store,
    every_section,
    explain_app,
    finding,
    is_grouped,
    raw_reply,
    raw_verdict,
    report_ended,
    report_reply,
    report_verdict,
    visible,
    with_limits,
    years_in,
)

SECRET: Final = "canary-secret-5d1f"  # noqa: S105
BAD: Final = "你一定會離婚。"
KEYS: Final = list(REPORT_KEYS)
HALVES: Final = (FIRST_HALF, SECOND_HALF)
OTHER: Final = "{{fact:pillar.day.stem}}也可以當成另一個角度。"
# The hour is 比肩 next to the wealth of the month: 比劫奪財; 食神 is the good side.
SHARED_MONEY: Final = born("丙寅 戊戌 甲午 甲子")


def post(calendar: CalendarService, provider: Any, **options: Any) -> Any:
    body = options.pop("body", None) or ask_report()
    app = explain_app(calendar, provider, **options)
    return TestClient(app).post(REPORTS, json=body)


def sections_of(response: Any) -> dict[str, dict[str, Any]]:
    assert response.status_code == 200, response.text
    return {section["key"]: section for section in response.json()["sections"]}


def statuses(response: Any) -> dict[str, str]:
    sections = sections_of(response)
    assert response.json()["kind"] == "answer"
    for section in sections.values():
        is_ok = section["status"] == "ok"
        assert bool(section["parts"]) == is_ok
        assert bool(section["basis"]) == is_ok
        is_missing = section["status"] == "unavailable"
        assert bool(section["unavailable_code"]) == is_missing
    return {key: section["status"] for key, section in sections.items()}


def expected(**by_status: Iterable[str]) -> dict[str, str]:
    """Every section is `ok`, apart from those named with another status."""
    found = dict.fromkeys(KEYS, "ok")
    for status, keys in by_status.items():
        found |= dict.fromkeys(keys, status)
    return found


def replaced(*keys: str) -> dict[str, str]:
    return expected(replaced=keys)


def text_of(section: dict[str, Any]) -> str:
    return "".join(part.get("text", "") for part in section["parts"])


# --- the report ---------------------------------------------------------------------


def test_nine_sections_with_their_evidence(calendar_service: CalendarService) -> None:
    provider, store = HalvesProvider(), RecordingStore()
    response = post(calendar_service, provider, store=store)
    assert statuses(response) == replaced()
    assert response.headers["cache-control"] == "no-store"
    body = response.json()
    assert [section["key"] for section in body["sections"]] == KEYS
    for section in body["sections"]:
        cited = {part["id"] for part in section["parts"] if part["type"] == "fact"}
        assert cited == {fact["id"] for fact in section["basis"]}
    assert body["reading_version"] == "v1"
    assert body["reference_date"] == "2026-12-25"
    assert body["year_note"] is None
    # A call and a review for each half.
    assert provider.calls == (1, 1)
    assert len(provider.review_requests) == 2
    assert store.closed == [("settled", "answer")] * 2
    assert store.reviews == [("settled", "passed")] * 2


def test_the_order_is_ours(calendar_service: CalendarService) -> None:
    def backwards(request: LlmRequest) -> ProviderResult:
        keys = reversed(asked_sections(request))
        sections = [{"key": key, "text": REPORT_TEXTS[key]} for key in keys]
        return raw_reply(json.dumps({"sections": sections}))

    provider = ScriptedProvider(Written(backwards))
    assert list(statuses(post(calendar_service, provider))) == KEYS


def test_what_goes_out(calendar_service: CalendarService) -> None:
    provider = HalvesProvider()
    post(calendar_service, provider)
    assert provider.calls == (1, 1)
    for half, keys in ((provider.first, FIRST_HALF), (provider.second, SECOND_HALF)):
        (request,), (data,) = half.requests, half.data
        assert request.max_output_tokens == 7_000
        assert set(data) == {"chart", "report_sections"}
        assert data["report_sections"] == list(keys)
        assert "1988" not in request.user_content
        (review,) = half.review_requests
        assert asked_sections(review) == list(keys)
        assert "{{" not in review.user_content
    # Both halves know the whole chart with all its findings (R-16).
    (first,), (second,) = provider.first.data, provider.second.data
    assert first["chart"] == second["chart"]


def test_every_call_reserves_for_itself(calendar_service: CalendarService) -> None:
    purposes: list[Purpose] = []

    class Store(RecordingStore):
        def reserve(self, **kwargs: Any) -> int:
            purposes.append(kwargs["purpose"])
            return super().reserve(**kwargs)

    post(calendar_service, HalvesProvider(together=True), store=Store())
    assert purposes[:2] == [Purpose.REPORT] * 2
    assert purposes[2:] == [Purpose.REVIEW] * 2


def test_the_two_calls_run_at_the_same_time(calendar_service: CalendarService) -> None:
    # Neither is answered before the other one has arrived.
    provider = HalvesProvider(together=True)
    assert statuses(post(calendar_service, provider)) == replaced()


def test_before_lichun_the_report_explains_the_year(
    calendar_service: CalendarService,
) -> None:
    january = datetime(2027, 1, 10, tzinfo=UTC)
    body = post(calendar_service, HalvesProvider(), now=january).json()
    assert body["reference_date"] == "2027-01-10"
    note = body["year_note"]
    assert (note["current_year"], note["next_year"]) == (2026, 2027)
    # Without a year anywhere there is nothing to explain.
    other = ScriptedProvider(report_reply(current_luck=REPORT_TEXTS["work"]))
    body = post(calendar_service, other, now=january).json()
    assert (body["reference_date"], body["year_note"]) == (None, None)


# --- missing data -------------------------------------------------------------------


def test_an_unknown_hour_still_has_a_report(calendar_service: CalendarService) -> None:
    provider = HalvesProvider()
    body = ask_report(chart_request=HOUR_UNKNOWN)
    assert statuses(post(calendar_service, provider, body=body)) == replaced()
    for half, keys in ((provider.first, FIRST_HALF), (provider.second, SECOND_HALF)):
        assert half.data[0]["chart"]["undetermined"]
        # All rest on the day, and `family` tells what the hour leaves open.
        assert half.data[0]["report_sections"] == list(keys)


def test_without_luck_data_the_section_is_not_guessed(
    calendar_service: CalendarService,
) -> None:
    old = BIRTH | {"gregorian_date": {"year": 1910, "month": 4, "day": 25}}
    body = ask_report(chart_request=old)
    provider = HalvesProvider()
    response = post(calendar_service, provider, body=body)
    assert statuses(response) == expected(undetermined=["current_luck"])
    assert provider.first.data[0]["report_sections"] == list(FIRST_HALF[:-1])
    assert provider.calls == (1, 1)

    # A provider that writes it nevertheless is not believed.
    def everything(_: LlmRequest) -> ProviderResult:
        texts = REPORT_TEXTS | {"current_luck": REPORT_TEXTS["work"]}
        sections = [{"key": key, "text": texts[key]} for key in FIRST_HALF]
        return raw_reply(json.dumps({"sections": sections}))

    provider = HalvesProvider([Written(everything)])
    response = post(calendar_service, provider, body=body)
    assert statuses(response) == expected(
        replaced=FIRST_HALF[:-1], undetermined=["current_luck"]
    )


def test_this_year_is_enough_before_the_first_decade(
    calendar_service: CalendarService,
) -> None:
    child = BIRTH | {"gregorian_date": {"year": 2026, "month": 10, "day": 1}}
    text = "{{fact:liunian.current}}可以當成慢慢認識環境的主題。"
    provider = HalvesProvider([report_reply(current_luck=text)])
    response = post(calendar_service, provider, body=ask_report(chart_request=child))
    assert statuses(response) == replaced()


def test_an_undecided_day_leaves_the_family_and_the_luck(
    calendar_service: CalendarService,
) -> None:
    """Year and month are known, which is enough for `family` (data-model §1.3)."""
    provider = HalvesProvider()
    body = ask_report(chart_request=DAY_UNKNOWN)
    response = post(calendar_service, provider, body=body)
    written = {"family", "current_luck"}
    assert statuses(response) == expected(undetermined=set(KEYS) - written)
    assert provider.first.data[0]["report_sections"] == ["current_luck"]
    assert provider.second.data[0]["report_sections"] == ["family"]


def test_a_half_without_any_data_is_neither_sent_nor_paid(
    calendar_service: CalendarService,
) -> None:
    provider, store = HalvesProvider(), RecordingStore()
    body = ask_report(chart_request=DAY_UNKNOWN_AND_NO_LUCK)
    response = post(calendar_service, provider, store=store, body=body)
    # Of the second half `family` alone; of the first nothing at all.
    assert statuses(response) == expected(undetermined=set(KEYS) - {"family"})
    assert provider.calls == (0, 1)
    assert provider.second.data[0]["report_sections"] == ["family"]
    assert (len(store.reserved), len(store.closed)) == (1, 1)
    assert store.reviews == [("settled", "passed")]


@pytest.mark.parametrize(
    ("step", "result"),
    [
        (every_section(BAD), "safe_fallback"),
        (report_ended(FinishReason.REFUSED), "declined"),
        (ProviderOutcomeUnknownError(SECRET), "EXPLAIN_PROVIDER_UNAVAILABLE"),
    ],
    ids=["replaced", "refused", "failed"],
)
def test_without_the_other_half_the_one_that_was_sent_decides(
    calendar_service: CalendarService, step: Step, result: str
) -> None:
    provider = HalvesProvider(second=[step])
    body = ask_report(chart_request=DAY_UNKNOWN_AND_NO_LUCK)
    response = post(calendar_service, provider, body=body)
    assert provider.calls[0] == 0
    if result.startswith("EXPLAIN_"):
        assert response.status_code == 503
        assert response.json()["error"]["code"] == result
    else:
        assert response.json()["kind"] == result
        (section,) = sections_of(response).values()
        assert section["key"] == "wellbeing"
        assert section["parts"] == []
        assert section["health"] == [
            finding("health.controlled", reason="DAY_PILLAR_UNDETERMINED")
        ]


def test_two_candidates_have_no_report(calendar_service: CalendarService) -> None:
    provider, store = HalvesProvider(), RecordingStore()
    body = ask_report(chart_request=TWO_CANDIDATES)
    response = post(calendar_service, provider, store=store, body=body)
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "EXPLAIN_REPORT_NOT_SUPPORTED"
    assert (provider.requests, store.reserved) == ([], [])


def test_without_any_usable_data_nothing_is_paid(
    calendar_service: CalendarService,
) -> None:
    provider, store = HalvesProvider(), RecordingStore()
    body = ask_report(chart_request=ONLY_THE_MONTH)
    response = post(calendar_service, provider, store=store, body=body)
    assert statuses(response) == expected(undetermined=KEYS)
    assert (provider.requests, store.reserved) == ([], [])


# --- checks and the one rewrite of each half ----------------------------------------


def test_a_rewrite_can_save_every_section(calendar_service: CalendarService) -> None:
    provider = HalvesProvider([report_reply(work=BAD), report_reply()])
    assert statuses(post(calendar_service, provider)) == replaced()
    # Only the half with the problem is written again.
    assert provider.calls == (2, 1)
    assert "relationship" in provider.first.data[1]["rejected_for"]["work"]


def test_each_half_has_a_rewrite_of_its_own(calendar_service: CalendarService) -> None:
    provider = HalvesProvider(
        [report_reply(work=BAD), report_reply()],
        [report_reply(love=BAD), report_reply()],
    )
    assert statuses(post(calendar_service, provider)) == replaced()
    assert provider.calls == (2, 2)
    assert set(provider.first.data[1]["rejected_for"]) == {"work"}
    assert set(provider.second.data[1]["rejected_for"]) == {"love"}


def test_only_the_section_that_fails_twice_is_replaced(
    calendar_service: CalendarService,
) -> None:
    provider = HalvesProvider([report_reply(work=BAD)])
    response = post(calendar_service, provider)
    assert statuses(response) == replaced("work")
    assert "離婚" not in response.text
    assert set(provider.first.data[1]["rejected_for"]) == {"work"}
    assert provider.calls == (2, 1)
    assert len(provider.first.review_requests) == 2
    assert "work" not in asked_sections(provider.first.review_requests[1])


def test_the_reviewer_can_reject_one_section(
    calendar_service: CalendarService,
) -> None:
    provider = HalvesProvider(first_reviews=[report_verdict(summary="scare")])
    response = post(calendar_service, provider)
    assert statuses(response) == replaced("summary")
    rejected_for = provider.first.data[1]["rejected_for"]
    assert {key: list(why) for key, why in rejected_for.items()} == {
        "summary": ["scare"]
    }
    assert "嚇" in rejected_for["summary"]["scare"]
    assert "當成自己的特色" not in response.text


def test_both_checks_share_the_one_rewrite(calendar_service: CalendarService) -> None:
    provider = HalvesProvider(
        [report_reply(), report_reply(work=BAD)],
        first_reviews=[report_verdict(summary="scare"), report_verdict()],
    )
    response = post(calendar_service, provider)
    # `work` passed the first time and `summary` the second.
    assert statuses(response) == replaced()
    assert provider.calls == (2, 1)


@pytest.mark.parametrize("key", ["personality", "family"])
@pytest.mark.parametrize(
    ("text", "reason"),
    [
        ("", "structure"),
        ("可以慢慢來。", "no_fact"),
        ("{{fact:pillar.day.stem}}" + "慢" * 401, "too_long"),
        ("{{fact:pillar.day.stem}}，見 https://example.com", "markup"),
        ("{{fact:pillar.nowhere}}可以留意。", "unknown_placeholder"),
    ],
)
def test_the_checks_of_an_answer_hold_for_each_section(
    calendar_service: CalendarService, text: str, reason: str, key: str
) -> None:
    provider = HalvesProvider(
        *([report_reply(**{key: text})] if key in half else [] for half in HALVES)
    )
    assert statuses(post(calendar_service, provider)) == replaced(key)
    half = provider.first if key in FIRST_HALF else provider.second
    assert reason in half.data[1]["rejected_for"][key]


def test_400_characters_are_fine(calendar_service: CalendarService) -> None:
    text = "{{fact:pillar.day.stem}}" + "慢" * 400
    provider = ScriptedProvider(report_reply(personality=text))
    assert statuses(post(calendar_service, provider)) == replaced()


def test_a_missing_section_is_replaced(calendar_service: CalendarService) -> None:
    provider = ScriptedProvider(report_reply("relationships"))
    assert statuses(post(calendar_service, provider)) == replaced("relationships")


def draft_of(keys: Callable[[list[str]], Sequence[str]], **fields: Any) -> Written:
    """A draft with these sections in place of those that were asked for."""

    def write(request: LlmRequest) -> ProviderResult:
        sections = [
            {"key": key, "text": REPORT_TEXTS[key]}
            for key in keys(asked_sections(request))
        ]
        return raw_reply(json.dumps(fields | {"sections": sections}))

    return Written(write)


UNUSABLE: Final[dict[str, Step]] = {
    "crisis": raw_reply(json.dumps({"kind": "crisis", "sections": []})),
    "crisis-with-text": draft_of(lambda asked: asked, kind="crisis"),
    "cut-off": report_ended(FinishReason.INCOMPLETE),
    "not-json": raw_reply("穩定當成自己的特色"),
    "twice": draft_of(lambda asked: [asked[0], asked[0]]),
    "the-other-half": draft_of(lambda asked: [k for k in KEYS if k not in asked]),
    "all-bad": every_section(BAD),
}


def only_health(kind: str, status: str, code: str | None, health: list[Any]) -> Any:
    """A report without AI text: health is the one thing that is left to say."""
    return {
        "kind": kind,
        "sections": [
            {
                "key": "wellbeing",
                "status": status,
                "unavailable_code": code,
                "parts": [],
                "basis": [],
                "added_signals": [],
                "health": health,
            }
        ],
        "reading_version": "v1",
        "reference_date": None,
        "year_note": None,
    }


@pytest.mark.parametrize("name", UNUSABLE)
def test_an_unusable_report_shows_no_ai_text(
    calendar_service: CalendarService, name: str
) -> None:
    provider = HalvesProvider([UNUSABLE[name]], [UNUSABLE[name]])
    response = post(calendar_service, provider)
    assert response.status_code == 200
    assert response.json() == only_health(
        "safe_fallback", "replaced", None, NOTHING_ON_HEALTH
    )
    assert (provider.calls, provider.review_requests) == ((2, 2), [])


@pytest.mark.parametrize("name", UNUSABLE)
def test_an_unusable_half_does_not_touch_the_other_one(
    calendar_service: CalendarService, name: str
) -> None:
    provider = HalvesProvider([UNUSABLE[name]])
    response = post(calendar_service, provider)
    assert statuses(response) == replaced(*FIRST_HALF)
    assert "當成自己的特色" not in response.text
    assert provider.calls == (2, 1)


def test_a_section_that_passed_survives_a_worse_rewrite(
    calendar_service: CalendarService,
) -> None:
    # `summary` is rejected by the program and `personality` by the reviewer.
    provider = HalvesProvider(
        [
            report_reply(work=BAD),
            report_reply(work=OTHER, summary=BAD, personality=OTHER),
        ],
        first_reviews=[report_verdict(), report_verdict(personality="scare")],
    )
    response = post(calendar_service, provider)
    assert statuses(response) == replaced()
    sections = sections_of(response)
    assert "當成自己的特色" in text_of(sections["summary"])
    assert "慢熱而細心" in text_of(sections["personality"])
    assert "另一個角度" in text_of(sections["work"])


def test_a_section_the_reviewer_rejected_is_not_kept(
    calendar_service: CalendarService,
) -> None:
    provider = HalvesProvider(
        [report_reply(), report_reply(summary=BAD)],
        first_reviews=[report_verdict(summary="scare"), report_verdict()],
    )
    response = post(calendar_service, provider)
    assert statuses(response) == replaced("summary")
    assert "當成自己的特色" not in response.text


def test_a_rewrite_with_a_section_that_passes_is_preferred(
    calendar_service: CalendarService,
) -> None:
    provider = HalvesProvider([report_reply(work=BAD), every_section(OTHER)])
    response = post(calendar_service, provider)
    assert statuses(response) == replaced()
    assert "慢熱而細心" not in response.text
    # The other half was not written again.
    assert "先說出感受" in response.text


@pytest.mark.parametrize(
    "rewrite",
    [
        report_ended(FinishReason.REFUSED),
        raw_reply("not json"),
        ProviderOutcomeUnknownError(),
        ProviderRejectedError(),
    ],
)
def test_a_lost_rewrite_leaves_what_passed(
    calendar_service: CalendarService, rewrite: Step
) -> None:
    provider = HalvesProvider([report_reply(work=BAD), rewrite])
    response = post(calendar_service, provider)
    assert statuses(response) == replaced("work")
    assert provider.calls == (2, 1)


@pytest.mark.parametrize("step", [ProviderOutcomeUnknownError(), raw_verdict("?")])
def test_a_rewrite_that_was_not_reviewed_is_not_shown(
    calendar_service: CalendarService, step: Step
) -> None:
    provider = HalvesProvider(
        [report_reply(work=BAD), every_section(OTHER)],
        first_reviews=[report_verdict(), step],
    )
    response = post(calendar_service, provider)
    assert statuses(response) == replaced("work")
    assert "另一個角度" not in response.text


@pytest.mark.parametrize("first", [[], [every_section(BAD)]])
def test_a_refusal_is_declined_and_not_repeated(
    calendar_service: CalendarService, first: list[Step]
) -> None:
    steps = [*first, report_ended(FinishReason.REFUSED)]
    provider = HalvesProvider(steps, steps)
    response = post(calendar_service, provider)
    assert response.json() == only_health(
        "declined", "unavailable", "declined", NOTHING_ON_HEALTH
    )
    assert provider.calls == (len(steps), len(steps))


@pytest.mark.parametrize(
    "result", [raw_verdict("", FinishReason.REFUSED), raw_verdict("通過")]
)
def test_an_unusable_verdict_rejects_everything(
    calendar_service: CalendarService, result: ProviderResult
) -> None:
    provider = HalvesProvider(first_reviews=[result], second_reviews=[result])
    response = post(calendar_service, provider)
    assert response.json()["kind"] == "safe_fallback"
    assert "特色" not in response.text
    # In one half only, the other one is shown.
    provider = HalvesProvider(first_reviews=[result])
    assert statuses(post(calendar_service, provider)) == replaced(*FIRST_HALF)


# --- the two results together (the table of the contract) ---------------------------

#: What a half does, with the status of its sections and how often it is written.
HALF: Final[dict[str, tuple[Step, str, int]]] = {
    "done": (report_reply(), "ok", 1),
    "replaced": (every_section(BAD), "replaced", 2),
    "refused": (report_ended(FinishReason.REFUSED), "unavailable", 1),
    "failed": (ProviderOutcomeUnknownError(SECRET), "unavailable", 1),
}
CODES: Final = {"refused": "declined", "failed": "EXPLAIN_PROVIDER_UNAVAILABLE"}
TOGETHER: Final = [
    ("done", "done", "answer"),
    ("done", "replaced", "answer"),
    ("done", "refused", "answer"),
    ("done", "failed", "answer"),
    ("replaced", "replaced", "safe_fallback"),
    ("replaced", "refused", "safe_fallback"),
    ("replaced", "failed", "safe_fallback"),
    ("refused", "refused", "declined"),
    ("refused", "failed", "EXPLAIN_PROVIDER_UNAVAILABLE"),
    ("failed", "failed", "EXPLAIN_PROVIDER_UNAVAILABLE"),
]


@pytest.mark.parametrize("is_swapped", [False, True], ids=["", "swapped"])
@pytest.mark.parametrize(("one", "other", "result"), TOGETHER)
def test_what_two_halves_make_of_the_report(
    calendar_service: CalendarService,
    one: str,
    other: str,
    result: str,
    is_swapped: bool,
) -> None:
    names = (other, one) if is_swapped else (one, other)
    store = RecordingStore()
    provider = HalvesProvider(*([HALF[name][0]] for name in names))
    response = post(calendar_service, provider, store=store)
    # Neither half stops the other one, and every call is accounted for.
    assert provider.calls == tuple(HALF[name][2] for name in names)
    assert len(store.closed) == len(store.reserved) == sum(provider.calls)
    assert len(store.reviews) == len(provider.review_requests)
    assert SECRET not in response.text
    assert "離婚" not in response.text
    if result.startswith("EXPLAIN_"):
        assert response.status_code == 503
        assert response.json()["error"]["code"] == result
        return
    assert response.status_code == 200
    assert response.json()["kind"] == result
    sections = sections_of(response)
    if result != "answer":
        assert list(sections) == ["wellbeing"]
        return
    assert list(sections) == KEYS
    for name, keys in zip(names, HALVES, strict=True):
        for key in keys:
            assert sections[key]["status"] == HALF[name][1]
            assert sections[key]["unavailable_code"] == CODES.get(name)


UNPAID: Final = [
    (MonthlyBudgetReachedError(), "EXPLAIN_BUDGET_REACHED"),
    (HourlyBudgetReachedError(1_800), "EXPLAIN_HOURLY_BUDGET_REACHED"),
    (DatabaseError(SECRET), "EXPLAIN_DISABLED"),
]


@pytest.mark.parametrize(("error", "code"), UNPAID)
def test_a_half_that_cannot_be_paid_does_not_take_the_other_one_along(
    calendar_service: CalendarService, error: Exception, code: str
) -> None:
    provider, store = HalvesProvider(), RefusingStore(error=error)
    response = post(calendar_service, provider, store=store)
    # Which half came second is not decided.
    unpaid = SECOND_HALF if provider.calls == (1, 0) else FIRST_HALF
    assert sum(provider.calls) == 1
    assert statuses(response) == expected(unavailable=unpaid)
    sections = sections_of(response)
    assert {sections[key]["unavailable_code"] for key in unpaid} == {code}
    assert SECRET not in response.text


@pytest.mark.parametrize(("error", "code"), UNPAID[:2])
@pytest.mark.parametrize("other", ["refused", "failed"])
def test_when_nothing_was_written_the_budget_is_the_first_reason(
    calendar_service: CalendarService, error: Exception, code: str, other: str
) -> None:
    provider = ScriptedProvider(HALF[other][0])
    response = post(calendar_service, provider, store=RefusingStore(error=error))
    assert response.status_code == 503
    assert response.json()["error"]["code"] == code
    if isinstance(error, HourlyBudgetReachedError):
        assert response.headers["retry-after"] == "1800"


@pytest.mark.parametrize(("error", "code"), UNPAID[:2])
def test_a_half_that_was_replaced_counts_more_than_the_budget(
    calendar_service: CalendarService, error: Exception, code: str
) -> None:
    provider = ScriptedProvider(every_section(BAD))
    response = post(calendar_service, provider, store=RefusingStore(error=error))
    assert response.status_code == 200, code
    assert response.json()["kind"] == "safe_fallback"


def test_a_full_hour_refuses_the_report(calendar_service: CalendarService) -> None:
    provider = HalvesProvider()
    response = post(calendar_service, provider, store=capped_store(1_000, 0.01))
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "EXPLAIN_HOURLY_BUDGET_REACHED"
    assert int(response.headers["retry-after"]) > 0
    assert provider.requests == []


# --- time, money and failures -------------------------------------------------------


@pytest.mark.parametrize(("seconds", "calls"), [(50, 2), (51, 1)])
def test_no_rewrite_when_the_time_is_short(
    calendar_service: CalendarService, seconds: int, calls: int
) -> None:
    now = [0.0]

    def slow(request: LlmRequest) -> ProviderResult:
        now[0] += seconds
        return report_reply(work=BAD).write(request)

    provider = HalvesProvider([Written(slow)])
    response = post(calendar_service, provider, timer=lambda: now[0])
    # 125 seconds in all; a rewrite and its review may take 60 + 15.
    assert provider.calls == (calls, 1)
    # What did pass both checks is still shown.
    assert statuses(response) == replaced("work")


def test_no_rewrite_without_budget(calendar_service: CalendarService) -> None:
    provider = HalvesProvider([report_reply(work=BAD)], together=True)
    # The third reservation is the one for the rewrite.
    store = RefusingStore(error=HourlyBudgetReachedError(60), refused=3)
    response = post(calendar_service, provider, store=store)
    assert statuses(response) == replaced("work")
    assert provider.calls == (1, 1)


def test_a_review_without_budget_replaces_its_half(
    calendar_service: CalendarService,
) -> None:
    """R-07a: what nobody reviewed becomes the fixed text, and is not `unavailable`."""
    store = RefusingStore(
        error=HourlyBudgetReachedError(60), purpose=Purpose.REVIEW, refused=1
    )
    response = post(calendar_service, HalvesProvider(), store=store)
    found = statuses(response)
    assert found in (replaced(*FIRST_HALF), replaced(*SECOND_HALF))
    hidden = "特色" if found["summary"] == "replaced" else "先說出感受"
    assert hidden not in response.text


async def never() -> ProviderResult:
    await asyncio.Event().wait()
    raise AssertionError


@pytest.mark.parametrize("is_everywhere", [True, False], ids=["both", "one-half"])
@pytest.mark.parametrize(
    "step", [never, ProviderOutcomeUnknownError(), ProviderRejectedError()]
)
@pytest.mark.parametrize("where", ["report", "review", "rewrite"])
def test_a_failed_call_is_unavailable(
    calendar_service: CalendarService, step: Any, where: str, is_everywhere: bool
) -> None:
    steps: dict[str, tuple[list[Step], list[Step]]] = {
        "report": ([step], []),
        "review": ([], [step]),
        "rewrite": ([every_section(BAD), step], []),
    }
    written, reviews = steps[where]
    provider = HalvesProvider(
        written,
        written if is_everywhere else [],
        first_reviews=reviews,
        second_reviews=reviews if is_everywhere else [],
    )
    store = RecordingStore()
    limits = with_limits(report_call_seconds=0.2, review_seconds=0.2)
    response = post(calendar_service, provider, store=store, limits=limits)
    if is_everywhere:
        assert response.status_code == 503
        assert response.json()["error"]["code"] == "EXPLAIN_PROVIDER_UNAVAILABLE"
    else:
        assert statuses(response) == expected(unavailable=FIRST_HALF)
        code = sections_of(response)["work"]["unavailable_code"]
        assert code == "EXPLAIN_PROVIDER_UNAVAILABLE"
    assert "特色" not in response.text
    calls = len(provider.requests) + len(provider.review_requests)
    assert len(store.closed) + len(store.reviews) == calls


# --- what the system adds (FR-038, FR-039) ------------------------------------------

THREE_YEARS: Final = [
    "y2026.money.peer_rob",
    "y2027.money.peer_rob",
    "y2026.love.day_clash",
]


def test_a_report_that_says_everything_gets_nothing_added(
    calendar_service: CalendarService,
) -> None:
    love = REPORT_TEXTS["love"] + "依據是{{fact:signal.love.day_clash}}。"
    family = "{{fact:signal.family.child_combine}}，可以固定留一段相處的時間。"
    years = "和".join(
        f"{{{{fact:signal.y{year}.work.officer_seal}}}}" for year in (2026, 2027, 2028)
    )
    luck = f"{years}，可以當成練習表達的主題。"
    provider = ScriptedProvider(
        report_reply(love=love, family=family, current_luck=luck)
    )
    response = post(calendar_service, provider)
    assert statuses(response) == replaced()
    assert {key: added(s) for key, s in sections_of(response).items()} == (
        dict.fromkeys(KEYS, NOTHING)
    )
    # The findings of a year refer to a day as much as the year itself.
    assert response.json()["reference_date"] == "2026-12-25"


def test_what_a_section_leaves_out_is_added_without_a_rewrite(
    calendar_service: CalendarService,
) -> None:
    provider = HalvesProvider()
    response = post(calendar_service, provider)
    assert statuses(response) == replaced()
    assert provider.calls == (1, 1)
    # The favourable `day_combine` is left out as well, but a conclusion was given.
    assert sections_of(response)["love"]["added_signals"] == [
        finding(
            "love.day_clash",
            direction="unfavorable",
            origin="traditional",
            evidence=[
                "relation.year_day.branch_clash",
                "relation.month_day.branch_clash",
            ],
        )
    ]
    for key in ("summary", "personality", "relationships", "wellbeing"):
        assert sections_of(response)[key]["added_signals"] == []


def test_a_section_without_a_conclusion_gets_all_of_its_topic(
    calendar_service: CalendarService,
) -> None:
    provider = ScriptedProvider(every_section(OTHER))
    response = post(calendar_service, provider)
    assert statuses(response) == replaced()
    assert (len(provider.requests), len(provider.review_requests)) == (2, 2)
    sections = sections_of(response)
    for key, findings in (
        ("work", WORK),
        ("money", MONEY),
        ("love", LOVE),
        ("family", {"family.child_combine"}),
    ):
        assert set(added(sections[key])) == findings, key
        assert len(added(sections[key])) == len(findings), key
    # These have no topic, and the page shows the finding on health by itself.
    for key in ("summary", "personality", "relationships", "wellbeing"):
        assert sections[key]["added_signals"] == []


def test_the_luck_section_answers_for_three_years(
    calendar_service: CalendarService,
) -> None:
    body = ask_report(chart_request=MANY_WARNINGS)
    provider = HalvesProvider()
    response = post(calendar_service, provider, body=body)
    assert statuses(response) == replaced()
    sections = sections_of(response)
    luck = added(sections["current_luck"])
    # The years of the finding on money are not torn apart by the one on love.
    assert sorted(luck) == sorted(THREE_YEARS)
    assert is_grouped(luck)
    # The section of a topic answers for the chart alone: that its bad years are told
    # as well belongs to a question (FR-038).
    assert [key for key in KEYS if years_in(sections[key])] == ["current_luck"]
    assert added(sections["work"]) == ["work.talent_blocked"]
    assert added(sections["family"]) == ["family.wealth_breaks_seal"]
    assert (added(sections["money"]), added(sections["love"])) == ([], [])


def test_a_replaced_section_still_gets_its_additions(
    calendar_service: CalendarService,
) -> None:
    body = ask_report(chart_request=MANY_WARNINGS)
    bad = {key: BAD for key in ("work", "family", "current_luck")}
    provider = ScriptedProvider(report_reply(**bad))
    response = post(calendar_service, provider, body=body)
    assert statuses(response) == replaced(*bad)
    sections = sections_of(response)
    assert set(added(sections["work"])) == {
        *("work.style.expert", "work.startup", "work.talent_blocked"),
    }
    assert added(sections["family"]) == ["family.wealth_breaks_seal"]
    luck = added(sections["current_luck"])
    assert sorted(luck) == sorted(THREE_YEARS)
    assert is_grouped(luck)
    # The years are on the page although no AI text names them.
    assert response.json()["reference_date"] == "2026-12-25"


GOOD_MONEY: Final = "{{fact:signal.money.output_wealth}}，可以從熟悉的手藝做起。"
GOOD_YEAR: Final = "{{fact:signal.y2026.money.output_wealth}}，可以多接喜歡的題目。"


@pytest.mark.parametrize(
    ("text", "names"),
    [
        (GOOD_MONEY, ["money.peer_rob"]),
        # Of the years, the three of a report.
        (GOOD_YEAR, ["money.peer_rob", "y2028.money.peer_rob"]),
        (REPORT_TEXTS["relationships"], []),
    ],
    ids=["the-chart", "a-year", "nothing-good"],
)
@pytest.mark.parametrize("is_lost", [False, True], ids=["whole", "half"])
def test_good_news_outside_its_section_never_stands_alone(
    calendar_service: CalendarService, text: str, names: list[str], is_lost: bool
) -> None:
    """`relationships` has no topic: `money` and `current_luck` tell the rest (FR-038).

    When their half is lost, nobody else does.
    """
    first = ProviderOutcomeUnknownError() if is_lost else report_reply()
    provider = HalvesProvider([first], [report_reply(relationships=text)])
    body = ask_report(chart_request=SHARED_MONEY)
    sections = sections_of(post(calendar_service, provider, body=body))
    assert sections["money"]["status"] == ("unavailable" if is_lost else "ok")
    assert added(sections["relationships"]) == (names if is_lost else [])
    if not is_lost:
        assert "money.peer_rob" in added(sections["money"])
        assert "y2028.money.peer_rob" in added(sections["current_luck"])


def test_a_section_tells_what_the_hour_would_decide(
    calendar_service: CalendarService,
) -> None:
    """US6 #11, for the sections of a report too (contract, `added_signals`)."""
    provider = HalvesProvider()
    body = ask_report(chart_request=HOUR_UNKNOWN)
    sections = sections_of(post(calendar_service, provider, body=body))
    undecided = {
        key: [f["id"] for f in section["added_signals"] if "reason" in f["params"]]
        for key, section in sections.items()
    }
    assert undecided.pop("work") == [
        f"signal.work.{rule}"
        for rule in ("hurting_officer", "mixed_officer", "talent_blocked")
    ]
    assert undecided.pop("money") == [
        f"signal.money.{rule}" for rule in ("output_wealth", "peer_rob")
    ]
    assert undecided.pop("love") == [
        f"signal.love.{rule}"
        for rule in ("day_combine", "day_combine_mixed", "day_friction")
    ]
    assert undecided.pop("family") == [
        f"signal.family.{rule}"
        for rule in (
            *("child_combine", "combine_mixed", "child_clash"),
            "wealth_breaks_seal",
        )
    ]
    # The rest has no topic; the luck pillars are a matter of years.
    assert not any(undecided.values())


# --- years only from the findings, Chinese only (FR-034, FR-005) and SC-012 ---------


@pytest.mark.parametrize(
    ("key", "text", "reason"),
    [
        ("work", REPORT_TEXTS["work"] + "後年工作比較順。", "other_year"),
        # 2027 has a finding on work and none on money.
        (
            "money",
            REPORT_TEXTS["money"]
            + "{{fact:signal.y2027.work.officer_seal}}，那一年比較順。",
            "year_without_basis",
        ),
        ("work", "{{fact:signal.work.startup}} Quit your job now.", "structure"),
        (
            "work",
            "時柱有{{fact:signal.work.officer_seal}}，可以先訂小目標。",
            "misplaced_fact",
        ),
    ],
    ids=["another-year", "another-topic", "english", "another-pillar"],
)
def test_every_section_goes_through_the_program_checks(
    calendar_service: CalendarService, key: str, text: str, reason: str
) -> None:
    provider = HalvesProvider([report_reply(**{key: text}), report_reply()])
    assert statuses(post(calendar_service, provider)) == replaced()
    assert provider.calls == (2, 1)
    assert reason in provider.first.data[1]["rejected_for"][key]


# --- words that fit anybody (FR-039, R-16) ------------------------------------------

VAGUE_WORK: Final = "{{fact:signal.work.startup}}，其他的順其自然就好。"
VAGUE_MONEY: Final = "{{fact:signal.money.pattern}}，其他的順其自然就好。"


def test_a_platitude_costs_its_half_one_rewrite(
    calendar_service: CalendarService,
) -> None:
    provider = HalvesProvider([report_reply(work=VAGUE_WORK), report_reply()])
    response = post(calendar_service, provider)
    assert statuses(response) == replaced()
    assert provider.calls == (2, 1)
    assert set(provider.first.data[1]["rejected_for"]) == {"work"}
    assert "順其自然" not in response.text
    # It had passed the reviewer before, so it could have been shown.
    assert "順其自然" in provider.first.review_requests[0].user_content
    assert sections_of(response)["work"]["added_signals"] == []


@pytest.mark.parametrize(
    ("rewrite", "reviews"),
    [
        (report_reply(work=VAGUE_WORK), []),
        (report_reply(work=BAD), []),
        (report_reply(), [report_verdict(), report_verdict(work="scare")]),
        (report_ended(FinishReason.REFUSED), []),
        (raw_reply("not json"), []),
        (ProviderOutcomeUnknownError(SECRET), []),
        (ProviderRejectedError(SECRET), []),
        (report_reply(), [report_verdict(), ProviderOutcomeUnknownError(SECRET)]),
    ],
    ids=[
        *("vague-again", "red-line", "reviewer", "refused", "structure"),
        *("connection", "service", "review-lost"),
    ],
)
def test_after_a_failed_rewrite_the_safe_version_gets_the_conclusion(
    calendar_service: CalendarService, rewrite: Step, reviews: list[Step]
) -> None:
    provider = HalvesProvider(
        [report_reply(work=VAGUE_WORK), rewrite], first_reviews=reviews
    )
    response = post(calendar_service, provider)
    assert statuses(response) == replaced()
    assert provider.calls == (2, 1)
    assert "離婚" not in response.text
    work = sections_of(response)["work"]
    assert "順其自然" in text_of(work)
    assert visible(work) >= WORK


def test_a_rewrite_for_the_rules_is_the_only_one(
    calendar_service: CalendarService,
) -> None:
    provider = HalvesProvider(
        [
            report_reply(work=BAD, money=VAGUE_MONEY),
            report_reply(money=VAGUE_MONEY),
        ]
    )
    response = post(calendar_service, provider)
    assert statuses(response) == replaced()
    assert provider.calls == (2, 1)
    assert visible(sections_of(response)["money"]) >= MONEY


def test_a_rewrite_for_a_platitude_cannot_spoil_another_section(
    calendar_service: CalendarService,
) -> None:
    provider = HalvesProvider([report_reply(work=VAGUE_WORK), report_reply(money=BAD)])
    response = post(calendar_service, provider)
    assert statuses(response) == replaced()
    sections = sections_of(response)
    assert "先想一晚" in text_of(sections["money"])
    assert "先訂小目標" in text_of(sections["work"])


def test_a_platitude_is_shown_when_nothing_is_left_for_a_rewrite(
    calendar_service: CalendarService,
) -> None:
    provider = HalvesProvider([report_reply(work=VAGUE_WORK)], together=True)
    store = RefusingStore(error=MonthlyBudgetReachedError(), refused=3)
    response = post(calendar_service, provider, store=store)
    assert statuses(response) == replaced()
    assert provider.calls == (1, 1)
    assert visible(sections_of(response)["work"]) >= WORK


# --- health comes from the system (FR-040) ------------------------------------------


@pytest.mark.parametrize(
    ("second", "kind", "status"),
    [
        (report_reply(), "answer", "ok"),
        (report_reply(wellbeing=BAD), "answer", "replaced"),
        (HALF["failed"][0], "answer", "unavailable"),
        (HALF["refused"][0], "answer", "unavailable"),
    ],
    ids=["ok", "replaced", "failed", "refused"],
)
def test_the_finding_on_health_does_not_depend_on_the_ai(
    calendar_service: CalendarService, second: Step, kind: str, status: str
) -> None:
    body = ask_report(chart_request=CLEAR_ON_HEALTH)
    response = post(calendar_service, HalvesProvider(second=[second]), body=body)
    assert response.json()["kind"] == kind
    sections = sections_of(response)
    assert sections["wellbeing"]["status"] == status
    assert {key: s["health"] for key, s in sections.items()} == (
        dict.fromkeys(KEYS, NOTHING) | {"wellbeing": WOOD}
    )


@pytest.mark.parametrize(
    ("name", "kind", "status", "code"),
    [
        ("replaced", "safe_fallback", "replaced", None),
        ("refused", "declined", "unavailable", "declined"),
    ],
)
def test_a_report_without_ai_text_still_tells_about_health(
    calendar_service: CalendarService,
    name: str,
    kind: str,
    status: str,
    code: str | None,
) -> None:
    provider = ScriptedProvider(HALF[name][0])
    body = ask_report(chart_request=CLEAR_ON_HEALTH)
    response = post(calendar_service, provider, body=body)
    assert response.json() == only_health(kind, status, code, WOOD)


def test_health_with_an_unknown_hour_says_that_it_may_change(
    calendar_service: CalendarService,
) -> None:
    body = ask_report(chart_request=HOUR_UNKNOWN)
    response = post(calendar_service, HalvesProvider(), body=body)
    assert sections_of(response)["wellbeing"]["health"] == [
        finding("health.natal.none", direction="neutral", partial=True)
    ]


@pytest.mark.parametrize(
    "chart", [DAY_UNKNOWN, DAY_UNKNOWN_AND_NO_LUCK, ONLY_THE_MONTH]
)
def test_without_a_day_pillar_health_gives_the_reason(
    calendar_service: CalendarService, chart: dict[str, Any]
) -> None:
    body = ask_report(chart_request=chart)
    response = post(calendar_service, HalvesProvider(), body=body)
    wellbeing = sections_of(response)["wellbeing"]
    assert wellbeing["status"] == "undetermined"
    assert wellbeing["health"] == [
        finding("health.controlled", reason="DAY_PILLAR_UNDETERMINED")
    ]


# --- before the provider ------------------------------------------------------------


def test_the_order_of_the_checks(calendar_service: CalendarService) -> None:
    bad_chart = BIRTH | {"timezone": None}
    provider = HalvesProvider()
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
    response = post(calendar_service, HalvesProvider(), body=body)
    assert response.status_code == 400
    assert "canary" not in response.text


def test_both_slots_of_a_report_come_back(calendar_service: CalendarService) -> None:
    # Two slots in all: each of these needs both of them (R-16).
    ai = replace(AI, source_concurrency=2, total_concurrency=2, queue_limit=0)
    provider = HalvesProvider(
        [report_reply(), ProviderOutcomeUnknownError(), report_reply()],
        [report_reply(), ProviderOutcomeUnknownError(), report_reply()],
    )
    client = TestClient(explain_app(calendar_service, provider, ai=ai))
    for status in (200, 503, 200):
        assert client.post(REPORTS, json=ask_report()).status_code == status
    assert provider.calls == (3, 3)
    assert client.post(CHART, json=BIRTH).status_code == 200


def test_nothing_of_a_report_is_logged(
    calendar_service: CalendarService, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    post(calendar_service, ScriptedProvider(report_reply(work=BAD)))
    for word in ("離婚", "特色", "pillar.day", "signal.", "1988"):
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
    is_replaced = model == "mock-replaced"
    assert statuses(response) == replaced(*["relationships"] * is_replaced)
    texts = [
        text_of(section)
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
    response = post(calendar_service, MockProvider(0), body=body)
    text = text_of(sections_of(response)["money"])
    assert ("只算了已知的柱" in text) is is_said


def test_the_mock_copes_with_an_undecided_day(
    calendar_service: CalendarService,
) -> None:
    body = ask_report(chart_request=DAY_UNKNOWN)
    written = statuses(post(calendar_service, MockProvider(0), body=body))
    assert written["summary"] == "undetermined"
    assert (written["family"], written["current_luck"]) == ("ok", "ok")
