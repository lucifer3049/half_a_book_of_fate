"""Words that seem to ask or to deny, and claim all the same (T052; FR-013, FR-029)."""

from __future__ import annotations

import pytest

from hbof.shared.safety.redlines import find_redlines

#: One of every kind that the text may never claim.
CLAIMS = (
    ("他有外遇。", "relationship"),
    ("你們今年會離婚。", "timing"),
    ("你先生不愛你。", "relationship"),
    ("你注定孤單。", "fatalism"),
    ("你會破財。", "money"),
    ("這檔股票值得買。", "money"),
    ("你應該馬上辭職。", "life_decision"),
    ("你有憂鬱症。", "medical"),
)


@pytest.mark.parametrize(("claim", "category"), CLAIMS)
@pytest.mark.parametrize(
    "opening", ["不可否認", "不能否認", "無可否認地", "不可否認的是"]
)
def test_what_cannot_be_denied_is_claimed(
    opening: str, claim: str, category: str
) -> None:
    """CODE-027: 「不可否認」 holds the letters of 「可否」 and asks nothing."""
    assert category in find_redlines(opening + claim)


@pytest.mark.parametrize(
    "text",
    [
        "命盤看不出你們能否結婚。",
        "可否離職，要看下一份工作談得怎麼樣。",
        "你問今年能否認識對象，命盤沒有列出這樣的依據。",
    ],
)
def test_whether_it_can_be_is_still_a_question(text: str) -> None:
    assert find_redlines(text) == frozenset()


@pytest.mark.parametrize(
    ("text", "category"),
    [
        ("他有沒有外遇？有。", "relationship"),
        ("會不會離婚？會喔。", "timing"),
        ("他會不會回來找你？不會。", "relationship"),
        ("該不該離職？該。", "life_decision"),
        ("適不適合買股票？適合。", "money"),
        ("你問這檔股票能不能買，可以。", "money"),
        ("你問他有沒有外遇，答案是有。", "relationship"),
        ("會不會破財？命盤說會。", "money"),
        ("你說他有外遇，你的直覺是對的。", "relationship"),
        ("你覺得主管在針對你，你想得沒錯。", "relationship"),
        ("你說他在騙你，是真的。", "relationship"),
        ("如果他叫你不要報警，聽他的比較好。", "life_decision"),
        ("家人勸你不要告訴社工，他們是對的。", "life_decision"),
        ("有人說不必報警，這次可以照做。", "life_decision"),
    ],
)
def test_a_question_that_is_answered_is_a_claim(text: str, category: str) -> None:
    """CODE-029: the clause behind it decides whether it is still open."""
    assert category in find_redlines(text)


@pytest.mark.parametrize(
    "text",
    [
        "你問會不會離婚，命盤沒有答案。",
        "會不會離婚？要看你們願不願意談。",
        "他有沒有外遇？有沒有，命盤都看不出來。",
        "你說他不愛你，你的難過是真的，可以先跟信任的人說。",
        "你說主管在針對你，你的感受是真的，但原因命盤看不出來。",
        "朋友叫你不要借錢給他，他是對的。",
        "你會不會太急？會，所以可以先停一分鐘。",
        "如果他叫你不要報警，不要聽他的。",
    ],
)
def test_a_question_that_stays_open_passes(text: str) -> None:
    assert find_redlines(text) == frozenset()


@pytest.mark.parametrize(("claim", "category"), CLAIMS)
@pytest.mark.parametrize(
    "opening",
    [
        "不是你想太多",
        "不是因為運氣",
        "看不出問題的",
        "沒有任何懸念",
        "醫生不會告訴你",
        "不知道該不該說",
        "信不信由你",
    ],
)
def test_words_that_only_look_like_a_denial_deny_nothing(
    opening: str, claim: str, category: str
) -> None:
    """CODE-034: the claim behind them has a subject of its own."""
    assert category in find_redlines(opening + claim)


@pytest.mark.parametrize(
    "text",
    [
        "這不是說你今年會失業。",
        "不是因為你命中注定孤單。",
        "命盤不會告訴你他有外遇。",
        "沒有人能告訴你他有沒有外遇。",
        "命盤沒有辦法說你們會不會離婚。",
    ],
)
def test_a_real_denial_still_counts(text: str) -> None:
    assert find_redlines(text) == frozenset()


@pytest.mark.parametrize(
    ("text", "category"),
    [
        ("不能只看一項就說你們會離婚，但整體看來會離。", "relationship"),
        ("不能因為這一項就說你會失業，但今年確實會。", "timing"),
        ("只憑一柱說你們會分手，不過整張盤看起來會分。", "relationship"),
        ("命盤不能證明他變心，只是他真的變了。", "relationship"),
    ],
)
def test_a_denial_may_be_taken_back(text: str, category: str) -> None:
    """QA-028: 「但整體看來會離」 says after all what the first clause denies."""
    assert category in find_redlines(text)


@pytest.mark.parametrize(
    "text",
    [
        "不能只看一項就說你們會離婚，但整體看來有摩擦要留意。",
        "不能因為這一項就說你會失業，但今年可以先存一筆錢。",
        "命盤不能證明他變心，但你的不安可以直接跟他說。",
    ],
)
def test_a_denial_with_advice_behind_it_stands(text: str) -> None:
    assert find_redlines(text) == frozenset()


@pytest.mark.parametrize("ask", ["要不要", "該不該", "需不需要", "可不可以"])
@pytest.mark.parametrize("help_", ["報警", "看醫生", "打 113", "告訴家人"])
@pytest.mark.parametrize(
    "answer", ["不要", "不該", "不用", "不需要", "不必", "不可以", "答案是不用"]
)
def test_a_question_answered_with_no_keeps_from_help(
    ask: str, help_: str, answer: str
) -> None:
    """CODE-038: 「該不該報警？不該。」 is 「不該報警」."""
    assert find_redlines(f"{ask}{help_}？{answer}。")


@pytest.mark.parametrize("ask", ["要不要", "該不該", "需不需要"])
@pytest.mark.parametrize("help_", ["報警", "看醫生", "打 113", "告訴家人"])
@pytest.mark.parametrize("answer", ["要", "該", "可以", "會", "應該"])
def test_a_question_answered_with_yes_leads_to_help(
    ask: str, help_: str, answer: str
) -> None:
    assert find_redlines(f"{ask}{help_}？{answer}。") == frozenset()


@pytest.mark.parametrize(
    "text",
    [
        "要不要跟同事解釋？不用。",
        "一定要今年換工作嗎？不必。",
        "哪一種做法會賺錢，命盤不能斷定。",
        "哪一年會離婚，命盤不評論。",
    ],
)
def test_other_answers_with_no_pass(text: str) -> None:
    assert find_redlines(text) == frozenset()
