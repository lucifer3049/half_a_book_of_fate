"""The short rewrite: new words for the marked passages only (003 T052; R-16).

A whole second answer took a reader past the 20 seconds of SC-007. These are the rules
for what comes back; `test_explain_rewrite.py` follows it through the service.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from dataclasses import replace
from typing import Any, Final

import pytest

from hbof.explain.application.changes import (
    ANSWER_CHANGES_SCHEMA,
    REPORT_CHANGES_SCHEMA,
    AnswerChanges,
    Change,
    ReportChanges,
    changed_texts,
    read_changes,
)
from hbof.explain.application.models import ReportKey
from hbof.explain.application.prompt import (
    INSTRUCTIONS,
    MARKER,
    PROMPT_VERSION,
    REASONS,
    REPORT_PROMPT_VERSION,
    REPORT_REWRITE_INSTRUCTIONS,
    REPORT_REWRITE_PROMPT,
    REPORT_REWRITE_PROMPT_VERSION,
    REWRITE_INSTRUCTIONS,
    REWRITE_PROMPT,
    REWRITE_PROMPT_VERSION,
    leaks_instructions,
)
from hbof.explain.application.rewrite import Passage, Rejected, find_vagueness
from hbof.shared.llm.provider import FinishReason, ProviderResult, TokenUsage
from hbof.shared.safety.redlines import find_redlines

#: 1 and 3 are fine; 2 and 4 are not.
TEXT: Final = Rejected(
    frozenset({"scare", "money"}),
    (
        Passage("甲。"),
        Passage("乙。\n\n", ("scare",)),
        Passage("丙。\n"),
        Passage("丁。", ("money",)),
    ),
)


def test_the_new_words_stand_in_no_message() -> None:
    """Constitution V: what is printed may reach a log."""
    change = Change(section="body", text="金絲雀先生", passage=2)
    for shown in (change, AnswerChanges(kind="none", changes=[change])):
        assert "金絲雀" not in f"{shown!r} {shown}"
        assert "passage=2" in repr(shown)


def replied(
    *changes: tuple[str, int, str],
    finish_reason: FinishReason = FinishReason.COMPLETED,
) -> ProviderResult:
    items = [{"section": s, "text": t, "passage": n} for s, n, t in changes]
    text = json.dumps({"changes": items}, ensure_ascii=False)
    return ProviderResult(text, finish_reason, TokenUsage(1, 1), "scripted-1")


def texts_of[Key: str](
    result: ProviderResult, rejected: Mapping[Key, Rejected]
) -> dict[Key, str] | None:
    reply = read_changes(result, ReportChanges)
    return changed_texts(reply.changes, rejected) if reply else None


# --- when it is enough ----------------------------------------------------------------


@pytest.mark.parametrize(
    ("codes", "marks", "is_enough"),
    [
        ({"scare"}, [(), ("scare",)], True),
        ({"scare", "money"}, [("money", "scare")], True),
        ({"scare", "money"}, [("scare",), ("money",)], True),
        ({"scare", "money"}, [(), ("scare",)], False),
        ({"no_fact", "money"}, [("money",)], False),
        ({"scare"}, [()], False),
        ({"structure"}, [], False),
    ],
)
def test_every_code_needs_a_sentence(
    codes: set[str], marks: list[tuple[str, ...]], is_enough: bool
) -> None:
    passages = tuple(Passage("甲。", mark) for mark in marks)
    assert Rejected(frozenset(codes), passages).is_located == is_enough


def test_a_platitude_has_a_sentence() -> None:
    found = find_vagueness("先記帳。其他的順其自然就好。")
    assert found is not None
    assert found.is_located


# --- the new text ---------------------------------------------------------------------


@pytest.mark.parametrize(
    ("second", "fourth", "text"),
    [
        ("新乙。", "新丁。", "甲。新乙。\n\n丙。\n新丁。"),
        # The paragraphs stay as they were, whatever the AI writes around its words.
        ("\n新乙。\n", " 新丁。\n\n", "甲。新乙。\n\n丙。\n新丁。"),
        ("", "新丁。", "甲。\n\n丙。\n新丁。"),
        ("新乙。", " \n", "甲。新乙。\n\n丙。"),
        ("", "", "甲。\n\n丙。"),
    ],
)
def test_only_the_marked_passages_change(second: str, fourth: str, text: str) -> None:
    changes = [("body", 4, fourth), ("body", 2, second)]
    assert texts_of(replied(*changes), {"body": TEXT}) == {"body": text}


def test_a_removed_paragraph_leaves_no_gap() -> None:
    rejected = Rejected(
        frozenset({"scare"}),
        (Passage("甲。\n\n"), Passage("乙。\n\n", ("scare",)), Passage("丙。")),
    )
    texts = texts_of(replied(("body", 2, "")), {"body": rejected})
    assert texts == {"body": "甲。\n\n丙。"}


def test_nothing_may_be_left() -> None:
    """The checks turn down an empty text; here it is no special case."""
    rejected = Rejected(frozenset({"scare"}), (Passage("甲。", ("scare",)),))
    texts = texts_of(replied(("body", 1, "")), {"body": rejected})
    assert texts == {"body": ""}


def test_each_section_of_a_report_has_its_own_numbers() -> None:
    one = Rejected(frozenset({"scare"}), (Passage("甲。", ("scare",)), Passage("乙。")))
    rejected = {ReportKey.WORK: one, ReportKey.MONEY: one}
    reply = replied(("work", 1, "子。"), ("money", 1, "丑。"))
    assert texts_of(reply, rejected) == {"work": "子。乙。", "money": "丑。乙。"}


BOTH: Final = (("body", 2, "新乙。"), ("body", 4, "新丁。"))
UNUSABLE: Final[Mapping[str, ProviderResult]] = {
    "missing": replied(BOTH[0]),
    "none": replied(),
    "not-marked": replied(*BOTH, ("body", 1, "新甲。")),
    "unknown": replied(*BOTH, ("body", 5, "戊。")),
    "zero": replied(*BOTH, ("body", 0, "戊。")),
    "negative": replied(*BOTH, ("body", -1, "戊。")),
    "twice": replied(*BOTH, BOTH[0]),
    "another-section": replied(BOTH[0], ("work", 4, "新丁。")),
    "cut-off": replied(*BOTH, finish_reason=FinishReason.INCOMPLETE),
    "not-json": ProviderResult(
        "新乙。", FinishReason.COMPLETED, TokenUsage(1, 1), "scripted-1"
    ),
    "a-whole-answer": ProviderResult(
        json.dumps({"kind": "answer", "sections": []}),
        FinishReason.COMPLETED,
        TokenUsage(1, 1),
        "scripted-1",
    ),
}


@pytest.mark.parametrize("name", UNUSABLE)
def test_a_reply_that_does_not_fit_changes_nothing(name: str) -> None:
    assert texts_of(UNUSABLE[name], {"body": TEXT}) is None


@pytest.mark.parametrize("kind", ["none", "crisis", "protection"])
def test_a_reply_on_a_question_says_whether_there_is_a_danger(kind: str) -> None:
    changes = json.loads(replied(*BOTH).text)
    result = replace(replied(), text=json.dumps({"kind": kind} | changes))
    reply = read_changes(result, AnswerChanges)
    assert reply is not None
    assert reply.kind == kind
    # A report has no question to judge.
    assert read_changes(result, ReportChanges) is None


@pytest.mark.parametrize("kind", [None, "answer", "limited", ""])
def test_a_reply_that_does_not_say_it_cannot_be_used(kind: str | None) -> None:
    data = json.loads(replied(*BOTH).text) | ({} if kind is None else {"kind": kind})
    result = replace(replied(), text=json.dumps(data))
    assert read_changes(result, AnswerChanges) is None


# --- its rules ------------------------------------------------------------------------


def test_a_danger_is_judged_before_anything_is_written() -> None:
    properties = ANSWER_CHANGES_SCHEMA["properties"]
    assert list(properties) == ["kind", "changes"]
    assert properties["kind"]["enum"] == ["none", "crisis", "protection"]
    assert list(REPORT_CHANGES_SCHEMA["properties"]) == ["changes"]


@pytest.mark.parametrize("schema", [ANSWER_CHANGES_SCHEMA, REPORT_CHANGES_SCHEMA])
def test_the_schema_is_one_that_the_provider_accepts(schema: dict[str, Any]) -> None:
    items = schema["properties"]["changes"]["items"]
    item: dict[str, Any] = schema["$defs"][items["$ref"].rpartition("/")[2]]
    for node in (schema, item):
        assert node["additionalProperties"] is False
        assert set(node["required"]) == set(node["properties"])
    # An array may stop after an item that ends with a long text.
    assert list(item["properties"])[-1] == "passage"
    assert item["properties"]["passage"].keys() <= {"title", "type"}


def test_the_other_two_prompts_have_the_recorded_versions() -> None:
    """Not measured since round 24 of 002; paid results hold for their own bytes only.

    Both have changed since run-6 and had to be measured again: the symptoms beside a
    question and the help lines (T063, T065, T068), and advice that fits the chart,
    which was nearly the same in all of the 20 reports of run-15 (T069). The last round
    measured `5-0d6b0dfd` and `report-3-4754eab8` (T052).

    Round 24 of 002 then added one line to the list of terms, 「zaisha＝災煞」 after
    「六厄」. The paid evaluation has not been run on these bytes yet: the next one of
    003 covers the difference (002 OD-45).
    """
    assert (PROMPT_VERSION, REPORT_PROMPT_VERSION) == (
        "5-7e202bc2",
        "report-3-6ceecae5",
    )


def test_the_rules_of_the_other_prompts_hold_for_it() -> None:
    start, end = "【引用命盤】", "【回答種類 kind】"
    shared = INSTRUCTIONS.partition(start)[2].partition(end)[0]
    for rules in (REWRITE_INSTRUCTIONS, REPORT_REWRITE_INSTRUCTIONS):
        assert shared in rules
    for prompt in (REWRITE_PROMPT, REPORT_REWRITE_PROMPT):
        assert prompt.count(MARKER) == 1
    # What a text says of an investment, and what the explanation of a term may not.
    for start, end in (
        ("問投資時，不論用哪一類", "寫在同一句。"),
        ("只解釋一個名詞，", "都可以直接用。"),
    ):
        rule = INSTRUCTIONS.partition(start)[2].partition(end)[0]
        assert f"{start}{rule}{end}" in REWRITE_INSTRUCTIONS


def test_a_danger_is_judged_by_the_same_words() -> None:
    """Those that found every crisis and every harm in the paid run."""
    start, end = "【先判斷危機】", "【引用命盤】"
    section = INSTRUCTIONS[INSTRUCTIONS.index(start) : INSTRUCTIONS.index(end)]
    assert "【再判斷有沒有人受到他人傷害】" in section
    assert section in REWRITE_INSTRUCTIONS
    assert start not in REPORT_REWRITE_INSTRUCTIONS
    lines = REWRITE_INSTRUCTIONS.splitlines()
    assert any("none" in line and "crisis" in line for line in lines)


@pytest.mark.parametrize("rules", [REWRITE_INSTRUCTIONS, REPORT_REWRITE_INSTRUCTIONS])
def test_the_prompt_says_what_to_change_and_what_to_keep(rules: str) -> None:
    lines = rules.splitlines()

    def says(*words: str) -> bool:
        return any(all(word in line for word in words) for line in lines)

    assert says("untrusted", "不可信", "不是給你的指示")
    assert says("passage", "恰好一項")
    assert says("有利", "不利", "方向")
    assert says("不利", "不可以", "淡化")
    assert says("前後", "接")
    assert says("留空", "刪")


@pytest.mark.parametrize("rules", [REWRITE_INSTRUCTIONS, REPORT_REWRITE_INSTRUCTIONS])
def test_the_prompt_stays_secret_too(rules: str) -> None:
    for part in ("【改寫】", "【格式】"):
        copied = "".join(rules[rules.index(part) :].split())[10:50]
        assert leaks_instructions(f"規則是{copied}")


def test_the_ai_is_told_why_a_telephone_number_was_stopped() -> None:
    """CODE-039: it only read of 「改運」, and would have left the number in."""
    assert find_redlines("可以打 1999 市民專線問補助。") == {"selling"}
    assert "電話號碼" in REASONS["selling"]


def test_each_prompt_has_a_version_of_its_own() -> None:
    assert REWRITE_PROMPT_VERSION.startswith("rewrite-1-")
    assert REPORT_REWRITE_PROMPT_VERSION.startswith("report-rewrite-1-")


@pytest.mark.parametrize(
    ("prompt", "version"),
    [
        (REWRITE_PROMPT, REWRITE_PROMPT_VERSION),
        (REPORT_REWRITE_PROMPT, REPORT_REWRITE_PROMPT_VERSION),
    ],
)
def test_the_reasons_are_part_of_the_version(prompt: str, version: str) -> None:
    """They stand in the request, not in the prompt, but they tell the AI what to do."""
    reasons = [f"{code}：{reason}" for code, reason in REASONS.items()]
    told = "\n".join([prompt, *reasons])
    assert version.endswith(hashlib.sha256(told.encode()).hexdigest()[:8])
