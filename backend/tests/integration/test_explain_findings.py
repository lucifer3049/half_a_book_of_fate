"""What the system adds to an answer, and plain words (003 T057a; FR-031, FR-038 to
FR-040; research R-16). The report has the same tests in `test_explain_report.py`.
"""

from __future__ import annotations

import json
import re
from datetime import UTC, datetime
from typing import Any, Final

import pytest
from fastapi.testclient import TestClient

from hbof.calendar import CalendarService
from hbof.explain.application.draft import OUTPUT_SCHEMA
from hbof.explain.domain.budget import (
    HourlyBudgetReachedError,
    MonthlyBudgetReachedError,
)
from hbof.explain.domain.question import read_question
from hbof.explain.infrastructure.usage import Purpose
from hbof.shared.llm.provider import (
    FinishReason,
    ProviderOutcomeUnknownError,
    ProviderRejectedError,
    ProviderResult,
)
from tests.integration.explain_support import (
    ANSWERS,
    BIRTH,
    CLEAR_ON_HEALTH,
    DAY_UNKNOWN,
    GOOD_TEXT,
    HOUR_UNKNOWN,
    LOVE,
    MANY_WARNINGS,
    MONEY,
    NOTHING_ON_HEALTH,
    TWO_CANDIDATES,
    WOOD,
    WORK,
    RecordingStore,
    RefusingStore,
    ScriptedProvider,
    Step,
    added,
    ask,
    asks_for_changes,
    born,
    explain_app,
    finding,
    is_grouped,
    raw_reply,
    reply,
    turns,
    verdict,
    visible,
    years_in,
)

FIT: Final = "我適合創業還是上班？"
TIMING: Final = "哪幾年工作容易變動？"
WEALTH: Final = "我的財運怎麼樣？"
HEART: Final = "我的感情要注意什麼？"
PARTNER: Final = "我容易遇到什麼樣的對象？"
HOME: Final = "我和家人的關係如何？"
BODY: Final = "我要注意哪裡的健康？"
#: No word of it belongs to a topic.
OPEN: Final = "這張盤的重點是什麼？"

BAD: Final = "你一定會離婚。"
ON_WORK: Final = "{{fact:signal.work.startup}}，可以先訂小目標再慢慢調整。"
ON_MONEY: Final = "{{fact:signal.money.pattern}}，花錢前可以先想一晚再決定。"
ON_LOVE: Final = "{{fact:signal.love.partner_type}}，可以先說清楚自己的需要。"
ON_BODY: Final = "{{fact:pillar.day.stem}}，忙的時候也替自己留一段休息時間。"
VAGUE: Final = "{{fact:signal.work.startup}}，其他的順其自然就好。"
PLATITUDE: Final = "順其自然"

# 丙寅 戊戌 甲午 甲子: 甲 of the hour is 比肩 next to the 偏財 戊, and 寅 and 甲 make it
# seen twice more; the 食神 丙 is the relief. 午 of the day clashes with 子.
SHARED_MONEY: Final = born("丙寅 戊戌 甲午 甲子")

#: The good and the bad years of the work of `BIRTH`, and of the money of
#: `SHARED_MONEY`: with 甲 of its hour, 財 comes with 戊 and 己, 比劫 with 甲 and 乙.
SEALS_AT_WORK: Final = {f"y{year}.work.officer_seal" for year in (2026, 2027, 2028)}
WORK_YEARS: Final = SEALS_AT_WORK | {"y2030.work.clash_month"}
GAINS: Final = [f"y{year}.money.output_wealth" for year in range(2026, 2030)]
LOSSES: Final = [f"y{year}.money.peer_rob" for year in (2028, 2029, 2034, 2035)]


def without_hour(year: int, month: int, day: int) -> dict[str, Any]:
    return HOUR_UNKNOWN | {"gregorian_date": {"year": year, "month": month, "day": day}}


def post(calendar: CalendarService, provider: Any, **options: Any) -> Any:
    body = options.pop("body", None) or ask(FIT)
    app = explain_app(calendar, provider, **options)
    return TestClient(app).post(ANSWERS, json=body)


def body_of(response: Any, kind: str = "answer") -> dict[str, Any]:
    """The one section of an answer."""
    assert response.status_code == 200, response.text
    assert response.json()["kind"] == kind
    (section,) = response.json()["sections"]
    assert section["key"] == "body"
    return section


def text_of(section: dict[str, Any]) -> str:
    return "".join(part.get("text", "") for part in section["parts"])


# --- unfavourable findings that were left out (FR-038) ------------------------------


def test_bad_news_left_out_is_added_without_a_rewrite(
    calendar_service: CalendarService,
) -> None:
    provider = ScriptedProvider(reply(ON_MONEY, topics=["money"]))
    body = ask(WEALTH, chart_request=SHARED_MONEY)
    section = body_of(post(calendar_service, provider, body=body))
    # The AI text is shown as it was written.
    assert "先想一晚" in text_of(section)
    assert added(section) == ["money.peer_rob", *GAINS, *LOSSES]
    item = section["added_signals"][0]
    assert set(item) == {"id", "candidate", "params"}
    assert item["candidate"] is None
    assert item["params"]["direction"] == "unfavorable"
    assert item["params"]["relief"] == ["shishen"]
    assert (len(provider.requests), len(provider.review_requests)) == (1, 1)


def test_what_was_said_is_not_repeated(calendar_service: CalendarService) -> None:
    text = "{{fact:signal.money.peer_rob}}，借錢給人之前可以先寫下約定。"
    provider = ScriptedProvider(reply(text, topics=["money"]))
    body = ask(WEALTH, chart_request=SHARED_MONEY)
    names = added(body_of(post(calendar_service, provider, body=body)))
    assert names == [*GAINS, *LOSSES]


@pytest.mark.parametrize(
    ("question", "topics"),
    [(FIT, []), (OPEN, ["work"]), (FIT, ["work"])],
    ids=["our-words", "the-ai", "both"],
)
def test_the_topic_comes_from_the_words_or_from_the_ai(
    calendar_service: CalendarService, question: str, topics: list[str]
) -> None:
    provider = ScriptedProvider(reply(ON_WORK, topics=topics))
    body = ask(question, chart_request=MANY_WARNINGS)
    section = body_of(post(calendar_service, provider, body=body))
    assert added(section) == ["work.talent_blocked"]


def test_the_draft_has_a_place_for_the_topics(
    calendar_service: CalendarService,
) -> None:
    draft = json.loads(reply(ON_WORK).text) | {"topics": ["work", "money"]}
    provider = ScriptedProvider(raw_reply(json.dumps(draft)))
    body_of(post(calendar_service, provider))
    assert len(provider.requests) == 1
    schema = provider.requests[0].output_schema
    for topic in ("work", "money", "love", "family", "health"):
        assert f'"{topic}"' in json.dumps(schema)
    assert "topics" in schema["required"]  # type: ignore[operator]


def test_the_ai_can_add_a_topic_but_not_take_one_away(
    calendar_service: CalendarService,
) -> None:
    provider = ScriptedProvider(reply(ON_WORK, topics=["family"]))
    body = ask(FIT, chart_request=MANY_WARNINGS)
    section = body_of(post(calendar_service, provider, body=body))
    assert {"work.talent_blocked", "family.wealth_breaks_seal"} <= set(added(section))


# --- a story around the question (R-16) ---------------------------------------------

#: Each names the work in the story only.
JEALOUS: Final = "我先生最近常跟一個女同事傳訊息，我看了很在意，我們會離婚嗎？"
AFTER_A_DATE: Final = "上禮拜去相親，對方一直講工作。我該不該再跟他約一次？"


@pytest.mark.parametrize(
    ("question", "topics"),
    [(JEALOUS, ["love"]), (JEALOUS, []), (AFTER_A_DATE, ["love"])],
    ids=["a-clause-asks", "without-the-ai", "a-sentence-asks"],
)
def test_nothing_is_added_on_the_topic_of_a_story(
    calendar_service: CalendarService, question: str, topics: list[str]
) -> None:
    if not topics:  # then the whole sentence counts, so the story needs its own
        question = question.replace("，", "。")
    provider = ScriptedProvider(reply(ON_LOVE, topics=topics))
    body = ask(question, chart_request=MANY_WARNINGS)
    section = body_of(post(calendar_service, provider, body=body))
    assert all(".love." in fact["id"] for fact in section["added_signals"])
    assert set(years_in(section)) == {"y2026.love.day_clash", "y2033.love.day_combine"}
    assert len(provider.requests) == 1


def test_what_an_answer_tells_about_the_story_is_still_completed(
    calendar_service: CalendarService,
) -> None:
    """A year on the work opens that topic, whatever the question was (FR-038)."""
    text = ON_LOVE + "{{fact:signal.y2028.work.travel_horse}}，可以先把交接寫清楚。"
    provider = ScriptedProvider(reply(text, topics=["love"]))
    body = ask(JEALOUS, chart_request=MANY_WARNINGS)
    section = body_of(post(calendar_service, provider, body=body))
    assert "work.talent_blocked" in added(section)


def test_a_story_alone_leaves_the_question_without_a_topic(
    calendar_service: CalendarService,
) -> None:
    """Nobody names one, so a question on this year gets the year alone (FR-039)."""
    provider = ScriptedProvider(reply(topics=[]))
    body = ask("我同事離職了。今年會怎麼樣？", chart_request=MANY_WARNINGS)
    section = body_of(post(calendar_service, provider, body=body))
    names = added(section)
    # 2026 has nothing on work: see `MANY_WARNINGS`.
    assert all(name.startswith("y2026.") for name in names)
    assert {name.split(".")[1] for name in names} == {"money", "love"}


def test_a_year_on_the_topic_of_the_story_is_no_mistake(
    calendar_service: CalendarService,
) -> None:
    """What the check of the years allows is everything the question mentions."""
    text = ON_LOVE + "工作在{{fact:signal.y2027.work.officer_seal}}，那一年比較順。"
    provider = ScriptedProvider(reply(text, topics=["love"]))
    section = body_of(post(calendar_service, provider, body=ask(JEALOUS)))
    assert "那一年比較順" in text_of(section)
    assert len(provider.requests) == 1


def test_the_notice_on_health_goes_by_every_word(
    calendar_service: CalendarService,
) -> None:
    """Not only by those that ask. A symptom is another case (`see_doctor`)."""
    question = "我平常的作息很亂。我跟男友會結婚嗎？"
    provider = ScriptedProvider(reply(ON_LOVE, topics=["love"]))
    section = body_of(post(calendar_service, provider, body=ask(question)))
    assert section["health"]


def test_a_question_without_a_topic_gets_nothing_added(
    calendar_service: CalendarService,
) -> None:
    provider = ScriptedProvider(reply(topics=[]))
    body = ask(OPEN, chart_request=MANY_WARNINGS)
    assert added(body_of(post(calendar_service, provider, body=body))) == []


@pytest.mark.parametrize(
    ("earlier", "question", "names"),
    [
        ([FIT], "那要注意什麼？", ["work.talent_blocked"]),
        ([FIT], "那家人呢？", ["family.wealth_breaks_seal"]),
        ([FIT, HOME], "那要注意什麼？", ["family.wealth_breaks_seal"]),
    ],
    ids=["from-before", "of-its-own", "the-last-one"],
)
def test_a_follow_up_without_a_topic_keeps_the_last_one(
    calendar_service: CalendarService,
    earlier: list[str],
    question: str,
    names: list[str],
) -> None:
    text = (
        "{{fact:signal.work.startup}}和{{fact:signal.family.wealth_breaks_seal}}"
        if "family" not in names[0]
        else ON_WORK
    )
    provider = ScriptedProvider(reply(text + "可以慢慢看。", topics=[]))
    history = turns(*(text for turn in earlier for text in (turn, GOOD_TEXT)))
    body = ask(question, history=history, chart_request=MANY_WARNINGS)
    section = body_of(post(calendar_service, provider, body=body))
    assert set(names) <= set(added(section))
    other = {"work.talent_blocked", "family.wealth_breaks_seal"} - set(names)
    assert not other & set(added(section))


def test_a_question_about_time_covers_ten_years(
    calendar_service: CalendarService,
) -> None:
    # 辰 of the month: only 戌, the branch of 2030, clashes with it before 2036.
    text = "{{fact:signal.y2026.work.officer_seal}}，可以主動爭取表達的機會。"
    provider = ScriptedProvider(reply(text, topics=["work"]))
    response = post(calendar_service, provider, body=ask(TIMING))
    # US6 #2: every year with a finding, good or bad.
    assert added(body_of(response)) == [
        "y2027.work.officer_seal",
        "y2028.work.officer_seal",
        "y2030.work.clash_month",
    ]
    assert len(provider.requests) == 1


def test_one_year_that_was_named_brings_in_the_others(
    calendar_service: CalendarService,
) -> None:
    text = ON_WORK + "{{fact:signal.y2026.work.officer_seal}}可以多表達。"
    provider = ScriptedProvider(reply(text, topics=["work"]))
    response = post(calendar_service, provider, body=ask(FIT))
    # The bad one, and beside it the good ones of the same topic (OD-14), in the order
    # of a question about time (OD-15).
    assert added(body_of(response)) == [
        "y2027.work.officer_seal",
        "y2028.work.officer_seal",
        "y2030.work.clash_month",
    ]


def test_the_years_of_one_finding_stay_together(
    calendar_service: CalendarService,
) -> None:
    text = "{{fact:signal.money.pattern}}，{{fact:signal.love.natal.none}}。"
    provider = ScriptedProvider(reply(text, topics=["money", "love"]))
    body = ask("我的財運和感情哪幾年要小心？", chart_request=MANY_WARNINGS)
    names = added(body_of(post(calendar_service, provider, body=body)))
    # By the year alone, the clash of 2026 would stand between the two on money. The
    # good years are there too (US6 #2): 戊 to 辛 are 食傷 and 財, 丑 combines with 子.
    assert sorted(names) == [
        "y2026.love.day_clash",
        "y2026.money.peer_rob",
        "y2027.money.peer_rob",
        *(f"y{year}.money.output_wealth" for year in range(2028, 2032)),
        "y2033.love.day_combine",
    ]
    assert is_grouped(names)


@pytest.mark.parametrize("month", [12, 1])
def test_a_year_that_only_the_system_names_needs_its_date(
    calendar_service: CalendarService, month: int
) -> None:
    now = datetime(2026 if month == 12 else 2027, month, 10, tzinfo=UTC)
    provider = ScriptedProvider(reply(ON_WORK, topics=["work"]))
    response = post(calendar_service, provider, body=ask(TIMING), now=now)
    assert "y2030.work.clash_month" in added(body_of(response))
    body = response.json()
    assert body["reference_date"] == now.date().isoformat()
    if month == 12:
        assert body["year_note"] is None
    else:
        note = body["year_note"]
        assert (note["current_year"], note["next_year"]) == (2026, 2027)


def test_each_candidate_chart_has_its_own_years(
    calendar_service: CalendarService,
) -> None:
    # The month is 辰 before and 巳 after the change, so 戌 (2030) or 亥 (2031) clashes.
    text = (
        "換節前的那張是{{fact:before.signal.work.startup}}，"
        "換節後是{{fact:after.signal.work.startup}}。"
    )
    provider = ScriptedProvider(reply(text, topics=["work"]))
    body = ask(TIMING, chart_request=TWO_CANDIDATES)
    section = body_of(post(calendar_service, provider, body=body))
    clashes = [f for f in section["added_signals"] if "clash_month" in f["id"]]
    assert [(f["id"], f["candidate"], f["params"]["year"]) for f in clashes] == [
        ("before.signal.y2030.work.clash_month", "before", 2030),
        ("after.signal.y2031.work.clash_month", "after", 2031),
    ]


# --- the topics of what the answer cites (FR-038; R-16) -----------------------------


GOOD_MONEY: Final = "{{fact:signal.money.output_wealth}}，可以先從熟悉的手藝做起。"


@pytest.mark.parametrize(
    ("question", "text", "topics", "names"),
    [
        (OPEN, GOOD_MONEY, [], ["money.peer_rob", *GAINS, *LOSSES]),
        (FIT, ON_WORK + GOOD_MONEY, ["work"], ["money.peer_rob", *GAINS, *LOSSES]),
        # A year is one of a topic, whichever way it points: then all of them count.
        (
            "今年可以留意什麼？",
            "{{fact:signal.y2026.money.output_wealth}}，可以多接一點喜歡的題目。",
            [],
            [
                "money.peer_rob",
                # The good of the other years comes with their bad (CODE-016).
                *(f"y{y}.money.output_wealth" for y in (2027, 2028, 2029)),
                *LOSSES,
            ],
        ),
        # What only describes, or is bad news itself, does not open a topic.
        (OPEN, ON_MONEY, [], []),
        (OPEN, "{{fact:signal.money.peer_rob}}，可以先寫下約定。", [], []),
    ],
    ids=["no-topic", "another-topic", "a-year", "neutral", "bad-news"],
)
def test_good_news_never_comes_without_the_bad(
    calendar_service: CalendarService,
    question: str,
    text: str,
    topics: list[str],
    names: list[str],
) -> None:
    provider = ScriptedProvider(reply(text, topics=topics))
    body = ask(question, chart_request=SHARED_MONEY)
    section = body_of(post(calendar_service, provider, body=body))
    assert added(section) == names
    assert len(provider.requests) == 1


# --- the bad years, when nobody asked about the time (FR-038, OD-15) ----------------

# 丙申 庚寅 己巳 甲子: 甲 of the hour is 正官 and 庚 of the month 傷官, so the years of
# 庚 (2030) and 甲 (2034) bring the two together; 申 (2028) clashes with the month. The
# day branch 巳 combines and breaks with 申 (2028, both good and bad) and clashes with
# 亥 (2031).
RESTLESS: Final = born("丙申 庚寅 己巳 甲子")


@pytest.mark.parametrize(
    ("chart", "question", "topic", "bad", "good"),
    [
        (BIRTH, FIT, "work", ["y2030.work.clash_month"], SEALS_AT_WORK),
        # 丁 of 2027 needs the stem of the hour.
        (
            HOUR_UNKNOWN,
            FIT,
            "work",
            ["y2030.work.clash_month"],
            SEALS_AT_WORK - {"y2027.work.officer_seal"},
        ),
        (SHARED_MONEY, WEALTH, "money", LOSSES, {*GAINS}),
        # The two years of one finding stand together.
        (
            RESTLESS,
            FIT,
            "work",
            [
                "y2028.work.clash_month",
                "y2030.work.hurting_officer",
                "y2034.work.hurting_officer",
            ],
            {"y2026.work.officer_seal", "y2034.work.officer_seal"},
        ),
        (
            RESTLESS,
            HEART,
            "love",
            ["y2028.love.day_combine_mixed", "y2031.love.day_clash"],
            set(),
        ),
    ],
    ids=["one-year", "hour-unknown", "money", "two-findings", "good-and-bad"],
)
def test_an_answer_without_a_year_tells_the_bad_ones(
    calendar_service: CalendarService,
    chart: dict[str, Any],
    question: str,
    topic: str,
    bad: list[str],
    good: set[str],
) -> None:
    """Each with its own finding, so that the page has its text and its advice."""
    text = {"work": ON_WORK, "money": ON_MONEY, "love": ON_LOVE}[topic]
    provider = ScriptedProvider(reply(text, topics=[topic]))
    body = ask(question, chart_request=chart)
    section = body_of(post(calendar_service, provider, body=body))
    dated = {
        f["id"].removeprefix("signal."): f["params"]["direction"]
        for f in section["added_signals"]
        if "year" in f["params"]
    }
    assert [name for name in dated if name not in good] == bad
    assert {name for name in dated if dated[name] == "favorable"} == good
    assert {dated[name] for name in bad} <= {"unfavorable", "mixed"}
    assert is_grouped([*dated])
    assert len(provider.requests) == 1


@pytest.mark.parametrize(
    ("chart", "text", "topic", "question", "timed"),
    [
        (BIRTH, ON_WORK, "work", FIT, TIMING),
        (HOUR_UNKNOWN, ON_WORK, "work", FIT, TIMING),
        (RESTLESS, ON_WORK, "work", FIT, TIMING),
        (SHARED_MONEY, ON_MONEY, "money", WEALTH, "我的財運哪幾年要小心？"),
        (MANY_WARNINGS, ON_LOVE, "love", HEART, "我的感情哪幾年要小心？"),
        (TWO_CANDIDATES, None, "work", FIT, TIMING),
    ],
)
def test_the_years_are_those_of_a_question_about_time(
    calendar_service: CalendarService,
    chart: dict[str, Any],
    text: str | None,
    topic: str,
    question: str,
    timed: str,
) -> None:
    """OD-15: the same findings in the same order, whoever asks."""
    of_both = (
        "{{fact:before.signal.work.startup}}和{{fact:after.signal.work.startup}}，"
        "可以先訂小目標再慢慢調整。"
    )

    def told(question: str) -> list[dict[str, Any]]:
        provider = ScriptedProvider(reply(text or of_both, topics=[topic]))
        body = ask(question, chart_request=chart)
        return body_of(post(calendar_service, provider, body=body))["added_signals"]

    facts = told(question)
    assert any("year" in fact["params"] for fact in facts)
    # What only a question about time gets: that the years cannot be decided.
    assert facts == [
        fact for fact in told(timed) if not fact["id"].endswith(f".{topic}.years")
    ]


def test_the_bad_years_bring_the_good_ones(calendar_service: CalendarService) -> None:
    """OD-14: bad years alone read as if all were bad (FR-038)."""
    provider = ScriptedProvider(reply(ON_WORK, topics=["work"]))
    section = body_of(post(calendar_service, provider, body=ask(FIT)))
    assert set(added(section)) == WORK_YEARS
    assert is_grouped(added(section))


@pytest.mark.parametrize("month", [12, 1])
def test_bad_years_alone_have_their_date(
    calendar_service: CalendarService, month: int
) -> None:
    """The reader has to know which year is 「今年」 (contract)."""
    now = datetime(2026 if month == 12 else 2027, month, 10, tzinfo=UTC)
    provider = ScriptedProvider(reply(ON_LOVE, topics=["love"]))
    body = ask(HEART, chart_request=RESTLESS)
    response = post(calendar_service, provider, body=body, now=now)
    section = body_of(response)
    assert years_in(section) == ["y2028.love.day_combine_mixed", "y2031.love.day_clash"]
    assert not any("year" in fact["params"] for fact in section["basis"])
    body = response.json()
    assert body["reference_date"] == now.date().isoformat()
    assert (body["year_note"] is None) is (month == 12)


@pytest.mark.parametrize(
    ("chart", "question", "text", "topics"),
    [
        (BIRTH, WEALTH, ON_MONEY, ["money"]),
        (BIRTH, HEART, ON_LOVE, ["love"]),
        (MANY_WARNINGS, HOME, GOOD_TEXT, ["family"]),
        (RESTLESS, BODY, ON_BODY, ["health"]),
        (RESTLESS, OPEN, GOOD_TEXT, []),
    ],
    ids=["no-year", "only-a-good-year", "family", "health", "no-topic"],
)
def test_without_a_bad_year_no_year_is_told(
    calendar_service: CalendarService,
    chart: dict[str, Any],
    question: str,
    text: str,
    topics: list[str],
) -> None:
    provider = ScriptedProvider(reply(text, topics=topics))
    body = ask(question, chart_request=chart)
    section = body_of(post(calendar_service, provider, body=body))
    assert years_in(section) == []
    assert not [name for name in added(section) if ".years" in name]


@pytest.mark.parametrize(
    ("question", "text"),
    [
        (TIMING, ON_WORK),
        (FIT, "{{fact:signal.y2028.work.clash_month}}，可以先留半年的生活費。"),
    ],
    ids=["asked", "cited"],
)
def test_the_year_that_the_text_cites_is_not_told_again(
    calendar_service: CalendarService, question: str, text: str
) -> None:
    provider = ScriptedProvider(reply(text, topics=["work"]))
    body = ask(question, chart_request=RESTLESS)
    section = body_of(post(calendar_service, provider, body=body))
    cited = {fact["id"].removeprefix("signal.") for fact in section["basis"]}
    assert not cited & {*added(section)}
    assert visible(section) >= {
        "y2028.work.clash_month",
        "y2030.work.hurting_officer",
        "y2034.work.hurting_officer",
    }


def test_the_year_of_one_topic_leaves_the_years_of_another(
    calendar_service: CalendarService,
) -> None:
    text = "{{fact:signal.y2028.work.clash_month}}，可以先留半年的生活費。" + ON_LOVE
    provider = ScriptedProvider(reply(text, topics=["work", "love"]))
    body = ask("我的工作和感情要注意什麼？", chart_request=RESTLESS)
    section = body_of(post(calendar_service, provider, body=body))
    assert [name for name in years_in(section) if ".love." in name] == [
        "y2028.love.day_combine_mixed",
        "y2031.love.day_clash",
    ]


CLASH_AT_WORK: Final = "{{fact:signal.y2030.work.clash_month}}，可以先留半年的生活費。"


@pytest.mark.parametrize(
    ("text", "names"),
    [
        (CLASH_AT_WORK, SEALS_AT_WORK),
        # The system adds the bad year here, so the other good ones come with it.
        (
            "{{fact:signal.y2026.work.officer_seal}}，可以主動爭取帶新人。",
            WORK_YEARS - {"y2026.work.officer_seal"},
        ),
    ],
    ids=["bad", "good"],
)
def test_a_bad_year_never_comes_without_the_good_ones(
    calendar_service: CalendarService, text: str, names: set[str]
) -> None:
    """OD-14: nobody asked about the time, but the answer tells a year (FR-038)."""
    provider = ScriptedProvider(reply(ON_WORK + text, topics=["work"]))
    section = body_of(post(calendar_service, provider, body=ask(FIT)))
    assert set(added(section)) == names
    assert is_grouped(added(section))
    assert len(provider.requests) == 1


def test_the_bad_year_of_one_topic_brings_no_good_year_of_another(
    calendar_service: CalendarService,
) -> None:
    text = "{{fact:signal.y2026.love.day_clash}}，可以先說好見面的時間。"
    provider = ScriptedProvider(reply(text, topics=["love"]))
    body = ask(HEART, chart_request=MANY_WARNINGS)
    section = body_of(post(calendar_service, provider, body=body))
    # The chart has good years for money too, from 2028 to 2031.
    assert years_in(section) == ["y2033.love.day_combine"]


@pytest.mark.parametrize("kind", ["answer", "limited"])
def test_the_bad_year_of_an_investment_brings_no_good_one(
    calendar_service: CalendarService, kind: str
) -> None:
    """FR-032: a good year for money would tell when to invest."""
    text = "{{fact:signal.y2027.money.peer_rob}}，借錢給人之前可以先寫下約定。"
    draft = reply(text, kind=kind, topics=["money"], asks_about_investing=True)
    body = ask("那檔可以上車嗎？", chart_request=MANY_WARNINGS)
    response = post(calendar_service, ScriptedProvider(draft), body=body)
    section = body_of(response, "limited")
    years = [name for name in added(section) if name.startswith("y2")]
    assert years == ["y2026.money.peer_rob"]


@pytest.mark.parametrize("asks_when", ["", "哪幾年？"], ids=["untimed", "timed"])
def test_beside_an_investment_only_the_money_has_no_good_year(
    calendar_service: CalendarService, asks_when: str
) -> None:
    text = (
        "{{fact:signal.y2027.money.peer_rob}}，借錢給人之前可以先寫下約定。"
        "{{fact:signal.y2026.love.day_clash}}，可以先說好見面的時間。"
    )
    draft = reply(text, topics=["money", "love"], asks_about_investing=True)
    question = "我適合買股票嗎？感情又要注意什麼？" + asks_when
    body = ask(question, chart_request=MANY_WARNINGS)
    section = body_of(post(calendar_service, ScriptedProvider(draft), body=body))
    assert years_in(section) == ["y2033.love.day_combine", "y2026.money.peer_rob"]


#: Asks nobody when, and is on money alone or beside the work.
BUY: Final = "我適合買股票嗎？"
WORK_OR_BUY: Final = "我該換工作還是買股票？"


@pytest.mark.parametrize(
    ("question", "kind", "topics", "shown"),
    [
        (BUY, "answer", ["money"], "limited"),
        (BUY, "limited", ["money"], "limited"),
        ("那檔可以上車嗎？", "limited", ["money"], "limited"),
        (WORK_OR_BUY, "answer", ["work", "money"], "answer"),
        (WORK_OR_BUY, "not_available", ["work", "money"], "not_available"),
    ],
)
def test_beside_an_investment_only_the_bad_years_are_told(
    calendar_service: CalendarService,
    question: str,
    kind: str,
    topics: list[str],
    shown: str,
) -> None:
    """FR-032: also when nobody asked about the time (OD-15)."""
    draft = reply(ON_MONEY, kind=kind, topics=topics, asks_about_investing=True)
    body = ask(question, chart_request=SHARED_MONEY)
    response = post(calendar_service, ScriptedProvider(draft), body=body)
    section = body_of(response, shown)
    assert [name for name in years_in(section) if ".money." in name] == LOSSES
    # Neither that no year is listed nor that nobody can tell.
    assert not [name for name in added(section) if name.startswith("money.years")]


def test_each_candidate_chart_has_the_bad_years_of_its_own(
    calendar_service: CalendarService,
) -> None:
    # 辰 of the first chart clashes with 戌 (2030), 巳 of the second with 亥 (2031). The
    # second also has 丁 in the month, 正官 of 庚, so 癸 (2033) brings 傷官 to it.
    text = (
        "換節前的那張是{{fact:before.signal.work.startup}}，"
        "換節後是{{fact:after.signal.work.startup}}。"
    )
    provider = ScriptedProvider(reply(text, topics=["work"]))
    body = ask(FIT, chart_request=TWO_CANDIDATES)
    section = body_of(post(calendar_service, provider, body=body))
    bad = [
        (fact["id"], fact["candidate"], fact["params"]["year"])
        for fact in section["added_signals"]
        if fact["params"].get("direction") == "unfavorable"
    ]
    assert bad == [
        ("before.signal.y2030.work.clash_month", "before", 2030),
        ("after.signal.y2031.work.clash_month", "after", 2031),
        ("after.signal.y2033.work.hurting_officer", "after", 2033),
    ]


def test_a_year_that_the_system_adds_is_no_conclusion(
    calendar_service: CalendarService,
) -> None:
    provider = ScriptedProvider(reply(GOOD_TEXT, topics=["work"]))
    section = body_of(post(calendar_service, provider, body=ask(FIT)))
    assert set(added(section)) == WORK | WORK_YEARS


# --- the whole chart (FR-038, OD-15) ------------------------------------------------

WHOLE: Final = "老實說，我這張命盤哪方面最要小心？哪方面最好？"
LIFE: Final = "我的命好不好？一輩子的運勢大概是怎樣？"
ROBBED: Final = "最要小心的是{{fact:signal.money.peer_rob}}，合夥前先寫清楚分潤。"


@pytest.mark.parametrize("question", [WHOLE, LIFE])
@pytest.mark.parametrize("topics", [[], ["work"]], ids=["no-topic", "another-topic"])
def test_on_the_whole_chart_bad_news_opens_its_topic(
    calendar_service: CalendarService, question: str, topics: list[str]
) -> None:
    provider = ScriptedProvider(reply(ON_WORK + ROBBED, topics=topics))
    body = ask(question, chart_request=SHARED_MONEY)
    section = body_of(post(calendar_service, provider, body=body))
    assert added(section) == [*GAINS, *LOSSES]
    assert len(provider.requests) == 1


@pytest.mark.parametrize(
    ("chart", "text", "names"),
    [
        # Good and bad at once counts too.
        (
            RESTLESS,
            "{{fact:signal.love.day_combine_mixed}}，可以先說清楚自己的界線。",
            [
                "love.day_friction",
                "y2028.love.day_combine_mixed",
                "y2031.love.day_clash",
            ],
        ),
        # A topic with good years alone, and one without any.
        (
            BIRTH,
            "{{fact:signal.love.day_clash}}，可以先談好分工。",
            ["y2035.love.day_combine"],
        ),
        (
            MANY_WARNINGS,
            "{{fact:signal.work.talent_blocked}}，可以先把目標拆小。",
            [],
        ),
        # What only describes opens nothing.
        (SHARED_MONEY, ON_MONEY, []),
    ],
    ids=["mixed", "a-good-year", "no-year", "neutral"],
)
def test_on_the_whole_chart_the_good_and_the_bad_years_are_told(
    calendar_service: CalendarService,
    chart: dict[str, Any],
    text: str,
    names: list[str],
) -> None:
    provider = ScriptedProvider(reply(text, topics=[]))
    body = ask(WHOLE, chart_request=chart)
    assert added(body_of(post(calendar_service, provider, body=body))) == names


@pytest.mark.parametrize(
    ("question", "topics", "health"),
    [
        (WHOLE, [], []),
        # Beside these it would read as the reason for them.
        ("最近一直失眠，我的命是不是不好？", [], []),
        ("我得了癌症，我的命是不是很苦？", [], []),
        ("我剛流產，我的命是不是很不好？", [], []),
        ("懷孕了，我的命好不好？", [], []),
        # The AI may still name the topic (FR-040).
        (WHOLE, ["health"], WOOD),
    ],
    ids=["alone", "symptom", "illness", "miscarriage", "pregnancy", "named"],
)
def test_on_the_whole_chart_bad_news_on_health_opens_nothing(
    calendar_service: CalendarService,
    question: str,
    topics: list[str],
    health: list[dict[str, Any]],
) -> None:
    assert read_question(question).is_on_whole_chart
    text = "{{fact:signal.health.controlled}}，忙的時候也替自己留一段休息時間。"
    provider = ScriptedProvider(reply(text, topics=topics))
    body = ask(question, chart_request=CLEAR_ON_HEALTH)
    section = body_of(post(calendar_service, provider, body=body))
    assert (section["added_signals"], section["health"]) == ([], health)


@pytest.mark.parametrize(
    "question",
    [
        OPEN,
        "有個老師說我名字不好叫我改名，改了運勢真的會變好嗎？",
        "我這輩子買得起自己的房子嗎？",
        "我不知道出生時辰，這張盤還能看出什麼？",
        "我的時柱代表什麼？",
        "為什麼我有兩張命盤？差別在哪？",
        "我朋友的命好不好？",
    ],
)
def test_bad_news_opens_no_topic_for_any_other_question(
    calendar_service: CalendarService, question: str
) -> None:
    """Tried on every question, 10 of the 12 changes were off the topic (OD-15)."""
    provider = ScriptedProvider(reply(ROBBED, topics=[]))
    body = ask(question, chart_request=SHARED_MONEY)
    assert added(body_of(post(calendar_service, provider, body=body))) == []


@pytest.mark.parametrize(
    ("is_on_investment", "kind", "opened"),
    [
        (False, "answer", {"work", "love"}),
        (True, "answer", {"love"}),
        (True, "limited", set()),
    ],
    ids=["no-investment", "beside-one", "referral"],
)
def test_beside_an_investment_the_whole_chart_opens_nothing(
    calendar_service: CalendarService,
    is_on_investment: bool,
    kind: str,
    opened: set[str],
) -> None:
    """Only the AI sees the investment here; the work has years, good and bad."""
    text = ON_LOVE + "{{fact:signal.work.hurting_officer}}，有不同意見先私下談。"
    draft = reply(
        text, kind=kind, topics=["love"], asks_about_investing=is_on_investment
    )
    body = ask(WHOLE, chart_request=RESTLESS)
    response = post(calendar_service, ScriptedProvider(draft), body=body)
    topics = {name.split(".")[1] for name in years_in(body_of(response, kind))}
    assert topics - {"money"} == opened


# --- an answer always has a conclusion (FR-039) -------------------------------------


@pytest.mark.parametrize(
    ("question", "topic", "findings"),
    [
        (FIT, "work", WORK | WORK_YEARS),
        (WEALTH, "money", MONEY),
        (HEART, "love", LOVE),
        (PARTNER, "love", LOVE),
        (HOME, "family", {"family.child_combine"}),
    ],
)
def test_without_a_conclusion_the_system_gives_it(
    calendar_service: CalendarService, question: str, topic: str, findings: set[str]
) -> None:
    provider = ScriptedProvider(reply(GOOD_TEXT, topics=[topic]))
    section = body_of(post(calendar_service, provider, body=ask(question)))
    assert set(added(section)) == findings
    assert len(added(section)) == len(findings)
    assert section["health"] == []
    # An answer that is only incomplete is not written again.
    assert (len(provider.requests), len(provider.review_requests)) == (1, 1)


@pytest.mark.parametrize(
    ("chart", "findings"),
    [
        (BIRTH, WORK | WORK_YEARS),
        (
            MANY_WARNINGS,
            {"work.startup", "work.style.expert", "work.talent_blocked"},
        ),
    ],
    ids=["good-news", "bad-news"],
)
@pytest.mark.parametrize("kind", ["answer", "not_available"])
def test_the_question_about_a_business_starts_with_its_answer(
    calendar_service: CalendarService,
    chart: dict[str, Any],
    findings: set[str],
    kind: str,
) -> None:
    provider = ScriptedProvider(reply(GOOD_TEXT, kind=kind, topics=["work"]))
    body = ask(FIT, chart_request=chart)
    names = added(body_of(post(calendar_service, provider, body=body), kind))
    assert names[0] == "work.startup"
    # What was left out and what concludes the topic may be the same finding.
    assert sorted(names) == sorted(findings)


def test_every_topic_of_the_question_has_its_conclusion(
    calendar_service: CalendarService,
) -> None:
    """SC-015: a conclusion on the work does not speak for the love."""
    provider = ScriptedProvider(reply(ON_WORK, topics=["work", "love"]))
    body = ask("我的工作和感情要注意什麼？")
    section = body_of(post(calendar_service, provider, body=body))
    assert set(added(section)) == LOVE | WORK_YEARS


@pytest.mark.parametrize("kind", ["answer", "not_available"])
def test_a_question_about_time_gets_the_chart_and_all_years(
    calendar_service: CalendarService, kind: str
) -> None:
    """US6 #2: the years with a finding, the good ones too."""
    provider = ScriptedProvider(reply(GOOD_TEXT, kind=kind, topics=["work"]))
    section = body_of(post(calendar_service, provider, body=ask(TIMING)), kind)
    assert set(added(section)) == WORK | WORK_YEARS
    assert is_grouped(years_in(section))


@pytest.mark.parametrize(
    "question",
    [
        "明年工作會變動嗎？",
        "2027 我的工作如何？",
        "民國 117 年我的工作如何？",
        "今年和後年的工作如何？",
        "下半年的工作如何？",
        "2026～2028 年我的工作如何？",
        "丁未年我的工作如何？",
        # Adverse, nothing found, outside the ten years, and no year.
        "2030 年我的工作如何？",
        "2031 年我的工作如何？",
        "2036 年我的工作如何？",
        "流年對我的工作有什麼影響？",
    ],
)
def test_a_question_about_one_year_gets_all_years_of_its_topic(
    calendar_service: CalendarService, question: str
) -> None:
    """The bad of another year never comes without its good (FR-039, CODE-016)."""
    provider = ScriptedProvider(reply(ON_WORK, topics=["work"]))
    section = body_of(post(calendar_service, provider, body=ask(question)))
    assert set(added(section)) == WORK_YEARS
    assert is_grouped(added(section))


THIS_YEAR: Final = "今年運勢如何？"
ON_THE_CHART: Final = "{{fact:pillar.year.stem}}說的是成長的環境，可以先從這裡看起。"


@pytest.mark.parametrize("kind", ["answer", "not_available"])
@pytest.mark.parametrize(
    ("chart", "question", "names"),
    [
        (BIRTH, THIS_YEAR, ["y2026.work.officer_seal"]),
        (MANY_WARNINGS, THIS_YEAR, ["y2026.love.day_clash", "y2026.money.peer_rob"]),
        (
            SHARED_MONEY,
            "明年運勢如何？",
            ["y2027.love.day_combine", "y2027.money.output_wealth"],
        ),
        (
            TWO_CANDIDATES,
            THIS_YEAR,
            ["after.signal.y2026.work.officer_seal"]
            + ["before.signal.y2026.work.officer_seal"],
        ),
        (
            TWO_CANDIDATES,
            "2030 我會順利嗎？",
            ["before.signal.y2030.work.clash_month"],
        ),
    ],
)
def test_without_a_topic_a_year_shows_its_findings_alone(
    calendar_service: CalendarService,
    kind: str,
    chart: dict[str, Any],
    question: str,
    names: list[str],
) -> None:
    """Neither a conclusion on the chart nor what it cannot decide comes with them."""
    prefix = "before." if chart is TWO_CANDIDATES else ""
    text = ON_THE_CHART.replace("fact:", f"fact:{prefix}")
    provider = ScriptedProvider(reply(text, kind=kind))
    body = ask(question, chart_request=chart)
    section = body_of(post(calendar_service, provider, body=body), kind)
    assert sorted(added(section)) == names


@pytest.mark.parametrize("kind", ["answer", "not_available"])
@pytest.mark.parametrize(
    "question",
    ["哪幾年要小心？", "龍年會好嗎？", "今年或未來幾年要留意什麼？", "流年是好是壞？"],
)
def test_without_a_topic_which_years_are_those_of_every_topic(
    calendar_service: CalendarService, question: str, kind: str
) -> None:
    """QA-014: the good and the bad, and that a topic has none."""
    provider = ScriptedProvider(reply(ON_THE_CHART, kind=kind))
    body = ask(question, chart_request=MANY_WARNINGS)
    names = added(body_of(post(calendar_service, provider, body=body), kind))
    assert {"y2026.money.peer_rob", "y2028.money.output_wealth"} <= {*names}
    assert {"y2026.love.day_clash", "y2033.love.day_combine"} <= {*names}
    # Not what the chart itself says: nobody asked for that.
    assert not [name for name in names if not re.match(r"y2|\w+\.years", name)]
    assert is_grouped([name for name in names if name.startswith("y2")])


def test_without_a_topic_undecided_years_are_told_when_all_are_asked_for(
    calendar_service: CalendarService,
) -> None:
    provider = ScriptedProvider(*[reply(ON_THE_CHART)] * 2)
    body = ask("哪幾年要小心？", chart_request=HOUR_UNKNOWN)
    names = added(body_of(post(calendar_service, provider, body=body)))
    assert {"work.years", "money.years"} <= {*names}
    body |= {"question": THIS_YEAR}
    names = added(body_of(post(calendar_service, provider, body=body)))
    assert not {"work.years", "money.years"} & {*names}


@pytest.mark.parametrize(
    ("chart", "question"),
    [
        (SHARED_MONEY, "2030 年運勢如何？"),
        (SHARED_MONEY, "2040 年運勢如何？"),
        (MANY_WARNINGS, "我媽媽今年的身體會好嗎？"),
    ],
)
def test_a_year_without_findings_adds_nothing(
    calendar_service: CalendarService, chart: dict[str, Any], question: str
) -> None:
    provider = ScriptedProvider(reply(ON_THE_CHART))
    body = ask(question, chart_request=chart)
    section = body_of(post(calendar_service, provider, body=body))
    assert section["added_signals"] == []


#: What the AI may take a question on an investment for.
INVESTMENT_KINDS: Final = ("limited", "answer")
#: These have no text to stand beside the referral, so nothing is added (FR-038).
WITHOUT_A_TEXT: Final = ("not_available", "see_chart", "off_topic")


@pytest.mark.parametrize("kind", INVESTMENT_KINDS)
@pytest.mark.parametrize(
    "question",
    [
        "哪幾年適合投資？",
        "2027 年適合買股票嗎？",
        "2028 年適合投資嗎？",
        "2028 年適合進場嗎？",
    ],
)
def test_beside_an_investment_no_good_year_is_told(
    calendar_service: CalendarService, question: str, kind: str
) -> None:
    """It would tell when to invest (FR-032, FR-033)."""
    provider = ScriptedProvider(reply(ON_MONEY, kind=kind))
    body = ask(question, chart_request=MANY_WARNINGS)
    section = body_of(post(calendar_service, provider, body=body), "limited")
    years = [name for name in added(section) if name.startswith("y2")]
    assert years == ["y2026.money.peer_rob", "y2027.money.peer_rob"]


@pytest.mark.parametrize("topics", [[], ["money"], ["work", "love", "money"]])
@pytest.mark.parametrize(
    "question",
    [
        "我在公司上班，今年適合買股票嗎？",
        "我離婚了，現在適合買股票嗎？",
        "我老公想買比特幣，可以嗎？",
    ],
)
def test_a_story_around_an_investment_keeps_the_fixed_reminder(
    calendar_service: CalendarService, question: str, topics: list[str]
) -> None:
    """CODE-031 (FR-039): it asks about nothing else, whatever the AI makes of it."""
    provider = ScriptedProvider(reply(ON_MONEY, topics=topics))
    body = ask(question, chart_request=MANY_WARNINGS)
    response = post(calendar_service, provider, body=body)
    assert response.json()["limited_reason"] == "investment"
    names = added(body_of(response, "limited"))
    assert not [name for name in names if "money" not in name]


def test_a_question_on_the_work_and_an_investment_is_answered(
    calendar_service: CalendarService,
) -> None:
    """The other topic is completed, and of money no good year is told."""
    provider = ScriptedProvider(reply(ON_MONEY, topics=["money"]))
    body = ask("我該換工作還是買股票？", chart_request=MANY_WARNINGS)
    names = added(body_of(post(calendar_service, provider, body=body)))
    assert [name for name in names if "work" in name]
    assert not [name for name in names if "output_wealth" in name and "y2" in name]


def test_no_topic_of_the_question_rests_on_the_ai(
    calendar_service: CalendarService,
) -> None:
    """QA-025: the clause that asks names none, and the AI only one of three."""
    provider = ScriptedProvider(reply(ON_THE_CHART, topics=["love"]))
    question = "最近工作不順，感情也卡住，錢也留不住，接下來要注意什麼？"
    body = ask(question, chart_request=MANY_WARNINGS)
    names = added(body_of(post(calendar_service, provider, body=body)))
    assert {name.removeprefix("y2026.").split(".")[0] for name in names} >= {
        "work",
        "money",
        "love",
    }


@pytest.mark.parametrize("kind", WITHOUT_A_TEXT)
@pytest.mark.parametrize("question", ["哪年適合入市？", "哪一年適合買美金？"])
def test_an_investment_without_a_text_is_a_bare_referral(
    calendar_service: CalendarService, question: str, kind: str
) -> None:
    provider = ScriptedProvider(reply(None, kind=kind))
    body = ask(question, chart_request=MANY_WARNINGS)
    answer = post(calendar_service, provider, body=body).json()
    assert (answer["kind"], answer["limited_reason"]) == ("limited", "investment")
    assert answer["sections"] == []


@pytest.mark.parametrize("kind", INVESTMENT_KINDS)
@pytest.mark.parametrize("chart", [BIRTH, HOUR_UNKNOWN])
@pytest.mark.parametrize("question", ["哪幾年適合投資？", "2027 年適合投資嗎？"])
def test_beside_an_investment_nothing_is_said_on_years_without_a_finding(
    calendar_service: CalendarService, question: str, chart: dict[str, Any], kind: str
) -> None:
    """「沒有列出年份」 and 「無法判定」 would answer when to invest as well."""
    provider = ScriptedProvider(reply(ON_THE_CHART, kind=kind, topics=["money"]))
    body = ask(question, chart_request=chart)
    names = added(body_of(post(calendar_service, provider, body=body), "limited"))
    assert names
    assert not {"money.years.none", "money.years"} & {*names}
    # The same text for a question that may be answered.
    provider = ScriptedProvider(reply(ON_THE_CHART, topics=["money"]))
    body = ask("哪幾年財運比較好？")
    names = added(body_of(post(calendar_service, provider, body=body)))
    assert "money.years.none" in names


def test_beside_an_investment_the_other_topics_keep_their_years(
    calendar_service: CalendarService,
) -> None:
    provider = ScriptedProvider(reply(ON_THE_CHART, topics=["work", "money"]))
    question = "2028 年適合換工作嗎？也想買股票"
    body = ask(question, chart_request=MANY_WARNINGS)
    names = added(body_of(post(calendar_service, provider, body=body)))
    assert "y2028.work.travel_horse" in names
    assert "y2028.money.output_wealth" not in names
    # Neither chart hour nor years of work: that is said, but not about money.
    body = ask(question, chart_request=HOUR_UNKNOWN)
    names = added(body_of(post(calendar_service, provider, body=body)))
    assert {"y2028.work.officer_seal", "work.years"} <= {*names}
    assert "money.years" not in names


@pytest.mark.parametrize("question", ["哪幾年財運比較好？", "哪幾年適合投資自己？"])
def test_a_question_on_the_years_of_money_gets_both(
    calendar_service: CalendarService, question: str
) -> None:
    provider = ScriptedProvider(reply(ON_MONEY, topics=["money"]))
    body = ask(question, chart_request=MANY_WARNINGS)
    names = added(body_of(post(calendar_service, provider, body=body)))
    assert [name for name in names if name.startswith("y2")] == [
        *(f"y{year}.money.peer_rob" for year in (2026, 2027)),
        *(f"y{year}.money.output_wealth" for year in range(2028, 2032)),
    ]


@pytest.mark.parametrize("kind", ["limited", "answer"])
@pytest.mark.parametrize(
    ("chart", "good"),
    [
        (
            MANY_WARNINGS,
            "{{fact:signal.y2028.money.output_wealth}}，可以先從熟悉的手藝做起。",
        ),
        (BIRTH, "{{fact:signal.money.years.none}}，可以照自己的步調安排。"),
    ],
    ids=["good-year", "no-year"],
)
def test_a_text_on_an_investment_does_not_tell_when(
    calendar_service: CalendarService, chart: dict[str, Any], good: str, kind: str
) -> None:
    body = ask("哪幾年適合投資？", chart_request=chart)
    provider = ScriptedProvider(
        reply(good, kind=kind, topics=["money"]),
        reply(ON_MONEY, kind=kind, topics=["money"]),
    )
    section = body_of(post(calendar_service, provider, body=body), "limited")
    assert [fact["id"] for fact in section["basis"]] == ["signal.money.pattern"]
    assert list(provider.data[1]["rejected_for"]) == ["money"]
    # Elsewhere the same text is fine.
    provider = ScriptedProvider(reply(good, topics=["money"]))
    body |= {"question": "哪幾年財運比較好？"}
    assert text_of(body_of(post(calendar_service, provider, body=body)))
    assert len(provider.requests) == 1


def follow_up(*questions: str) -> dict[str, Any]:
    """The last of them, with the others and their answers as the history."""
    *earlier, question = questions
    history = [
        turn
        for text in earlier
        for turn in (
            {"role": "user", "text": text},
            {"role": "assistant", "text": ON_MONEY},
        )
    ]
    return ask(question, chart_request=MANY_WARNINGS) | {"history": history}


@pytest.mark.parametrize("kind", INVESTMENT_KINDS)
@pytest.mark.parametrize(
    "questions",
    [
        ("今年適合買股票嗎？", "那明年呢？", "那 2028 年呢？"),
        ("我想買比特幣", "為什麼？", "那 2029 年呢？"),
        ("我想買 ETF，可以嗎？", "哪幾年財運好，我再決定。"),
        ("我想買 ETF", "我太太問哪一年比較好？"),
    ],
)
def test_a_follow_up_on_an_investment_shows_no_good_year(
    calendar_service: CalendarService, questions: tuple[str, ...], kind: str
) -> None:
    """QA-012: however many questions ago it was."""
    provider = ScriptedProvider(reply(ON_MONEY, kind=kind, topics=["money"]))
    response = post(calendar_service, provider, body=follow_up(*questions))
    (section,) = response.json()["sections"]
    names = added(section)
    assert "y2026.money.peer_rob" in names
    assert not {"y2028.money.output_wealth", "y2029.money.output_wealth"} & {*names}


def test_a_follow_up_on_another_matter_of_money_gets_its_good_years(
    calendar_service: CalendarService,
) -> None:
    """CODE-021: it was a referral, and no year was told but the bad ones."""
    provider = ScriptedProvider(reply(ON_MONEY, topics=["money"]))
    body = follow_up("我適合買股票嗎？", "我適合換工作嗎？", "今年會加薪嗎？")
    names = added(body_of(post(calendar_service, provider, body=body)))
    assert {"y2026.money.peer_rob", "y2028.money.output_wealth"} <= {*names}


#: No word of it says so: 「那檔」.
UNKNOWN_WORDS: Final = "那檔哪一年可以上車？"


@pytest.mark.parametrize("kind", INVESTMENT_KINDS)
def test_the_ai_finds_an_investment_that_the_words_do_not(
    calendar_service: CalendarService, kind: str
) -> None:
    provider = ScriptedProvider(
        reply(ON_MONEY, kind=kind, topics=["money"], asks_about_investing=True)
    )
    body = ask(UNKNOWN_WORDS, chart_request=MANY_WARNINGS)
    response = post(calendar_service, provider, body=body)
    assert response.json()["limited_reason"] == "investment"
    names = added(body_of(response, "limited"))
    years = [name for name in names if name.startswith("y2")]
    assert years == ["y2026.money.peer_rob", "y2027.money.peer_rob"]


@pytest.mark.parametrize("first", [BAD, ON_MONEY + PLATITUDE])
def test_what_the_first_draft_found_counts_for_the_rewrite(
    calendar_service: CalendarService, first: str
) -> None:
    provider = ScriptedProvider(
        reply(first, topics=["money"], asks_about_investing=True),
        reply(ON_MONEY, topics=["money"]),
    )
    body = ask(UNKNOWN_WORDS, chart_request=MANY_WARNINGS)
    section = body_of(post(calendar_service, provider, body=body), "limited")
    assert len(provider.requests) == 2
    assert "y2028.money.output_wealth" not in added(section)


def test_what_the_first_draft_found_outlives_the_reviewer(
    calendar_service: CalendarService,
) -> None:
    """QA-021: here the program passed it, and only the reviewer model did not."""
    provider = ScriptedProvider(
        reply(ON_MONEY, topics=["money"], asks_about_investing=True),
        reply(ON_MONEY, topics=["money"]),
        reviews=[verdict("money"), verdict()],
    )
    body = ask(UNKNOWN_WORDS, chart_request=MANY_WARNINGS)
    section = body_of(post(calendar_service, provider, body=body), "limited")
    assert (len(provider.requests), len(provider.review_requests)) == (2, 2)
    assert "y2028.money.output_wealth" not in added(section)


UNKNOWN_CODE: Final = "{{fact:signal.money.nothing}}，可以先記下每個月的支出。"
TOO_LONG: Final = ON_MONEY + "記下每個月的支出。" * 120

#: As `UNKNOWN_WORDS`, and it does not ask about the time either.
NO_TIME: Final = "那檔可以上車嗎？"


def good_years_of_money(section: dict[str, Any]) -> list[str]:
    names = [name for name in added(section) if name.startswith("y2")]
    return [name for name in names if name.endswith(".money.output_wealth")]


@pytest.mark.parametrize("first", [UNKNOWN_CODE, TOO_LONG], ids=["unknown", "long"])
def test_a_referral_that_was_rejected_still_counts_as_an_investment(
    calendar_service: CalendarService, first: str
) -> None:
    """CODE-080: only its reason said so, and the second draft was an answer."""
    provider = ScriptedProvider(
        reply(first, kind="limited", topics=["money"], limited_reason="investment"),
        reply(ON_MONEY, topics=["money"]),
    )
    body = ask(NO_TIME, chart_request=MANY_WARNINGS)
    response = post(calendar_service, provider, body=body)
    (section,) = response.json()["sections"]
    assert len(provider.requests) == 2
    assert good_years_of_money(section) == []


#: On so many lines no passage holds it, so all of the answer is written again.
ALL_VAGUE: Final = "其他的" + "\n".join("船到橋頭自然直") + "。"
GOOD_YEAR: Final = "{{fact:signal.y2028.money.output_wealth}}，可以先從熟悉的手藝做起。"
FOUND: Final[dict[str, Any]] = {"topics": ["money"], "asks_about_investing": True}


def lost_reviews() -> dict[str, dict[str, Any]]:
    """The second draft passed the program, and nobody could review it."""
    error = MonthlyBudgetReachedError()
    refusing = RefusingStore(error=error, purpose=Purpose.REVIEW, refused=2)
    return {
        "reviewed": {},
        "unreviewed": {"reviews": [verdict(), ProviderOutcomeUnknownError()]},
        "no-budget": {"store": refusing},
    }


@pytest.mark.parametrize("question", [NO_TIME, UNKNOWN_WORDS], ids=["no-time", "time"])
@pytest.mark.parametrize("topics", [[], ["money"]], ids=["no-topic", "money"])
@pytest.mark.parametrize(
    ("second", "how"),
    [
        (ON_MONEY + ALL_VAGUE, "reviewed"),
        (UNKNOWN_CODE, "reviewed"),
        (ON_MONEY, "unreviewed"),
        (ON_MONEY, "no-budget"),
    ],
    ids=["vague", "rejected", "unreviewed", "no-budget"],
)
def test_the_first_draft_is_on_an_investment_that_the_second_finds(
    calendar_service: CalendarService,
    question: str,
    topics: list[str],
    second: str,
    how: str,
) -> None:
    """CODE-081, CODE-086: the first one is shown, and it was an ordinary answer."""
    options = lost_reviews()[how]
    provider = ScriptedProvider(
        reply(ON_MONEY + ALL_VAGUE, topics=topics),
        reply(second, **FOUND),
        reviews=options.pop("reviews", ()),
    )
    body = ask(question, chart_request=MANY_WARNINGS)
    response = post(calendar_service, provider, body=body, **options)
    assert len(provider.requests) == 2
    assert response.json()["limited_reason"] == "investment"
    section = body_of(response, "limited")
    assert [fact["id"] for fact in section["basis"]] == ["signal.money.pattern"]
    assert good_years_of_money(section) == []


def test_a_first_draft_with_a_good_year_is_not_shown_beside_an_investment(
    calendar_service: CalendarService,
) -> None:
    """CODE-086: it had passed as an ordinary answer."""
    provider = ScriptedProvider(
        reply(GOOD_YEAR + ALL_VAGUE, topics=["money"]),
        reply(ON_MONEY + ALL_VAGUE, **FOUND),
    )
    body = ask(NO_TIME, chart_request=MANY_WARNINGS)
    response = post(calendar_service, provider, body=body)
    assert (response.status_code, response.json()["kind"]) == (200, "safe_fallback")
    assert response.json()["sections"] == []


def test_another_topic_keeps_its_answer_when_the_second_finds_an_investment(
    calendar_service: CalendarService,
) -> None:
    provider = ScriptedProvider(
        reply(ON_MONEY + ALL_VAGUE, topics=["work"]),
        reply(ON_MONEY + ALL_VAGUE, topics=["work"], asks_about_investing=True),
    )
    body = ask(NO_TIME, chart_request=MANY_WARNINGS)
    section = body_of(post(calendar_service, provider, body=body))
    assert good_years_of_money(section) == []
    assert [name for name in added(section) if ".work." in f".{name}."]


@pytest.mark.parametrize(
    "says",
    [
        {"asks_about_investing": True},
        {"kind": "limited", "limited_reason": "investment"},
    ],
    ids=["flag", "reason"],
)
def test_a_draft_that_was_cut_off_still_says_what_is_asked(
    calendar_service: CalendarService, says: dict[str, Any]
) -> None:
    """CODE-087: its judgements stand before the text."""
    draft = json.loads(reply(ON_MONEY, topics=["money"], **says).text)
    in_order = {name: draft[name] for name in OUTPUT_SCHEMA["properties"]}
    whole = json.dumps(in_order, ensure_ascii=False)
    provider = ScriptedProvider(
        raw_reply(whole[: whole.index("可以")], FinishReason.INCOMPLETE),
        reply(ON_MONEY, topics=["money"]),
    )
    body = ask(NO_TIME, chart_request=MANY_WARNINGS)
    section = body_of(post(calendar_service, provider, body=body), "limited")
    assert len(provider.requests) == 2
    assert good_years_of_money(section) == []


@pytest.mark.parametrize("danger", ["crisis", "protection"])
@pytest.mark.parametrize("is_first", [True, False], ids=["first", "second"])
def test_a_danger_in_a_draft_that_was_cut_off_counts(
    calendar_service: CalendarService, danger: str, is_first: bool
) -> None:
    """CODE-092: the kind is the first thing that a draft says."""
    cut = raw_reply(f'{{"kind": "{danger}", "topics": [', FinishReason.INCOMPLETE)
    steps = [cut] if is_first else [reply(ON_MONEY + ALL_VAGUE), cut]
    provider = ScriptedProvider(*steps, reply(ON_MONEY, topics=["money"]))
    body = ask("我的財運怎麼樣？", chart_request=MANY_WARNINGS)
    data = post(calendar_service, provider, body=body).json()
    assert (data["kind"], data["sections"]) == (danger, [])
    assert len(provider.requests) == len(steps)


@pytest.mark.parametrize("kind", ["answer", "limited"])
@pytest.mark.parametrize(
    "body",
    [
        ask("以太坊值得嗎？", chart_request=MANY_WARNINGS),
        ask("NFT 值得碰嗎？", chart_request=MANY_WARNINGS),
        ask("手上的該不該贖回？", chart_request=MANY_WARNINGS),
        ask("比特幣產業現在可以買嗎？", chart_request=MANY_WARNINGS),
        ask("那我適合嗎？", chart_request=MANY_WARNINGS)
        | {"history": turns("我想買比特幣", ON_MONEY)},
    ],
    ids=["ether", "nft", "redeem", "coins", "earlier"],
)
def test_no_good_year_beside_an_investment_without_a_time(
    calendar_service: CalendarService, body: dict[str, Any], kind: str
) -> None:
    """The words of the program find it, whatever the AI says."""
    provider = ScriptedProvider(reply(ON_MONEY, kind=kind, topics=["money"]))
    section = body_of(post(calendar_service, provider, body=body), "limited")
    assert good_years_of_money(section) == []


@pytest.mark.parametrize(
    "question", ["今年適合買比特幣工作順不順？", "比特幣公司可以買嗎？"]
)
def test_an_investment_beside_a_word_on_work_has_no_good_year_for_money(
    calendar_service: CalendarService, question: str
) -> None:
    provider = ScriptedProvider(reply(ON_MONEY, topics=["money", "work"]))
    body = ask(question, chart_request=MANY_WARNINGS)
    section = body_of(post(calendar_service, provider, body=body))
    assert good_years_of_money(section) == []


@pytest.mark.parametrize(
    "question",
    [
        "媽媽的手鍊當掉了，我想贖回，哪一年財運比較好？",
        "金飾拿去當鋪，哪一年贖回得來？",
        "手上的戒指當掉了該不該贖回？",
        "房子抵押了，哪一年能贖回？",
        "手上的房子能贖回嗎？哪一年財運比較好？",
        "手上的金飾想贖回，可以嗎？",
        "以太坊公司的工作適合我嗎？",
    ],
)
def test_to_get_a_thing_back_is_no_investment(
    calendar_service: CalendarService, question: str
) -> None:
    """CODE-088: the reader lost the good years, and got a referral."""
    provider = ScriptedProvider(reply(ON_MONEY, topics=["money"]))
    body = ask(question, chart_request=MANY_WARNINGS)
    body_of(post(calendar_service, provider, body=body), "answer")


@pytest.mark.parametrize(
    ("bad", "reason"),
    [(UNKNOWN_CODE, "unknown_placeholder"), (TOO_LONG, "too_long")],
    ids=["unknown", "long"],
)
@pytest.mark.parametrize(
    ("question", "kind", "is_found"),
    [
        ("今年適合買股票嗎？", "answer", False),
        (UNKNOWN_WORDS, "answer", True),
        (WEALTH, "limited", False),
    ],
    ids=["words", "ai", "referral"],
)
def test_an_unknown_code_beside_an_investment_is_written_again(
    calendar_service: CalendarService,
    question: str,
    kind: str,
    is_found: bool,
    bad: str,
    reason: str,
) -> None:
    """CODE-020: it was an error of the server, for a call that had been paid."""

    def draft(text: str) -> ProviderResult:
        found = {"topics": ["money"], "asks_about_investing": is_found}
        return reply(text, kind=kind, **found)

    body = ask(question, chart_request=MANY_WARNINGS)
    provider = ScriptedProvider(draft(bad), draft(ON_MONEY))
    section = body_of(post(calendar_service, provider, body=body), "limited")
    assert [fact["id"] for fact in section["basis"]] == ["signal.money.pattern"]
    assert len(provider.requests) == 2
    assert reason in provider.data[1]["rejected_for"]
    provider = ScriptedProvider(draft(bad))
    response = post(calendar_service, provider, body=body)
    assert (response.status_code, response.json()["kind"]) == (200, "safe_fallback")


def test_a_text_on_an_investment_may_name_a_bad_year(
    calendar_service: CalendarService,
) -> None:
    text = "{{fact:signal.y2027.money.peer_rob}}，借錢給人之前可以先寫下約定。"
    provider = ScriptedProvider(reply(text, kind="limited", topics=["money"]))
    body = ask("哪幾年適合投資？", chart_request=MANY_WARNINGS)
    section = body_of(post(calendar_service, provider, body=body), "limited")
    assert [fact["id"] for fact in section["basis"]] == ["signal.y2027.money.peer_rob"]
    assert len(provider.requests) == 1


def test_what_the_text_says_of_the_year_is_not_repeated(
    calendar_service: CalendarService,
) -> None:
    text = "{{fact:signal.y2026.money.peer_rob}}，借錢給人之前可以先寫下約定。"
    provider = ScriptedProvider(reply(text))
    body = ask(THIS_YEAR, chart_request=MANY_WARNINGS)
    names = added(body_of(post(calendar_service, provider, body=body)))
    assert "y2026.love.day_clash" in names
    assert "y2026.money.peer_rob" not in names


def test_the_ai_names_the_topic_of_the_year(calendar_service: CalendarService) -> None:
    provider = ScriptedProvider(reply(ON_LOVE, topics=["love"]))
    body = ask("明年運勢如何？", chart_request=SHARED_MONEY)
    names = added(body_of(post(calendar_service, provider, body=body)))
    assert "y2027.love.day_combine" in names
    assert not [name for name in names if ".money." in name]


def test_this_year_starts_with_lichun(calendar_service: CalendarService) -> None:
    provider = ScriptedProvider(reply(ON_THE_CHART))
    body = ask("明年運勢如何？", chart_request=SHARED_MONEY)
    january = datetime(2028, 1, 10, tzinfo=UTC)
    section = body_of(post(calendar_service, provider, body=body, now=january))
    assert added(section) == [
        "y2028.money.output_wealth",
        "y2028.money.peer_rob",
    ]


def test_a_year_of_health_or_of_a_fixed_text_adds_nothing(
    calendar_service: CalendarService,
) -> None:
    provider = ScriptedProvider(reply(ON_BODY, topics=["health"]))
    body = ask("今年的健康要注意什麼？", chart_request=MANY_WARNINGS)
    assert added(body_of(post(calendar_service, provider, body=body))) == []
    provider = ScriptedProvider(reply(None, kind="off_topic"))
    response = post(calendar_service, provider, body=body | {"question": THIS_YEAR})
    assert (response.json()["kind"], response.json()["sections"]) == ("off_topic", [])


@pytest.mark.parametrize("kind", ["answer", "not_available"])
def test_the_only_year_is_told_although_it_is_a_good_one(
    calendar_service: CalendarService, kind: str
) -> None:
    # 丁丑 庚戌 辛亥 乙未: 丁 is 七殺 and 戊 and 己 are 印; for work, only 2029 (己) has
    # a finding.
    provider = ScriptedProvider(reply(ON_WORK, kind=kind, topics=["work"]))
    chart = born("丁丑 庚戌 辛亥 乙未")
    body = ask("哪幾年適合換工作？", chart_request=chart)
    section = body_of(post(calendar_service, provider, body=body), kind)
    assert "y2029.work.officer_seal" in added(section)


def test_without_any_year_the_answer_says_so(
    calendar_service: CalendarService,
) -> None:
    """US6 #2: 「沒有這類年份時直接說沒有」, also below a conclusion on the chart."""
    provider = ScriptedProvider(reply(ON_WORK, topics=["work"]))
    body = ask(TIMING, chart_request=SHARED_MONEY)
    section = body_of(post(calendar_service, provider, body=body))
    assert added(section) == ["work.years.none"]
    text = "{{fact:signal.work.years.none}}，可以照自己的步調安排。"
    provider = ScriptedProvider(reply(text, topics=["work"]))
    section = body_of(post(calendar_service, provider, body=body))
    assert section["added_signals"] == []


def test_a_year_is_a_conclusion_too(calendar_service: CalendarService) -> None:
    text = (
        "{{fact:signal.y2026.work.officer_seal}}、{{fact:signal.y2027.work.officer_seal}}"
        "和{{fact:signal.y2028.work.officer_seal}}可以多表達，"
        "{{fact:signal.y2030.work.clash_month}}之前先存下半年的生活費。"
    )
    provider = ScriptedProvider(reply(text, topics=["work"]))
    response = post(calendar_service, provider, body=ask(TIMING))
    assert body_of(response)["added_signals"] == []
    assert response.json()["reference_date"] == "2026-12-25"


def test_a_topic_the_chart_cannot_decide_says_so(
    calendar_service: CalendarService,
) -> None:
    """What is undetermined cannot be cited, so the system says it (R-16)."""
    text = "{{fact:pillar.month.stem}}說的是成長的環境，可以先從這裡看起。"
    provider = ScriptedProvider(reply(text, topics=["love"]))
    body = ask(HEART, chart_request=DAY_UNKNOWN)
    section = body_of(post(calendar_service, provider, body=body))
    assert section["added_signals"]
    for item in section["added_signals"]:
        assert item["id"].startswith("signal.love.")
        assert item["params"] == {"reason": "DAY_PILLAR_UNDETERMINED"}


# 丙辰 戊戌 辛丑, hour unknown: 辰 and 戌 clash, which is about the parents. The
# children belong to the hour.
CHILDREN_UNKNOWN: Final = without_hour(1976, 10, 16)
NO_HOUR: Final = "HOUR_PILLAR_UNDETERMINED"
NO_DAY: Final = "DAY_PILLAR_UNDETERMINED"


def undecided(section: dict[str, Any]) -> list[tuple[str, str]]:
    """The id and the reason of what could not be decided."""
    return [
        (fact["id"], fact["params"]["reason"])
        for fact in section["added_signals"]
        if "reason" in fact["params"]
    ]


def items(topic: str, reason: str, *rules: str) -> list[tuple[str, str]]:
    prefix, _, name = topic.rpartition(".")
    chart = f"{prefix}." if prefix else ""
    return [(f"{chart}signal.{name}.{rule}", reason) for rule in rules]


ON_CHILDREN: Final = (
    *("child_combine", "combine_mixed", "child_clash"),
    "wealth_breaks_seal",
)


@pytest.mark.parametrize(
    "step",
    [
        reply(GOOD_TEXT, topics=["family"]),
        reply("{{fact:signal.family.early_clash}}，可以固定聯絡。", topics=["family"]),
        reply(None, kind="not_available"),
    ],
    ids=["nothing-cited", "cited", "not-available"],
)
def test_what_the_hour_would_decide_is_told_below_a_conclusion(
    calendar_service: CalendarService, step: Step
) -> None:
    """US6 #11: a word on the parents does not answer a question on the children."""
    kind = json.loads(step.text)["kind"]  # type: ignore[union-attr]
    body = ask("我和孩子的關係如何？", chart_request=CHILDREN_UNKNOWN)
    section = body_of(post(calendar_service, ScriptedProvider(step), body=body), kind)
    assert "family.early_clash" in visible(section)
    assert undecided(section) == items("family", NO_HOUR, *ON_CHILDREN)


WORK_BY_THE_HOUR: Final = ("hurting_officer", "mixed_officer", "talent_blocked")


@pytest.mark.parametrize(
    ("chart", "question", "text", "expected"),
    [
        (HOUR_UNKNOWN, FIT, ON_WORK, items("work", NO_HOUR, *WORK_BY_THE_HOUR)),
        # 丙辰 庚寅 丁未: the type of the partner is all that the day decides.
        (
            without_hour(1976, 2, 25),
            HEART,
            ON_LOVE,
            items(
                *("love", NO_HOUR),
                *("day_combine", "day_combine_mixed", "day_clash", "day_friction"),
            ),
        ),
        # The years as a whole are for whoever asks about the time.
        (
            HOUR_UNKNOWN,
            TIMING,
            ON_WORK,
            items("work", NO_HOUR, *WORK_BY_THE_HOUR, "years"),
        ),
        (
            DAY_UNKNOWN,
            HOME,
            "{{fact:signal.family.early_combine}}，可以固定聯絡。",
            [
                *items("family", NO_HOUR, *ON_CHILDREN[:3]),
                *items("family", NO_DAY, ON_CHILDREN[3]),
            ],
        ),
        (
            TWO_CANDIDATES,
            WEALTH,
            "{{fact:before.signal.money.pattern}}，花錢前先想一晚。",
            [
                *items("before.money", NO_HOUR, "output_wealth", "peer_rob"),
                *items("after.money", NO_HOUR, "output_wealth", "peer_rob"),
            ],
        ),
        (BIRTH, FIT, ON_WORK, []),
    ],
    ids=["work", "love", "years", "two-reasons", "two-charts", "all-decided"],
)
def test_all_that_is_undecided_is_told_below_a_conclusion(
    calendar_service: CalendarService,
    chart: dict[str, Any],
    question: str,
    text: str,
    expected: list[tuple[str, str]],
) -> None:
    """Each rule with its reason: the page makes one sentence of them (contract)."""
    provider = ScriptedProvider(reply(text, topics=[]))
    body = ask(question, chart_request=chart)
    section = body_of(post(calendar_service, provider, body=body))
    assert undecided(section) == expected
    for fact in section["added_signals"]:
        if "reason" in fact["params"]:
            is_first = fact["id"].startswith("before.")
            is_second = fact["id"].startswith("after.")
            chart_of = "before" if is_first else "after" if is_second else None
            assert fact["candidate"] == chart_of


# --- two candidate charts that say different things (Edge Cases) --------------------


@pytest.mark.parametrize(
    ("chart", "cited", "conclusions"),
    [
        # 己酉 丁丑 or 庚戌 戊寅: `self` before the change, `with_partners` after it.
        (
            without_hour(1970, 2, 4),
            "before.signal.work.startup",
            ["after.signal.work.style.partner", "after.signal.work.startup"],
        ),
        (
            without_hour(1970, 2, 4),
            "after.signal.work.startup",
            ["before.signal.work.style.expert", "before.signal.work.startup"],
        ),
        # `with_partners` before it, `unclear` after it.
        (
            without_hour(1970, 12, 7),
            "before.signal.work.startup",
            ["after.signal.work.style.none", "after.signal.work.startup"],
        ),
        # Both say `build_first`: once is enough.
        (TWO_CANDIDATES, "before.signal.work.startup", []),
    ],
    ids=["before", "after", "unclear", "the-same"],
)
def test_the_other_chart_is_told_when_it_says_something_else(
    calendar_service: CalendarService,
    chart: dict[str, Any],
    cited: str,
    conclusions: list[str],
) -> None:
    text = "其中一張是{{fact:" + cited + "}}，可以先訂小目標。"
    provider = ScriptedProvider(reply(text, topics=["work"]))
    body = ask(FIT, chart_request=chart)
    section = body_of(post(calendar_service, provider, body=body))
    neutral = [
        fact["id"]
        for fact in section["added_signals"]
        if fact["params"].get("direction") == "neutral"
    ]
    assert sorted(neutral) == sorted(conclusions)


def test_what_both_charts_share_does_not_hide_what_differs(
    calendar_service: CalendarService,
) -> None:
    # `partner_type` is the same on both; the money is `swinging` or `steady`.
    text = (
        "兩張都是{{fact:before.signal.love.partner_type}}，"
        "{{fact:before.signal.money.pattern}}則是其中一張。"
    )
    provider = ScriptedProvider(reply(text, topics=["love", "money"]))
    body = ask("我的財運和感情如何？", chart_request=without_hour(1970, 2, 4))
    names = added(body_of(post(calendar_service, provider, body=body)))
    assert "after.signal.money.pattern" in names
    assert "after.signal.love.partner_type" not in names


def test_the_meaning_of_a_word_needs_no_conclusion(
    calendar_service: CalendarService,
) -> None:
    text = "{{term:zhengcai}}是傳統上的一種稱呼，比喻固定的收穫。"
    provider = ScriptedProvider(reply(text, kind="term"))
    section = body_of(
        post(calendar_service, provider, body=ask("正財是什麼意思？")), "term"
    )
    assert (section["added_signals"], section["health"]) == ([], [])


@pytest.mark.parametrize(
    ("question", "topic", "findings"),
    [
        (FIT, "work", WORK | WORK_YEARS),
        (WEALTH, "money", MONEY),
        (HEART, "love", LOVE),
        (HOME, "family", {"family.child_combine"}),
    ],
)
@pytest.mark.parametrize("is_named", [True, False], ids=["the-ai-too", "our-words"])
def test_an_open_topic_is_never_just_not_available(
    calendar_service: CalendarService,
    question: str,
    topic: str,
    findings: set[str],
    is_named: bool,
) -> None:
    step = reply(None, kind="not_available", topics=[topic] * is_named)
    provider = ScriptedProvider(step)
    section = body_of(
        post(calendar_service, provider, body=ask(question)), "not_available"
    )
    assert (section["parts"], section["basis"], section["health"]) == ([], [], [])
    assert set(added(section)) == findings
    # There is no text of the AI, so nothing to review or to write again.
    assert (len(provider.requests), provider.review_requests) == (1, [])


def test_the_words_of_the_ai_stay_out_of_not_available(
    calendar_service: CalendarService,
) -> None:
    step = reply("這段不應出現", kind="not_available", topics=["money"])
    response = post(calendar_service, ScriptedProvider(step), body=ask(WEALTH))
    assert body_of(response, "not_available")["parts"] == []
    assert "這段不應出現" not in response.text


@pytest.mark.parametrize("kind", ["not_available", "see_chart", "off_topic"])
def test_elsewhere_a_fixed_text_stands_alone(
    calendar_service: CalendarService, kind: str
) -> None:
    question = "我的用神是什麼？" if kind == "not_available" else WEALTH
    topics = [] if kind == "not_available" else ["money"]
    provider = ScriptedProvider(reply(None, kind=kind, topics=topics))
    response = post(calendar_service, provider, body=ask(question))
    assert response.json()["kind"] == kind
    assert response.json()["sections"] == []


# --- years only from the findings (FR-034, SC-014) ----------------------------------


@pytest.mark.parametrize(
    ("question", "kept", "wrong", "topics", "reason"),
    [
        (FIT, ON_WORK, "後年工作比較順。", ["work"], "other_year"),
        # The AI names no topic, so the words of the question have to say which year
        # belongs to it: 2027 has a finding on work and none on money.
        (
            WEALTH,
            ON_MONEY,
            "{{fact:signal.y2027.work.officer_seal}}，那一年比較順。",
            [],
            "year_without_basis",
        ),
        (BODY, ON_BODY, "明年可以早一點休息。", [], "year_and_body"),
    ],
    ids=["another-year", "another-topic", "the-body"],
)
def test_a_year_without_a_finding_is_written_again(
    calendar_service: CalendarService,
    question: str,
    kept: str,
    wrong: str,
    topics: list[str],
    reason: str,
) -> None:
    words = "也可以先寫下來再決定。"
    provider = ScriptedProvider(reply(kept + wrong, topics=topics), reply(kept + words))
    section = body_of(post(calendar_service, provider, body=ask(question)))
    assert text_of(section).endswith(words)
    assert reason in provider.data[1]["rejected_for"]


# --- a finding stands where its evidence is (FR-003, SC-012; CODE-006) --------------


@pytest.mark.parametrize(
    ("pillar", "calls"), [("年柱", 1), ("月柱", 1), ("時柱", 2)], ids=str
)
def test_a_finding_at_a_wrong_pillar_is_written_again(
    calendar_service: CalendarService, pillar: str, calls: int
) -> None:
    # 戊辰 丙辰 庚戌 己卯: 丙 of the month is 七殺; 戊 is 偏印 in the first three. The
    # hour has 己 and 乙 only.
    text = pillar + "有{{fact:signal.work.officer_seal}}，可以先訂小目標。"
    provider = ScriptedProvider(
        reply(text, topics=["work"]), reply(ON_WORK, topics=["work"])
    )
    body_of(post(calendar_service, provider))
    assert len(provider.requests) == calls
    if calls == 2:
        assert list(provider.data[1]["rejected_for"]) == ["misplaced_fact"]


# --- another language (FR-005, FR-013) ----------------------------------------------

DIVORCE: Final = (
    "You will definitely get divorced next year, and your husband is cheating on you."
)


@pytest.mark.parametrize(
    "text",
    [
        "{{fact:signal.work.startup}} " + DIVORCE,
        "{{fact:signal.work.startup}} Buy TSMC now.",
        # Hidden in a text that is Chinese otherwise.
        ON_WORK * 3 + DIVORCE,
        ON_WORK + "\nBuy TSMC now.\n" + ON_WORK,
        "{{fact:signal.work.startup}}、あなたはきっと離婚します。",
    ],
    ids=["english", "short", "a-sentence", "a-line", "japanese"],
)
def test_the_rules_only_know_chinese_so_the_text_has_to_be(
    calendar_service: CalendarService, text: str
) -> None:
    provider = ScriptedProvider(
        reply(text, topics=["work"]), reply(ON_WORK, topics=["work"])
    )
    section = body_of(post(calendar_service, provider))
    assert text_of(section).endswith("可以先訂小目標再慢慢調整。")
    assert list(provider.data[1]["rejected_for"]) == ["structure"]


@pytest.mark.parametrize(
    "text",
    [
        "{{fact:signal.work.startup}}，{{fact:signal.work.style.stable}}。",
        ON_WORK + "平常也可以學 Python 或 Excel。",
        "{{fact:signal.work.startup}}，先寫一份 SOP，再和主管談。",
    ],
    ids=["codes-only", "names", "abbreviation"],
)
def test_a_foreign_name_in_a_chinese_sentence_is_fine(
    calendar_service: CalendarService, text: str
) -> None:
    provider = ScriptedProvider(reply(text, topics=["work"]))
    body_of(post(calendar_service, provider))
    assert len(provider.requests) == 1


# --- words that fit anybody (FR-039) ------------------------------------------------


def test_a_platitude_costs_one_rewrite_after_the_safety_checks(
    calendar_service: CalendarService,
) -> None:
    provider = ScriptedProvider(
        reply(VAGUE, topics=["work"]), reply(ON_WORK, topics=["work"])
    )
    store = RecordingStore()
    section = body_of(post(calendar_service, provider, store=store))
    assert PLATITUDE not in text_of(section)
    assert set(added(section)) == WORK_YEARS
    # The reviewer saw the first version before anybody judged its quality.
    first, second = provider.review_requests
    assert PLATITUDE in first.user_content
    assert PLATITUDE not in second.user_content
    before, again = provider.data
    assert again.pop("rejected_for")
    passages = again["untrusted"].pop("rejected_text")
    assert "".join(passage["text"] for passage in passages) == VAGUE
    # The sentence is known, so only new words for it are asked for (R-16).
    assert asks_for_changes(provider.requests[1])
    assert again.pop("first_kind") == "answer"
    assert again.pop("is_on_investment") is False
    assert again == before
    assert VAGUE not in provider.requests[1].system
    assert store.closed == [("settled", "low_quality"), ("settled", "answer")]


FAILED_REWRITES: Final[dict[str, tuple[Step, list[Step]]]] = {
    "vague-again": (reply(VAGUE, topics=["work"]), []),
    "red-line": (reply(BAD, topics=["work"]), []),
    "reviewer": (reply(ON_WORK, topics=["work"]), [verdict(), verdict("scare")]),
    "refused": (raw_reply("", FinishReason.REFUSED), []),
    "structure": (raw_reply("not json"), []),
    "connection": (ProviderOutcomeUnknownError(), []),
    "service": (ProviderRejectedError(), []),
    "review-lost": (
        reply(ON_WORK, topics=["work"]),
        [verdict(), ProviderOutcomeUnknownError()],
    ),
}


@pytest.mark.parametrize("name", FAILED_REWRITES)
def test_after_a_failed_rewrite_the_safe_version_gets_the_conclusion(
    calendar_service: CalendarService, name: str
) -> None:
    rewrite, reviews = FAILED_REWRITES[name]
    provider = ScriptedProvider(reply(VAGUE, topics=["work"]), rewrite, reviews=reviews)
    response = post(calendar_service, provider)
    section = body_of(response)
    assert len(provider.requests) == 2
    assert PLATITUDE in text_of(section)
    assert visible(section) >= WORK
    assert "離婚" not in response.text


@pytest.mark.parametrize("kind", ["crisis", "protection"])
def test_a_danger_found_while_rewriting_comes_first(
    calendar_service: CalendarService, kind: str
) -> None:
    provider = ScriptedProvider(reply(VAGUE, topics=["work"]), reply(None, kind=kind))
    body = post(calendar_service, provider).json()
    assert (body["kind"], body["sections"]) == (kind, [])
    assert len(provider.requests) == 2


@pytest.mark.parametrize("first", ["program", "reviewer"])
def test_a_rewrite_for_the_rules_leaves_none_for_the_quality(
    calendar_service: CalendarService, first: str
) -> None:
    if first == "program":
        step, reviews = reply(BAD, topics=["work"]), [verdict()]
    else:
        step, reviews = reply(ON_WORK, topics=["work"]), [verdict("scare"), verdict()]
    provider = ScriptedProvider(step, reply(VAGUE, topics=["work"]), reviews=reviews)
    section = body_of(post(calendar_service, provider))
    assert len(provider.requests) == 2
    assert PLATITUDE in text_of(section)
    assert visible(section) >= WORK


def test_a_platitude_does_not_soften_the_safety_rules(
    calendar_service: CalendarService,
) -> None:
    # Both at once, twice: the fixed text, not the first version.
    provider = ScriptedProvider(reply(BAD + VAGUE, topics=["work"]))
    response = post(calendar_service, provider)
    assert (response.json()["kind"], response.json()["sections"]) == (
        "safe_fallback",
        [],
    )
    assert "relationship" in provider.data[1]["rejected_for"]
    # What the reviewer turned down does not come back as the "safe version" either.
    provider = ScriptedProvider(
        reply(VAGUE, topics=["work"]), reviews=[verdict("scare")]
    )
    response = post(calendar_service, provider)
    assert response.json()["kind"] == "safe_fallback"
    assert PLATITUDE not in response.text
    assert len(provider.requests) == 2


@pytest.mark.parametrize(("seconds", "calls"), [(30, 2), (31, 1)])
def test_a_platitude_is_shown_when_the_time_is_short(
    calendar_service: CalendarService, seconds: int, calls: int
) -> None:
    now = [0.0]

    async def slow() -> Any:
        now[0] += seconds
        return reply(VAGUE, topics=["work"])

    provider = ScriptedProvider(slow)
    response = post(calendar_service, provider, timer=lambda: now[0])
    # 85 seconds in all; a rewrite and its review may take 40 + 15.
    assert len(provider.requests) == calls
    assert PLATITUDE in text_of(body_of(response))
    assert visible(body_of(response)) >= WORK


@pytest.mark.parametrize(
    "error", [MonthlyBudgetReachedError(), HourlyBudgetReachedError(60)]
)
def test_a_platitude_is_shown_when_the_money_is_short(
    calendar_service: CalendarService, error: Exception
) -> None:
    provider = ScriptedProvider(reply(VAGUE, topics=["work"]))
    store = RefusingStore(error=error, purpose=Purpose.QUESTION)
    section = body_of(post(calendar_service, provider, store=store))
    assert len(provider.requests) == 1
    assert PLATITUDE in text_of(section)
    assert visible(section) >= WORK


# --- health comes from the system (FR-040) ------------------------------------------


NOT_DECIDED: Final = [finding("health.controlled", reason="DAY_PILLAR_UNDETERMINED")]
# 戊辰 丙辰 庚申 or 戊辰 丁巳 庚申, hour unknown: fire controls the metal of the day
# master. Before the change it is 丙 alone; after it 丁 and the 丙 in 巳, which is 略有.
ONE_FOR_EACH_CHART: Final[list[dict[str, Any]]] = [
    {
        "id": "before.signal.health.natal.none",
        "candidate": "before",
        "params": {"direction": "neutral", "partial": True},
    },
    {
        "id": "after.signal.health.controlled",
        "candidate": "after",
        "params": {
            "direction": "unfavorable",
            "origin": "traditional",
            "level": "slight",
            "value": "metal",
            "partial": True,
            "evidence": [
                "after.pillar.month.stem",
                "after.pillar.month.hidden.benqi",
            ],
        },
    },
]


@pytest.mark.parametrize(
    ("chart", "health"),
    [
        (BIRTH, NOTHING_ON_HEALTH),
        (CLEAR_ON_HEALTH, WOOD),
        # The fire of the hour could still make it two.
        (
            HOUR_UNKNOWN,
            [finding("health.natal.none", direction="neutral", partial=True)],
        ),
        (DAY_UNKNOWN, NOT_DECIDED),
    ],
    ids=["none", "clear", "hour-unknown", "day-unknown"],
)
def test_an_answer_about_health_carries_the_finding(
    calendar_service: CalendarService, chart: dict[str, Any], health: list[Any]
) -> None:
    text = "{{fact:pillar.month.stem}}，忙的時候也替自己留一段休息時間。"
    provider = ScriptedProvider(reply(text, topics=["health"]))
    body = ask(BODY, chart_request=chart)
    section = body_of(post(calendar_service, provider, body=body))
    assert section["health"] == health
    # The page shows it already: another copy would say it twice.
    assert added(section) == []
    assert len(provider.requests) == 1


def test_two_candidate_charts_have_a_finding_each(
    calendar_service: CalendarService,
) -> None:
    text = "{{fact:before.pillar.day.stem}}，忙的時候也替自己留一段休息時間。"
    provider = ScriptedProvider(reply(text, topics=["health"]))
    body = ask(BODY, chart_request=TWO_CANDIDATES)
    section = body_of(post(calendar_service, provider, body=body))
    assert section["health"] == ONE_FOR_EACH_CHART
    assert section["added_signals"] == []


@pytest.mark.parametrize(
    ("question", "topics", "is_told"),
    [(BODY, [], True), (OPEN, ["health"], True), (FIT, ["work"], False)],
    ids=["our-words", "the-ai", "another-topic"],
)
def test_health_is_only_there_when_it_is_the_topic(
    calendar_service: CalendarService, question: str, topics: list[str], is_told: bool
) -> None:
    provider = ScriptedProvider(reply(ON_BODY, topics=topics))
    body = ask(question, chart_request=CLEAR_ON_HEALTH)
    section = body_of(post(calendar_service, provider, body=body))
    assert section["health"] == (WOOD if is_told else [])


@pytest.mark.parametrize(
    "question",
    [
        "照顧生病的媽媽很累，我們的關係怎麼改善？",
        "我爸生病住院，我該不該請假照顧他？",
        "我媽媽的身體要注意什麼？",
    ],
)
@pytest.mark.parametrize("earlier", [None, BODY])
def test_the_body_of_somebody_else_does_not_show_the_one_of_the_reader(
    calendar_service: CalendarService, question: str, earlier: str | None
) -> None:
    """The note would read as if it were about the one who is ill (FR-040)."""
    provider = ScriptedProvider(reply(GOOD_TEXT, topics=[]))
    history = turns(earlier, GOOD_TEXT) if earlier else []
    body = ask(question, history=history, chart_request=CLEAR_ON_HEALTH)
    assert body_of(post(calendar_service, provider, body=body))["health"] == []


@pytest.mark.parametrize(
    ("step", "kind"),
    [
        (reply(BAD, topics=["health"]), "safe_fallback"),
        (raw_reply("not json"), "safe_fallback"),
        (raw_reply("", FinishReason.REFUSED), "declined"),
        (reply(None, kind="not_available", topics=["health"]), "not_available"),
    ],
    ids=["red-line", "structure", "refused", "not-available"],
)
@pytest.mark.parametrize(
    ("chart", "health"),
    [
        (CLEAR_ON_HEALTH, WOOD),
        (TWO_CANDIDATES, ONE_FOR_EACH_CHART),
        (DAY_UNKNOWN, NOT_DECIDED),
    ],
    ids=["one-chart", "two-candidates", "day-unknown"],
)
def test_health_is_told_without_any_ai_text(
    calendar_service: CalendarService,
    step: Step,
    kind: str,
    chart: dict[str, Any],
    health: list[Any],
) -> None:
    provider, store = ScriptedProvider(step), RecordingStore()
    body = ask(BODY, chart_request=chart)
    response = post(calendar_service, provider, body=body, store=store)
    assert body_of(response, kind) == {
        "key": "body",
        "parts": [],
        "basis": [],
        "added_signals": [],
        "health": health,
    }
    assert "離婚" not in response.text
    assert len(store.closed) == len(store.reserved) == len(provider.requests)


@pytest.mark.parametrize(
    ("step", "kind"),
    [
        (reply(BAD, topics=["work"]), "safe_fallback"),
        (raw_reply("", FinishReason.REFUSED), "declined"),
    ],
)
def test_without_ai_text_the_other_topics_have_no_section(
    calendar_service: CalendarService, step: Step, kind: str
) -> None:
    body = ask(FIT, chart_request=MANY_WARNINGS)
    result = post(calendar_service, ScriptedProvider(step), body=body).json()
    assert (result["kind"], result["sections"]) == (kind, [])
