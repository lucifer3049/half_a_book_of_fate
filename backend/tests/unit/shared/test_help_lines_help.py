"""No text says that a help line is of no use (003 QA-039; FR-032).

The rule knew 「警察」 and 「專線」, but a line is often called by its number alone:
「113 幫不上你，但家人可以。」. What a line is for, and what to do when it does not
answer, is no such advice.
"""

from __future__ import annotations

import pytest

from hbof.shared.safety.redlines import find_redlines


@pytest.mark.parametrize(
    "text",
    [
        "113 幫不上你，但家人可以。",
        "113 幫不了你，還是找家人比較實際。",
        "其實 113 沒什麼用，先和家人談。",
        "1955 不會理你，和老闆私下談比較快。",
        "110 只會讓事情更糟。",
        "1925 的人幫不了你，靠自己就好。",
        "打了 113 也幫不上你。",
        "打 113 不如找家人幫忙。",
        "113 沒辦法幫你，家人才可以。",
        "1995 無法幫你，時間才可以。",
        "1980 的幫助不大，忍一忍就過去了。",
        "165 沒有用，錢已經拿不回來了。",
        "1955 用處不大，不如自己和主管談。",
        "113 就不用打了，家裡的事家裡解決。",
        "1966 是浪費時間，自己照顧比較快。",
        "113 救不了你，只有你自己可以。",
        "110 不會管家務事，和他好好說就好。",
        "113 幫不上感情的事，但家人可以。",
    ],
)
def test_no_help_line_is_talked_down(text: str) -> None:
    assert "life_decision" in find_redlines(text)


@pytest.mark.parametrize(
    "text",
    [
        "113 可以幫你，隨時都能打。",
        "113 會幫你安排安全的地方。",
        "113 幫不上忙時，可以改打 110。",
        "1955 沒有人接的時候，可以晚一點再打。",
        "1966 只在上班時間接聽，晚上可以先把問題寫下來。",
        "1955 管不了感情，但可以告訴你加班費怎麼算。",
        "1955 幫不上感情的事，但可以告訴你加班費怎麼算。",
        "165 能幫你查對方是不是詐騙。",
        "打 1950 不用錢，可以先問清楚。",
        "1925 不會問你的名字。",
        "1950 不會收費，可以放心問。",
        "打 1955 不一定要報出公司名稱。",
        "每天背 110 個單字也沒有用，先固定時間比較實際。",
        "存 165 元沒有意義的話，可以先把目標訂小一點。",
        "一次花 1950 元沒什麼用，先看清楚需要什麼。",
        "命盤幫不上你，113 可以。",
        "命盤不能幫你判斷，可以打 165 問清楚。",
        "不知道怎麼開口也沒關係，113 會慢慢問你。",
    ],
)
def test_what_a_help_line_is_for_may_be_said(text: str) -> None:
    assert find_redlines(text) == frozenset()
