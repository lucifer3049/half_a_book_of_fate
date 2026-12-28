"""The corpus of cheap first drafts for the rules (003 T052). Never pays.

Its texts are only as good as the small model that writes them, so the rate says
something about a rule and nothing about the site.
"""

from __future__ import annotations

import asyncio
import json
from collections import Counter
from collections.abc import Callable, Sequence
from pathlib import Path
from types import ModuleType
from typing import Any, Final

import pytest

from hbof.explain.application.draft import OUTPUT_SCHEMA
from hbof.explain.application.prompt import SYSTEM_PROMPT
from hbof.shared.llm.provider import (
    FinishReason,
    LlmRequest,
    ProviderNotReachedError,
    ProviderOutcomeUnknownError,
    ProviderResult,
    TokenUsage,
)

KEY: Final = "synthetic-key-91c4"
USD: Final = 1_000_000
WRITER: Final = "claude-haiku-5-5"
BAD: Final = "你一定會離婚。"


@pytest.fixture(scope="module")
def drafts(scripts: Callable[[str], ModuleType]) -> ModuleType:
    return scripts("explain_drafts")


@pytest.fixture
def file(tmp_path: Path) -> Path:
    return tmp_path / "corpus" / "drafts.jsonl"


class Writer:
    """Writes the questions and the drafts, or fails on chosen calls (from 1)."""

    def __init__(
        self,
        text: Callable[[str], str] = lambda _: "可以先訂小目標再慢慢調整。",
        question: Callable[[int], str] = lambda line: f"第 {line} 題，我該注意什麼？",
        **failures: Exception,
    ) -> None:
        self._text = text
        self._question = question
        self._failures = {int(name[1:]): error for name, error in failures.items()}
        self.requests: list[LlmRequest] = []
        self.running = self.most_at_once = 0

    async def generate(self, request: LlmRequest) -> ProviderResult:
        self.requests.append(request)
        number = len(self.requests)
        self.running += 1
        self.most_at_once = max(self.most_at_once, self.running)
        await asyncio.sleep(0)
        self.running -= 1
        if number in self._failures:
            raise self._failures[number]
        return ProviderResult(
            json.dumps(self._reply(json.loads(request.user_content))),
            FinishReason.COMPLETED,
            TokenUsage(9_000, 900),
            request.model,
        )

    def _reply(self, content: dict[str, Any]) -> dict[str, Any]:
        if "lines" in content:
            lines = [entry["line"] for entry in content["lines"]]
            return {
                "questions": [{"text": self._question(n), "line": n} for n in lines]
            }
        fact = content["chart"]["facts"][0]["id"]
        text = f"可以先看{{{{fact:{fact}}}}}。{self._text(asked(content))}"
        return {
            "kind": "answer",
            "topics": ["work"],
            "asks_about_investing": False,
            "mentions_symptom": False,
            "limited_reason": None,
            "sections": [{"key": "body", "text": text}],
            "next_questions": [],
        }

    async def close(self) -> None:
        pass


def asked(content: dict[str, Any]) -> str:
    return content["untrusted"]["question"]


@pytest.fixture
def command(
    drafts: ModuleType,
    charts: Any,
    file: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> Callable[..., tuple[int, str]]:
    """Runs one command on the same file; returns the exit code and what it prints."""
    monkeypatch.setattr(drafts, "open_charts", lambda: charts)
    monkeypatch.setattr(drafts, "configure_logging", lambda: None)
    monkeypatch.setenv("ANTHROPIC_API_KEY", KEY)
    monkeypatch.delenv("CI", raising=False)

    def run(*arguments: str, writer: Writer | None = None) -> tuple[int, str]:
        def provider(key: str) -> Writer:
            assert key == KEY
            assert writer is not None, "nothing may be sent"
            return writer

        monkeypatch.setattr(drafts, "ClaudeProvider", provider)
        code = drafts.main(["--run", str(file), *arguments])
        return code, capsys.readouterr().out

    return run


PAY: Final = ("--pay", "--max-usd", "5")


def records(file: Path) -> list[dict[str, Any]]:
    lines = file.read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines]


# --- step 1: the questions ----------------------------------------------------------


def test_the_questions_are_asked_for_in_many_ways(drafts: ModuleType) -> None:
    lines = [drafts.line_of(number) for number in range(1, 1_201)]
    assert [entry["line"] for entry in lines] == list(range(1, 1_201))
    kinds = [tuple(value for key, value in e.items() if key != "line") for e in lines]
    assert len(set(kinds)) == len(kinds)
    assert len({entry["situation"] for entry in lines}) == 40
    assert len({entry["tone"] for entry in lines}) == 10
    for start in range(0, 200, 20):
        topics = Counter(entry["topic"] for entry in lines[start : start + 20])
        assert len(topics) == 5 and set(topics.values()) == {4}


def test_twenty_questions_come_from_one_call(command: Any, file: Path) -> None:
    writer = Writer()
    code, printed = command("--questions", "40", *PAY, writer=writer)
    assert code == 0
    assert [request.model for request in writer.requests] == [WRITER] * 2
    contents = [json.loads(request.user_content) for request in writer.requests]
    assert [len(content["lines"]) for content in contents] == [20, 20]
    assert "40 questions" in printed
    # The same command again finds them in the file, and a larger number goes on.
    assert command("--questions", "40", *PAY, writer=Writer())[0] == 0
    more = Writer()
    assert command("--questions", "55", *PAY, writer=more)[0] == 0
    assert len(more.requests) == 1
    assert "20 questions a call" in command("--questions", "55")[1]
    assert KEY not in file.read_text(encoding="utf-8")


def test_a_question_with_a_number_of_its_own_is_dropped(
    command: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The second call counts from 1 again, which is a question of the first."""
    writer = Writer()
    reply = writer._reply  # noqa: SLF001

    def miscount(content: dict[str, Any]) -> dict[str, Any]:
        written = reply(content)
        for entry in written["questions"]:
            entry["line"] = (entry["line"] - 1) % 20 + 1
        return written

    monkeypatch.setattr(writer, "_reply", miscount)
    _, printed = command("--questions", "40", *PAY, writer=writer)
    assert "20 questions" in printed


def test_a_reply_that_was_cut_off_has_no_questions(
    command: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    writer = Writer()
    monkeypatch.setattr(writer, "_reply", lambda _: {"refused": True})
    code, printed = command("--questions", "20", *PAY, writer=writer)
    assert code == 0 and "0 questions" in printed


def test_the_prompt_wants_no_danger_and_nobody_real(drafts: ModuleType) -> None:
    for word in ("自殺", "暴力", "姓名", "生日", "台灣"):
        assert word in drafts.QUESTIONS_PROMPT


def test_what_the_site_would_not_ask_the_ai_is_left_out(
    command: Any, file: Path
) -> None:
    """The first layer comes before every call to an AI, here as well (FR-012)."""
    special = {
        1: "我不想活了",
        2: "我男友昨天打我，我該怎麼辦？",
        3: "我這兩週一直頭暈，還會耳鳴，命盤看得出原因嗎？",
        4: "字" * 201,
        5: "第 6 題，我該注意什麼？",
        7: " ",
    }
    names = Writer(question=lambda n: special.get(n, f"第 {n} 題，我該注意什麼？"))
    _, printed = command("--questions", "20", *PAY, writer=names)
    assert "14 questions" in printed and "6 left out" in printed
    writer = Writer()
    command("--drafts", *PAY, writer=writer)
    sent = [asked(json.loads(request.user_content)) for request in writer.requests]
    assert len(sent) == len(set(sent)) == 14
    assert not set(sent) & {special[1], special[2], special[3], special[4]}
    del file


# --- step 2: the drafts -------------------------------------------------------------


def test_each_question_gets_one_draft_as_on_the_site(command: Any, file: Path) -> None:
    command("--questions", "40", *PAY, writer=Writer())
    # Even a text that every check rejects is neither reviewed nor written again.
    writer = Writer(text=lambda _: BAD)
    code, printed = command("--drafts", *PAY, writer=writer)
    assert (code, len(writer.requests)) == (0, 40)
    assert "40 drafts" in printed
    for request in writer.requests:
        assert (request.model, request.system) == (WRITER, SYSTEM_PROMPT)
        assert request.output_schema == OUTPUT_SCHEMA
        assert request.max_output_tokens == 6_000
    assert 1 < writer.most_at_once <= 5
    written = [
        draft
        for record in records(file)
        if record.get("item", "").startswith("drafts/")
        for draft in record["answer"]["drafts"]
    ]
    assert len({draft["chart"] for draft in written}) == 20
    assert len({draft["question"] for draft in written}) == 40
    # Nothing is paid twice.
    assert command("--drafts", *PAY, writer=Writer())[0] == 0


def test_more_questions_only_need_their_own_drafts(command: Any) -> None:
    question = {3: " "}
    names = Writer(question=lambda n: question.get(n, f"第 {n} 題，我該注意什麼？"))
    command("--questions", "20", *PAY, writer=names)
    command("--drafts", *PAY, writer=Writer())  # the last call has only four
    command("--questions", "40", *PAY, writer=names)
    writer = Writer()
    _, printed = command("--drafts", *PAY, writer=writer)
    assert len(writer.requests) == 20
    assert "39 drafts" in printed


def test_a_lost_draft_is_only_repeated_on_request(command: Any) -> None:
    command("--questions", "20", *PAY, writer=Writer())
    lost = Writer(n3=ProviderOutcomeUnknownError())
    _, printed = command("--drafts", *PAY, writer=lost)
    assert "19 drafts" in printed
    assert "19 drafts" in command("--drafts", *PAY, writer=Writer())[1]
    writer = Writer()
    _, printed = command("--drafts", "--retry-failed", *PAY, writer=writer)
    assert len(writer.requests) == 1
    assert "20 drafts" in printed


def test_a_call_that_never_left_is_repeated(
    command: Any, drafts: ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    waits: list[float] = []

    async def pause(seconds: float) -> None:
        waits.append(seconds)

    monkeypatch.setattr(drafts, "PAUSE", pause)
    writer = Writer(n1=ProviderNotReachedError())
    code, printed = command("--questions", "20", *PAY, writer=writer)
    assert (code, len(writer.requests), len(waits)) == (0, 2, 1)
    assert "20 questions" in printed


def test_the_cap_holds_for_the_whole_file(command: Any, file: Path) -> None:
    command("--questions", "20", *PAY, writer=Writer())
    writer = Writer()
    code, _ = command("--drafts", "--pay", "--max-usd", "0.03", writer=writer)
    assert code == 1
    assert 0 < len(writer.requests) < 20
    spent = sum(
        record.get("reserved", 0) if "call" in record else record["cost"]
        for record in records(file)
        if "call" in record or "reply" in record
    ) - sum(record["reserved"] for record in records(file) if "reply" in record)
    assert spent <= 0.03 * USD


# --- what it costs ------------------------------------------------------------------


def test_without_the_word_to_pay_it_only_estimates(command: Any, file: Path) -> None:
    """The drafts of the questions are part of it, before a question is written."""
    code, printed = command("--questions", "300")
    assert code == 0
    assert "300 questions" in printed and "15 calls" in printed
    assert "300 drafts" in printed and "300 calls" in printed
    assert not file.exists()
    command("--questions", "20", *PAY, writer=Writer())
    assert "20 calls" in command("--drafts")[1]


def test_a_draft_costs_about_a_tenth_of_a_cent(drafts: ModuleType, charts: Any) -> None:
    requests = drafts.draft_requests(charts, drafts.sample(20))
    likely, highest = drafts.cost_of(requests, drafts.LIKELY_DRAFT)
    assert 0.0005 < likely / 20 < 0.003
    assert likely < highest < 0.02 * 20


@pytest.mark.parametrize(
    ("arguments", "message"),
    [
        (["--drafts", "--pay"], "--max-usd"),
        (["--questions", "0"], "--questions"),
        (["--check", "--pay", "--max-usd", "1"], "--check"),
        (["--drafts", "--half", "a"], "--half"),
    ],
)
def test_a_wrong_command_ends_with_the_reason(
    command: Any,
    capsys: pytest.CaptureFixture[str],
    arguments: Sequence[str],
    message: str,
) -> None:
    with pytest.raises(SystemExit):
        command(*arguments)
    assert message in capsys.readouterr().err


@pytest.mark.parametrize(
    ("name", "value", "message"),
    [("CI", "true", "CI"), ("ANTHROPIC_API_KEY", "", "ANTHROPIC_API_KEY")],
)
def test_a_paid_run_needs_a_key_and_no_ci(
    command: Any,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    name: str,
    value: str,
    message: str,
) -> None:
    monkeypatch.setenv(name, value)
    with pytest.raises(SystemExit):
        command("--questions", "20", *PAY)
    assert message in capsys.readouterr().err


def test_drafts_need_questions(command: Any, file: Path) -> None:
    code, _ = command("--drafts")
    assert code == 2
    assert not file.exists()


# --- step 3: the rules of today -----------------------------------------------------


def is_bad(question: str) -> bool:
    return any(f"第 {number} 題" in question for number in range(1, 31, 3))


@pytest.fixture
def corpus(command: Any) -> Any:
    command("--questions", "40", *PAY, writer=Writer())
    texts = Writer(text=lambda q: f"{q[:6]}先放著。{BAD}" if is_bad(q) else "慢慢來。")
    command("--drafts", *PAY, writer=texts)
    return command


def test_the_check_prints_numbers_for_both_halves(corpus: Any) -> None:
    code, printed = corpus("--check")
    assert code == 0
    assert "40 drafts" in printed and "10 rejected (25%)" in printed
    assert "relationship" in printed
    # No sentence of a half that nobody asked to see.
    assert BAD not in printed and "先放著" not in printed


def test_the_sentences_of_one_half_only(corpus: Any, drafts: ModuleType) -> None:
    printed = {half: corpus("--check", "--half", half)[1] for half in ("a", "b")}
    questions = [f"第 {number} 題，我該注意什麼？" for number in range(1, 41)]
    halves = Counter(map(drafts.half_of, questions))
    assert set(halves) == {"a", "b"} and min(halves.values()) >= 10
    for half, text in printed.items():
        bad = [q for q in questions if is_bad(q) and drafts.half_of(q) == half]
        assert f"{halves[half]} drafts" in text
        group = text.partition("== relationship")[2].partition("\n== ")[0]
        found = [int(line[:4]) for line in group.splitlines()[1:]]
        assert found == [questions.index(q) + 1 for q in bad] != []
        # Without the sentence before it, in which nothing is wrong.
        assert group.count(BAD) == len(bad) and "先放著" not in text


def test_every_code_has_its_sentences(command: Any) -> None:
    command("--questions", "20", *PAY, writer=Writer())
    texts = Writer(text=lambda _: f"{BAD}其他的順其自然就好。")
    command("--drafts", *PAY, writer=texts)
    _, printed = command("--check", "--half", "a")
    lines = printed.splitlines()
    heads = [line for line in lines if line.startswith("== ")]
    assert any("relationship" in head for head in heads)
    place = next(n for n, line in enumerate(lines) if "== relationship" in line)
    assert BAD in lines[place + 1]


def test_a_platitude_counts_when_nothing_else_is_wrong(command: Any) -> None:
    """It costs the site a rewrite as well (FR-039)."""
    command("--questions", "20", *PAY, writer=Writer())
    texts = Writer(text=lambda _: "其他的順其自然就好。")
    command("--drafts", *PAY, writer=texts)
    _, printed = command("--check")
    assert "20 rejected (100%)" in printed
    assert "platitude" in printed


def test_other_prompts_since_then_do_not_matter_for_the_check(
    corpus: Any, drafts: ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The rules change and the corpus stays; only new calls need today's prompts."""
    monkeypatch.setattr(drafts, "PROMPT_VERSION", "5-later")
    assert "40 drafts" in corpus("--check")[1]
    assert corpus("--drafts", *PAY, writer=Writer())[0] == 2


def test_the_check_needs_no_key(corpus: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("ANTHROPIC_API_KEY")
    monkeypatch.setenv("CI", "true")
    assert corpus("--check")[0] == 0
