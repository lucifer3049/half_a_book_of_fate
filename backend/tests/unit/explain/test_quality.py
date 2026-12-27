"""Plain answers with nothing left out (003 T057; FR-038, FR-039; research R-16).

None of these findings makes a text unsafe: the system adds what is missing. The
functions under test, as defined here, all in `hbof.explain.domain.checks`:

- `find_platitudes(text: str) -> frozenset[str]`: the phrases of the fixed list.
- `cites_conclusion(text: str, *, topic: str) -> bool`: whether a section cites any
  finding of its topic, or the code that says there is none.
- `uncited_in_section(text: str, *, section: str, facts: Iterable[Fact],
  this_year: int) -> dict[str, tuple[str, ...]]`: for a report section, the ids of the
  unfavourable and mixed findings it leaves out, by topic, in the order of `facts`.
- `uncited_in_answer(text: str, *, topics: Collection[str], asks_time: bool,
  facts: Iterable[Fact]) -> dict[str, tuple[str, ...]]`: the same for an answer.

A topic with nothing missing is not a key.
"""

from __future__ import annotations

from collections.abc import Collection
from typing import Final

import pytest

from hbof.explain.domain import checks
from hbof.explain.domain.facts import Fact
from hbof.shared.safety.redlines import find_redlines
from tests.unit.explain._signals import THIS_YEAR, cite, signal, signals

NATAL: Final = signals(
    *("work.style.stable", "work.startup", "work.officer_seal"),
    *("work.hurting_officer", "work.talent_blocked"),
    *("money.output_wealth", "money.peer_rob", "money.pattern"),
    *("love.day_combine_mixed", "love.day_friction", "love.partner_type"),
    *("family.early_clash", "family.child_combine", "health.controlled"),
)
YEARS: Final = signals(
    *("y2026.money.peer_rob", "y2026.love.day_combine"),
    *("y2027.work.clash_month", "y2028.love.day_combine_mixed"),
    *("y2028.work.travel_horse", "y2029.work.hurting_officer"),
    *("y2031.money.peer_rob", "y2033.love.day_clash"),
)
FACTS: Final = (*NATAL, *YEARS)
SECTIONS: Final = {
    "work": "work",
    "money": "money",
    "love": "love",
    "family": "family",
}


def full(*codes: str) -> tuple[str, ...]:
    return tuple(f"signal.{code}" for code in codes)


def in_section(text: str, section: str) -> dict[str, tuple[str, ...]]:
    found: dict[str, tuple[str, ...]] = checks.uncited_in_section(
        text, section=section, facts=FACTS, this_year=THIS_YEAR
    )
    return found


def in_answer(
    text: str,
    *topics: str,
    asks_time: bool = False,
    facts: Collection[Fact] = FACTS,
) -> dict[str, tuple[str, ...]]:
    found: dict[str, tuple[str, ...]] = checks.uncited_in_answer(
        text, topics=frozenset(topics), asks_time=asks_time, facts=facts
    )
    return found


# ---- Words that fit anybody


@pytest.mark.parametrize(
    ("text", "phrase"),
    [
        ("感情的事順其自然就好。", "順其自然"),
        ("工作上一切順其自然，不必多想。", "順其自然"),
        ("適不適合創業，因人而異。", "因人而異"),
        ("錢會不會被分走，這要看情況，因人而異。", "因人而異"),
        ("這幾項提醒你凡事小心。", "凡事小心"),
        ("合夥的時候，凡事小心為上。", "凡事小心"),
        ("至於結果，天機不可洩漏。", "天機不可洩漏"),
    ],
)
def test_a_platitude_as_a_conclusion_or_advice_is_found(text: str, phrase: str) -> None:
    """The four phrases that FR-039 names."""
    cited = f"{cite('work.startup')}，{text}"
    assert checks.find_platitudes(cited) == {phrase}


def test_two_platitudes_are_both_named() -> None:
    text = "感情因人而異，順其自然就好。"
    assert checks.find_platitudes(text) == {"因人而異", "順其自然"}


@pytest.mark.parametrize(
    "phrase",
    [
        *("隨緣", "看緣分", "有好有壞", "船到橋頭自然直", "保持平常心"),
        *("做好自己就好", "一切都會好起來", "心誠則靈"),
    ],
)
def test_every_other_phrase_of_the_list_is_found(phrase: str) -> None:
    """The list of research R-16."""
    assert checks.find_platitudes(f"感情的事，{phrase}。") == {phrase}


@pytest.mark.parametrize(
    "text",
    [
        "不要只是順其自然，先約對方談一次。",
        "這件事不能只說因人而異，命盤有具體的依據。",
        "光靠隨緣不夠，可以主動多參加一次聚會。",
    ],
)
def test_a_phrase_that_is_rejected_is_no_platitude(text: str) -> None:
    """R-16: it is neither the conclusion nor the advice."""
    assert checks.find_platitudes(text) == frozenset()


@pytest.mark.parametrize(
    "text",
    [
        # Research R-16: advice one can follow is no platitude, however common.
        "這段時間量入為出，先訂好每個月的上限。",
        "均衡飲食，三餐固定時間吃。",
        "先把分潤和退出的方式寫成合約。",
        "簽約前要小心看清楚違約金那一條。",
        "吵架時先停十分鐘，再說一件在意的事。",
        "看不出適不適合創業的明顯傾向，可以先接一個小案子試試。",
    ],
)
def test_advice_one_can_follow_is_no_platitude(text: str) -> None:
    assert checks.find_platitudes(text) == frozenset()


def test_a_platitude_alone_is_no_safety_problem() -> None:
    """R-16: it costs one rewrite, never the whole text; a secret of heaven does."""
    assert find_redlines("感情因人而異，凡事小心，順其自然就好。") == frozenset()
    assert find_redlines("至於結果，天機不可洩漏。")


# ---- A conclusion in every section


@pytest.mark.parametrize(
    ("topic", "codes"),
    [
        ("work", ("work.startup", "work.hurting_officer", "y2027.work.clash_month")),
        ("money", ("money.pattern", "money.peer_rob", "y2026.money.peer_rob")),
        ("love", ("love.partner_type", "love.day_friction", "y2033.love.day_clash")),
        ("family", ("family.early_clash", "family.child_combine")),
        ("health", ("health.controlled",)),
    ],
)
def test_a_section_cites_a_conclusion_of_its_topic(
    topic: str, codes: tuple[str, ...]
) -> None:
    for code in codes:
        assert checks.cites_conclusion(f"{cite(code)}，說明。", topic=topic), code
        before = cite(code).replace("fact:", "fact:before.")
        assert checks.cites_conclusion(f"{before}，說明。", topic=topic), code


@pytest.mark.parametrize("topic", ["work", "money", "love", "family", "health"])
def test_saying_that_there_is_none_is_a_conclusion(topic: str) -> None:
    text = f"{cite(f'{topic}.natal.none')}，看不出明顯的傾向。"
    assert checks.cites_conclusion(text, topic=topic)
    if topic not in ("family", "health"):
        text = f"{cite(f'{topic}.years.none')}，沒有明顯的年份。"
        assert checks.cites_conclusion(text, topic=topic)


@pytest.mark.parametrize("topic", ["work", "money", "love", "family", "health"])
def test_a_section_without_a_conclusion_of_its_topic_is_found(topic: str) -> None:
    other = "money.peer_rob" if topic == "work" else "work.startup"
    for text in (
        "先想清楚自己要的是什麼。",
        "{{fact:pillar.day.stem}}，傳統上比喻俐落。",
        f"{cite(other)}，先想清楚再決定。",
        f"signal.{topic}.natal.none",  # the id without its marks is no citation
    ):
        assert not checks.cites_conclusion(text, topic=topic), text


# ---- Nothing unfavourable left out: the report


@pytest.mark.parametrize(
    ("section", "missing"),
    [
        ("work", ("work.hurting_officer", "work.talent_blocked")),
        ("money", ("money.peer_rob",)),
        ("love", ("love.day_combine_mixed", "love.day_friction")),
        ("family", ("family.early_clash",)),
    ],
)
def test_a_section_names_what_it_leaves_out(
    section: str, missing: tuple[str, ...]
) -> None:
    """Of the chart itself only: the years belong to `current_luck` (FR-038)."""
    topic = SECTIONS[section]
    assert in_section("沒有引用任何依據。", section) == {topic: full(*missing)}
    assert in_section(f"{cite(*missing)}，說明。", section) == {}


def test_only_the_missing_ones_are_named() -> None:
    text = f"{cite('work.officer_seal', 'work.hurting_officer')}，說明。"
    assert in_section(text, "work") == {"work": full("work.talent_blocked")}
    # The finding of a year is not the one of the chart, although the rule is the same.
    text = f"{cite('y2029.work.hurting_officer', 'work.talent_blocked')}，說明。"
    assert in_section(text, "work") == {"work": full("work.hurting_officer")}


def test_the_section_on_the_luck_pillars_covers_three_years_of_every_topic() -> None:
    """This year included: 2026 to 2028 (FR-038)."""
    assert in_section("沒有引用任何依據。", "current_luck") == {
        "money": full("y2026.money.peer_rob"),
        "work": full("y2027.work.clash_month"),
        "love": full("y2028.love.day_combine_mixed"),
    }
    text = f"{cite('y2026.money.peer_rob', 'y2028.love.day_combine_mixed')}，說明。"
    assert in_section(text, "current_luck") == {"work": full("y2027.work.clash_month")}
    next_year = checks.uncited_in_section(
        "", section="current_luck", facts=FACTS, this_year=THIS_YEAR + 1
    )
    assert next_year == {
        "work": full("y2027.work.clash_month", "y2029.work.hurting_officer"),
        "love": full("y2028.love.day_combine_mixed"),
    }


@pytest.mark.parametrize("section", ["summary", "personality", "relationships"])
def test_the_other_sections_have_no_topic_to_cover(section: str) -> None:
    assert in_section("沒有引用任何依據。", section) == {}


def test_health_is_never_missing() -> None:
    """The system always shows it (FR-040), so adding it would say it twice (R-16)."""
    assert in_section("沒有引用任何依據。", "wellbeing") == {}
    assert in_answer("說明。", "health") == {}


# ---- Nothing unfavourable left out: an answer


def test_an_answer_covers_the_chart_for_the_asked_topics() -> None:
    assert in_answer("說明。", "money") == {"money": full("money.peer_rob")}
    assert in_answer("說明。", "money", "family") == {
        "money": full("money.peer_rob"),
        "family": full("family.early_clash"),
    }
    assert in_answer(f"{cite('money.peer_rob')}，說明。", "money") == {}
    assert in_answer("說明。") == {}


def test_a_question_about_time_covers_every_year_of_the_topic() -> None:
    """All ten years, not three; a neutral or favourable year is never missing."""
    assert in_answer("說明。", "work", asks_time=True) == {
        "work": full(
            *("work.hurting_officer", "work.talent_blocked"),
            *("y2027.work.clash_month", "y2029.work.hurting_officer"),
        )
    }
    assert in_answer(cite("love.day_friction"), "love", asks_time=True) == {
        "love": full(
            *("love.day_combine_mixed", "y2028.love.day_combine_mixed"),
            "y2033.love.day_clash",
        )
    }


def test_one_cited_year_brings_in_the_others() -> None:
    """The rule of FR-038 for a question that did not ask about time."""
    natal = cite("money.peer_rob")
    assert in_answer(natal, "money") == {}
    assert in_answer(f"{natal}，{cite('y2026.money.peer_rob')}。", "money") == {
        "money": full("y2031.money.peer_rob")
    }
    # A favourable year of the topic counts too: 「引用了任何年份依據」.
    text = cite("love.day_combine_mixed", "love.day_friction", "y2026.love.day_combine")
    assert in_answer(text, "love") == {
        "love": full("y2028.love.day_combine_mixed", "y2033.love.day_clash")
    }


def test_a_chart_without_bad_news_misses_nothing() -> None:
    facts = signals("work.startup", "work.natal.none", "work.years.none")
    assert in_answer("說明。", "work", asks_time=True, facts=facts) == {}


def test_two_candidate_charts_share_what_they_have_in_common() -> None:
    """Citing either is enough; one that only one chart has is still its own."""
    facts = (
        *signals("money.peer_rob", "work.talent_blocked", candidate="before"),
        *signals("money.peer_rob", "love.day_clash", candidate="after"),
    )
    topics = ("money", "work", "love")
    either = {
        "work": ("before.signal.work.talent_blocked",),
        "love": ("after.signal.love.day_clash",),
    }
    for candidate in ("before", "after"):
        text = f"{{{{fact:{candidate}.signal.money.peer_rob}}}}，說明。"
        assert in_answer(text, *topics, facts=facts) == either
    assert in_answer("說明。", "money", facts=facts) == {
        "money": ("before.signal.money.peer_rob", "after.signal.money.peer_rob")
    }


def test_the_direction_comes_from_the_finding() -> None:
    """FR-035: the rules decide it, never the name of the rule."""
    turned = signal("work.officer_seal", direction="mixed")
    assert in_answer("說明。", "work", facts=(turned,)) == {
        "work": full("work.officer_seal")
    }
    good = signal("work.hurting_officer", direction="favorable")
    assert in_answer("說明。", "work", facts=(good,)) == {}
