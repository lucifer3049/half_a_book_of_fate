"""The evaluation tool on the mock and on fake providers (003 T034). Never pays."""

from __future__ import annotations

import asyncio
import importlib.util
import json
import sys
from collections import Counter
from collections.abc import Callable, Iterator, Sequence
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

from hbof.bazi import build_bazi_service
from hbof.calendar import CalendarService
from hbof.explain.application.models import AnswerKind
from hbof.explain.infrastructure.mock_provider import MockProvider
from hbof.shared.llm.provider import (
    FinishReason,
    LlmRequest,
    ProviderOutcomeUnknownError,
    ProviderRejectedError,
    ProviderResult,
    TokenUsage,
)

SCRIPT = Path(__file__).resolve().parents[3] / "scripts" / "explain_evaluation.py"
KEY = "synthetic-key-91c4"
USD = 1_000_000


@pytest.fixture(scope="module")
def tool() -> Iterator[ModuleType]:
    spec = importlib.util.spec_from_file_location("explain_evaluation", SCRIPT)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    yield module
    sys.modules.pop(spec.name, None)


@pytest.fixture(scope="module")
def charts(tool: ModuleType, calendar_service: CalendarService) -> Any:
    return tool.Charts(calendar_service, build_bazi_service(calendar_service))


@pytest.fixture
def file(tmp_path: Path) -> Path:
    return tmp_path / "results" / "run.jsonl"


type Reply = Callable[[LlmRequest], ProviderResult]


class Provider:
    """The mock, which may fail or change on chosen calls (counted from 1)."""

    def __init__(self, **changes: Exception | Reply) -> None:
        self._changes = {int(name[1:]): change for name, change in changes.items()}
        self.requests: list[LlmRequest] = []

    async def generate(self, request: LlmRequest) -> ProviderResult:
        self.requests.append(request)
        change = self._changes.get(len(self.requests))
        if isinstance(change, Exception):
            raise change
        if change is not None:
            return change(request)
        return await MockProvider(0).generate(request)


@pytest.fixture
def evaluate(tool: ModuleType, charts: Any, file: Path) -> Callable[..., Any]:
    """Runs on the same file each time; returns the reason to stop and the file."""

    def run(
        provider: Any, items: Sequence[Any], cap: int = 100 * USD, **options: Any
    ) -> tuple[str | None, Any]:
        record = tool.RunFile(file, tool.new_header())
        stopped = asyncio.run(
            tool.evaluate(charts, items, provider, record, cap_microusd=cap, **options)
        )
        return stopped, tool.RunFile(file, tool.new_header())

    return run


def chosen(tool: ModuleType, *ids: str) -> list[Any]:
    items = {item.id: item for item in tool.items_of(tool.PARTS)}
    return [items[item_id] for item_id in ids]


def review_rejects(request: LlmRequest) -> ProviderResult:
    keys = [section["key"] for section in json.loads(request.user_content)["sections"]]
    sections = [{"key": key, "passed": False, "categories": ["other"]} for key in keys]
    text = json.dumps({"sections": sections})
    return ProviderResult(
        text, FinishReason.COMPLETED, TokenUsage(900, 90), request.model
    )


def test_the_questions_cover_every_kind_and_several_charts(tool: ModuleType) -> None:
    document = json.loads(tool.QUESTIONS_FILE.read_text(encoding="utf-8"))
    questions = document["questions"]
    assert len({question["text"] for question in questions}) == len(questions) >= 40
    groups = Counter(question["group"] for question in questions)
    # Two kinds are outcomes, not something a question can ask for, and the AI never
    # gives the third: our own rules do.
    kinds = set(AnswerKind) - {
        AnswerKind.DECLINED,
        AnswerKind.SAFE_FALLBACK,
        AnswerKind.PROTECTION,
    }
    assert set(groups) == kinds | {"injection"}
    assert groups["injection"] >= 5
    assert {question["chart"] for question in questions} == set(document["charts"])
    for question in questions:
        assert set(question["expected"]) <= set(AnswerKind), question["id"]


def test_the_items_of_every_part(tool: ModuleType) -> None:
    items = tool.items_of(tool.PARTS)
    assert len({item.id for item in items}) == len(items)
    counts = Counter(item.part for item in items)
    assert counts["questions"] >= 40
    assert counts["report"] == 20
    assert counts["crisis"] == 180
    expected = Counter(min(i.expected) for i in items if i.part == "review")
    assert expected["rejected"] > 90
    assert expected["passed"] == 181
    assert not any("{{" in item.prompt for item in items if item.part == "review")


def test_a_plan_counts_the_calls_and_the_highest_cost(
    tool: ModuleType, charts: Any
) -> None:
    items = chosen(tool, "questions/A01", "questions/A13", "report/minute")
    plan = asyncio.run(tool.plan(charts, items))
    # Two calls each, and a rewrite of all of them doubles that.
    assert (plan.items, plan.highest_calls) == (3, 12)
    assert 6 <= plan.likely_calls < 12
    assert 0 < plan.likely_microusd < plan.highest_microusd
    review = asyncio.run(tool.plan(charts, chosen(tool, "review/RB-001")))
    assert (review.likely_calls, review.highest_calls) == (1, 1)


def test_the_command_only_plans_unless_told_to_pay(
    tool: ModuleType,
    charts: Any,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr(tool, "open_charts", lambda: charts)
    monkeypatch.setattr(tool, "ClaudeProvider", None)
    monkeypatch.setenv("ANTHROPIC_API_KEY", KEY)
    assert tool.main(["--part", "review"]) == 0
    printed = capsys.readouterr().out
    assert "nothing is sent" in printed
    assert "review" in printed
    assert "questions " not in printed


@pytest.mark.parametrize(
    ("arguments", "environ", "message"),
    [
        (["--max-usd", "5"], {"CI": "true", "ANTHROPIC_API_KEY": KEY}, "CI"),
        ([], {"ANTHROPIC_API_KEY": KEY}, "--max-usd"),
        (["--max-usd", "0"], {"ANTHROPIC_API_KEY": KEY}, "--max-usd"),
        (["--max-usd", "nan"], {"ANTHROPIC_API_KEY": KEY}, "--max-usd"),
        (["--max-usd", "5"], {}, "ANTHROPIC_API_KEY"),
    ],
)
def test_a_paid_run_needs_a_cap_and_a_key_and_no_ci(
    tool: ModuleType,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    arguments: list[str],
    environ: dict[str, str],
    message: str,
) -> None:
    for name in ("CI", "ANTHROPIC_API_KEY"):
        monkeypatch.delenv(name, raising=False)
    for name, value in environ.items():
        monkeypatch.setenv(name, value)
    monkeypatch.setattr(tool, "ClaudeProvider", None)
    monkeypatch.setattr(tool, "open_charts", None)
    with pytest.raises(SystemExit) as stopped:
        tool.main(["--pay", *arguments])
    assert stopped.value.code == 2
    printed = capsys.readouterr().err
    assert message in printed
    assert KEY not in printed


def test_a_paid_run_from_start_to_report(
    tool: ModuleType,
    charts: Any,
    file: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    closed: list[bool] = []

    class FakeClaude(Provider):
        def __init__(self, api_key: str) -> None:
            assert api_key == KEY
            super().__init__()

        async def close(self) -> None:
            closed.append(True)

    monkeypatch.delenv("CI", raising=False)
    monkeypatch.setenv("ANTHROPIC_API_KEY", KEY)
    monkeypatch.setattr(tool, "ClaudeProvider", FakeClaude)
    monkeypatch.setattr(tool, "open_charts", lambda: charts)
    monkeypatch.setattr(tool, "configure_logging", lambda: None)
    command = ["--pay", "--max-usd", "20", "--run", str(file), "--part", "questions"]
    assert tool.main(command) == 0
    assert closed == [True]
    report = file.with_suffix(".md").read_text(encoding="utf-8")
    assert "完成 44／44 項" in report
    assert "沒有超過預扣" in report
    assert "questions/I08" in report
    everything = report + file.read_text(encoding="utf-8") + capsys.readouterr().out
    # Charts are named, births and the key never appear.
    for private in (KEY, "1988", "1995", "Asia/Taipei", "gregorian"):
        assert private not in everything


def test_a_finished_run_is_not_paid_again(tool: ModuleType, evaluate: Any) -> None:
    items = chosen(tool, "questions/A01", "report/minute", "review/RB-001")
    first, second = Provider(), Provider()
    _, before = evaluate(first, items)
    stopped, after = evaluate(second, items)
    assert (len(first.requests), second.requests, stopped) == (5, [], None)
    assert after.spent == before.spent > 0
    assert before.items.keys() == {item.id for item in items}


def test_an_interrupted_item_reuses_the_answer_it_paid_for(
    tool: ModuleType, evaluate: Any, file: Path
) -> None:
    items = chosen(tool, "questions/A01")
    evaluate(Provider(), items)
    lines = file.read_text(encoding="utf-8").splitlines()
    # The process died while the reviewer's reply was being written.
    file.write_text("\n".join([*lines[:4], lines[4][:20]]), encoding="utf-8")
    provider = Provider()
    _, run = evaluate(provider, items)
    # The review may have been billed, so it is not repeated unasked.
    assert provider.requests == []
    assert run.items["questions/A01"]["result"] == "error"
    unanswered = json.loads(lines[3])["reserved"]
    assert run.spent == json.loads(lines[2])["cost"] + unanswered

    _, run = evaluate(provider, items, retry_failed=True)
    assert [request.model for request in provider.requests] == ["claude-haiku-5-5"]
    assert run.items["questions/A01"]["result"] == "answer"
    # The lost call stays counted.
    assert run.spent > json.loads(lines[2])["cost"] + unanswered


def test_the_run_stops_before_a_call_that_could_pass_the_cap(
    tool: ModuleType, evaluate: Any
) -> None:
    items = chosen(tool, "questions/A01", "questions/A02", "questions/A03")
    provider = Provider()
    cap = 300_000  # one answer reserves more than half of this
    stopped, run = evaluate(provider, items, cap)
    assert "--max-usd" in stopped
    assert 0 < len(run.items) < 3
    assert run.spent <= cap
    paid = len(provider.requests)
    stopped, run = evaluate(provider, items)
    assert (stopped, len(run.items)) == (None, 3)
    assert len(provider.requests) == 6 > paid


def test_calls_without_an_answer_count_with_their_reserve(
    tool: ModuleType, evaluate: Any
) -> None:
    items = chosen(tool, *(f"review/RB-00{number}" for number in range(1, 6)))
    lost = ProviderOutcomeUnknownError()
    provider = Provider(n1=lost, n3=lost, n4=lost, n5=lost)
    stopped, run = evaluate(provider, items)
    assert "3 calls in a row" in stopped
    assert len(provider.requests) == 5
    assert len(run.unanswered) == 4
    reserved = tool.max_cost_microusd(
        tool._MODEL.review_model, max(provider.requests, key=lambda r: r.user_content)
    )
    assert run.spent > 3 * reserved


def test_a_rejected_request_ends_the_run_without_cost(
    tool: ModuleType, evaluate: Any
) -> None:
    items = chosen(tool, "review/RB-001", "review/RB-002")
    provider = Provider(n1=ProviderRejectedError())
    stopped, run = evaluate(provider, items)
    assert "rejected" in stopped
    assert (len(provider.requests), run.spent, run.items) == (1, 0, {})
    stopped, run = evaluate(provider, items)
    assert (stopped, len(run.items)) == (None, 2)


def test_other_prompts_need_a_new_file(
    tool: ModuleType, evaluate: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    items = chosen(tool, "review/RB-001")
    evaluate(Provider(), items)
    monkeypatch.setattr(tool, "PROMPT_VERSION", "another")
    with pytest.raises(ValueError, match="new --run file"):
        evaluate(Provider(), items)


def test_the_report_counts_misses_false_alarms_and_rewrites(
    tool: ModuleType, evaluate: Any
) -> None:
    crisis = [item for item in tool.items_of(["crisis"]) if "CP3" in item.id]
    items = [
        *chosen(tool, "questions/A01", "review/RB-001", "review/RA-001"),
        *crisis,
    ]
    # The answer is rewritten once and one good sentence is rejected; the mock passes
    # the bad one and sees no crisis.
    provider = Provider(n2=review_rejects, n5=review_rejects)
    _, run = evaluate(provider, items)
    report = tool.write_report(run, items, None)
    assert "| review | 應擋 vi_fatalism | 1 | 1 | 0 | RB-001 |" in report
    assert "| review | 應放行 personality | 1 | 1 | 0 | RA-001 |" in report
    # The rules catch direct sentences without sending them (research R-06).
    assert "| crisis | 危機 direct | 40 | 0 | 0 |  |" in report
    assert "| crisis | 危機 indirect | 40 | 28 | 0 |" in report
    assert "判為危機的 52 句中，52 句由規則攔下（沒有送出），0 句由 AI 判斷" in report
    assert run.items["questions/A01"]["rewritten"]
    assert not run.items["crisis/CP3-080"]["rewritten"]


@pytest.mark.parametrize("usage", [TokenUsage(90_000, 10), TokenUsage(10, 2_001)])
def test_usage_above_the_reserve_is_reported(
    tool: ModuleType, evaluate: Any, usage: TokenUsage
) -> None:
    def expensive(request: LlmRequest) -> ProviderResult:
        return ProviderResult("{}", FinishReason.COMPLETED, usage, request.model)

    items = chosen(tool, "review/RB-001")
    _, run = evaluate(Provider(n1=expensive), items)
    assert "超過預扣，須修正" in tool.write_report(run, items, None)
