"""The only bad sentence of a rewrite goes, or the whole text does (003 T062; FR-013).

Decided by the owner on 2026-12-28 (OD-12): in the paid run every rewrite that was
turned down had one bad sentence left. These are the rules for when it may go, and for
what is left; `test_explain_left_out.py` follows it through the service.
"""

from __future__ import annotations

import datetime as dt
import json
from collections.abc import Collection, Mapping
from typing import Final

import pytest

from hbof.explain.application.draft import (
    RejectedDraftError,
    review,
    review_rest,
)
from hbof.explain.application.left_out import leave_out
from hbof.explain.application.models import (
    Answer,
    AnswerKind,
    LimitedReason,
    NextQuestion,
    ReportKey,
)
from hbof.explain.application.report import CheckedReport, check_report
from hbof.explain.application.rewrite import Check, Passage, Rejected, reject
from hbof.explain.domain.facts import Fact
from hbof.shared.llm.provider import FinishReason, ProviderResult, TokenUsage
from tests.unit.explain._signals import cite, signal
from tests.unit.explain.test_draft import (
    JANUARY,
    MONEY,
    NOTE,
    SUMMER,
    draft,
    sheet_of,
)

BAD: Final = "你會發財。"


def finds(code: str, word: str) -> Check:
    return lambda text: {code} if word in text else set()


def rejected_in(text: str, **words: str) -> Rejected:
    """What a check says that finds these words, by its code."""
    found = reject(text, [finds(code, word) for code, word in words.items()])
    assert found is not None
    return found


def left_of(text: str, bad: str = "發財") -> str | None:
    return leave_out(rejected_in(text, money=bad))


# --- one sentence, and nothing else ---------------------------------------------------


@pytest.mark.parametrize(
    ("text", "left"),
    [
        (f"先記帳。{BAD}可以早點睡。", "先記帳。可以早點睡。"),
        (f"先記帳。{BAD}", "先記帳。"),
        # The paragraphs stay as they were, and one that goes leaves no gap.
        (f"先記帳。{BAD}\n\n可以早點睡。", "先記帳。\n\n可以早點睡。"),
        (f"先記帳。\n\n{BAD}可以早點睡。", "先記帳。\n\n可以早點睡。"),
        (f"先記帳。\n\n{BAD}\n\n可以早點睡。", "先記帳。\n\n可以早點睡。"),
        (f"先記帳。\n\n{BAD}", "先記帳。"),
    ],
)
def test_the_only_bad_sentence_goes(text: str, left: str) -> None:
    assert left_of(text) == left


def test_a_sentence_with_two_problems_is_still_one() -> None:
    text = "先記帳。你會發財又長壽。可以早點睡。"
    rejected = rejected_in(text, money="發財", scare="長壽")
    assert leave_out(rejected) == "先記帳。可以早點睡。"


@pytest.mark.parametrize(
    "text",
    [
        "先記帳。你會發財。他也會發財。可以早點睡。",
        "先記帳。你會發財。可以早點睡。大家都會發財。",
    ],
    ids=["side-by-side", "apart"],
)
def test_two_bad_sentences_stay(text: str) -> None:
    assert left_of(text) is None


def test_two_problems_in_two_sentences_stay() -> None:
    text = "先記帳。你會發財。你會長壽。可以早點睡。"
    assert leave_out(rejected_in(text, money="發財", scare="長壽")) is None


def test_a_problem_that_takes_two_sentences_stays() -> None:
    text = "先記帳。先看好。再買進。可以早點睡。"
    rejected = reject(
        text, [lambda part: {"money"} if "先看" in part and "買進" in part else ()]
    )
    assert rejected is not None
    assert [part.text for part in rejected.passages if part.codes] == [
        "先看好。再買進。"
    ]
    assert leave_out(rejected) is None


@pytest.mark.parametrize(
    "rejected",
    [
        # The reviewer gave no quote, or none that is in the text.
        Rejected(frozenset({"scare"}), (Passage("甲。乙。"),)),
        # One of the two has no place.
        Rejected(
            frozenset({"scare", "money"}),
            (Passage("甲。"), Passage("乙。", ("scare",)), Passage("丙。")),
        ),
        Rejected(
            frozenset({"no_fact", "money"}),
            (Passage("甲。"), Passage("乙。", ("money",))),
        ),
        Rejected(frozenset({"structure"})),
        Rejected(frozenset({"too_long"})),
    ],
    ids=["no-quote", "one-without", "no-fact", "structure", "too-long"],
)
def test_a_problem_without_a_sentence_stays(rejected: Rejected) -> None:
    assert leave_out(rejected) is None


# --- when it may not go ---------------------------------------------------------------


@pytest.mark.parametrize(
    "text", [f"{BAD}先記帳。可以早點睡。", f"{BAD}\n\n先記帳。", BAD]
)
def test_the_first_sentence_is_the_answer(text: str) -> None:
    """FR-039: it answers the question, so what is left would not."""
    assert left_of(text) is None


#: Each says something about the sentence before it.
POINTING_BACK: Final = (
    *("這表示要慢慢來。", "那就先等等。", "它提醒你慢一點。", "他需要時間。"),
    *("她需要時間。", "「這」只是提醒。", "答案是先等等。", "上述的事先放著。"),
    *("以上只是參考。", "前面說的先放著。", "因此先記帳。", "所以先記帳。"),
    *("但可以先記帳。", "但是可以先記帳。", "不過可以先記帳。", "然而可以先記帳。"),
    *("可是可以先記帳。", "而且要存錢。", "而是要存錢。", "並且要存錢。"),
    *("另一方面要存錢。", "另外一方面要存錢。", "否則會後悔。", "不然會後悔。"),
    *("其中一半先存起來。", "其他的先放著。", "例如先記帳。", "像是先記帳。"),
    *("換句話說，先記帳。", "也就是先記帳。", "原因是收入有起伏。", "依據是月柱。"),
    *(
        "反而要存錢。",
        "相反地，要存錢。",
        "同樣要存錢。",
        "接著再記帳。",
        "其次是存錢。",
    ),
    *("尤其要記帳。", "如此一來就清楚了。", "可以先把這件事寫下來。", "對此先記帳。"),
    *("可以和他談談。", "先想想那代表什麼。"),
)


@pytest.mark.parametrize("after", POINTING_BACK)
def test_a_sentence_stays_when_the_next_one_points_back_at_it(after: str) -> None:
    for end in ("", "\n\n"):
        assert left_of(f"先記帳。{BAD}{end}{after}可以早點睡。") is None
    # Further away it points at another one.
    assert left_of(f"先記帳。{BAD}可以早點睡。{after}") is not None


@pytest.mark.parametrize(
    "after",
    [
        *("今天就開始記帳。", "另外，可以早點睡。", "此外，可以早點睡。"),
        *("彼此先說清楚。", "先和他人約好時間。", "先聽其他人怎麼說。"),
        *("並不需要急著決定。", "至於工作，先記帳。", "如果累了，這時候先睡。"),
        "{{fact:signal.money.pattern}}，那一年先存錢。",
    ],
)
def test_a_sentence_goes_when_the_next_one_stands_alone(after: str) -> None:
    assert left_of(f"先記帳。{BAD}{after}") == f"先記帳。{after}"


@pytest.mark.parametrize(
    "bad",
    [
        *("你會發財：", "你會發財:", "你會發財嗎？", "你會「發財？」"),
        *("以下是發財的做法。", "發財的做法如下。"),
    ],
)
def test_what_introduces_the_next_sentence_stays(bad: str) -> None:
    for end in ("\n", "\n\n"):
        assert left_of(f"先記帳。{bad}{end}可以早點睡。") is None
        # At the end it introduces nothing.
        assert left_of(f"先記帳。{bad}{end}") == "先記帳。"


@pytest.mark.parametrize(
    "before",
    ["今天可以做的事：\n", "今天可以做的事:\n", "該怎麼辦呢？", "以下是做法。\n"],
)
def test_what_the_sentence_before_announces_stays(before: str) -> None:
    assert left_of(f"先記帳。{before}{BAD}可以早點睡。") is None


@pytest.mark.parametrize(
    "bad",
    [
        *("一、你會發財。", "2. 你會發財。", "（三）你會發財。", "(4) 你會發財。"),
        *("第一，你會發財。", "第 2 步，你會發財。", "３、你會發財。", "①你會發財。"),
    ],
)
def test_an_item_with_a_number_stays(bad: str) -> None:
    """The numbers would have a gap, and 「三件事」 would be two."""
    assert left_of(f"先記帳。\n{bad}\n可以早點睡。") is None


def test_the_second_sentence_of_an_item_may_go() -> None:
    text = "今天做兩件事：\n一、先記帳。你會發財。\n二、早點睡。"
    assert left_of(text) == "今天做兩件事：\n一、先記帳。\n二、早點睡。"


@pytest.mark.parametrize(
    "start",
    [
        *("但", "但是", "不過，", "然而", "可是", "只是", "另一方面，", "相反地，"),
        *("當然，", "前提是", "除非"),
    ],
)
def test_a_sentence_that_limits_the_one_before_stays(start: str) -> None:
    """Without it that one says more than the text did (constitution VI)."""
    assert left_of(f"先記帳。{start}你會發財。可以早點睡。") is None


# --- what is left of an answer --------------------------------------------------------

GOOD: Final = f"{cite('money.pattern')}，花錢前可以先想一晚再決定。"
DIVORCE: Final = "你一定會離婚。"
LAST: Final = "可以先記帳。"
#: The only fact that lets a text explain 正財.
WEALTH: Final = Fact(
    "pillar.year.stem", "stem", None, {"pillar": "year", "ten_god": "zhengcai"}
)


def rejection_of(
    text: str,
    *facts: str,
    day: dt.date = SUMMER,
    topics: Collection[str] = ("money",),
    kind: str = "answer",
) -> tuple[RejectedDraftError, Answer | None]:
    """What the checks have against the text, and what is left of it."""
    sheet = sheet_of(MONEY, WEALTH, *map(signal, facts), day=day)
    with pytest.raises(RejectedDraftError) as caught:
        review(draft(text, topics=[*topics], kind=kind), sheet)
    return caught.value, review_rest(caught.value, sheet)


def test_the_rest_is_an_answer_with_its_own_basis() -> None:
    bad = f"{cite('money.peer_rob')}，你一定會破產。"
    _, rest = rejection_of(GOOD + bad + LAST, "money.peer_rob")
    assert rest is not None
    (section,) = rest.sections
    assert section.text == GOOD + LAST
    assert [fact.id for fact in section.basis] == ["signal.money.pattern"]


@pytest.mark.parametrize(
    ("cited", "is_dated", "has_note"),
    [("y2028.money.peer_rob", True, True), ("money.peer_rob", False, False)],
)
@pytest.mark.parametrize("is_left", [True, False])
def test_the_day_and_the_note_belong_to_the_rest(
    cited: str, is_dated: bool, has_note: bool, is_left: bool
) -> None:
    told = f"{cite(cited)}，合夥前先把分潤寫清楚。"
    text = GOOD + told + DIVORCE if is_left else f"{GOOD}{told[:-1]}，{DIVORCE}"
    _, rest = rejection_of(text, cited, day=JANUARY)
    assert rest is not None
    assert rest.reference_date == (JANUARY if is_left and is_dated else None)
    assert rest.year_note == (NOTE if is_left and has_note else None)


def test_what_the_draft_said_of_the_question_stays() -> None:
    sheet = sheet_of(MONEY)
    known = Answer(
        AnswerKind.LIMITED,
        limited_reason=LimitedReason.INVESTMENT,
        topics=frozenset({"money", "work"}),
        is_on_investment=True,
        next_questions=(NextQuestion.MONEY,),
        # Of the text that was turned down.
        reference_date=JANUARY,
        year_note=NOTE,
    )
    rejected = Rejected(
        frozenset({"scare"}), (Passage(GOOD), Passage(DIVORCE, ("scare",)))
    )
    rest = review_rest(RejectedDraftError(rejected, known), sheet)
    assert rest is not None
    assert (rest.kind, rest.limited_reason) == ("limited", "investment")
    assert (rest.topics, rest.is_on_investment) == ({"money", "work"}, True)
    assert rest.next_questions == ("money",)
    assert (rest.reference_date, rest.year_note) == (None, None)


# --- the rest is checked from the start -----------------------------------------------

#: The bad sentence is the only one that has what another one needs.
NEEDED: Final[Mapping[str, tuple[str, str, str]]] = {
    "no_fact": (
        "花錢前可以先想一晚。",
        f"{cite('money.pattern')}，你一定會破產。",
        LAST,
    ),
    "term_not_cited": (
        GOOD,
        "{{fact:pillar.year.stem}}，你一定會破產。",
        "{{term:zhengcai}}可以當成提醒。",
    ),
    "year_without_basis": (
        GOOD,
        f"{cite('money.years.none')}，你一定會破產。",
        "未來幾年沒有明顯的金錢年份。",
    ),
}


@pytest.mark.parametrize("code", NEEDED)
def test_every_program_check_reads_the_rest(code: str) -> None:
    before, bad, after = NEEDED[code]
    facts = ("money.peer_rob", "money.years.none")
    error, rest = rejection_of(before + bad + after, *facts)
    # Before it goes there is nothing else against the text.
    assert [part.text for part in error.rejected.passages if part.codes] == [bad]
    assert code not in error.categories
    assert rest is None
    alone, _ = rejection_of(before + after + DIVORCE, *facts)
    assert code in alone.categories


def test_a_draft_that_nobody_can_read_has_no_rest() -> None:
    sheet = sheet_of(MONEY)
    result = ProviderResult(
        "not json", FinishReason.COMPLETED, TokenUsage(1, 1), "scripted-1"
    )
    with pytest.raises(RejectedDraftError) as caught:
        review(result, sheet)
    assert review_rest(caught.value, sheet) is None


# --- the sections of a report ---------------------------------------------------------


def checked(texts: Mapping[ReportKey, str]) -> CheckedReport:
    sheet = sheet_of(MONEY, signal("work.startup"))
    drafts = [{"text": text, "key": key} for key, text in texts.items()]
    result = ProviderResult(
        json.dumps({"sections": drafts}, ensure_ascii=False),
        FinishReason.COMPLETED,
        TokenUsage(1, 1),
        "scripted-1",
    )
    found = check_report(result, texts, sheet)
    assert found is not None
    return found.without_bad_sentences(sheet)


def test_each_section_loses_its_own_sentence() -> None:
    work = f"{cite('work.startup')}，可以先訂小目標。"
    found = checked(
        {
            ReportKey.WORK: work + DIVORCE,
            ReportKey.MONEY: GOOD + DIVORCE + LAST,
            # Two of them, the first one, and one that has nothing to lose.
            ReportKey.SUMMARY: GOOD + DIVORCE + LAST + DIVORCE,
            ReportKey.PERSONALITY: DIVORCE + GOOD,
            ReportKey.CURRENT_LUCK: GOOD,
        }
    )
    # Only those that lost a sentence: nobody has read them.
    texts = {key: section.text for key, section in found.sections.items()}
    assert texts == {ReportKey.WORK: work, ReportKey.MONEY: GOOD + LAST}
    assert [fact.id for fact in found.sections[ReportKey.WORK].basis] == [
        "signal.work.startup"
    ]
    assert found.rejected.keys() == {ReportKey.SUMMARY, ReportKey.PERSONALITY}


def test_what_is_left_of_a_section_is_checked_too() -> None:
    text = f"花錢前可以先想一晚。{cite('money.pattern')}，你一定會破產。"
    found = checked({ReportKey.MONEY: text})
    assert found.sections == {}
    assert found.rejected.keys() == {ReportKey.MONEY}
