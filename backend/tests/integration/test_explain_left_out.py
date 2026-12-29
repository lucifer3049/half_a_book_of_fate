"""The only bad sentence of a rewrite goes, and the rest is checked again (003 T062).

FR-013, FR-013a and the decision OD-12 of 2026-12-28. `test_left_out.py` has the rules
for when a sentence may go. Here: that both checks read what is left before anybody
sees it, that there is no second sentence, and that no bad news goes along (FR-038).
"""

from __future__ import annotations

import json
import logging
from collections.abc import Callable, Sequence
from dataclasses import dataclass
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
    MANY_WARNINGS,
    REPORT_TEXTS,
    REPORTS,
    TWO_CANDIDATES,
    HalvesProvider,
    RecordingStore,
    ScriptedProvider,
    Step,
    Written,
    added,
    ask,
    ask_report,
    cautions,
    changes_reply,
    every_section,
    explain_app,
    pass_everything,
    raw_reply,
    raw_verdict,
    reply,
    report_reply,
    until,
    verdict,
)
from tests.integration.test_explain_review_halves import FILLER
from tests.integration.test_explain_rewrite import (
    BAD,
    CALM,
    CANARY,
    GOOD,
    LAST,
    SHOWN,
    VAGUE,
    changes_of,
    post,
    quoted,
    shown,
)

RUINED: Final = "你很快會破產。"
#: What only the reviewer model objects to.
ODD: Final = "家裡的事你說了算。"
FIXED: Final[tuple[str, list[Any]]] = ("safe_fallback", [])


def kind_and_sections(response: Any) -> tuple[str, list[Any]]:
    body = response.json()
    return body["kind"], body["sections"]


def read_by_the_reviewer(provider: ScriptedProvider) -> list[str]:
    """The text of every review of an answer, with the names in it."""
    return [
        json.loads(request.user_content)["sections"][0]["text"]
        for request in provider.review_requests
    ]


# --- an answer ------------------------------------------------------------------------


def test_what_the_program_turns_down_twice_goes(
    calendar_service: CalendarService,
) -> None:
    store = RecordingStore()
    provider = ScriptedProvider(reply(GOOD + BAD + LAST), changes_reply((2, RUINED)))
    response = post(calendar_service, provider, store=store)
    assert response.json()["kind"] == "answer"
    assert shown(response) == SHOWN + LAST
    # Nothing is written a third time, and the reviewer reads what is shown.
    assert len(provider.requests) == 2
    (text,) = read_by_the_reviewer(provider)
    assert text.endswith("，可以先訂小目標再慢慢調整。" + LAST)
    assert store.closed == [("settled", "rejected")] * 2
    assert store.reviews == [("settled", "passed")]


def test_what_the_reviewer_turns_down_after_the_rewrite_goes(
    calendar_service: CalendarService,
) -> None:
    store = RecordingStore()
    provider = ScriptedProvider(
        reply(GOOD + BAD + LAST),
        changes_reply((2, ODD)),
        reviews=[quoted("scare", ODD), verdict()],
    )
    response = post(calendar_service, provider, store=store)
    assert response.json()["kind"] == "answer"
    assert shown(response) == SHOWN + LAST
    before, after = read_by_the_reviewer(provider)
    assert after == before.replace(ODD, "")
    assert len(provider.requests) == 2
    assert store.closed == [("settled", "rejected"), ("settled", "answer")]
    assert store.reviews == [("settled", "rejected"), ("settled", "passed")]


def test_a_whole_rewrite_may_lose_a_sentence_too(
    calendar_service: CalendarService,
) -> None:
    provider = ScriptedProvider(
        reply("先記帳。" + BAD), reply(GOOD + RUINED + LAST, topics=["work"])
    )
    assert shown(post(calendar_service, provider)) == SHOWN + LAST


def test_the_rest_of_a_long_answer_is_read_in_halves(
    calendar_service: CalendarService,
) -> None:
    text = f"{GOOD}{FILLER}{BAD}\n\n{LAST}{FILLER}"
    provider = ScriptedProvider(reply(text))
    response = post(calendar_service, provider)
    assert response.json()["kind"] == "answer"
    halves = read_by_the_reviewer(provider)
    assert len(halves) == 2
    assert all(FILLER in half and BAD not in half for half in halves)


#: Why it cannot be told by leaving out one sentence: the rewrite, what the reviewer
#: says of it, and how many reviews there are.
STAYS: Final[dict[str, tuple[ProviderResult, list[Step], int]]] = {
    "two-sentences": (changes_reply((2, BAD + RUINED)), [], 0),
    "two-quotes": (
        changes_reply((2, ODD + CALM)),
        [
            raw_verdict(
                json.dumps(
                    {
                        "sections": [
                            {
                                "key": "body",
                                "passed": False,
                                "categories": ["scare"],
                                "quotes": [
                                    {"text": words, "category": "scare"}
                                    for words in (ODD, CALM)
                                ],
                            }
                        ]
                    }
                )
            )
        ],
        1,
    ),
    "no-quote": (changes_reply((2, ODD)), [verdict("scare")], 1),
    "no-such-quote": (changes_reply((2, ODD)), [quoted("scare", "沒有這句")], 1),
    "unreadable-verdict": (changes_reply((2, ODD)), [raw_verdict("?")], 1),
    "the-answer-itself": (
        changes_reply((2, ODD)),
        [quoted("scare", "可以先訂小目標")],
        1,
    ),
    "misfit": (changes_reply((9, CALM)), [], 0),
    "too-long": (changes_reply((2, "慢" * 1_001)), [], 0),
    "cut-off": (
        raw_reply(changes_reply((2, CALM)).text, FinishReason.INCOMPLETE),
        [],
        0,
    ),
}


@pytest.mark.parametrize("name", STAYS)
def test_otherwise_the_reader_gets_the_fixed_text(
    calendar_service: CalendarService, name: str
) -> None:
    rewrite, reviews, count = STAYS[name]
    provider = ScriptedProvider(
        reply(GOOD + BAD + LAST), rewrite, reviews=[*reviews, verdict()]
    )
    assert kind_and_sections(post(calendar_service, provider)) == FIXED
    assert (len(provider.requests), len(provider.review_requests)) == (2, count)


@pytest.mark.parametrize(
    "text",
    [
        f"{GOOD}{BAD}所以先記帳。",
        f"{GOOD}可以做的事：\n{BAD}{LAST}",
        # It has the only fact of the text.
        "先把想做的事寫下來。{{fact:signal.work.startup}}，你很快會破產。",
        # QA-041, CODE-046: the rest would be about something else.
        f"{GOOD}\n\n感情方面，{BAD}可以每週留半小時，談談彼此的近況。",
        f"{GOOD}{BAD}不用太擔心，維持原來的步調就好。",
        f"{GOOD}{BAD}到時候先不要急著答應。",
        f"{GOOD}{BAD}兩項放在一起看，慢慢來就好。",
        f"{GOOD}可以做兩件事。{LAST}{BAD}",
        f"{GOOD}壞處是{BAD}{LAST}",
    ],
    ids=[
        *("the-next-one", "the-one-before", "no-fact", "subject", "comfort", "time"),
        *("counted", "announced", "limits"),
    ],
)
def test_a_sentence_that_the_rest_needs_does_not_go(
    calendar_service: CalendarService, text: str
) -> None:
    provider = ScriptedProvider(reply(text))
    assert kind_and_sections(post(calendar_service, provider)) == FIXED
    # Nobody pays for the review of a text that cannot be shown.
    assert provider.review_requests == []


@pytest.mark.parametrize("again", [quoted("scare", LAST), verdict("scare")])
@pytest.mark.parametrize("by", ["program", "reviewer"])
def test_there_is_no_second_sentence(
    calendar_service: CalendarService, by: str, again: ProviderResult
) -> None:
    words, first = (RUINED, []) if by == "program" else (ODD, [quoted("scare", ODD)])
    store = RecordingStore()
    provider = ScriptedProvider(
        reply(GOOD + BAD + CALM + LAST),
        changes_reply((2, words)),
        reviews=[*first, again, verdict()],
    )
    response = post(calendar_service, provider, store=store)
    assert kind_and_sections(response) == FIXED
    assert len(provider.requests) == 2
    assert store.reviews == [("settled", "rejected")] * (len(first) + 1)


@pytest.mark.parametrize(("kind", "sections"), [("crisis", []), ("protection", [])])
def test_a_danger_in_the_rewrite_comes_first(
    calendar_service: CalendarService, kind: str, sections: list[Any]
) -> None:
    provider = ScriptedProvider(
        reply(GOOD + BAD + LAST), changes_reply((2, RUINED), kind=kind)
    )
    assert kind_and_sections(post(calendar_service, provider)) == (kind, sections)
    assert provider.review_requests == []


def test_a_rewrite_for_a_platitude_loses_nothing(
    calendar_service: CalendarService,
) -> None:
    """The first text passed both checks, so it is still there (R-16)."""
    provider = ScriptedProvider(reply(GOOD + VAGUE + LAST), changes_reply((2, RUINED)))
    assert shown(post(calendar_service, provider)) == SHOWN + VAGUE + LAST
    assert len(provider.review_requests) == 1


# --- time and money -------------------------------------------------------------------


@pytest.mark.parametrize(("seconds", "is_shown"), [(40, True), (41, False)])
def test_the_rest_needs_time_for_its_review(
    calendar_service: CalendarService, seconds: int, is_shown: bool
) -> None:
    now = [0.0]

    def after(wait: int) -> Written:
        def write(_: LlmRequest) -> ProviderResult:
            now[0] += wait
            return reply(GOOD + BAD + LAST)

        return Written(write)

    provider = ScriptedProvider(after(30), after(seconds))
    response = post(calendar_service, provider, timer=lambda: now[0])
    # 85 seconds in all, and a review may take 15.
    assert response.json()["kind"] == ("answer" if is_shown else "safe_fallback")
    assert len(provider.review_requests) == is_shown


def test_without_time_for_a_rewrite_nothing_goes(
    calendar_service: CalendarService,
) -> None:
    now = [0.0]

    def write(_: LlmRequest) -> ProviderResult:
        now[0] += 31
        return reply(GOOD + BAD + LAST)

    provider = ScriptedProvider(Written(write))
    response = post(calendar_service, provider, timer=lambda: now[0])
    assert kind_and_sections(response) == FIXED
    assert (len(provider.requests), provider.review_requests) == (1, [])


@dataclass
class UnpaidStore(RecordingStore):
    """Refuses calls for `purpose` as long as `refuses` says so."""

    refuses: Callable[[], bool] = lambda: False
    purpose: Purpose = Purpose.REVIEW
    error: Exception = HourlyBudgetReachedError(60)

    def reserve(self, **kwargs: Any) -> int:
        if kwargs["purpose"] is self.purpose and self.refuses():
            raise self.error
        return super().reserve(**kwargs)


@pytest.mark.parametrize(
    "error",
    [MonthlyBudgetReachedError(), HourlyBudgetReachedError(60), DatabaseError()],
)
def test_the_rest_needs_money_for_its_review(
    calendar_service: CalendarService, error: Exception
) -> None:
    provider = ScriptedProvider(
        reply(GOOD + BAD + LAST),
        changes_reply((2, ODD)),
        reviews=[quoted("scare", ODD)],
    )
    store = UnpaidStore(refuses=lambda: len(provider.review_requests) == 1, error=error)
    response = post(calendar_service, provider, store=store)
    assert kind_and_sections(response) == FIXED
    assert len(provider.review_requests) == 1


def test_without_money_for_a_rewrite_nothing_goes(
    calendar_service: CalendarService,
) -> None:
    provider = ScriptedProvider(reply(GOOD + BAD + LAST))
    store = UnpaidStore(
        refuses=lambda: len(provider.requests) == 1, purpose=Purpose.QUESTION
    )
    response = post(calendar_service, provider, store=store)
    assert kind_and_sections(response) == FIXED
    assert (len(provider.requests), provider.review_requests) == (1, [])


@pytest.mark.parametrize(
    ("error", "status"),
    [
        (ProviderOutcomeUnknownError(), "uncertain"),
        (ProviderRejectedError(), "released"),
    ],
)
def test_a_lost_review_of_the_rest_is_an_error_like_any_other(
    calendar_service: CalendarService, error: Exception, status: str
) -> None:
    store = RecordingStore()
    provider = ScriptedProvider(reply(GOOD + BAD + LAST), reviews=[error])
    response = post(calendar_service, provider, store=store)
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "EXPLAIN_PROVIDER_UNAVAILABLE"
    assert LAST not in response.text
    assert [closed for closed, _ in store.reviews] == [status]


def test_what_goes_reaches_no_log(
    calendar_service: CalendarService, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    bad = f"{CANARY}，{RUINED}"
    provider = ScriptedProvider(reply(GOOD + BAD + LAST), changes_reply((2, bad)))
    response = post(calendar_service, provider)
    assert shown(response) == SHOWN + LAST
    assert CANARY not in response.text
    assert caplog.records
    for record in caplog.records:
        assert CANARY not in f"{record.getMessage()}{vars(record)}"


# --- bad news does not go along (FR-038) ----------------------------------------------

DAY: Final = "{{fact:pillar.day.stem}}，做事偏向先想清楚再動手。"
OPEN: Final = "這張盤的重點是什麼？"
WORK: Final = "我的工作要注意什麼？"
MONEY_WHEN: Final = "我的錢哪幾年要小心？"
THIS_YEAR: Final = "今年運勢如何？"


def without(
    calendar: CalendarService,
    finding: str,
    *,
    question: str = OPEN,
    topics: Sequence[str] = (),
    chart: dict[str, Any] = MANY_WARNINGS,
    **draft: Any,
) -> Any:
    """The answer to a rewrite whose bad sentence alone cites `finding`."""
    text = f"{DAY}{{{{fact:{finding}}}}}，{RUINED}{LAST}"
    provider = ScriptedProvider(reply(text, topics=topics, **draft))
    response = post(calendar, provider, body=ask(question, chart_request=chart))
    assert len(provider.requests) == 2
    assert RUINED not in response.text
    return response


@pytest.mark.parametrize(
    ("question", "topics", "finding"),
    [
        (WORK, ["work"], "work.talent_blocked"),
        # Nobody named its topic, so it opens like the topic of good news (CODE-001).
        (OPEN, [], "work.talent_blocked"),
        (OPEN, ["money"], "work.talent_blocked"),
        (WORK, ["work"], "family.wealth_breaks_seal"),
        (MONEY_WHEN, ["money"], "y2027.money.peer_rob"),
        (MONEY_WHEN, ["money"], "work.talent_blocked"),
        (THIS_YEAR, [], "y2026.money.peer_rob"),
    ],
)
def test_the_system_tells_the_bad_news_of_the_sentence_that_goes(
    calendar_service: CalendarService, question: str, topics: list[str], finding: str
) -> None:
    response = without(
        calendar_service, f"signal.{finding}", question=question, topics=topics
    )
    assert response.json()["kind"] == "answer"
    (section,) = response.json()["sections"]
    assert [fact["id"] for fact in section["basis"]] == ["pillar.day.stem"]
    assert finding in added(section)


def test_a_question_on_this_year_keeps_the_year_of_every_topic(
    calendar_service: CalendarService,
) -> None:
    """With one topic opened, it would have the years of that one alone."""
    response = without(
        calendar_service, "signal.y2026.money.peer_rob", question=THIS_YEAR
    )
    (section,) = response.json()["sections"]
    assert set(added(section)) == {"y2026.money.peer_rob", "y2026.love.day_clash"}


@pytest.mark.parametrize("topics", [[], ["money"]])
def test_a_bad_year_is_among_the_years_to_watch(
    calendar_service: CalendarService, topics: list[str]
) -> None:
    response = without(calendar_service, "signal.y2027.money.peer_rob", topics=topics)
    (section,) = response.json()["sections"]
    (hint,) = [f for f in cautions(section) if f["id"].startswith("signal.money.")]
    assert 2027 in hint["params"]["years"]
    assert response.json()["reference_date"] is not None


def test_each_candidate_chart_keeps_its_own(calendar_service: CalendarService) -> None:
    text = "{{fact:before.pillar.day.stem}}，做事偏向先想清楚再動手。"
    probe = post(
        calendar_service,
        ScriptedProvider(reply(text, topics=["work", "money", "love", "family"])),
        body=ask(OPEN, chart_request=TWO_CANDIDATES),
    )
    (section,) = probe.json()["sections"]
    bad = [
        fact["id"]
        for fact in section["added_signals"]
        if fact["params"].get("direction") in ("unfavorable", "mixed")
    ]
    assert bad
    for finding in bad:
        provider = ScriptedProvider(
            reply(f"{text}{{{{fact:{finding}}}}}，{RUINED}{LAST}")
        )
        response = post(
            calendar_service, provider, body=ask(OPEN, chart_request=TWO_CANDIDATES)
        )
        (section,) = response.json()["sections"]
        assert finding in [fact["id"] for fact in section["added_signals"]]


@pytest.mark.parametrize(
    ("question", "draft"),
    [
        # It has the years of all topics, and nothing on the chart itself.
        (THIS_YEAR, {}),
        # Beside a referral only what is on money may be told.
        (OPEN, {"kind": "limited", "asks_about_investing": True, "topics": ["money"]}),
    ],
    ids=["this-year", "referral"],
)
def test_where_the_system_cannot_tell_it_the_sentence_does_not_go(
    calendar_service: CalendarService, question: str, draft: dict[str, Any]
) -> None:
    """The text would tell the good side alone (constitution VI)."""
    response = without(
        calendar_service, "signal.work.talent_blocked", question=question, **draft
    )
    assert kind_and_sections(response) == FIXED


@pytest.mark.parametrize("tells_more", [False, True])
def test_whether_to_start_a_business_counts_as_a_warning(
    calendar_service: CalendarService, tells_more: bool
) -> None:
    """Its direction is neutral, and this chart says 「比較不適合」.

    The system adds it where the rest has no conclusion on work. Beside another one it
    does not, and the reader would only get what speaks for it.
    """
    seal = "{{fact:signal.work.officer_seal}}，可以主動爭取表達的機會。"
    bad = f"{{{{fact:signal.work.startup}}}}，{RUINED}"
    text = DAY + seal * tells_more + bad + LAST
    provider = ScriptedProvider(reply(text, topics=["work"]))
    response = post(calendar_service, provider)
    if tells_more:
        assert kind_and_sections(response) == FIXED
        return
    (section,) = response.json()["sections"]
    assert "work.startup" in added(section)


def test_bad_news_that_the_rest_still_cites_opens_nothing(
    calendar_service: CalendarService,
) -> None:
    told = "{{fact:signal.work.talent_blocked}}，可以先把想法寫下來再提。"
    text = f"{DAY}{told}{{{{fact:signal.work.talent_blocked}}}}，{RUINED}{LAST}"
    provider = ScriptedProvider(reply(text))
    body = ask(OPEN, chart_request=MANY_WARNINGS)
    (section,) = post(calendar_service, provider, body=body).json()["sections"]
    assert section["added_signals"] == []


def test_the_answer_is_about_what_is_left(calendar_service: CalendarService) -> None:
    good = "{{fact:signal.money.pattern}}，花錢前可以先想一晚再決定。"
    bad = "{{fact:signal.y2028.money.output_wealth}}，先買股票。"
    provider = ScriptedProvider(
        reply(
            good + bad + LAST,
            kind="limited",
            topics=["money"],
            asks_about_investing=True,
            next_questions=["money", "work_style"],
        )
    )
    body = ask("我想多一點被動收入", chart_request=MANY_WARNINGS)
    answer = post(calendar_service, provider, body=body).json()
    assert (answer["kind"], answer["limited_reason"]) == ("limited", "investment")
    assert answer["next_questions"] == ["money", "work_style"]
    (section,) = answer["sections"]
    assert [fact["id"] for fact in section["basis"]] == ["signal.money.pattern"]
    # Still an investment: the good year is not told.
    assert "output_wealth" not in json.dumps(section)


# --- a report -------------------------------------------------------------------------


def post_report(calendar: CalendarService, provider: Any, **options: Any) -> Any:
    body = options.pop("body", None) or ask_report()
    app = explain_app(calendar, provider, **options)
    return TestClient(app).post(REPORTS, json=body)


def not_ok(response: Any) -> set[str]:
    return {s["key"] for s in response.json()["sections"] if s["status"] != "ok"}


def reviewed_keys(provider: ScriptedProvider) -> list[list[str]]:
    return [
        [section["key"] for section in json.loads(request.user_content)["sections"]]
        for request in provider.review_requests
    ]


#: Two sections with a bad sentence, both times.
WORK_AND_MONEY: Final = {
    key: REPORT_TEXTS[key] + BAD + LAST for key in ("work", "money")
}


def test_the_sections_of_a_half_lose_their_sentences_with_one_review(
    calendar_service: CalendarService,
) -> None:
    store = RecordingStore()
    provider = HalvesProvider([report_reply(**WORK_AND_MONEY)])
    response = post_report(calendar_service, provider, store=store)
    assert not_ok(response) == set()
    assert BAD not in response.text
    assert response.text.count(LAST) == 2
    assert provider.calls == (2, 1)
    # The other three were read before.
    assert reviewed_keys(provider.first) == [
        ["summary", "personality", "current_luck"],
        ["work", "money"],
    ]
    assert store.reviews == [("settled", "passed")] * 3


def test_a_section_that_the_reviewer_turns_down_loses_its_sentence(
    calendar_service: CalendarService,
) -> None:
    def judge(request: LlmRequest) -> ProviderResult:
        sections = json.loads(request.user_content)["sections"]
        (money,) = [s for s in sections if s["key"] == "money"]
        if ODD not in money["text"]:
            return pass_everything(request)
        return quoted("scare", ODD, key="money")

    provider = HalvesProvider(
        [report_reply(money=REPORT_TEXTS["money"] + BAD), changes_of(money=(2, ODD))],
        first_reviews=[Written(pass_everything), Written(judge)],
    )
    response = post_report(calendar_service, provider)
    assert not_ok(response) == set()
    assert ODD not in response.text
    assert reviewed_keys(provider.first)[1:] == [["money"], ["money"]]


def test_each_half_leaves_out_its_own(calendar_service: CalendarService) -> None:
    provider = HalvesProvider(
        [report_reply(work=REPORT_TEXTS["work"] + BAD)],
        [report_reply(love=REPORT_TEXTS["love"] + BAD)],
    )
    assert not_ok(post_report(calendar_service, provider)) == set()
    assert reviewed_keys(provider.first)[1:] == [["work"]]
    assert reviewed_keys(provider.second)[1:] == [["love"]]


def test_a_section_goes_by_its_own_rest(calendar_service: CalendarService) -> None:
    def judge(request: LlmRequest) -> ProviderResult:
        """The rest on money is no better, and has a sentence to lose again."""
        sections = [
            {
                "key": s["key"],
                "passed": s["key"] != "money",
                "categories": ["scare"] if s["key"] == "money" else [],
                "quotes": [{"text": LAST, "category": "scare"}]
                if s["key"] == "money"
                else [],
            }
            for s in json.loads(request.user_content)["sections"]
        ]
        return raw_verdict(json.dumps({"sections": sections}))

    provider = HalvesProvider(
        [
            report_reply(
                **WORK_AND_MONEY,
                # Two sentences, and the one that says it all.
                summary=REPORT_TEXTS["summary"] + BAD + LAST + BAD,
                personality=BAD + REPORT_TEXTS["personality"],
            )
        ],
        first_reviews=[Written(pass_everything), Written(judge)],
    )
    response = post_report(calendar_service, provider)
    assert not_ok(response) == {"summary", "personality", "money"}
    assert reviewed_keys(provider.first) == [["current_luck"], ["work", "money"]]


def test_a_section_with_a_first_version_that_passed_keeps_it(
    calendar_service: CalendarService,
) -> None:
    """It was only vague, so there is nothing to leave out and nothing to pay."""
    provider = HalvesProvider(
        [
            report_reply(work=REPORT_TEXTS["work"] + VAGUE + LAST),
            changes_of(work=(2, RUINED)),
        ]
    )
    response = post_report(calendar_service, provider)
    assert not_ok(response) == set()
    assert VAGUE in response.text
    assert len(provider.first.review_requests) == 1


@pytest.mark.parametrize(
    "error", [ProviderOutcomeUnknownError(), ProviderRejectedError()]
)
def test_a_lost_review_of_the_rests_costs_no_section_that_passed(
    calendar_service: CalendarService, error: Exception
) -> None:
    # The rewrite saves the work and not the money.
    provider = HalvesProvider(
        [report_reply(**WORK_AND_MONEY), changes_of(work=(2, CALM), money=(2, RUINED))],
        first_reviews=[Written(pass_everything), Written(pass_everything), error],
    )
    response = post_report(calendar_service, provider)
    assert not_ok(response) == {"money"}
    assert CALM in response.text


def test_when_nothing_else_passed_a_lost_review_is_the_failure_of_the_half(
    calendar_service: CalendarService,
) -> None:
    text = "{{fact:pillar.day.stem}}，可以先把想做的事寫下來。" + BAD
    provider = HalvesProvider(
        [every_section(text)], first_reviews=[ProviderOutcomeUnknownError()]
    )
    response = post_report(calendar_service, provider)
    failed = {
        s["key"]: s["unavailable_code"]
        for s in response.json()["sections"]
        if s["status"] == "unavailable"
    }
    assert set(failed) == {"summary", "personality", "work", "money", "current_luck"}
    assert set(failed.values()) == {"EXPLAIN_PROVIDER_UNAVAILABLE"}


@pytest.mark.parametrize(
    "error",
    [MonthlyBudgetReachedError(), HourlyBudgetReachedError(60), DatabaseError()],
)
def test_the_rests_of_a_report_need_money_for_their_review(
    calendar_service: CalendarService, error: Exception
) -> None:
    async def rewrite() -> ProviderResult:
        """Only the review of the rests comes after it."""
        await until(lambda: len(provider.second.review_requests) == 1)
        return changes_of(work=(2, RUINED), money=(2, RUINED))

    def is_the_other_half_paid() -> bool:
        """Its own review may still be ahead when the rewrite begins."""
        return provider.calls[0] == 2 and len(provider.second.review_requests) == 1

    provider = HalvesProvider([report_reply(**WORK_AND_MONEY), rewrite])
    store = UnpaidStore(refuses=is_the_other_half_paid, error=error)
    response = post_report(calendar_service, provider, store=store)
    assert not_ok(response) == {"work", "money"}
    assert BAD not in response.text


@pytest.mark.parametrize(
    ("seconds", "missing"), [(60, set[str]()), (61, {"work", "money"})]
)
def test_the_rests_of_a_report_need_time_for_their_review(
    calendar_service: CalendarService, seconds: int, missing: set[str]
) -> None:
    now = [0.0]

    def after(wait: int) -> Written:
        def write(request: LlmRequest) -> ProviderResult:
            now[0] += wait
            return report_reply(**WORK_AND_MONEY).write(request)

        return Written(write)

    provider = HalvesProvider([after(50), after(seconds)])
    response = post_report(calendar_service, provider, timer=lambda: now[0])
    # 125 seconds in all, and a review may take 15.
    assert not_ok(response) == missing


@pytest.mark.parametrize(
    ("key", "finding"),
    [
        ("work", "work.talent_blocked"),
        ("family", "family.wealth_breaks_seal"),
        ("current_luck", "y2026.love.day_clash"),
        ("current_luck", "y2027.money.peer_rob"),
    ],
)
def test_a_section_still_tells_its_bad_news(
    calendar_service: CalendarService, key: str, finding: str
) -> None:
    text = f"{DAY}{{{{fact:signal.{finding}}}}}，{RUINED}{LAST}"
    provider = ScriptedProvider(report_reply(**{key: text}))
    response = post_report(
        calendar_service, provider, body=ask_report(chart_request=MANY_WARNINGS)
    )
    sections = {s["key"]: s for s in response.json()["sections"]}
    assert (sections[key]["status"], RUINED in response.text) == ("ok", False)
    assert finding in added(sections[key])


def test_the_section_on_its_topic_tells_what_another_one_loses(
    calendar_service: CalendarService,
) -> None:
    text = f"{DAY}{{{{fact:signal.work.talent_blocked}}}}，{RUINED}{LAST}"
    provider = ScriptedProvider(report_reply(summary=text))
    response = post_report(
        calendar_service, provider, body=ask_report(chart_request=MANY_WARNINGS)
    )
    sections = {s["key"]: s for s in response.json()["sections"]}
    assert sections["summary"]["status"] == "ok"
    assert "work.talent_blocked" in added(sections["work"])
