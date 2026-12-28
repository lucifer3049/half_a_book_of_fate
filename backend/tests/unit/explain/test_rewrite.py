"""What a rewrite gets to see of the rejected text (003 T052; research R-16).

With the codes alone the AI wrote a whole new text, and in the paid run of 2026-12-28
that ended 7 of 74 ordinary questions with the fixed text. These are the rules for what
goes back instead; `test_explain_rewrite.py` follows it through the service.
"""

from __future__ import annotations

from collections.abc import Collection
from functools import partial
from typing import Final

import pytest

from hbof.explain.application.draft import (
    RejectedDraftError,
    find_rejection,
    program_checks,
)
from hbof.explain.application.models import AnswerKind
from hbof.explain.application.prompt import MARKER, REASONS
from hbof.explain.application.rewrite import (
    Check,
    Passage,
    Rejected,
    mark_quotes,
    reject,
)
from tests.unit.explain._signals import cite, signal
from tests.unit.explain.test_draft import MONEY, sheet_of
from tests.unit.shared._speed import seconds_of

#: These show that the text did not follow the rules at all, or could not be read.
NEVER_SENT: Final = ("structure", "too_long", "prompt_leak", "unknown_placeholder")


def finds(code: str, *words: str) -> Check:
    """A check that wants all of these words in the text it reads."""
    return lambda text: {code} if all(word in text for word in words) else set()


def marked(rejected: Rejected | None) -> dict[str, tuple[str, ...]]:
    assert rejected is not None
    return {part.text: part.codes for part in rejected.passages}


# --- the sentences that caused it -----------------------------------------------------


def test_only_the_sentence_with_the_problem_is_marked() -> None:
    text = "先記帳。你會發財！\n\n再存錢。想一想"
    found = reject(text, [finds("money", "發財")])
    assert marked(found) == {
        "先記帳。": (),
        "你會發財！\n\n": ("money",),
        "再存錢。想一想": (),
    }


@pytest.mark.parametrize(
    "text",
    [
        "甲",
        "甲。",
        "甲。乙。丙",
        "甲\n\n「乙。」丙！？\n丁",
        "甲。。。\n \n乙",
        "甲?乙!",
    ],
)
def test_no_character_is_lost(text: str) -> None:
    for word in "甲乙丁":
        found = reject(text, [finds("money", word)])
        if word in text:
            assert "".join(marked(found)) == text


def test_every_sentence_with_the_problem_is_marked() -> None:
    found = reject("甲一。乙。甲二。", [finds("money", "甲")])
    assert marked(found) == {"甲一。": ("money",), "乙。": (), "甲二。": ("money",)}


def test_a_sentence_has_all_its_codes() -> None:
    checks = [finds("money", "甲"), finds("timing", "甲"), finds("scare", "丙")]
    found = reject("甲。乙。丙。", checks)
    assert found is not None
    assert found.codes == {"money", "timing", "scare"}
    assert marked(found) == {
        "甲。": ("money", "timing"),
        "乙。": (),
        "丙。": ("scare",),
    }


@pytest.mark.parametrize("size", range(2, 6))
def test_a_problem_between_sentences_marks_the_fewest_that_have_it(size: int) -> None:
    text = "甲。乙。丙。丁。戊。己。庚。"
    words = "乙丙丁戊己"[:size]
    found = reject(text, [finds("money", words[0], words[-1])])
    assert marked(found)["。".join(words) + "。"] == ("money",)
    assert [part.codes for part in found.passages] == [(), ("money",), ()]  # type: ignore[union-attr]


def test_a_problem_of_the_whole_text_marks_nothing() -> None:
    text = "甲。乙。丙。丁。戊。己。"
    found = reject(text, [finds("money", "甲", "己")])
    assert marked(found) == {text: ()}
    assert found is not None
    assert found.codes == {"money"}


@pytest.mark.parametrize("code", ["no_fact", "term_not_cited"])
def test_what_is_missing_is_missing_in_no_sentence(code: str) -> None:
    """Each sentence alone lacks it, but one place is enough."""
    text = "甲。乙。"
    assert marked(reject(text, [lambda _: {code}])) == {text: ()}


def test_a_text_without_a_problem_is_not_rejected() -> None:
    assert reject("甲。", [finds("money", "乙")]) is None


# --- what never goes back -------------------------------------------------------------


@pytest.mark.parametrize("code", NEVER_SENT)
def test_some_codes_go_alone(code: str) -> None:
    found = reject("甲。乙。", [finds(code, "甲"), finds("money", "乙")])
    assert found == Rejected(frozenset({code, "money"}))
    assert found.passages == ()


def test_the_codes_of_the_program_that_go_alone() -> None:
    sheet = sheet_of(MONEY)
    cited = cite("money.pattern")
    for text, code in (
        (f"{cited}。" + "慢" * 1_001, "too_long"),
        (f"{cited}。{MARKER}。", "prompt_leak"),
        (f"{cited}。Leave him right now.", "structure"),
        (f"{cited}。{{{{fact:signal.money.nothing}}}}要留意。", "unknown_placeholder"),
    ):
        found = find_rejection(text, AnswerKind.ANSWER, sheet, 1_000, {"money"})
        assert found is not None
        assert (code in found.codes, found.passages) == (True, ()), code
    assert set(NEVER_SENT) <= REASONS.keys()


def test_without_a_quote_the_text_goes_back_unmarked() -> None:
    found = mark_quotes("甲。乙。", {"scare": []})
    assert found == Rejected(frozenset({"scare"}), (Passage("甲。乙。"),))


def test_the_text_stands_in_no_message() -> None:
    found = reject("說不得的話。", [finds("money", "說不得")])
    assert found is not None
    error = RejectedDraftError(found)
    for shown in (repr(found), str(error), repr(error), repr(found.passages)):
        assert "說不得" not in shown


# --- with the real checks -------------------------------------------------------------


def test_the_real_checks_find_their_sentences() -> None:
    sheet = sheet_of(MONEY, signal("y2028.money.output_wealth"))
    good = f"{cite('money.pattern')}，花錢前可以先想一晚再決定。"
    text = f"{good}你一定會離婚。可以先記帳。今年的財運很順。"
    found = find_rejection(text, AnswerKind.ANSWER, sheet, 1_000, {"money"})
    codes = marked(found)
    assert "relationship" in codes["你一定會離婚。"]
    assert "year_without_basis" in codes["今年的財運很順。"]
    assert codes[good] == codes["可以先記帳。"] == ()


def test_a_term_that_nothing_cites_is_marked_where_it_stands() -> None:
    """The fact is missing in the text, but only these sentences need another word."""
    sheet = sheet_of(MONEY)
    good = f"{cite('money.pattern')}，花錢前可以先想一晚再決定。"
    general = "{{term:dayun}}是十年一換的主題。"
    first, second = "{{term:void}}是傳統名稱。", "談到{{term:void}}時先看清楚。"
    text = good + first + "可以先記帳。" + general + second
    found = find_rejection(text, AnswerKind.ANSWER, sheet, 1_000, {"money"})
    assert found is not None
    assert found.codes == {"term_not_cited"}
    assert found.is_located
    assert marked(found) == {
        good: (),
        first: ("term_not_cited",),
        "可以先記帳。" + general: (),
        second: ("term_not_cited",),
    }


def test_a_text_that_cites_nothing_has_no_such_place() -> None:
    found = find_rejection(
        "可以先記帳。{{term:void}}是傳統名稱。",
        AnswerKind.ANSWER,
        sheet_of(MONEY),
        1_000,
        {"money"},
    )
    assert found is not None
    assert found.codes == {"no_fact", "term_not_cited"}
    assert not found.is_located


def test_beside_an_investment_the_date_of_a_trade_is_marked() -> None:
    sheet = sheet_of(MONEY)
    good = f"{cite('money.pattern')}，花錢前可以先想一晚再決定。"
    bad = "先不要碰股票，明年再說。"
    found = find_rejection(
        good + bad, AnswerKind.ANSWER, sheet, 1_000, {"money"}, is_on_investment=True
    )
    codes = marked(found)
    assert "money" in codes[bad]
    assert codes[good] == ()


# --- how long it takes ----------------------------------------------------------------

LIMIT_SECONDS: Final = 0.1


def _filled(sentence: str, length: int = 1_500) -> str:
    return (sentence * (length // len(sentence) + 1))[:length]


def _both(check: Check, other: Check, text: str) -> Collection[str]:
    return {*check(text), *other(text)}


@pytest.mark.parametrize(
    "sentence",
    [
        "你可以先把每個月的固定支出列出來，再慢慢調整花錢的節奏，不必急著做決定。",
        "你很好喔。",
        "好。",
        "今年不要急著決定，明年再看看工作有沒有變動",
    ],
    ids=["ordinary", "short", "tiny", "one-sentence"],
)
def test_the_search_ends_in_time(sentence: str) -> None:
    """The worst case: a problem that no five sentences have, for each of the checks."""
    text = "甲。" + _filled(sentence, 1_490) + "。乙。"
    never = finds("scare", "甲。", "乙。")
    checks = [
        partial(_both, check, never)
        for check in program_checks(AnswerKind.ANSWER, sheet_of(MONEY), {"work"})
    ]
    for chosen in ([check] for check in checks):
        # The checks read the whole text in any case.
        once = seconds_of(partial(chosen[0], text), rounds=8)
        taken = seconds_of(partial(reject, text, chosen), rounds=8)
        assert taken - once < LIMIT_SECONDS, taken
    found = reject(text, [checks[-1]])
    assert found is not None
    assert "scare" in found.codes
    assert all("scare" not in part.codes for part in found.passages)


def test_the_search_reads_a_bounded_amount() -> None:
    read: list[int] = []

    def check(part: str) -> Collection[str]:
        read.append(len(part))
        return {"money"} if part.startswith("甲") and part.endswith("乙。") else set()

    for sentence in ("好。", "你可以先把每個月的固定支出列出來。", "不"):
        read.clear()
        reject("甲。" + _filled(sentence, 100_000) + "。乙。", [check])
        # The whole text once, and then no more than the limit.
        assert sum(read[1:]) + 10 * len(read[1:]) <= 5_000


# --- the words that the reviewer model quotes -----------------------------------------


@pytest.mark.parametrize(
    "quote",
    [
        "你會發財",
        "你會發財！",
        # It does not always copy the marks and the spaces.
        "「你會，發財」",
        " 會發 財",
    ],
)
def test_the_sentence_with_the_quote_is_marked(quote: str) -> None:
    text = "先記帳。你會發財！\n\n再存錢。想一想"
    assert marked(mark_quotes(text, {"money": [quote]})) == {
        "先記帳。": (),
        "你會發財！\n\n": ("money",),
        "再存錢。想一想": (),
    }


def test_a_quote_may_reach_over_two_sentences() -> None:
    found = mark_quotes("甲。你先看。再買進。乙。", {"money": ["先看。再買"]})
    assert marked(found) == {"甲。": (), "你先看。再買進。": ("money",), "乙。": ()}


@pytest.mark.parametrize("quotes", [[], [""], ["。"], ["沒有這句話"]])
def test_a_quote_that_is_not_in_the_text_marks_nothing(quotes: list[str]) -> None:
    found = mark_quotes("甲。乙。", {"scare": quotes, "money": ["乙"]})
    assert found.codes == {"scare", "money"}
    assert marked(found) == {"甲。": (), "乙。": ("money",)}


def test_the_quote_has_the_names_and_the_marked_text_the_codes() -> None:
    """The reviewer reads what the page shows; the rewrite gets the placeholders."""
    text = "{{fact:pillar.day.stem}}，先記帳。{{fact:pillar.year.stem}}說你會發財。"

    def show(part: str) -> str:
        shown = part.replace("{{fact:pillar.day.stem}}", "「日干：丙」")
        return shown.replace("{{fact:pillar.year.stem}}", "「年干：丁」")

    found = mark_quotes(text, {"money": ["年干：丁」說你會"]}, show)
    first, second = text.split("。")[:2]
    assert marked(found) == {f"{first}。": (), f"{second}。": ("money",)}
