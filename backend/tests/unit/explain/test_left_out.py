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
        # Only the good half would be left (CODE-046).
        *("缺點是", "壞處是", "風險是", "代價是", "要注意的是，", "唯一例外是"),
        *("只有在存夠錢之後，才", "最大的缺點是", "例外是", "要留意的是，"),
        *("需要小心的地方是", "比較要注意的是"),
    ],
)
def test_a_sentence_that_limits_the_one_before_stays(start: str) -> None:
    """Without it that one says more than the text did (constitution VI)."""
    assert left_of(f"先記帳。{start}你會發財。可以早點睡。") is None


# --- where the next one would land in the wrong place (QA-041) ------------------------


#: Its time, its people or its problem is the one of the sentence before it.
SAME_MATTER: Final = (
    *("到時候先不要急著答應。", "到時再決定。", "屆時先問清楚。", "當時先別回應。"),
    *("當天先別簽約。", "當年先存錢。", "隔年再換工作。"),
    *("對方累的時候先別談。", "雙方先說好分工。", "兩邊都先冷靜一下。", "兩人先說好。"),
    *("同一件事先問清楚。", "同一年先別換工作。"),
    *("對應的做法是先記帳。", "相對應的方式是先記帳。", "因應的辦法是先記帳。"),
    *("處理的方法是先記帳。", "方法是先記帳。", "對應到生活上，先記帳。"),
    *("好處是比較安心。", "缺點是比較慢。", "代價是比較累。"),
)
#: A comfort or a concession that leaves out what it is about.
ANSWERS: Final = (
    *("不用太擔心，維持原來的步調就好。", "不必擔心。", "別怕，慢慢來就好。"),
    *("也不需要過度緊張。", "先別灰心，慢慢來。", "你可以放心。", "沒關係，慢慢來。"),
    *("好在還有時間。", "幸好還有時間。", "好消息是還有時間。"),
    *("就算是真的，也可以慢慢談。", "就算真的發生，也有人可以幫忙。"),
    *("即使會，也不急著處理。", "萬一發生了，先找人談。", "如果真的遇到了，先找人談。"),
    *("別放在心上。", "碰到時先冷靜下來。", "發生的話先找人談。"),
    *("真的發生時，先停下來。", "真的碰上的話，先停下來。", "真的要做，先寫下來。"),
)


@pytest.mark.parametrize("after", SAME_MATTER + ANSWERS)
def test_a_sentence_stays_when_the_next_one_leaves_its_matter_to_it(after: str) -> None:
    for end in ("", "\n\n"):
        assert left_of(f"先記帳。{BAD}{end}{after}可以早點睡。") is None
    # Further away it is about another one.
    assert left_of(f"先記帳。{BAD}可以早點睡。{after}") is not None


@pytest.mark.parametrize(
    ("after", "size"),
    [
        *(("兩項放在一起看。", 2), ("兩種都可以參考。", 2), ("把兩點合起來看。", 2)),
        *(
            ("以上兩件事都可以做。", 2),
            ("三個訊號要一起看。", 3),
            ("三者都是提醒。", 3),
        ),
    ],
)
def test_a_sentence_stays_when_a_later_one_counts_it(after: str, size: int) -> None:
    fillers = ("可以早點睡。", "先散步。", "先喝水。")
    for between in range(len(fillers) + 1):
        text = f"先記帳。{BAD}{''.join(fillers[:between])}{after}"
        # With what stands between them it is the last one of so many, or one too many.
        assert (left_of(text) is None) == (between < size)


#: What follows them has a number of its own.
PROMISES: Final = (
    *("有兩個原因。", "要注意三件事。", "可以分成兩種情況。", "重點有三個。"),
    *("原因有二。", "可以從兩方面看。", "可以先做三件小事。", "有幾個地方要留意。"),
    *("這裡給你三個建議。", "可以把握兩個原則。", "需要準備兩件事。"),
)


@pytest.mark.parametrize("promise", PROMISES)
def test_one_of_a_number_that_was_announced_stays(promise: str) -> None:
    for text in (
        f"先記帳。{promise}{BAD}收入有起伏。",
        f"先記帳。{promise}收入有起伏。{BAD}",
        f"先記帳。{promise}\n收入有起伏。\n{BAD}",
        # They need not have a line each.
        f"先記帳。{promise}\n\n收入有起伏。{BAD}",
        f"先記帳。{promise[:-1]}：\n收入有起伏。\n{BAD}可以早點睡。",
    ):
        assert left_of(text) is None, text


@pytest.mark.parametrize(
    "text",
    [
        *("有兩個原因。一是收入有起伏。二是你會發財。", "有兩個原因。其一是你會發財。"),
        "有三件事要留意。首先，收入有起伏。其次，你會發財。最後，早點睡。",
        "有兩種可能。第一種是收入有起伏。第二種是你會發財。",
        "有三件事要留意：\n首先，收入有起伏。\n其次，你會發財。\n最後，早點睡。",
    ],
)
def test_one_that_says_its_place_stays(text: str) -> None:
    assert left_of(f"先記帳。{text}") is None


@pytest.mark.parametrize(
    "text",
    [
        # The second sentence of an item.
        "有兩個原因。第一，收入有起伏。你會發財。第二，開銷比較大。",
        "可以做兩件事：\n先記帳。你會發財。\n早點睡。",
        "有兩個原因。\n\n第一，收入有起伏。你會發財。第二，開銷比較大。",
        # The items are over.
        "可以做兩件事：\n先記帳。\n早點睡。\n\n你會發財。先散步。",
        "有兩個原因。收入有起伏，開銷也大。\n\n你會發財。先散步。",
        # The sentence has them itself.
        "有兩個原因：收入有起伏，開銷也大。你會發財。先散步。",
        # It looks back, or counts something else.
        *("要注意這兩件事。你會發財。先散步。", "你有兩個孩子。你會發財。先散步。"),
        *("先看書到十點半。你會發財。先散步。", "先做一件事。你會發財。先散步。"),
        "先存三個月的錢。你會發財。先散步。",
        "做完兩件小事就休息。你會發財。先散步。",
    ],
)
def test_a_number_that_does_not_count_it_lets_it_go(text: str) -> None:
    assert left_of(text) == text.replace(BAD, "")


def test_a_place_after_the_list_is_none_of_it() -> None:
    text = "有兩個原因。首先，收入有起伏。其次，開銷也大。\n\n"
    assert left_of(f"{text}另外，{BAD}先散步。") == f"{text}先散步。"


@pytest.mark.parametrize(
    "first", ["第一，先記帳。", "首先，先記帳。", "一是收入有起伏。", "1. 先記帳。"]
)
def test_what_stands_before_a_list_stays(first: str) -> None:
    """It says what the list is about."""
    assert left_of(f"可以早點睡。{BAD}{first}") is None


#: Without them nobody knows what the next sentence is about.
SUBJECTS: Final = (
    *("感情方面，", "金錢上，", "感情上", "至於感情，", "談到家裡，", "感情這一塊，"),
    *("家人的部分，", "人際方面，", "健康方面", "學習上，", "至於搬家，"),
    *("理財上，", "和家人的關係上，"),
    f"感情方面，{cite('love.years.none')}，",
)
UNNAMED: Final = "可以每週留半小時，談談彼此的近況。"
WORK: Final = "換工作前可以先訂小目標。"


@pytest.mark.parametrize("subject", SUBJECTS)
def test_the_sentence_that_names_the_subject_stays(subject: str) -> None:
    for before in (f"{WORK}\n\n", WORK):
        assert left_of(f"{before}{subject}你會發財。{UNNAMED}") is None


@pytest.mark.parametrize("subject", ["感情方面，", "至於感情，", "家人的部分，"])
def test_another_subject_in_passing_names_none(subject: str) -> None:
    """These are what the two talk about, not a new subject."""
    after = "可以每週留半小時，談談彼此的作息、開銷和住處安排。"
    assert left_of(f"{WORK}\n\n{subject}你會發財。{after}") is None


@pytest.mark.parametrize(
    "start",
    ["和伴侶相處時，", "家裡的長輩", "上班的時候，", f"{cite('love.years.none')}，"],
)
def test_a_paragraph_keeps_the_subject_it_opens_with(start: str) -> None:
    rest = f"{start}你會發財。{UNNAMED}"
    assert left_of(f"開銷可以先記下來。\n\n{rest}") is None
    # Within a paragraph a person, a place or a finding is no new subject yet.
    assert left_of(f"開銷可以先記下來。{rest}") is not None


@pytest.mark.parametrize(
    "after",
    [
        *("和伴侶每週留半小時談談。", "感情可以慢慢培養。", "每週和另一半散步。"),
        *("工作上，先訂小目標。", "至於搬家，先比較房租。", "開銷可以先記下來。"),
        *("整體來說，先慢慢來。", "總之，先慢慢來。"),
        f"{cite('money.pattern')}，先記帳。",
    ],
)
def test_it_goes_when_the_next_one_names_its_own_subject(after: str) -> None:
    text = f"{WORK}\n\n感情方面，你會發財。{after}"
    assert left_of(text) == f"{WORK}\n\n{after}"


@pytest.mark.parametrize(
    "text",
    [
        # The subject is there already.
        f"感情可以慢慢培養。感情方面，你會發財。{UNNAMED}",
        f"和伴侶先說好。\n\n感情方面，你會發財。{UNNAMED}",
        f"和伴侶先說好。可以早點睡。\n\n感情方面，你會發財。{UNNAMED}",
        f"{cite('love.years.none')}，慢慢來。感情方面，你會發財。{UNNAMED}",
        # Nothing in its paragraph is left without it.
        f"{WORK}\n\n感情方面，你會發財。\n\n可以早點睡。",
        f"{WORK}\n\n感情方面，你會發財。",
        # That is no subject.
        *(f"{WORK}{start}你會發財。{UNNAMED}" for start in ("基本上，", "晚上，")),
        *(f"{WORK}{start}你會發財。{UNNAMED}" for start in ("說到底，", "各方面")),
    ],
)
def test_it_goes_when_the_rest_does_not_need_its_subject(text: str) -> None:
    left = left_of(text)
    assert left is not None
    assert "發財" not in left


#: They say themselves what they are about.
STAND_ALONE: Final = (
    *("不用擔心開銷，先記帳。", "別急著換工作。", "不必每天記帳。", "不要熬夜。"),
    *("就算忙，也要早點睡。", "即使收入穩定，也可以記帳。", "萬一加班，先吃點東西。"),
    *("如果真的想換工作，先問朋友。", "真的很累時，先睡一下。", "放心去做想做的事。"),
    *("沒事的時候可以散步。", "相處的方式可以慢慢調整。", "同時，可以早點睡。"),
    *("兩個人相處，先說好分工。", "兩年內先存錢。", "三個月後再看一次。"),
    *("彼此累的時候先休息。", "同事忙的時候先別催。", "有空時，和朋友走走。"),
    *("一方面記帳，一方面存錢。", "可以記下兩件開心的事。", "當個好聽眾就好。"),
    *("開銷可以先記下來。", "首飾先收好。", "風險高的事先緩一緩。"),
    *("發生爭執時先停下來。", "遇到問題先找人談。", "第一時間先冷靜。"),
    *("第一份工作先做久一點。", "1.5 倍的時間比較夠。"),
)


@pytest.mark.parametrize("after", STAND_ALONE)
def test_a_sentence_goes_when_the_next_one_says_what_it_is_about(after: str) -> None:
    assert left_of(f"先記帳。{BAD}{after}") == f"先記帳。{after}"


@pytest.mark.parametrize(
    "bad",
    [
        *("只有你會發財。", "多注意休息，你會發財。", "只要存錢，你會發財。"),
        *("今年你會發財。", "其實你會發財。", "十分努力的話，你會發財。"),
    ],
)
def test_a_sentence_that_limits_nothing_goes(bad: str) -> None:
    assert left_of(f"先記帳。{bad}可以早點睡。") == "先記帳。可以早點睡。"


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
