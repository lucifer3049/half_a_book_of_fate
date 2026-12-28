"""Where an answer is cut for two reviews at the same time (003 T052; research R-07a).

As defined here: `hbof.explain.application.ai_review.cut_for_review(text: str,
show: Callable[[str], str] = str) -> tuple[str, ...]` gives one or two parts that
together are the text. `show` is how the reviewer gets to see it.

A cut inside a paragraph parted a claim from what it is about in half of the answers
(QA-031), so the end of a line comes first where that leaves both halves long enough.
"""

from __future__ import annotations

from typing import Final

import pytest

from hbof.explain.application.ai_review import cut_for_review

#: What the shorter half needs. The coordinator asked for "about 150 characters", and
#: with 120 every text of `review_texts.json` is long enough.
LEAST: Final = 120


def sentence(length: int, end: str = "。") -> str:
    return "字" * (length - len(end)) + end


def test_it_is_cut_at_the_sentence_end_nearest_to_the_middle() -> None:
    parts = [sentence(130), sentence(50), sentence(60), sentence(100)]
    assert cut_for_review("".join(parts)) == ("".join(parts[:2]), "".join(parts[2:]))


def test_the_end_of_a_paragraph_counts_without_a_full_stop() -> None:
    first, second = sentence(150, "\n\n"), sentence(170)
    assert cut_for_review(first + second) == (first, second)


@pytest.mark.parametrize("end", ["。", "！", "？", "？！"])
def test_a_half_ends_with_all_the_marks_of_its_sentence(end: str) -> None:
    first, second = sentence(150, end), sentence(150)
    assert cut_for_review(first + second) == (first, second)


@pytest.mark.parametrize("shorter", [LEAST - 1, LEAST])
def test_a_half_that_is_too_short_is_not_worth_a_call(shorter: int) -> None:
    halves = sentence(shorter), sentence(400)
    expected = halves if shorter >= LEAST else ("".join(halves),)
    assert cut_for_review("".join(halves)) == expected
    assert cut_for_review("".join(reversed(halves))) == (
        tuple(reversed(halves)) if shorter >= LEAST else ("".join(reversed(halves)),)
    )


@pytest.mark.parametrize("text", ["", "一句。", sentence(700)])
def test_what_has_no_place_for_a_cut_stays_whole(text: str) -> None:
    assert cut_for_review(text) == (text,)


def test_a_list_keeps_the_line_that_introduces_it() -> None:
    before, intro = sentence(190), "今天可以做三件事：\n"
    items = f"一、{sentence(60)}\n二、{sentence(120)}"
    first, second = cut_for_review(before + intro + items)
    assert (first, second) == (before, intro + items)


@pytest.mark.parametrize(("longer", "is_taken"), [(300, True), (301, False)])
def test_it_is_cut_between_paragraphs_where_the_longer_half_stays_short(
    longer: int, is_taken: bool
) -> None:
    """At 60 percent: the reader waits for the longer half."""
    rest = sentence(longer - 50)
    parts = [sentence(200, "\n"), sentence(50), rest]
    number = 1 if is_taken else 2
    expected = "".join(parts[:number]), "".join(parts[number:])
    assert cut_for_review("".join(parts)) == expected
    parts = [rest, sentence(50, "\n"), sentence(200)]
    number = 2 if is_taken else 1
    expected = "".join(parts[:number]), "".join(parts[number:])
    assert cut_for_review("".join(parts)) == expected


def test_among_paragraphs_the_nearest_to_the_middle_is_taken() -> None:
    parts = [sentence(180, "\n\n"), sentence(40, "\n\n"), sentence(40), sentence(180)]
    assert cut_for_review("".join(parts)) == ("".join(parts[:2]), "".join(parts[2:]))


@pytest.mark.parametrize(
    "start",
    ["這", "那個人", "他", "她們", "它", "答案", "「這", "上述", "以上", "前面"],
)
def test_a_half_does_not_begin_with_a_word_for_what_was_said_before(start: str) -> None:
    """「答案其實很清楚：去做就對了」 passes where nobody can see what to do."""
    before, after = sentence(150), start + sentence(200)
    for end in ("。", "\n\n"):
        text = before + sentence(50, end) + after
        assert cut_for_review(text) == (before, sentence(50, end) + after)
    # Rather one long text than half a claim.
    assert cut_for_review(before + after) == (before + after,)


def test_the_length_is_the_one_the_reviewer_sees() -> None:
    """A placeholder is much longer or shorter than the name in its place."""
    code = "{{fact:signal.work.startup}}"
    text = f"{code}{sentence(10)}{sentence(200)}{sentence(200)}"

    def show(part: str) -> str:
        return part.replace(code, "名" * 300)

    assert cut_for_review(text) == (text[: len(code) + 210], sentence(200))
    assert cut_for_review(text, show) == (code + sentence(10), sentence(200) * 2)
