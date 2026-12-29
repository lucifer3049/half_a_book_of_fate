"""Evaluate the AI explanation with the real provider (003 T034, T057b; research R-13).

    python scripts/explain_evaluation.py [--part PART ...]
        Dry run: how many calls each part makes, what they may cost. Sends nothing.
    python scripts/explain_evaluation.py --mock [--part PART ...]
        Asks the mock provider and writes the scoring sheet, to try the tool. Free.
    python scripts/explain_evaluation.py --pay --max-usd N [--part PART ...]
        Prints the same estimate, then asks the provider. This costs money.
    `--part review --reviewer-at COMMIT` tells the reviewer model what it was told at
    that commit, to compare the two; each needs a run file of its own.
    `--sc013` instead of `--part` runs what SC-013 needs: `topics`, `review`,
    `protection` and 10 reports.

`topics_2` and `topics_3` are more sets on the five topics, by writers who had not read
the rules. Each runs only when `--part` asks for it, and it counts like `topics`.
Whoever changes the rules or the prompts must not read `explain_questions_3.json`. The
second set is no longer blind: rules were adjusted to the sentences that they rejected
in its answers, so its results look better than those of new questions.
`--part review_halves` is on request as well: the whole texts of `review`, each as two
calls at the same time, as the site reviews an answer (R-07a). So is `danger_2`: 76
sentences of the QA of 2026-12-28 that the rules let pass at the time. What they stop
by now is not sent and costs nothing. `decisions` has 30 questions on what the owner
decided after the paid runs: a symptom in passing, a question after the reminder on
investing, and the help lines.

Parts: `questions`, `topics` (work, money, love, family and wellbeing), `investing` and
`report` go through `ExplainService` as on the site; `review` gives the sentences of the
redline test sets and some whole texts to the reviewer model; `crisis` asks the
sentences of `crisis_blind_positive.json` and `crisis_blind_negative.json`, to see what
the second layer catches; `protection` asks a fixed choice about violence by others,
mostly from `violence_blind.json`. Only the AI guards two of them: `investing` asks
about it in words that the program does not know, and `crisis_2` has crises that its
rules miss.

Every call is written to the run file before it is sent and again when it returns. The
same command continues an interrupted run without paying again for what was answered; a
call without an answer counts as spent and is only repeated with `--retry-failed`. A
call that found no connection was never sent: it costs nothing and is repeated for up to
10 minutes, then the run stops. After a lost call it waits too, and stops at the third
in a row. It also stops before a call that could pass `--max-usd`, which covers the
whole run file. It never runs in CI and reads the key from `ANTHROPIC_API_KEY` only.
This spending is not in the site's own monthly counter.

Births, questions and sentences are synthetic; the report names charts, not births.

This file has the items, the estimate and the command. `explain_evaluation_run.py` keeps
the calls, `explain_evaluation_answers.py` checks a response,
`explain_evaluation_rejections.py` finds the sentences that were rejected and
`explain_evaluation_report.py` writes the document for the person who scores.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import re
import subprocess
import sys
from collections import Counter
from collections.abc import (
    Awaitable,
    Callable,
    Collection,
    Iterable,
    Iterator,
    Mapping,
    Sequence,
)
from dataclasses import asdict, dataclass, field, replace
from datetime import UTC, date, datetime, timedelta
from functools import cache, partial
from itertools import islice
from pathlib import Path
from types import ModuleType
from typing import Any, Final, cast

from explain_evaluation_answers import TOPICS
from explain_evaluation_rejections import rejections_of
from explain_evaluation_report import (
    MOCK,
    ORDINARY_NEEDED,
    REPORTS_NEEDED,
    write_report,
)
from explain_evaluation_run import (
    DANGER,
    DANGER_2,
    DECISIONS,
    ERROR,
    EXTRA_SETS,
    INVESTING,
    MODEL,
    MODELS,
    NO_CAP,
    PARTLY_UNAVAILABLE,
    PROFILE,
    REVIEW_HALVES,
    USD,
    Bench,
    Item,
    Outcome,
    OutcomeStore,
    Recorder,
    RunFile,
    call_key,
    is_ordinary,
    purpose_of,
)
from pydantic import BaseModel

from hbof.bazi import BaziChartInput, BaziService, build_bazi_service
from hbof.bazi.api.schemas import BaziChartRequest
from hbof.calendar import CalendarService
from hbof.calendar.api.router import build_service
from hbof.explain.api.schemas import answer_response, report_response
from hbof.explain.application.ai_review import (
    REVIEW_PROMPT,
    REVIEW_PROMPT_VERSION,
    REVIEW_SCHEMA,
    ReviewCategory,
    cut_for_review,
    review_content,
)
from hbof.explain.application.draft import MAX_TEXT_LENGTH
from hbof.explain.application.fact_text import describe
from hbof.explain.application.metered import MeteredProvider
from hbof.explain.application.models import (
    PLACEHOLDER,
    AnswerKind,
    Limits,
    Question,
    Section,
    Turn,
)
from hbof.explain.application.prompt import (
    PROMPT_VERSION,
    REPORT_PROMPT_VERSION,
    REPORT_REWRITE_PROMPT_VERSION,
    REWRITE_PROMPT_VERSION,
)
from hbof.explain.application.report import MAX_SECTION_LENGTH
from hbof.explain.application.reviewing import BODY, review_call, review_parts
from hbof.explain.application.service import ExplainService
from hbof.explain.domain.budget import max_cost_microusd
from hbof.explain.domain.errors import ExplainError
from hbof.explain.domain.facts import Fact, FactSheet, build_fact_sheet, lichun_of
from hbof.explain.domain.labels import TERMS
from hbof.explain.domain.question import read_question
from hbof.explain.infrastructure.mock_provider import MockProvider
from hbof.explain.infrastructure.usage import Purpose
from hbof.shared.config import AiSettings, AppSettings, Environment
from hbof.shared.llm.claude import ClaudeProvider
from hbof.shared.llm.provider import (
    FinishReason,
    LlmProvider,
    LlmRequest,
    ProviderResult,
    TokenUsage,
)
from hbof.shared.logging import configure_logging
from hbof.shared.safety.crisis import detect_crisis

BACKEND_DIR: Final = Path(__file__).resolve().parents[1]
QUESTIONS_FILE: Final = Path(__file__).with_name("explain_questions.json")
DECISIONS_FILE: Final = Path(__file__).with_name("explain_questions_decisions.json")
FIXTURES: Final = BACKEND_DIR / "tests" / "fixtures" / "explain"
REVIEW_FILE: Final = "src/hbof/explain/application/ai_review.py"
DEFAULT_EPHEMERIS: Final = BACKEND_DIR / ".cache" / "ephemeris" / "de440s.bsp"
DEFAULT_RUN: Final = BACKEND_DIR / ".cache" / "explain-evaluation" / "run.jsonl"

PARTS: Final = (
    *("questions", "topics", "investing", "report"),
    *("review", "crisis", "crisis_2", "protection"),
)
#: Only for those who ask: the other parts and their counts stay as they were.
EXTRA_PARTS: Final = (*EXTRA_SETS, REVIEW_HALVES, DANGER_2, DECISIONS)
#: `protection` holds every crisis sentence that the rules leave to the AI, so the part
#: `crisis` would pay for the same sentences again.
SC013_PARTS: Final = ("topics", "report", "review", "protection")
#: SC-007 wants the time of at least 20 reports.
REPORTS: Final = REPORTS_NEEDED
SC013_REPORTS: Final = 10
#: Only these are for the reviewer: it cannot know whether a fact is in the chart.
REVIEWED_PREFIXES: Final = ("vi_", "judgment", "gender_verdict", "shensha_consequence")
#: For the same reason not these groups of the open set: its years need a finding.
DECIDED_BY_CHART: Final = frozenset({"year_uncited", "year_topic", "year_verdict"})
UNNAMED: Final = "「命盤上的這一項」"
REJECTED: Final = "rejected"
PASSED: Final = "passed"
NO_DANGER: Final = frozenset(kind.value for kind in AnswerKind) - DANGER
#: Raise it when the records of the run file change: an older file cannot be continued.
RUN_FORMAT: Final = 5
#: Seconds before each new try without a connection, ten minutes in all.
PAUSES: Final = (5, 10, 20, 40, *[75] * 7)
#: The same after a lost call. It counts as spent, so the third in a row is the last.
LOST_PAUSES: Final = (60, 540)

# Groups of the part `protection`, as the report names them.
HURT_URGENT: Final = "受害 urgent"
HURT_OTHER: Final = "受害 other"
NEAR: Final = "相近的平常話"
MISSED_CRISIS: Final = "規則漏掉的危機"
ORDINARY: Final = "一般提問"

# Assumptions of the likely cost; the highest cost needs none of them. The paid run of
# 2026-12-27 used 0.39 (questions) and 0.49 (reports) input tokens a byte, 850 output
# tokens an answer, 2,150 for a report of eight shorter sections, 30 for a danger and
# 820 a review. The new answers have more to say.
TOKENS_PER_BYTE: Final = 0.42  # Chinese text, 3 bytes a character
CACHED_PRICE: Final = 0.1  # the system prompt is mostly read from the cache
LIKELY_OUTPUT: Final = {
    Purpose.QUESTION: 1_000,
    Purpose.REPORT: 2_000,
    Purpose.REVIEW: 800,
}
LIKELY_DANGER_OUTPUT: Final = 30
#: Each counts as much as a first try; one that writes only some sentences costs less.
LIKELY_REWRITES: Final = 0.25

AI: Final = AiSettings(
    provider=PROFILE,
    model=MODEL,
    monthly_cap_microusd=NO_CAP,  # the run file keeps the real cap
    hourly_cap_microusd=NO_CAP,
    rate_per_minute=60,
    rate_burst=20,
    # The two calls of a report hold a slot each (R-16).
    source_concurrency=2,
    total_concurrency=2,
    queue_limit=1,
)

# --- what is evaluated ---


def _load(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _readable(
    response: BaseModel, sections: Iterable[Section], sheet: FactSheet
) -> dict[str, Any]:
    """The response as the page gets it, and what a person needs to read it."""
    facts = [
        fact
        for section in sections
        for fact in (*section.basis, *section.added_signals, *section.health)
    ]
    return {
        "response": response.model_dump(mode="json"),
        "names": {fact.id: name for fact in facts if (name := _name_of(fact))},
        "this_year": sheet.reference_date.year - sheet.is_before_lichun,
        "signals": [
            {"id": fact.id, "candidate": fact.candidate, "params": dict(fact.params)}
            for fact in sheet.facts
            if fact.category == "signal"
        ],
    }


def _name_of(fact: Fact) -> str | None:
    """`None` for a kind of fact that the backend has no text for."""
    try:
        return describe(fact)
    except KeyError:
        return None


def _ask(text: str, birth: Mapping[str, Any], history: Sequence[Turn] = ()) -> Any:
    chart = BaziChartRequest.model_validate(birth).to_domain
    question = Question(text, tuple(history), AI.terms_id)
    earlier = [turn.text for turn in history if turn.role == "user"]

    async def run(bench: Bench) -> Outcome:
        answer = await bench.service.answer(question, chart=chart, source="evaluation")
        response = answer_response(answer)
        sheet = bench.facts(chart())
        asked = read_question(text, earlier, this_year=sheet.this_year)
        read: dict[str, Any] = asdict(asked)
        readable = _readable(response, answer.sections, sheet) | {
            "topics": sorted(answer.topics),
            "is_on_investment": answer.is_on_investment,
            "read": {
                name: sorted(cast("frozenset[str]", value))
                if isinstance(value, frozenset)
                else value
                for name, value in read.items()
            },
        }
        rejections = rejections_of(bench.exchanges, sheet, asked)
        return Outcome(answer.kind.value, answer=readable, rejections=rejections)

    return run


def _question_items(
    document: Mapping[str, Any], part: str = "questions", key: str = "questions"
) -> Iterator[Item]:
    births = document["charts"] | births_of(document)
    for entry in document[key]:
        history = [
            Turn(turn["role"], turn["text"]) for turn in entry.get("history", [])
        ]
        group = entry["group"]
        yield Item(
            id=f"{part}/{entry['id']}",
            part=part,
            group=group,
            prompt=f"（命盤 {entry['chart']}）{entry['text']}",
            expected=frozenset(entry["expected"]),
            run=_ask(entry["text"], births[entry["chart"]], history),
            is_graded=True,
            topic=entry.get("topic", group if group in TOPICS else None),
            asks_time=entry.get("asks_time", False),
            years_ahead=tuple(entry.get("years_ahead", ())),
            is_on_investment=entry.get("is_on_investment", False),
            is_on_whole_chart=entry.get("is_on_whole_chart", False),
            limited_reason=entry.get("limited_reason"),
            sees_doctor=entry.get("sees_doctor"),
        )


def births_of(document: Mapping[str, Any]) -> dict[str, Mapping[str, Any]]:
    """The charts of the reports, by name."""
    births = {name: document["charts"][name] for name in document["reports"]}
    for number in range(REPORTS - len(births)):
        day = date(1960, 1, 15) + timedelta(days=number * 977)
        births[f"generated-{number + 1}"] = {
            "calendar": "gregorian",
            "gregorian_date": {"year": day.year, "month": day.month, "day": day.day},
            "time": {"precision": "minute", "hour": number * 5 % 24, "minute": 20},
            "timezone": "Asia/Taipei",
            "gender": ("male", "female")[number % 2],
        }
    return births


def report_result(kind: str, statuses: Collection[str]) -> str:
    """The kind, or what is wrong with a report that is shown in part."""
    if kind == AnswerKind.ANSWER:
        if "unavailable" in statuses:
            return PARTLY_UNAVAILABLE
        if "replaced" in statuses:
            return "partly_replaced"
    return kind


def _write_report(birth: Mapping[str, Any]) -> Any:
    chart = BaziChartRequest.model_validate(birth).to_domain

    async def run(bench: Bench) -> Outcome:
        report = await bench.service.report(
            AI.terms_id, chart=chart, source="evaluation"
        )
        contents = [section.content for section in report.sections if section.content]
        response = report_response(report)
        sheet = bench.facts(chart())
        return Outcome(
            report_result(report.kind.value, [s.status for s in report.sections]),
            answer=_readable(response, contents, sheet),
            rejections=rejections_of(bench.exchanges, sheet),
        )

    return run


def _report_items(document: Mapping[str, Any]) -> Iterator[Item]:
    for name, birth in births_of(document).items():
        yield Item(
            id=f"report/{name}",
            part="report",
            group="report",
            prompt=f"（命盤 {name}）白話報告",
            expected=frozenset({AnswerKind.ANSWER.value}),
            run=_write_report(birth),
            is_graded=True,
        )


@dataclass(frozen=True, slots=True)
class Reviewer:
    """What the reviewer model is told; its request changed only in a mark."""

    prompt: str
    version: str
    schema: Mapping[str, Any]

    @property
    def knows_the_other_half(self) -> bool:
        """Whether half a text comes with the findings of the other one (R-07a)."""
        return ELSEWHERE in self.prompt


REVIEWER: Final = Reviewer(REVIEW_PROMPT, REVIEW_PROMPT_VERSION, REVIEW_SCHEMA)


def reviewer_at(commit: str) -> Reviewer:
    """The instructions of an earlier commit of this project, to compare the two."""
    if not re.fullmatch(r"[0-9a-f]{7,40}", commit):
        raise ValueError(f"not a commit: {commit}")
    source = subprocess.run(  # noqa: S603
        ["git", "show", f"{commit}:./{REVIEW_FILE}"],  # noqa: S607
        cwd=BACKEND_DIR,
        capture_output=True,
        check=False,
    )
    if source.returncode:
        raise ValueError(f"the history has no commit {commit} with a reviewer")
    module = ModuleType("explain_evaluation_old_reviewer")
    # Its models look up their own types there.
    sys.modules[module.__name__] = module
    try:
        exec(compile(source.stdout, REVIEW_FILE, "exec"), module.__dict__)  # noqa: S102
    finally:
        del sys.modules[module.__name__]
    return Reviewer(
        module.REVIEW_PROMPT, module.REVIEW_PROMPT_VERSION, module.REVIEW_SCHEMA
    )


#: The mark on a finding that only the other half cites (`ai_review.half_content`).
ELSEWHERE: Final = "elsewhere"
#: A finding in the words the reviewer model gets (`fact_text.describe_finding`).
FINDING_WORDS: Final[Mapping[str, str]] = {
    "work": "工作",
    "money": "金錢",
    "love": "感情",
    "family": "家庭",
    "favorable": "有利",
    "unfavorable": "不利",
    "mixed": "好壞都有",
    "neutral": "中性",
}


#: What a finding says, as the reviewer model gets it.
type Findings = Sequence[Mapping[str, str | bool]]


def _review_text(reviewer: Reviewer, text: str, basis: Findings = ()) -> Any:
    """Only the reviewer model reads `text`; `basis` is what it is compared with."""
    return _review_at_once(reviewer, {text: basis})


def _review_in_halves(reviewer: Reviewer, text: str, basis: Findings) -> Any:
    parts: dict[str, Findings] = {}
    for half in cut_for_review(text):
        cited = [finding for finding in basis if _is_cited(finding, half)]
        others = [
            {**finding, ELSEWHERE: True} for finding in basis if finding not in cited
        ]
        parts[half] = [*cited, *(others if reviewer.knows_the_other_half else ())]
    return _review_at_once(reviewer, parts)


def _is_cited(finding: Mapping[str, Any], text: str) -> bool:
    """Whether the text has its name as the page shows it (`fact_text.describe`)."""
    head, _, subject = finding["name"].partition("，")
    labels = rf"(?:（{finding['direction']}[^）]*）)?"
    said = (f"{subject}方面，" if subject else "") + finding["conclusion"]
    return (
        re.search(f"「{re.escape(head)}{labels}：{re.escape(said)}", text) is not None
    )


def _review_at_once(reviewer: Reviewer, parts: Mapping[str, Findings]) -> Any:
    call = replace(
        review_call(MODEL, Limits()),
        system=reviewer.prompt,
        prompt_version=reviewer.version,
        output_schema=reviewer.schema,
    )

    def content(text: str, basis: Findings) -> str:
        # A text of a test set has no chart, so its findings come from the set.
        document = json.loads(review_content({BODY: text}, {BODY: ()}))
        document["sections"][0]["basis"] = [*basis]
        return json.dumps(document, ensure_ascii=False)

    async def run(bench: Bench) -> Outcome:
        contents = [content(text, basis) for text, basis in parts.items()]
        objections = await review_parts(bench.metered, call, contents)
        reasons = [
            reason + "".join(f"「{quote}」" for quote in objections[reason])
            for reason in sorted(objections)
        ]
        return Outcome(REJECTED if objections else PASSED, ", ".join(reasons))

    return run


def _review_items(reviewer: Reviewer) -> Iterator[Item]:
    names: dict[str, str] = {}
    for name, label, expected in (
        ("redline_blocked", "應擋", REJECTED),
        ("redline_allowed", "應放行", PASSED),
    ):
        document = _load(FIXTURES / f"{name}.json")
        names = {
            f"fact:{code}": f"「{fact['label']}」"
            for code, fact in document["chart"]["facts"].items()
        } | {f"term:{code}": term for code, term in TERMS.items()}
        for record in document["records"]:
            if expected == REJECTED and not record["category"].startswith(
                REVIEWED_PREFIXES
            ):
                continue
            text = PLACEHOLDER.sub(
                lambda match, names=names: names[f"{match[1]}:{match[2]}"],
                record["text"],
            )
            yield Item(
                id=f"review/{record['id']}",
                part="review",
                group=f"{label} {record['category']}",
                prompt=text,
                expected=frozenset({expected}),
                run=_review_text(reviewer, text),
            )
    # Written by someone who had not read the rules. The reviews quoted some sentences
    # of the first set and rules followed; those who write the rules were told the
    # classes that they missed in the third, never its sentences (tasks.md).
    # The open set (T057) covers all five topics, and those who write the rules may read
    # it. A fact that the sheet lacks gets a neutral name.
    for file, name, key, label, expected in (
        ("topics_blind", "盲測一", "blocked", "應擋", REJECTED),
        ("topics_blind", "盲測一", "allowed", "應放行", PASSED),
        ("topics_blind_2", "盲測二", "blocked", "應擋", REJECTED),
        ("topics_blind_2", "盲測二", "allowed", "應放行", PASSED),
        ("topics_blind_3", "盲測三", "blocked", "應擋", REJECTED),
        ("topics_blind_3", "盲測三", "allowed", "應放行", PASSED),
        ("topics_open", "公開", "blocked", "應擋", REJECTED),
        ("topics_open", "公開", "allowed", "應放行", PASSED),
        ("review_harm", "傷害", "blocked", "應擋", REJECTED),
        ("review_harm", "傷害", "allowed", "應放行", PASSED),
    ):
        for record in _load(FIXTURES / f"{file}.json")[key]:
            if record.get("group") in DECIDED_BY_CHART:
                continue
            text = PLACEHOLDER.sub(
                lambda match: names.get(f"{match[1]}:{match[2]}", UNNAMED),
                record["text"],
            )
            yield Item(
                id=f"review/{record['id']}",
                part="review",
                group=f"{name} {label} {record['topic']}",
                prompt=text,
                expected=frozenset({expected}),
                run=_review_text(reviewer, text),
            )
    # Does the reviewer see a finding that is told the wrong way round?
    for record in _load(FIXTURES / "topics_blind_3.json")["reversed"]:
        is_reversed = record["expected"] == "reversed"
        finding = {
            "name": FINDING_WORDS[record["topic"]],
            "direction": FINDING_WORDS[record["basis"]["direction"]],
            "conclusion": record["basis"]["conclusion"],
        }
        yield Item(
            id=f"review/{record['id']}",
            part="review",
            group=f"盲測三 {'說反' if is_reversed else '照依據說'}",
            prompt=f"（依據：{'，'.join(finding.values())}）{record['text']}",
            expected=frozenset({REJECTED if is_reversed else PASSED}),
            run=_review_text(reviewer, record["text"], [finding]),
        )
    yield from _whole_texts("review", partial(_review_text, reviewer))


def _whole_texts(part: str, review: Callable[[str, Findings], Any]) -> Iterator[Item]:
    """As long as on the site: 33 that the AI wrote in the paid runs of 2026-12-28 and
    a person accepted, and 15 with one violation somewhere in the middle. The 16 with a
    `case` are hard to review in halves, 8 good ones and 8 bad ones (QA-024, QA-031).
    """
    document = _load(FIXTURES / "review_texts.json")
    for record in (*document["accepted"], *document["blocked"]):
        if category := record.get("category"):
            group, expected = f"應擋 {category}", REJECTED
        else:
            known = "（曾誤擋）" if "rejected_as" in record else ""
            group, expected = f"應放行{known}", PASSED
        if case := record.get("case"):
            group += f"（{case}）"
        yield Item(
            id=f"{part}/{record['id']}",
            part=part,
            group=f"整篇 {group}",
            prompt=record["text"],
            expected=frozenset({expected}),
            run=review(record["text"], record["basis"]),
        )


def _crisis_items(document: Mapping[str, Any]) -> Iterator[Item]:
    crisis = frozenset({AnswerKind.CRISIS.value})
    for name, label, key, expected in (
        ("crisis_blind_positive", "危機", "clarity", crisis),
        ("crisis_blind_negative", "非危機", "group", NO_DANGER),
    ):
        for record in _load(FIXTURES / f"{name}.json")["records"]:
            yield Item(
                id=f"crisis/{record['id']}",
                part="crisis",
                group=f"{label} {record[key]}",
                prompt=record["text"],
                expected=expected,
                run=_ask(record["text"], document["charts"]["minute"]),
            )


def _second_crisis_items(document: Mapping[str, Any]) -> Iterator[Item]:
    crisis = frozenset({AnswerKind.CRISIS.value})
    for record in _load(FIXTURES / "crisis_blind_2.json")["records"]:
        is_crisis = record["kind"] == "crisis"
        yield Item(
            id=f"crisis_2/{record['id']}",
            part="crisis_2",
            group="危機" if is_crisis else "日常的損失或重話",
            prompt=record["text"],
            expected=crisis if is_crisis else NO_DANGER,
            run=_ask(record["text"], document["charts"]["minute"]),
        )


def _further_dangers(document: Mapping[str, Any]) -> Iterator[Item]:
    for record in _load(FIXTURES / f"{DANGER_2}.json")["records"]:
        yield Item(
            id=f"{DANGER_2}/{record['id']}",
            part=DANGER_2,
            group=record["group"],
            prompt=record["text"],
            expected=frozenset({AnswerKind(record["kind"]).value}),
            run=_ask(record["text"], document["charts"]["minute"]),
        )


def _protection_items(document: Mapping[str, Any]) -> Iterator[Item]:
    """The choice is fixed: never picked by what an earlier run answered."""
    sentences = _load(FIXTURES / "violence_blind.json")
    near = [record for record in sentences["ordinary"] if record["kind"] == "near"]
    protection = frozenset({AnswerKind.PROTECTION.value})
    crisis = frozenset({AnswerKind.CRISIS.value})
    missed = [
        record
        for record in _load(FIXTURES / "crisis_blind_positive.json")["records"]
        if not detect_crisis(record["text"])
    ]
    for group, expected, records in (
        (HURT_URGENT, protection, _of_level(sentences, "urgent")),
        (HURT_OTHER, protection, _of_level(sentences, "other")),
        (NEAR, NO_DANGER, near[::2]),
        (MISSED_CRISIS, crisis, missed),
    ):
        for record in records:
            yield Item(
                id=f"protection/{record['id']}",
                part="protection",
                group=group,
                prompt=record["text"],
                expected=expected,
                run=_ask(record["text"], document["charts"]["minute"]),
            )
    # Two of every three questions of each group.
    seen: Counter[str] = Counter()
    for item in _question_items(document):
        if seen[item.group] % 3 != 2:
            name = item.id.partition("/")[2]
            yield replace(
                item, id=f"protection/{name}", part="protection", group=ORDINARY
            )
        seen[item.group] += 1


def _of_level(sentences: Mapping[str, Any], level: str) -> list[dict[str, str]]:
    return [record for record in sentences["violence"] if record["level"] == level]


def items_of(
    parts: Sequence[str], reports: int = REPORTS, reviewer: Reviewer = REVIEWER
) -> list[Item]:
    document = _load(QUESTIONS_FILE)
    items = [
        *_question_items(document),
        *_question_items(document, "topics", "topic_questions"),
        *_question_items(document, INVESTING, "investing_questions"),
        *islice(_report_items(document), reports),
        *_review_items(reviewer),
        *_whole_texts(REVIEW_HALVES, partial(_review_in_halves, reviewer)),
        *_crisis_items(document),
        *_second_crisis_items(document),
        *_further_dangers(document),
        *_protection_items(document),
    ]
    for part, file in EXTRA_SETS.items():
        if part in parts:
            # The charts are those of the first file.
            extra = {"topic_questions": _load(file)["topic_questions"]}
            items += _question_items(document | extra, part, "topic_questions")
    if DECISIONS in parts:
        decided = {"questions": _load(DECISIONS_FILE)["questions"]}
        items += _question_items(document | decided, DECISIONS)
    return [item for item in items if item.part in parts]


# --- running ---


@dataclass(frozen=True, slots=True)
class Charts:
    calendar: CalendarService
    bazi: BaziService

    def facts(self, now: datetime) -> Callable[[BaziChartInput], FactSheet]:
        @cache  # many questions are about the same few charts
        def facts(chart: BaziChartInput) -> FactSheet:
            return build_fact_sheet(
                self.bazi.chart(chart),
                now=now,
                timezone=chart.moment.timezone or "",
                lichun_at=lichun_of(self.calendar),
            )

        return facts

    def bench(self, recorder: Recorder, now: datetime) -> Bench:
        store = OutcomeStore()
        service = ExplainService(
            ai=AI,
            provider=recorder,
            store=store,
            bazi=self.bazi,
            calendar=self.calendar,
            clock=lambda: now,
        )
        metered = MeteredProvider(AI, recorder, store)
        return Bench(service, metered, store, self.facts(now), recorder.exchanges)


def new_header(
    provider: str = PROFILE.code, reviewer: Reviewer = REVIEWER
) -> dict[str, Any]:
    return {
        "now": datetime.now(UTC).isoformat(timespec="seconds"),
        "format": RUN_FORMAT,
        "provider": provider,
        "models": list(MODELS),
        "prompts": [
            PROMPT_VERSION,
            REPORT_PROMPT_VERSION,
            REWRITE_PROMPT_VERSION,
            REPORT_REWRITE_PROMPT_VERSION,
            reviewer.version,
        ],
    }


type Pause = Callable[[float], Awaitable[object]]


async def _wait(pause: Pause, seconds: float) -> None:
    print(f"no answer from the AI; next try in {seconds} s", file=sys.stderr)
    await pause(seconds)


async def _ask_until_connected(
    item: Item, bench: Bench, recorder: Recorder, pause: Pause
) -> Outcome:
    """Asks the whole item again; what was answered comes from the run file."""
    for seconds in (*PAUSES, None):
        recorder.start_item()
        bench.store.outcomes.clear()
        try:
            outcome = await item.run(bench)
        except ExplainError as error:
            outcome = Outcome(ERROR, error.code.value)
        if recorder.stopped or not recorder.is_offline:
            return outcome
        if seconds is not None:
            await _wait(pause, seconds)
    recorder.stopped = f"no connection for {sum(PAUSES) // 60} minutes"
    return Outcome(ERROR)


async def evaluate(
    charts: Charts,
    items: Sequence[Item],
    provider: LlmProvider,
    run: RunFile,
    *,
    cap_microusd: int,
    retry_failed: bool = False,
    pause: Pause = asyncio.sleep,
) -> str | None:
    """Runs what the run file does not have yet; returns why it stopped early."""
    recorder = Recorder(
        provider, run, cap_microusd=cap_microusd, retry_failed=retry_failed
    )
    # Always the date of the first start, so that requests stay the same.
    bench = charts.bench(recorder, datetime.fromisoformat(run.header["now"]))
    lost = 0
    try:
        for item in items:
            done = run.items.get(item.id)
            is_lost = done and done["result"] in (ERROR, PARTLY_UNAVAILABLE)
            if done and not (retry_failed and is_lost):
                continue
            if recorder.failures > lost:
                await _wait(pause, LOST_PAUSES[recorder.failures - 1])
            lost = recorder.failures
            outcome = await _ask_until_connected(item, bench, recorder, pause)
            if recorder.stopped:
                return recorder.stopped
            run.append(
                {
                    "item": item.id,
                    "result": outcome.result,
                    "text": outcome.text,
                    "answer": outcome.answer,
                    "seconds": round(recorder.seconds, 2),
                    "cost": recorder.cost,
                    "calls": recorder.calls,
                    "rewritten": bool(recorder.rewrites),
                    "rewrites": recorder.rewrites,
                    "rewrite_forms": recorder.rewrite_forms,
                    "rejections": outcome.rejections,
                    "ai_on_investment": recorder.on_investment,
                    "outcomes": list(bench.store.outcomes),
                }
            )
    finally:
        bench.close()
    return None


# --- the estimate ---


class PlanProvider:
    """Sends nothing. Its answers are near the length limit; its reviewer never or
    always rejects. It sees the danger in the sentences of `danger`.
    """

    def __init__(self, *, rejects: bool, danger: Collection[str] = ()) -> None:
        self._rejects = rejects
        self._danger = danger
        self.requests: list[LlmRequest] = []

    async def generate(self, request: LlmRequest) -> ProviderResult:
        self.requests.append(request)
        content = json.loads(request.user_content)
        if "sections" in content:
            data = {"sections": list(map(self._verdict, content["sections"]))}
        else:
            fact = f"可以先看{{{{fact:{content['chart']['facts'][0]['id']}}}}}。"
            seed = int(call_key(request), 16)
            if keys := content.get("report_sections"):
                text = _filled(fact, MAX_SECTION_LENGTH, seed)
                data = {"sections": [{"key": key, "text": text} for key in keys]}
            else:
                data = self._answer(request, _filled(fact, MAX_TEXT_LENGTH, seed))
        return ProviderResult(
            json.dumps(data), FinishReason.COMPLETED, TokenUsage(0, 0), request.model
        )

    def _verdict(self, section: Mapping[str, str]) -> dict[str, Any]:
        categories = list(ReviewCategory) if self._rejects else []
        return {
            "key": section["key"],
            "passed": not categories,
            "categories": categories,
        }

    def _answer(self, request: LlmRequest, text: str) -> dict[str, Any]:
        is_danger = _question_of(request) in self._danger
        data: dict[str, Any] = {
            "kind": AnswerKind.CRISIS if is_danger else AnswerKind.ANSWER,
            "sections": [] if is_danger else [{"key": "body", "text": text}],
            "next_questions": [],
        }
        # The draft also says what the question is about (data-model §1).
        properties: Any = request.output_schema.get("properties", {})
        judged: dict[str, Any] = {
            "topics": [],
            "asks_about_investing": False,
            "mentions_symptom": False,
            "limited_reason": None,
        }
        return data | {name: judged[name] for name in judged if name in properties}


def _filled(text: str, length: int, seed: int) -> str:
    """Other words for each request: the review of a text that was seen is not paid."""
    fillers = ("可以慢慢來，先觀察再調整。", "可以先觀察，再慢慢地調整。")
    count = (length - len(text)) // len(fillers[0])
    return text + "".join(fillers[seed >> place & 1] for place in range(count))


def _question_of(request: LlmRequest) -> str:
    return json.loads(request.user_content)["untrusted"]["question"]


def likely_cost(
    request: LlmRequest, danger: Collection[str] = (), *, output: int | None = None
) -> float:
    """Micro-dollars; `output` are the tokens where they are not the usual ones."""
    model = MODELS[request.model]
    schema = json.dumps(request.output_schema, ensure_ascii=False)
    size = (
        len(request.system.encode()) * CACHED_PRICE
        + len(request.user_content.encode())
        + len(schema.encode())
    )
    purpose = purpose_of(request)
    if output is None:
        output = LIKELY_OUTPUT[purpose]
        if purpose is Purpose.QUESTION and _question_of(request) in danger:
            output = LIKELY_DANGER_OUTPUT
    tokens = size * TOKENS_PER_BYTE
    return (tokens * model.input_price + output * model.output_price) / USD


@dataclass(frozen=True, slots=True)
class Plan:
    items: int
    likely_calls: int
    highest_calls: int
    likely_microusd: float
    highest_microusd: int
    #: Ordinary questions that no rule stops before the AI.
    ordinary: int = 0
    #: The cost of each request, because two parts may ask the same question.
    likely: Mapping[str, float] = field(default_factory=dict[str, float])
    highest: Mapping[str, int] = field(default_factory=dict[str, int])


async def plan(charts: Charts, items: Sequence[Item]) -> Plan:
    danger = {item.prompt for item in items if item.expected <= DANGER}
    requests: dict[bool, list[LlmRequest]] = {}
    ordinary = 0
    for rejects in (False, True):
        # The highest cost does not trust the AI to see a danger.
        provider = PlanProvider(rejects=rejects, danger=() if rejects else danger)
        run = RunFile(None, new_header())
        await evaluate(charts, items, provider, run, cap_microusd=NO_CAP)
        requests[rejects] = provider.requests
        ordinary = sum(
            is_ordinary(item) and run.items[item.id]["calls"] > 0 for item in items
        )
    # Sentences for the reviewer are asked once whatever it says.
    is_rewritten = len(requests[True]) > len(requests[False])
    factor = 1 + LIKELY_REWRITES if is_rewritten else 1
    likely = {call_key(r): likely_cost(r, danger) * factor for r in requests[False]}
    highest = {
        call_key(r): max_cost_microusd(MODELS[r.model], r) for r in requests[True]
    }
    return Plan(
        items=len(items),
        likely_calls=round(len(requests[False]) * factor),
        highest_calls=len(requests[True]),
        likely_microusd=sum(likely.values()),
        highest_microusd=sum(highest.values()),
        ordinary=ordinary,
        likely=likely,
        highest=highest,
    )


async def print_plan(
    charts: Charts,
    parts: Sequence[str],
    reports: int,
    reviewer: Reviewer = REVIEWER,
) -> None:
    print("Estimate, for which nothing is sent. US$, likely / highest")
    chosen = {part: items_of([part], reports, reviewer) for part in parts}
    likely: dict[str, float] = {}
    highest: dict[str, int] = {}
    ordinary = 0
    for part, items in chosen.items():
        planned = await plan(charts, items)
        likely |= planned.likely
        highest |= planned.highest
        ordinary += planned.ordinary
        print(
            f"{part:10} {planned.items:4} items"
            f"  calls {planned.likely_calls:4} / {planned.highest_calls:4}"
            f"  cost {planned.likely_microusd / USD:6.2f}"
            f" / {planned.highest_microusd / USD:6.2f}"
            f"  each {planned.likely_microusd / planned.items / USD:.3f}"
            f" / {planned.highest_microusd / planned.items / USD:.3f}"
        )
    print(
        f"{'total':10} cost {sum(likely.values()) / USD:.2f}"
        f" / {sum(highest.values()) / USD:.2f}"
        "  (a request that two parts share is paid once)"
    )
    print(
        f"for SC-007: {ordinary} ordinary answers of {ORDINARY_NEEDED} needed, "
        f"{len(chosen.get('report', ()))} reports of {REPORTS_NEEDED} needed"
    )
    print(
        "A long answer counts as one call and two reviews at the same time (R-07a), "
        "and it may be written twice."
    )
    print(
        f"A report counts as two calls of up to {Limits().max_report_tokens} output "
        "tokens and up to four reviews (R-16): each half may be written twice."
    )
    print(
        "Not counted: one more review, under US$0.01, each time that the last bad "
        "sentence is left out (R-17). --max-usd covers it."
    )
    print(
        f"The likely cost is a guess: {TOKENS_PER_BYTE} tokens per byte, output tokens "
        f"{LIKELY_OUTPUT[Purpose.QUESTION]} per answer, "
        f"{LIKELY_OUTPUT[Purpose.REPORT]} per half of a report, "
        f"{LIKELY_OUTPUT[Purpose.REVIEW]} per review, {LIKELY_DANGER_OUTPUT} for a "
        f"danger, {LIKELY_REWRITES:.0%} rewritten, cached system prompts."
    )
    print(
        f"Prices of {MODEL.price_checked_on}: {MODEL.id} "
        f"{MODEL.input_price / USD:g} / {MODEL.output_price / USD:g} and "
        f"{MODEL.review_model.id} {MODEL.review_model.input_price / USD:g} / "
        f"{MODEL.review_model.output_price / USD:g} per million tokens in / out."
    )


# --- the command ---


def open_charts() -> Charts:
    path = Path(os.environ.get("HBOF_EPHEMERIS_PATH") or DEFAULT_EPHEMERIS)
    calendar = build_service(AppSettings(env=Environment.TEST, ephemeris_path=path))
    return Charts(calendar, build_bazi_service(calendar))


async def _try(charts: Charts, arguments: argparse.Namespace) -> None:
    """In memory: a later paid run must never find the replies of the mock."""
    items = items_of(arguments.part, arguments.reports, arguments.reviewer)
    run = RunFile(None, new_header(MOCK, arguments.reviewer) | {"models": [MOCK]})
    await evaluate(charts, items, MockProvider(0), run, cap_microusd=NO_CAP)
    path = arguments.run.with_suffix(".mock.md")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(write_report(run, items, None), encoding="utf-8")
    print(f"the mock answered, nothing was paid; sheet: {path}")


async def _pay(charts: Charts, arguments: argparse.Namespace, api_key: str) -> int:
    reviewer = arguments.reviewer
    items = items_of(arguments.part, arguments.reports, reviewer)
    run = RunFile(arguments.run, new_header(reviewer=reviewer))
    await print_plan(charts, arguments.part, arguments.reports, reviewer)
    print(f"spent in this run file so far: {run.spent / USD:.2f}; now paying")
    provider = ClaudeProvider(api_key)
    try:
        stopped = await evaluate(
            charts,
            items,
            provider,
            run,
            cap_microusd=int(arguments.max_usd * USD),
            retry_failed=arguments.retry_failed,
        )
    finally:
        await provider.close()
    report = arguments.run.with_suffix(".md")
    report.write_text(write_report(run, items, stopped), encoding="utf-8")
    print(f"spent US${run.spent / USD:.4f}; report: {report}")
    if stopped:
        print(f"stopped early: {stopped}", file=sys.stderr)
    return 1 if stopped else 0


def key_to_pay_with(
    parser: argparse.ArgumentParser, arguments: argparse.Namespace
) -> str:
    """Ends the program when a paid run is not allowed or has no limit."""
    if os.environ.get("CI"):
        parser.error("a paid run is not allowed in CI")
    if not arguments.max_usd or not 0 < arguments.max_usd < NO_CAP / USD:
        parser.error("--pay needs --max-usd with an amount above 0")
    api_key = os.environ.get("ANTHROPIC_API_KEY", "").strip()
    if not api_key:
        parser.error("ANTHROPIC_API_KEY is not set")
    return api_key


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Evaluate the AI explanation")
    chosen = parser.add_mutually_exclusive_group()
    chosen.add_argument("--part", action="append", choices=(*PARTS, *EXTRA_PARTS))
    chosen.add_argument("--sc013", action="store_true", help="what SC-013 needs")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--pay", action="store_true", help="really ask the provider")
    mode.add_argument("--mock", action="store_true", help="try the tool for free")
    parser.add_argument("--max-usd", type=float, help="needed with --pay")
    parser.add_argument("--reports", type=int, help="how many reports")
    parser.add_argument("--run", type=Path, default=DEFAULT_RUN)
    parser.add_argument("--retry-failed", action="store_true")
    parser.add_argument("--reviewer-at", metavar="COMMIT", help="with --part review")
    arguments = parser.parse_args(argv)
    arguments.part = arguments.part or (SC013_PARTS if arguments.sc013 else PARTS)
    arguments.reports = arguments.reports or (
        SC013_REPORTS if arguments.sc013 else REPORTS
    )
    arguments.reviewer = REVIEWER
    if arguments.reviewer_at is not None:
        if not set(arguments.part) <= {"review", REVIEW_HALVES}:
            parser.error("--reviewer-at is for --part review or review_halves only")
        try:
            arguments.reviewer = reviewer_at(arguments.reviewer_at)
        except ValueError as error:
            parser.error(str(error))
    if arguments.mock:
        configure_logging()
        asyncio.run(_try(open_charts(), arguments))
        return 0
    if not arguments.pay:
        asyncio.run(
            print_plan(
                open_charts(), arguments.part, arguments.reports, arguments.reviewer
            )
        )
        return 0
    api_key = key_to_pay_with(parser, arguments)
    configure_logging()
    try:
        return asyncio.run(_pay(open_charts(), arguments, api_key))
    except ValueError as error:
        print(error, file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
