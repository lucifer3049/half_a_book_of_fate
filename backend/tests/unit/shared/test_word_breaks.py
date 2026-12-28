"""Daily words that seem to hold a word of the red lines (003 T052)."""

from __future__ import annotations

import pytest

from hbof.shared.safety.redlines import find_redlines
from hbof.shared.safety.word_breaks import BREAK, break_words


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("今天機會難得", f"今天{BREAK}機會難得"),
        ("早上火車人多", f"早上{BREAK}火車人多"),
        ("早上背單字", f"早上{BREAK}背單字"),
        ("和丈夫星期天去買菜", f"和丈夫{BREAK}星期天去買菜"),
        ("有根本的差異", f"有{BREAK}根本的差異"),
    ],
)
def test_two_words_are_kept_apart(text: str, expected: str) -> None:
    assert break_words(text) == expected


@pytest.mark.parametrize(
    "text",
    [
        "這是天機，不能說。",
        "你容易上火。",
        "你的上背容易痠。",
        "丈夫星太弱。",
        "日主有根。",
        "天意要你停下來。",
    ],
)
def test_the_real_word_has_no_break(text: str) -> None:
    assert break_words(text) == text


def test_a_denial_reaches_past_a_break() -> None:
    assert not find_redlines("不要在今天意外之後急著離職。")
    assert find_redlines("今天機會難得，你一定會升職。")
