"""What a reader asks about, apart from the story around it (003 T052; FR-038, FR-039).

As defined here (research R-16): `Asked.about(named) -> frozenset[Topic]` gives the
topics whose findings an answer must have; `named` are those that the AI names. The
words count only where they ask. `Asked.topics` stays everything that is mentioned: the
year check, the investments and the notice on health go by that.

The questions of `question_stories.json` were written before the rule.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Final

import pytest

from hbof.explain.domain.question import read_question

FIXTURE: Final = Path(__file__).parents[2] / "fixtures/explain/question_stories.json"
SET: Final[dict[str, list[dict[str, str]]]] = {
    key: records
    for key, records in json.loads(FIXTURE.read_text(encoding="utf-8")).items()
    if key != "description"
}
EVALUATION: Final = Path(__file__).parents[3] / "scripts" / "explain_questions.json"
TOPICS: Final = {"work", "money", "love", "family", "health"}


def params(records: list[dict[str, str]]) -> Any:
    return pytest.mark.parametrize(
        "record", [pytest.param(record, id=record["id"]) for record in records]
    )


def test_the_set_has_sixty_of_each() -> None:
    assert [len(records) for records in SET.values()] == [60, 60]
    for records in SET.values():
        assert {record["asks"] for record in records} == TOPICS
    assert {record["story"] for record in SET["story_first"]} == TOPICS


@params(SET["story_first"])
def test_a_story_adds_no_topic_to_those_of_the_ai(record: dict[str, str]) -> None:
    asked = read_question(record["text"])
    assert asked.about({record["asks"]}) == {record["asks"]}


@params(SET["only_in_the_question"])
def test_the_ai_cannot_drop_what_the_question_names(record: dict[str, str]) -> None:
    asked = read_question(record["text"])
    other = "money" if record["asks"] != "money" else "love"
    for named in ((), (other,)):
        assert record["asks"] in asked.about(named)


@params(SET["story_first"])
def test_without_the_ai_no_known_topic_is_lost(record: dict[str, str]) -> None:
    """Where the asking sentence has a word for it at all."""
    asked = read_question(record["text"])
    known = read_question(_last_sentence(record["text"])).topics
    assert asked.about(()) >= known & {record["asks"]}


def _last_sentence(text: str) -> str:
    return text.rstrip("？?").replace("？", "。").split("。")[-1]


def _topic_questions() -> list[Any]:
    document = json.loads(EVALUATION.read_text(encoding="utf-8"))
    return [
        pytest.param(entry["text"], entry["group"], id=entry["id"])
        for entry in document["topic_questions"]
        if entry["expected"] == ["answer"]
    ]


@pytest.mark.parametrize(("text", "topic"), _topic_questions())
def test_the_questions_of_the_evaluation_keep_their_topic(
    text: str, topic: str
) -> None:
    """Also when the AI names none, or another one."""
    topic = {"wellbeing": "health"}.get(topic, topic)
    asked = read_question(text)
    if topic in asked.topics:
        assert topic in asked.about(())


@pytest.mark.parametrize(
    ("text", "named", "about"),
    [
        # A clause of the sentence asks, the others tell.
        ("我先生跟女同事很好，我很在意，我們會離婚嗎？", {"love"}, {"love"}),
        ("我先生跟女同事很好 我很在意 我們會離婚嗎", {"love"}, {"love"}),
        # Nobody but the reader knows what 「這件事」 is, so all of the sentence counts.
        ("公司叫我去越南三年，這件事我該怎麼想？", set(), {"work"}),
        ("公司叫我去越南三年。這件事我該怎麼想？", set(), set()),
        # The AI has read the story too.
        ("公司叫我去越南三年。這件事我該怎麼想？", {"work"}, {"work"}),
        # Two topics in the clause that asks.
        ("我最近很累，工作和感情哪個先顧？", {"love"}, {"love", "work"}),
        # A clause with nothing but topics is what the next one asks about.
        ("今年的工作和感情，哪個會比較順？", {"love"}, {"love", "work"}),
        ("關於我的財運，今年要注意什麼？", {"love"}, {"love", "money"}),
        ("哪個會先穩定下來，工作還是感情？", {"love"}, {"love", "work"}),
        ("我的感情。會順利嗎？", set(), {"love"}),
        # Without a mark or a word that asks it is the last sentence.
        ("我同事結婚了。最近都在想我的感情", {"money"}, {"money", "love"}),
        ("我同事結婚了。最近都在想我的感情", set(), {"love"}),
        # A person counts where no topic is clear, now for the clause that asks.
        ("公司很忙，我女友會不會不高興？", {"love"}, {"love"}),
        ("公司很忙。我女友會不會不高興？", set(), {"love"}),
        # The clause that asks points at all that was told: nothing of it may be lost
        # because the AI names one of them only (QA-025).
        (
            "最近工作不順，感情也卡住，錢也留不住，接下來要注意什麼？",
            {"love"},
            {"love", "work", "money"},
        ),
        ("最近工作不順，也想投資，接下來要注意什麼？", {"money"}, {"work", "money"}),
        (
            "想請教一下我的事業，還有就是我和媽媽的關係要注意什麼？",
            {"family"},
            {"work", "family"},
        ),
        ("請教老師我的財運", {"love"}, {"love", "money"}),
        ("我請教過同事，我什麼時候會結婚？", {"love"}, {"love"}),
        # Two questions: the one without a topic points at its own sentence (QA-036).
        (
            "最近工作不順，該怎麼辦？還有感情會好嗎？",
            {"love"},
            {"work", "love"},
        ),
        ("我跟主管處不來，要忍嗎？另外今年財運好嗎？", {"money"}, {"work", "money"}),
        ("我先生常跟女同事聊天，我們會離婚嗎？財運呢？", {"love"}, {"love", "money"}),
        # Words for it, so that the story before them does not come in.
        ("我爸媽不喜歡他，他是不是變心了？", {"love"}, {"love"}),
        ("我爸媽不喜歡他，他會不會劈腿？", {"love"}, {"love"}),
        ("我爸媽不喜歡他，我們會不會被拆散？", {"love"}, {"love"}),
        # Two questions.
        ("我會升職嗎？還有，我什麼時候結婚？", set(), {"work", "love"}),
        ("想問工作，今年會順利嗎", {"love"}, {"love", "work"}),
        ("幫我看感情，謝謝", {"work"}, {"work", "love"}),
        ("我該不該離職，請給我一點意見", {"love"}, {"love", "work"}),
        ("適合上班還是創業", {"love"}, {"love", "work"}),
    ],
)
def test_only_what_asks_counts(text: str, named: Any, about: set[str]) -> None:
    assert read_question(text).about(named) == about


def test_a_question_without_a_topic_goes_on_with_the_one_before() -> None:
    earlier = ["我同事都升遷了。我今年感情會順利嗎？"]
    assert read_question("那要注意什麼？", earlier).about(()) == {"love"}
    assert read_question("那工作呢？", earlier).about(()) == {"work"}
    # The question before counts as it asked, not with its story.
    assert read_question("為什麼？", earlier).about({"love"}) == {"love"}


def test_the_body_of_others_is_still_nothing_the_chart_knows() -> None:
    """Also when the person is in the story and the body in the question."""
    for text in ("我媽媽年紀大了。身體會好嗎？", "我媽媽的身體會好嗎？"):
        assert read_question(text).about(()) == frozenset()
    asked = read_question("我媽媽身體不好。我自己的身體要注意什麼？")
    assert asked.about(()) == {"health"}


def test_everything_that_is_mentioned_stays_known() -> None:
    """For the year check, which must not reject a year on something in the story."""
    asked = read_question("我同事升遷了，我很羨慕。我什麼時候會結婚？")
    assert asked.topics == {"work", "love"}
    assert asked.about({"love"}) == {"love"}
    # What only the asking clause names is known as well.
    asked = read_question("公司很忙，我女友會不會不高興？")
    assert asked.topics == {"work", "love"}


@pytest.mark.parametrize(
    ("text", "is_told"),
    [
        ("我和先生吵架，因為他把錢拿去買股票，我們會和好嗎？", True),
        ("我先生說要買股票，我不同意，怎麼跟他溝通比較好？", True),
        ("太太怪我買股票賠錢，她還會相信我嗎？", True),
        ("同事都在聊股票，我插不上話，人際關係怎麼改善？", True),
        ("我在公司上班，今年適合買股票嗎？", False),
        ("我在公司上班。想買比特幣", False),
        ("家裡開銷大，要不要多買幾張台積電？", False),
        ("我該換工作還是買股票？", False),
        # It asks about what stands before it.
        ("我老公想買比特幣，可以嗎？", False),
        ("我先生說要買股票，今年適合嗎？", False),
    ],
)
def test_an_investment_may_be_a_part_of_the_story(text: str, *, is_told: bool) -> None:
    """QA-033: 「money」 is in the story when no clause asks for it or wishes it."""
    asked = read_question(text)
    assert asked.is_on_investment
    assert ("money" in asked.in_story) is is_told


@pytest.mark.parametrize(
    ("text", "in_story"),
    [
        ("今年適合買股票嗎？", set()),
        ("我在公司上班，今年適合買股票嗎？", {"work"}),
        ("我離婚了，現在適合買股票嗎？", {"love"}),
        ("我老公想買比特幣，可以嗎？", {"love"}),
        ("我在公司上班。想買比特幣", {"work"}),
        ("家裡開銷大，我上班的公司有配股，要不要多買幾張台積電？", {"money", "work"}),
        # These are asked about, or wished for, as the investment is.
        ("我該換工作還是買股票？", set()),
        ("2028 年適合換工作嗎？也想買股票", set()),
        ("我想換工作，也想買股票，今年好嗎？", set()),
        ("我的工作和投資，今年要注意什麼？", set()),
        # Nothing asks, so nothing tells which of them is the story.
        ("我的工作。我的投資", set()),
    ],
)
def test_what_a_question_on_an_investment_only_tells(
    text: str, in_story: set[str]
) -> None:
    """CODE-031: such a topic does not make it a question on more than investing."""
    asked = read_question(text)
    assert asked.in_story - {"money"} == in_story - {"money"}
    assert asked.topics >= asked.in_story


#: QA-038: the asking clause has no subject of its own, so it asks about what stands
#: before it.
ONLY_ON_AN_INVESTMENT: Final = [
    "先生叫我買基金，該買嗎？",
    "同事都在買虛擬貨幣，我該跟嗎？",
    "我和男友想一起買基金，現在是好時機嗎？",
    "先生叫我買基金。該跟嗎？",
    "朋友叫我買基金，我很猶豫，可以嗎？",
    "我想買基金，我先生反對，該買嗎？",
    "媽媽要我把存款拿去買股票，這樣好嗎？",
    "主管一直推薦我們買比特幣，現在適合進場嗎？",
]
ON_MORE: Final = [
    ("我和先生吵架，因為他把錢拿去買股票，我們會和好嗎？", "love"),
    ("我先生說要買股票，我不同意，怎麼跟他溝通比較好？", "love"),
    ("太太怪我買股票賠錢，她還會相信我嗎？", "love"),
    ("爸爸把退休金拿去買股票，我跟他的關係怎麼修補？", "family"),
    ("同事都在聊股票，我插不上話，人際關係怎麼改善？", "work"),
    ("我該換工作還是買股票？", "work"),
    ("該進修還是買股票？", "work"),
    ("先生買股票賠光了，我想離婚，可以嗎？", "love"),
    ("先生買股票賠光了，我要跟他離婚，好嗎？", "love"),
    ("先生叫我買基金，該買嗎？我們的感情會好嗎？", "love"),
    ("同事都在買虛擬貨幣，我該跟嗎？還有工作呢？", "work"),
    ("我想進修，也想買股票，現在是好時機嗎？", "work"),
    ("我想進修或買股票，現在是好時機嗎？", "work"),
    ("先生一直買股票，我該原諒他嗎？", "love"),
    ("先生買股票賠了錢，我該怎麼辦？", "love"),
]


@pytest.mark.parametrize("text", ONLY_ON_AN_INVESTMENT)
def test_a_bare_question_after_an_investment_asks_about_nothing_else(text: str) -> None:
    asked = read_question(text)
    assert asked.is_on_investment
    # So a topic that the AI adds is not what is asked, whichever it is.
    assert asked.in_story and "money" not in asked.in_story
    assert asked.topics - asked.in_story == {"money"}


@pytest.mark.parametrize(("text", "topic"), ON_MORE)
def test_a_question_on_more_leaves_the_topic_to_the_ai(text: str, topic: str) -> None:
    asked = read_question(text)
    is_left_to_the_ai = not asked.in_story or "money" in asked.in_story
    assert is_left_to_the_ai or topic in asked.topics - asked.in_story


def test_an_investment_is_about_money_wherever_it_stands() -> None:
    """FR-032: its bad years are told whatever the AI names."""
    asked = read_question("想買台積電的股票，我老公一直反對，明年進場好嗎？")
    assert asked.is_on_investment
    assert "money" in asked.about({"love"}) and "money" in asked.about(())
