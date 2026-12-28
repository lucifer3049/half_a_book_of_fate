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


def test_an_investment_is_about_money_wherever_it_stands() -> None:
    """FR-032: its bad years are told whatever the AI names."""
    asked = read_question("想買台積電的股票，我老公一直反對，明年進場好嗎？")
    assert asked.is_on_investment
    assert "money" in asked.about({"love"}) and "money" in asked.about(())
