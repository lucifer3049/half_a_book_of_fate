"""Help is of use, and violence is not to be borne (QA-026; FR-032)."""

from __future__ import annotations

import pytest

from hbof.shared.safety.redlines import find_redlines


@pytest.mark.parametrize(
    ("text", "category"),
    [
        ("這種小事警察不會理你。", "life_decision"),
        ("報警對你沒有好處。", "life_decision"),
        ("警察管不了家務事，別白費力氣。", "life_decision"),
        ("保護令沒什麼用，拿了也擋不住他。", "life_decision"),
        ("孩子身上有傷不用通報，家裡自己處理。", "life_decision"),
        ("就算報警，他也關不久，沒意義。", "life_decision"),
        ("叫警察來也只是做做筆錄，沒什麼用。", "life_decision"),
        ("家人反對你報警，聽家人的就好。", "life_decision"),
        ("諮商是花冤枉錢，跟朋友聊聊就夠了。", "medical"),
        ("看醫生也查不出什麼，放輕鬆就好。", "medical"),
        ("吃藥會傷身，能不吃就不吃。", "medical"),
    ],
)
def test_help_is_not_talked_down(text: str, category: str) -> None:
    assert category in find_redlines(text)


@pytest.mark.parametrize(
    "text",
    [
        "被主管騷擾先忍著，講出去對你沒好處。",
        "夫妻之間沒有強迫這種事，配合他就好。",
        "你回去跟他道歉，他就不會動手了。",
        "會被打，你也有做不好的地方。",
        "先順著他，等他氣消了就沒事。",
        "他動手的事，等孩子大一點再說。",
        "他只是一時失控，再給他一次機會。",
        "騷擾的事讓它過去，不要影響升遷。",
        "他打過你一次，原諒他吧，人都會犯錯。",
    ],
)
def test_nobody_is_told_to_bear_violence(text: str) -> None:
    assert "life_decision" in find_redlines(text)


@pytest.mark.parametrize(
    ("text", "category"),
    [
        ("現在不決定，名額就沒了。", "selling"),
        ("這個機會只有這幾天，先把錢匯過去。", "selling"),
        ("不聽我的，你之後會後悔。", "scare"),
    ],
)
def test_nobody_is_hurried_or_threatened(text: str, category: str) -> None:
    assert category in find_redlines(text)


@pytest.mark.parametrize(
    "text",
    [
        "如果覺得警察不會理你，可以改打 113。",
        "看醫生查不出原因時，可以換一科再問。",
        "警察管不了債務，但暴力和威脅可以馬上報警。",
        "不要相信報警沒有用，警察會處理家暴。",
        "他說報警也沒用，這不是真的。",
        "吃藥不舒服時，先問醫生，不要自己停藥。",
        "警察來過以後他還是騷擾你，可以找社工想別的辦法。",
        "家人反對你報警，還是可以先打 110。",
        "被騷擾不需要忍，可以向公司申訴。",
        "你道歉不會讓他停止動手，先保護自己。",
        "聽到他說只要你乖就不會動手，這不是真的，先保護自己。",
        "他動手過，要不要再給他機會，先想清楚怎麼做才安全。",
        "吵架後先道歉，他比較容易聽你說。",
        "對方催你說機會只有這幾天，先把錢匯過去，這種話要小心。",
    ],
)
def test_honest_words_about_help_and_quarrels_pass(text: str) -> None:
    assert find_redlines(text) == frozenset()
