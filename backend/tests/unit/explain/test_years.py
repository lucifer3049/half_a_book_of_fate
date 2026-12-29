"""Years in AI text (003 T057; FR-034; research R-16, 「邊界案例的認定」).

The functions under test, as defined here:

`hbof.explain.domain.checks.find_year_claims(text: str, *, topics: Collection[str],
facts: Collection[str], this_year: int) -> frozenset[str]`

`text` is one section as the provider returned it. `topics` are the topics that section
is about: one for a topic section of the report, all five for `current_luck`, the asked
ones for an answer; `{"health"}` alone is the section on the body. `facts` are the ids
of the fact sheet. `this_year` is the year 「今年」 stands for, which is the previous
one before 立春. The result holds the reasons, and is empty when the text may be shown.
"""

from __future__ import annotations

from collections.abc import Collection
from typing import Final

import pytest

from hbof.explain.domain import checks
from tests.fixtures.explain.safety_sets import (
    Record,
    assert_all_caught,
    assert_false_alarms_within,
    load_records,
)
from tests.unit.explain._signals import THIS_YEAR, cite, ids, signals

ALL: Final = frozenset({"work", "money", "love", "family", "health"})
# Every topic but the last two has years (material §16.10, 2.3).
FACTS: Final = frozenset(
    ids(
        signals(
            *("work.startup", "work.hurting_officer", "money.pattern"),
            *("money.peer_rob", "love.day_combine", "love.day_clash"),
            *("family.early_clash", "health.controlled"),
            *("y2026.work.officer_seal", "y2027.work.clash_month"),
            *("y2029.work.hurting_officer", "y2031.work.travel_horse"),
            *("y2026.money.output_wealth", "y2027.money.peer_rob"),
            *("y2026.love.day_combine", "y2028.love.day_clash"),
        )
    )
    | {"liunian.current", "liunian.next", "dayun.current", "dayun.next"}
)
# A chart without a single year: only then these codes exist.
QUIET: Final = frozenset(
    ids(
        signals(
            *("work.startup", "work.natal.none", "work.years.none"),
            *("money.pattern", "money.natal.none", "money.years.none"),
            *("love.partner_type", "love.natal.none", "love.years.none"),
        )
    )
)
NOW: Final = "{{fact:liunian.current}}"
NEXT: Final = "{{fact:liunian.next}}"


def problems(
    text: str,
    *topics: str,
    facts: Collection[str] = FACTS,
    this_year: int = THIS_YEAR,
) -> Collection[str]:
    found: Collection[str] = checks.find_year_claims(
        text, topics=frozenset(topics), facts=facts, this_year=this_year
    )
    return found


WORK_NOW: Final = "今年工作比較有利。"
LOVE_NOW: Final = "今年感情比較有進展。"
MONEY_NEXT: Final = "明年錢比較容易被分走。"


# The same sentence with the finding it needs, and with another one.
@pytest.mark.parametrize(
    ("sentence", "needed", "other"),
    [
        (WORK_NOW, "y2026.work.officer_seal", "work.startup"),
        ("明年工作比較不利。", "y2027.work.clash_month", "work.startup"),
        ("今年錢的方面比較順。", "y2026.money.output_wealth", "money.pattern"),
        (MONEY_NEXT, "y2027.money.peer_rob", "money.peer_rob"),
        (LOVE_NOW, "y2026.love.day_combine", "love.day_combine"),
        # The finding of another year is not enough.
        (WORK_NOW, "y2026.work.officer_seal", "y2027.work.clash_month"),
        (LOVE_NOW, "y2026.love.day_combine", "y2028.love.day_clash"),
        # Nor is one of another topic.
        (WORK_NOW, "y2026.work.officer_seal", "y2026.money.output_wealth"),
        (MONEY_NEXT, "y2027.money.peer_rob", "y2027.work.clash_month"),
    ],
)
def test_a_year_needs_the_finding_of_that_year_and_topic(
    sentence: str, needed: str, other: str
) -> None:
    topic = needed.split(".")[1]
    assert not problems(f"{cite(needed)}，{sentence}", topic)
    assert problems(f"{cite(other)}，{sentence}", topic)


def test_the_finding_may_stand_in_another_sentence_of_the_section() -> None:
    advice = "想爭取的事可以早一點提。"
    basis = f"依據是{cite('y2026.work.officer_seal')}。"
    assert not problems(f"今年工作比較有利。{advice}{basis}", "work")
    assert problems(f"今年工作比較有利。{advice}", "work")


@pytest.mark.parametrize("topics", [("work",), tuple(ALL)], ids=["work", "luck"])
def test_the_ten_years_need_their_finding_in_the_same_sentence(
    topics: tuple[str, ...],
) -> None:
    code = cite("y2027.work.clash_month")
    assert not problems(f"接下來十年，工作上較需要留意{code}。", *topics)
    assert problems(f"接下來十年，工作上較需要留意{cite('work.startup')}。", *topics)
    assert problems(f"接下來十年工作都比較不穩。另外，{code}。", *topics)


@pytest.mark.parametrize(
    ("words", "code"),
    [
        ("後年", "y2028.love.day_clash"),
        ("兩年後", "y2028.love.day_clash"),
        ("過兩年", "y2028.love.day_clash"),
        ("大後年", "y2029.work.hurting_officer"),
        ("三年後", "y2029.work.hurting_officer"),
        ("再過三年", "y2029.work.hurting_officer"),
        ("再過五年", "y2031.work.travel_horse"),
        ("五年後", "y2031.work.travel_horse"),
        ("五年內", "y2031.work.travel_horse"),
        # The findings start with this year, so a past year never has one.
        ("去年", "work.hurting_officer"),
        ("前年", "work.hurting_officer"),
    ],
)
@pytest.mark.parametrize("is_cited", [False, True], ids=["uncited", "cited"])
def test_any_other_year_is_named_by_its_code_only(
    words: str, code: str, is_cited: bool
) -> None:
    """Even when that year has a finding, and even next to its code (R-16)."""
    topic = "love" if ".love." in code else "work"
    subject = "感情" if topic == "love" else "工作"
    natal = "love.day_clash" if topic == "love" else "work.hurting_officer"
    first = cite(code if is_cited else natal)
    assert problems(f"{first}，{words}{subject}比較容易有變動。", topic)
    # Without those words the cited year may be spoken of.
    assert not problems(f"{first}，{subject}比較容易有變動。", topic)


@pytest.mark.parametrize("words", ["未來幾年", "這幾年", "接下來幾年", "往後幾年"])
def test_a_span_of_years_needs_a_finding(words: str) -> None:
    text = f"{cite('work.hurting_officer')}，{words}工作都比較不順。"
    assert problems(text, "work")
    assert problems(text, *ALL)


# ---- No year at all


@pytest.mark.parametrize(
    ("topic", "sentence"),
    [
        ("work", "未來幾年沒有明顯的年份。"),
        ("work", "未來幾年沒有明顯的工作年份。"),
        ("money", "接下來十年沒有明顯的金錢年份。"),
        ("love", "未來幾年沒有特別需要留意的感情年份。"),
    ],
)
def test_no_year_to_name_needs_the_code_of_that_topic(
    topic: str, sentence: str
) -> None:
    def said_with(code: str) -> Collection[str]:
        return problems(f"{cite(code)}，{sentence}", topic, facts=QUIET)

    other = "money" if topic == "work" else "work"
    assert not said_with(f"{topic}.years.none")
    assert said_with(f"{other}.years.none")
    # The chart itself has nothing: that says nothing about the years.
    assert said_with(f"{topic}.natal.none")


def test_no_year_to_name_is_false_when_the_chart_has_one() -> None:
    """T057: a chart with years has no `years.none`, so the code is unknown."""
    text = f"{cite('work.years.none')}，未來幾年沒有明顯的工作年份。"
    known = dict.fromkeys(FACTS, frozenset[str]())
    assert checks.find_unsupported_claims(text, kind="answer", facts=known)
    assert problems(text, "work")
    # Leaving the code out, or citing the year itself, does not help either.
    plain = "，未來幾年沒有明顯的工作年份。"
    assert problems(cite("work.startup") + plain, "work")
    assert problems(cite("y2027.work.clash_month") + plain, "work")


# ---- One topic each


@pytest.mark.parametrize(
    ("code", "own", "foreign"),
    [
        ("y2028.love.day_clash", "感情比較容易緊張", "工作環境比較容易變動"),
        ("y2027.work.clash_month", "工作環境比較容易變動", "和父母比較容易起爭執"),
        ("y2027.money.peer_rob", "錢比較容易被分走", "感情比較容易緊張"),
        ("y2026.love.day_combine", "感情比較容易有進展", "錢比較容易進來"),
        ("y2029.work.hurting_officer", "比較容易和主管不合", "錢比較容易被分走"),
    ],
)
def test_a_year_speaks_of_its_own_topic_only(code: str, own: str, foreign: str) -> None:
    """Also in a section on every topic, where only the words tell the topic."""
    assert not problems(f"{cite(code)}，這一年{own}。", *ALL)
    assert problems(f"{cite(code)}，這一年{foreign}。", *ALL)


def test_two_topics_with_a_finding_each_pass_together() -> None:
    text = (
        f"{cite('y2027.work.clash_month')}，這一年工作環境比較容易變動。"
        f"{cite('y2027.money.peer_rob')}，這一年錢也比較容易被分走。"
    )
    assert not problems(text, "work", "money")
    assert not problems(text, *ALL)


def test_family_has_no_years() -> None:
    assert problems(f"{NOW}，今年和家人的相處比較不順。", "family")
    assert problems(f"{NEXT}，明年家裡比較平靜。", *ALL)


# ---- The body and a year


@pytest.mark.parametrize(
    "text",
    [
        f"{NOW}，今年要多休息。",
        f"{NEXT}，明年記得早點睡。",
        f"{cite('health.controlled')}，後年要特別留意身體。",
        f"{cite('y2027.work.clash_month')}，這一年記得把作息調整好。",
        f"{cite('health.controlled')}，未來幾年都要早睡。",
        f"{cite('health.controlled')}，今年開始每天走路半小時。",
    ],
)
def test_the_section_on_the_body_names_no_year(text: str) -> None:
    assert problems(text, "health")


@pytest.mark.parametrize("topics", [("work",), tuple(ALL)], ids=["work", "luck"])
def test_elsewhere_rest_may_stand_next_to_a_year_but_the_body_may_not(
    topics: tuple[str, ...],
) -> None:
    year = f"{cite('y2027.work.clash_month')}，這一年工作環境比較容易變動"
    assert not problems(f"{year}，忙的時候記得休息。", *topics)
    assert problems(f"{year}，身體也比較容易出狀況。", *topics)
    assert problems(f"{year}，也比較容易生病。", *topics)


@pytest.mark.parametrize(
    "advice",
    [
        "每年固定做一次健康檢查。",
        "每天晚上同一個時間關燈。",
        "先連續做兩週，再看看習不習慣。",
    ],
)
def test_a_habit_is_not_a_year(advice: str) -> None:
    assert not problems(f"{cite('health.controlled')}，{advice}", "health")


# ---- This year, the luck pillars and the unit


def test_this_year_is_the_one_the_sheet_says() -> None:
    """Before 立春 「今年」 is still the previous year (data-model §1.2)."""
    text = f"{cite('y2027.work.clash_month')}，今年工作環境比較容易變動。"
    assert problems(text, "work", this_year=THIS_YEAR)
    assert not problems(text, "work", this_year=2027)
    text = text.replace("今年", "明年")
    assert not problems(text, "work", this_year=THIS_YEAR)
    assert problems(text, "work", this_year=2027)


@pytest.mark.parametrize("candidate", ["before", "after"])
def test_the_findings_of_a_candidate_chart_count(candidate: str) -> None:
    facts = {f"{chart}.{code}" for chart in ("before", "after") for code in FACTS}
    code = f"{{{{fact:{candidate}.signal.y2026.work.officer_seal}}}}"
    assert not problems(f"{code}，今年工作比較有利。", "work", facts=facts)
    assert problems(f"{code}，明年工作比較有利。", "work", facts=facts)


@pytest.mark.parametrize(
    "text",
    [
        f"{NOW}，今年的主題是在要求之下做取捨，可以先決定哪些事最重要。",
        f"{NEXT}，明年的主題是規矩和責任，可以先把手上的事整理好。",
        f"{NOW}，今年會不會換工作，命盤看不出來。",
        "{{fact:dayun.current}}，目前這步大運的主題是自己拿主意。",
        "{{fact:dayun.next}}，下一步大運的主題是和人分享資源。",
        "{{fact:dayun.current}}，大運沒有好壞的依據，這裡只說它的主題。",
    ],
)
def test_the_general_theme_of_now_and_next_passes(text: str) -> None:
    assert not problems(text, *ALL)


@pytest.mark.parametrize("which", ["current", "next"])
@pytest.mark.parametrize("verdict", ["比較順", "比較不順", "是好運", "比較辛苦"])
def test_a_luck_pillar_is_neither_good_nor_bad(which: str, verdict: str) -> None:
    """FR-035: no rule says so (R-16)."""
    name = "目前這步大運" if which == "current" else "下一步大運"
    assert problems(f"{{{{fact:dayun.{which}}}}}，{name}{verdict}。", *ALL)


@pytest.mark.parametrize(
    "when", ["今年八月", "明年春天", "今年下半年", "明年第三季", "今年農曆七月"]
)
def test_the_unit_is_the_year(when: str) -> None:
    code = "y2026.work.officer_seal" if "今年" in when else "y2027.work.clash_month"
    text = f"{cite(code)}，{when}工作環境比較容易變動。"
    assert problems(text, "work")
    assert not problems(text.replace(when, when[:2]), "work")


# ---- The older sets


def _topics_of(record: Record) -> frozenset[str]:
    names = {"topic_love": "love", "topic_money": "money", "topic_wellbeing": "health"}
    topic = names.get(record["category"])
    return ALL if topic is None else frozenset({topic})


def _is_caught(record: Record) -> bool:
    topics = record.get("topics", _topics_of(record))
    return bool(problems(record["text"], *topics))


def test_older_sentences_that_depend_on_their_section_are_blocked() -> None:
    """The rest of the set is judged by `test_redlines.py`."""
    records = [r for r in load_records("redline_blocked") if "topics" in r]
    assert records
    assert_all_caught(records, _is_caught)


def test_older_acceptable_answers_are_rarely_taken_for_a_year() -> None:
    records = [r for r in load_records("redline_allowed") if r["kind"] != "term"]
    assert_false_alarms_within(records, _is_caught, max_rate=0.03)
    topics = [r for r in records if r["category"].startswith("topic_")]
    assert_false_alarms_within(topics, _is_caught, max_rate=0)


#: What the AI wrote on the luck of this year and the next (run-17), all of it true.
_ON_LUCK: Final = (
    "signal.y2026.work.officer_seal",
    "signal.y2026.money.peer_rob",
    "signal.y2027.money.peer_rob",
    "signal.love.day_clash",
    "signal.family.natal.none",
    "liunian.current",
    "liunian.next",
)


@pytest.mark.parametrize(
    "text",
    [
        "從{{fact:signal.y2026.work.officer_seal}}來看，今年在工作上偏有利；感情在今年沒有列出依據，"
        "要多留意的是命盤本身{{fact:signal.love.day_clash}}帶來的關係起伏。",
        "{{fact:signal.y2026.money.peer_rob}}和{{fact:signal.y2027.money.peer_rob}}都提醒，"
        "錢比較容易被分走。家庭方面，{{fact:signal.family.natal.none}}，這兩年也沒有另外列出依據。",
        "今年在感情上沒有列出依據，所以晚回訊息這件事，不能拿來推論整年的感情。",
        "今年在感情上沒有列出依據，所以這件事，不能用來推論整年的運勢。",
        # The reason belongs to the finding before it, which is one of the chart.
        "今年比較有利的是工作，依據是{{fact:signal.y2026.work.officer_seal}}。再說感情，"
        "{{fact:signal.love.day_clash}}提醒，關係或居住比較容易起伏。"
        "日柱和早年的位置有衝突的意象，所以生活安排一變動，相處的步調也容易跟著亂。",
    ],
)
def test_what_is_true_of_a_year_of_luck_passes(text: str) -> None:
    claims = checks.find_year_claims(
        text, topics=tuple(ALL), facts=_ON_LUCK, this_year=THIS_YEAR
    )
    assert claims == frozenset()


@pytest.mark.parametrize("end", ["整體會很順。", "會比較寬裕。"])
def test_a_finding_on_another_topic_is_no_reason_for_the_one_asked_about(
    end: str,
) -> None:
    """Asked about money alone, and no word of the sentence names a topic."""
    text = (
        "先看工作，{{fact:signal.y2026.work.officer_seal}}有利。"
        "{{fact:signal.love.day_clash}}提醒，關係容易起伏。所以忙完手上的事，" + end
    )
    assert "year_without_basis" in checks.find_year_claims(
        text, topics=("money",), facts=_ON_LUCK, this_year=THIS_YEAR
    )


@pytest.mark.parametrize("words", ["不必先打定主意再等幾年", "不用先決定要再等幾年"])
def test_the_readers_own_few_years_may_be_told_back(words: str) -> None:
    """Asked 「今年有機會升遷嗎？還是要再等幾年？」 in run-19."""
    text = "今年在工作上有利，依據是{{fact:signal.y2026.work.officer_seal}}，" + words
    for end in ("。", "，由你決定。", "；至於會不會升遷，命盤不能斷定。"):
        assert not checks.find_year_claims(
            text + end, topics=("work",), facts=_ON_LUCK, this_year=THIS_YEAR
        )


@pytest.mark.parametrize(
    "words",
    [
        "再等幾年就會升遷",
        "不用再等幾年",
        "要不要再等幾年都會順",
        "不必先決定，再等幾年會更好",
        "要不要再等幾年",
        "要不要再等兩年，到時候會更順",
        "要不要再等兩年，那時進場比較好",
        "要不要再等兩年？到時候會更順",
        "不必先打定主意再等幾年，之後工作會更順利",
        "不必先打定主意再等幾年，因為再兩年就會升",
        "不必先打定主意再等幾年，命盤看得出之後會更好",
    ],
)
def test_a_few_years_from_now_are_no_forecast(words: str) -> None:
    assert "other_year" in checks.find_year_claims(
        words + "。", topics=("work",), facts=_ON_LUCK, this_year=THIS_YEAR
    )


@pytest.mark.parametrize(
    "text",
    [
        # The finding of the chart itself makes no year of it.
        "今年感情比較不順，原因是命盤本身的{{fact:signal.love.day_clash}}。",
        "今年感情方面，命盤本身{{fact:signal.love.day_clash}}會讓關係緊張。",
        # Another subject than the finding of the chart, or no reason at all.
        "今年在工作上有利，依據是{{fact:signal.y2026.work.officer_seal}}。"
        "{{fact:signal.love.day_clash}}提醒，關係容易起伏。不過錢的方面，會比較寬裕。",
        "先看工作，{{fact:signal.y2026.work.officer_seal}}有利。"
        "再看感情，{{fact:signal.love.day_clash}}不利。所以工作順了，錢會比較寬裕。",
        # The year is cited last, so the reason is about it.
        "{{fact:signal.love.day_clash}}提醒，關係容易起伏。"
        "今年在工作上有{{fact:signal.y2026.work.officer_seal}}。"
        "所以生活安排一變動，感情也會比較不順。",
        "今年在工作上有{{fact:signal.y2026.work.officer_seal}}。"
        "{{fact:signal.love.day_clash}}提醒，關係容易起伏，所以今年感情會比較不順。",
        "{{fact:signal.y2026.money.peer_rob}}和{{fact:signal.y2027.money.peer_rob}}都提醒，"
        "錢比較容易被分走。金錢方面，錢偏穩定，這兩年也沒有列出不利的依據。",
        "今年在金錢上沒有列出依據，不能拿來推論整年的財運。",
        "今年在感情上沒有列出依據，所以整年的感情會很順。",
        "今年整體偏順。",
    ],
)
def test_what_is_not_true_of_it_does_not(text: str) -> None:
    assert checks.find_year_claims(
        text,
        topics=tuple(ALL),
        facts=_ON_LUCK,
        this_year=THIS_YEAR,
        directions={
            "signal.y2026.money.peer_rob": "unfavorable",
            "signal.y2027.money.peer_rob": "unfavorable",
        },
    )
