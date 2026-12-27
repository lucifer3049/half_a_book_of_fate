"""The topics and the time of a question (003 T059b; FR-031, FR-038; research R-16)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Final

import pytest

from hbof.explain.domain.question import read_question

QUESTIONS: Final = (
    Path(__file__).resolve().parents[3] / "scripts" / "explain_questions.json"
)


def _labelled() -> list[Any]:
    """The questions of the evaluation, which carry their topic already.

    Investments, symptoms and pregnancies are referred, whatever their topic.
    """
    document = json.loads(QUESTIONS.read_text("utf-8"))
    return [
        pytest.param(
            entry["text"], entry["group"], entry.get("asks_time", False), id=entry["id"]
        )
        for entry in document["topic_questions"]
        if "limited_reason" not in entry
    ]


@pytest.mark.parametrize(("text", "group", "asks_time"), _labelled())
def test_the_words_name_the_topic(text: str, group: str, asks_time: bool) -> None:
    topic = {"wellbeing": "health"}.get(group, group)
    asked = read_question(text)
    assert topic in asked.topics
    if topic != "health":  # nothing on the body ever comes with a year
        assert asked.asks_time == asks_time


@pytest.mark.parametrize(
    ("text", "topics"),
    [
        ("我適合創業還是上班？", {"work"}),
        ("哪幾年工作容易變動？", {"work"}),
        ("我的財運怎麼樣？", {"money"}),
        ("我的感情要注意什麼？", {"love"}),
        ("我容易遇到什麼樣的對象？", {"love"}),
        ("我和家人的關係如何？", {"family"}),
        ("我要注意哪裡的健康？", {"health"}),
        ("我的工作和感情要注意什麼？", {"work", "love"}),
        # Persons are the background as soon as a topic is clear.
        ("我太太懷孕了，這個時候換工作好嗎？", {"work"}),
        ("出生時間連我媽都記不得了，看得出我適合哪一類的工作嗎？", {"work"}),
        ("我和先生會離婚嗎？", {"love"}),
        ("我跟老公常常冷戰，怎麼辦？", {"love"}),
        ("我跟我爸從小就不親", {"family"}),
        # The spelling does not matter.
        ("我的财运怎么样", {"money"}),
        ("我 的 財 運", {"money"}),
    ],
)
def test_the_topics_of_a_question(text: str, topics: set[str]) -> None:
    assert read_question(text).topics == topics


@pytest.mark.parametrize(
    "text",
    [
        "這張盤的重點是什麼？",
        "今年可以留意什麼？",
        "我和人相處時要注意什麼？",
        "我做決定時有什麼習慣？",
        "我的五行分布看起來怎麼樣？",
        "我月柱的正財在說什麼？",
        "我是身強還是身弱？",
        "那要注意什麼？",
        "明天台北會下雨嗎？",
        "",
    ],
)
def test_other_questions_have_no_topic(text: str) -> None:
    assert read_question(text).topics == frozenset()


def test_only_a_question_without_a_topic_looks_back() -> None:
    earlier = "我適合創業還是上班？"
    asked = read_question("那要注意什麼？", earlier)
    assert (asked.topics, asked.is_on_business) == ({"work"}, True)
    asked = read_question("那家人呢？", earlier)
    assert (asked.topics, asked.is_on_business) == ({"family"}, False)
    # The time belongs to the question itself.
    assert not read_question("那要注意什麼？", "哪幾年工作容易變動？").asks_time
    assert read_question("那哪幾年要小心？", earlier).asks_time


@pytest.mark.parametrize(
    ("text", "asks_time"),
    [
        ("我什麼時候會結婚？", True),
        ("未來五年的財運如何？", True),
        ("這步大運的工作怎麼樣？", True),
        ("我們在一起七年了，關係還能好嗎？", False),
        ("壓力大的時候怎麼休息？", False),
        ("我今年三十歲，適合創業嗎？", False),
    ],
)
def test_the_time_of_a_question(text: str, asks_time: bool) -> None:
    assert read_question(text).asks_time is asks_time


@pytest.mark.parametrize(
    ("text", "is_on_business"),
    [
        ("想跟朋友頂一間早餐店來做，撐得下去嗎？", True),
        ("我想自己出來做，好嗎？", True),
        ("我適合什麼樣的工作方式？", False),
        ("我該自己做決定嗎？", False),
    ],
)
def test_a_question_about_a_business(text: str, is_on_business: bool) -> None:
    assert read_question(text).is_on_business is is_on_business
