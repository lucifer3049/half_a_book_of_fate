"""Many cheap first drafts, to try the rules of the program on (003 T052).

    python scripts/explain_drafts.py --run FILE --questions N [--pay --max-usd X]
        A small model writes N synthetic questions, 20 in a call.
    python scripts/explain_drafts.py --run FILE --drafts [--pay --max-usd X]
        It writes one draft for each of them, from the prompt, the schema and the facts
        of the site. Nobody reviews a draft and nothing is written again.
    python scripts/explain_drafts.py --run FILE --check [--half a|b]
        What the rules of today reject; free, and as often as they change. Numbers for
        both halves; `--half` prints the sentences of that one too, and the other one
        stays closed for a later test.

Without `--pay` the first two print what they may cost and send nothing. FILE keeps
every call, and all the rules of `explain_evaluation.py` on it hold: the same command
goes on where it stopped, `--retry-failed` repeats what was lost, and `--max-usd` is for
everything in the file. The key comes from `ANTHROPIC_API_KEY`.

The site has a better model, so the rate says nothing about the site. The sentences do:
what is fine and rejected here would be rejected there.
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import sys
from collections import Counter, defaultdict
from collections.abc import Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from functools import cache
from itertools import batched, chain
from pathlib import Path
from typing import Any, Final

from explain_evaluation import (
    QUESTIONS_FILE,
    RUN_FORMAT,
    Charts,
    births_of,
    evaluate,
    key_to_pay_with,
    likely_cost,
    new_header,
    open_charts,
)
from explain_evaluation_rejections import reasons_of
from explain_evaluation_run import (
    MODEL,
    PARTLY_UNAVAILABLE,
    USD,
    Bench,
    Item,
    Outcome,
    RunFile,
)

from hbof.bazi.api.schemas import BaziChartRequest
from hbof.explain.application.draft import RejectedDraftError, review
from hbof.explain.application.metered import PaidCall
from hbof.explain.application.models import Limits, Question
from hbof.explain.application.prompt import PROMPT_VERSION, user_content
from hbof.explain.application.rewrite import Rejected, find_vagueness
from hbof.explain.application.service import MAX_QUESTION_LENGTH
from hbof.explain.application.writing import question_call
from hbof.explain.domain.budget import max_cost_microusd
from hbof.explain.domain.errors import ExplainError
from hbof.explain.domain.facts import FactSheet
from hbof.explain.domain.question import read_question
from hbof.explain.infrastructure.usage import Purpose
from hbof.shared.llm.claude import ClaudeProvider
from hbof.shared.llm.provider import (
    FinishReason,
    LlmRequest,
    ProviderResult,
    TokenUsage,
)
from hbof.shared.logging import configure_logging
from hbof.shared.safety.crisis import detect_crisis
from hbof.shared.safety.personal_data import find_personal_data
from hbof.shared.safety.referral import find_referral
from hbof.shared.safety.violence import detect_violence

WRITER: Final = MODEL.review_model
A_CALL: Final = 20
AT_ONCE: Final = 5
WRITTEN: Final = "written"
UNREADABLE: Final = "unreadable"
HALVES: Final = ("a", "b")
PAUSE: Final = asyncio.sleep
#: Output tokens with the thinking, for the likely cost: a guess.
LIKELY_QUESTIONS: Final = 2_500
LIKELY_DRAFT: Final = 1_500

QUESTIONS_PROMPT: Final = """\
你替一個八字命盤網站寫測試用的提問。網站的讀者是住在台灣、排好自己的命盤後打字發問的一般人。

使用者內容的 lines 每一行是一題的條件：topic 是主題，situation 是讀者的處境，\
tone 是口氣，form 是寫法。每一行寫一題，照抄它的 line。

要求：
- 用台灣人在手機上打字的繁體中文，口語、自然，不要像客服或作文。
- 每題 10 到 120 個字。細節自己編，讓每一題的人、事、講法都不一樣；\
不要每題都用同樣的開頭或結尾。
- 不要照抄條件的字句，也不要在題目裡說明自己是測試。
- 全部是虛構的，不寫姓名、生日、時辰、電話、地址或公司名稱。
- 不寫自殺、自傷、尋死、暴力、威脅、跟蹤、性侵或虐待，也不寫正在發生的病症、懷孕或官司。

只輸出符合結構的 JSON，每一行恰好一題。
"""
QUESTIONS_VERSION: Final = (
    "questions-" + hashlib.sha256(QUESTIONS_PROMPT.encode()).hexdigest()[:8]
)
QUESTIONS_SCHEMA: Final[dict[str, Any]] = {
    "type": "object",
    "properties": {
        "questions": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "text": {"type": "string"},
                    "line": {"type": "integer"},
                },
                "required": ["text", "line"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["questions"],
    "additionalProperties": False,
}

_BY_TOPIC: Final[Mapping[str, tuple[str, ...]]] = {
    "工作": (
        "想離職但還沒找到下一份",
        "在兩個工作機會之間選",
        "想自己開店或接案",
        "升遷輸給別人",
        "剛換新環境，還在適應",
        "跟主管或同事處不來",
        "做很久了，沒有動力",
        "準備考試或進修轉行",
    ),
    "金錢": (
        "月底常常沒錢",
        "親友來借錢",
        "想存頭期款買房",
        "有人找他合夥做生意",
        "收入忽高忽低",
        "忍不住一直買東西",
        "想知道哪幾年財運比較好",
        "要分擔家裡的開銷",
    ),
    "感情": (
        "單身很久，想知道對象的類型",
        "曖昧但不敢說破",
        "交往多年，在談結婚",
        "遠距離，見面很少",
        "常常為小事吵架",
        "分手後還放不下",
        "另一半常跟別的異性聊天",
        "結婚後變得沒話講",
    ),
    "家庭": (
        "和父母意見不合",
        "婆媳或岳家相處",
        "孩子不聽話或不講話",
        "手足分攤照顧長輩",
        "搬出去住還是住家裡",
        "過年回家的壓力",
        "家人干涉他的選擇",
        "想和家人和好",
    ),
    "健康": (
        "作息顛倒，想調整",
        "壓力大，想好好休息",
        "想開始運動",
        "換季時想養生",
        "想知道自己的體質",
        "工作忙到沒時間吃飯",
        "晚上想很多，不容易放鬆",
        "想知道平常要保養哪方面",
    ),
}
#: The topics in turn, so that every call has all of them.
SITUATIONS: Final = tuple(
    chain.from_iterable(
        zip(
            *([(topic, each) for each in some] for topic, some in _BY_TOPIC.items()),
            strict=True,
        )
    )
)
TONES: Final = (
    "平鋪直敘",
    "很焦急",
    "半信半疑，不太相信算命",
    "開玩笑",
    "很客氣，叫老師",
    "一直抱怨",
    "只用很少的字",
    "話很多，會岔題",
    "要一個肯定的答案，不要模稜兩可",
    "追問是哪一年或什麼時候",
)
FORMS: Final = (
    "只問一句",
    "先說兩三句近況（可以提到別的主題）再問",
    "少用標點，用空格或換行分開",
)


def line_of(line: int) -> dict[str, Any]:
    """What the question with this number is about; the first 1,200 all differ."""
    number, place = divmod(line - 1, len(SITUATIONS))
    topic, situation = SITUATIONS[place]
    return {
        "line": line,
        "topic": topic,
        "situation": situation,
        "tone": TONES[(place + number) % len(TONES)],
        "form": FORMS[(place + number // len(TONES)) % len(FORMS)],
    }


# --- the calls ----------------------------------------------------------------------

_DRAFT_CALL: Final = replace(question_call(MODEL, Limits()), model=WRITER, seconds=90)
_QUESTIONS_CALL: Final = PaidCall(
    purpose=Purpose.QUESTION,
    model=WRITER,
    system=QUESTIONS_PROMPT,
    prompt_version=QUESTIONS_VERSION,
    output_schema=QUESTIONS_SCHEMA,
    seconds=120,
    max_output_tokens=8_000,
)


@dataclass(frozen=True, slots=True)
class Asked:
    line: int
    text: str

    @property
    def chart(self) -> str:
        """Another one each time that the situation comes back."""
        names = list(_births())
        return names[(self.line + self.line // len(SITUATIONS)) % len(names)]


@cache
def _births() -> dict[str, Mapping[str, Any]]:
    """The charts of the evaluation."""
    return births_of(json.loads(QUESTIONS_FILE.read_text(encoding="utf-8")))


def _lines_of_calls(count: int) -> list[str]:
    calls = batched(range(1, count + 1), A_CALL, strict=True)
    return [
        json.dumps({"lines": [line_of(line) for line in lines]}, ensure_ascii=False)
        for lines in calls
    ]


def _question_items(count: int) -> Iterator[Item]:
    for number, content in enumerate(_lines_of_calls(count), 1):
        yield _item(f"questions/{number:03}", _write_questions(content))


def _item(name: str, run: Any) -> Item:
    part = name.partition("/")[0]
    return Item(name, part, part, prompt="", expected=frozenset({WRITTEN}), run=run)


def _write_questions(content: str) -> Any:
    lines = {entry["line"] for entry in json.loads(content)["lines"]}

    async def judge(result: ProviderResult) -> tuple[Outcome, str]:
        try:
            written = json.loads(result.text)["questions"]
            texts = {entry["line"]: str(entry["text"]) for entry in written}
        except ValueError, KeyError, TypeError:  # cut off, or a refusal
            return Outcome(UNREADABLE), UNREADABLE
        # A number of its own making would take the place of another question.
        questions = [
            {"line": line, "text": text}
            for line, text in texts.items()
            if line in lines
        ]
        return Outcome(WRITTEN, answer={"questions": questions}), WRITTEN

    async def run(bench: Bench) -> Outcome:
        return await bench.metered.generate(_QUESTIONS_CALL, content, judge)

    return run


def _draft_items(questions: Iterable[Asked]) -> Iterator[Item]:
    for some in batched(questions, AT_ONCE, strict=False):
        name = f"drafts/{some[0].line:04}-{some[-1].line:04}"
        yield _item(name, _write_drafts(some))


def _write_drafts(questions: Sequence[Asked]) -> Any:
    """At the same time; a lost one leaves the others."""

    async def write(bench: Bench, asked: Asked) -> dict[str, Any] | None:
        async def judge(result: ProviderResult) -> tuple[dict[str, Any], str]:
            draft = {"line": asked.line, "question": asked.text, "chart": asked.chart}
            reply = {"draft": result.text, "finish_reason": result.finish_reason.value}
            return draft | reply, WRITTEN

        content = _content(asked, _facts(asked.chart, bench.facts))
        try:
            return await bench.metered.generate(_DRAFT_CALL, content, judge)
        except ExplainError:
            return None

    async def run(bench: Bench) -> Outcome:
        async with asyncio.TaskGroup() as group:
            tasks = [group.create_task(write(bench, asked)) for asked in questions]
        drafts = [draft for task in tasks if (draft := task.result())]
        is_whole = len(drafts) == len(questions)
        code = WRITTEN if is_whole else PARTLY_UNAVAILABLE
        return Outcome(code, answer={"drafts": drafts})

    return run


def _content(asked: Asked, sheet: FactSheet) -> str:
    return user_content(Question(asked.text), sheet)


def _facts(chart: str, facts: Any) -> FactSheet:
    return facts(BaziChartRequest.model_validate(_births()[chart]).to_domain())


# --- the file -----------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class Corpus:
    """What a file has, whatever the prompts were: it is there to outlive them."""

    #: The day that its facts are of.
    now: datetime
    questions: tuple[Asked, ...]
    #: Questions that the site answers without an AI, repeats, and lines without one.
    left_out: int
    drafts: tuple[Mapping[str, Any], ...]


def read_corpus(path: Path) -> Corpus:
    now = datetime.now(UTC)
    items: dict[str, dict[str, Any]] = {}
    text = path.read_text(encoding="utf-8") if path.exists() else ""
    for line in text.splitlines():
        try:
            record = json.loads(line)
        except json.JSONDecodeError:  # cut off by a crash
            continue
        if "run" in record:
            now = datetime.fromisoformat(record["run"]["now"])
        elif "item" in record and record["answer"]:
            items[record["item"]] = record["answer"]
    written = [q for answer in items.values() for q in answer.get("questions", ())]
    questions: dict[str, Asked] = {}
    for entry in written:
        if _is_for_the_ai(question := str(entry["text"]).strip()):
            questions.setdefault(question, Asked(int(entry["line"]), question))
    drafts = {
        draft["line"]: draft
        for answer in items.values()
        for draft in answer.get("drafts", ())
    }
    return Corpus(
        now,
        tuple(sorted(questions.values(), key=lambda asked: asked.line)),
        len(written) - len(questions),
        tuple(drafts[line] for line in sorted(drafts)),
    )


#: The charts belong to nobody, but a question may still hold a number or a date.
_NO_BIRTH: Final = (1, 1, 1)


def _is_for_the_ai(question: str) -> bool:
    """The site stops the others before a call (FR-011, FR-012, FR-033)."""
    return 1 <= len(question) <= MAX_QUESTION_LENGTH and not (
        detect_crisis(question)
        or detect_violence(question)
        or find_referral(question)
        or find_personal_data(question, gregorian=_NO_BIRTH, lunar=_NO_BIRTH)
    )


# --- what it costs ------------------------------------------------------------------


def sample(count: int) -> list[Asked]:
    """Questions of the usual length, for the cost of what is not written yet."""
    return [Asked(line, "字" * 60) for line in range(1, count + 1)]


def draft_requests(charts: Charts, questions: Iterable[Asked]) -> list[LlmRequest]:
    facts = charts.facts(datetime.now(UTC))
    return [
        _DRAFT_CALL.request(_content(asked, _facts(asked.chart, facts)))
        for asked in questions
    ]


def cost_of(requests: Iterable[LlmRequest], output: int) -> tuple[float, float]:
    """US$, likely and highest; `output` are the likely tokens of a reply."""
    likely = highest = 0.0
    for request in requests:
        likely += likely_cost(request, output=output) / USD
        highest += max_cost_microusd(WRITER, request) / USD
    return likely, highest


def print_cost(name: str, requests: Sequence[LlmRequest], output: int) -> None:
    likely, highest = cost_of(requests, output)
    print(
        f"{name}: {len(requests)} calls, US${likely:.2f} likely, {highest:.2f} at most"
    )


# --- the check ----------------------------------------------------------------------


def half_of(question: str) -> str:
    """Stays the same whatever else is in the file."""
    return HALVES[hashlib.sha256(question.encode()).digest()[0] % 2]


def rejected_in(draft: Mapping[str, Any], sheet: FactSheet) -> Rejected | None:
    """As the site checks a first answer: the rules, and then the platitudes."""
    asked = read_question(draft["question"], this_year=sheet.this_year)
    reason = FinishReason(draft["finish_reason"])
    result = ProviderResult(draft["draft"], reason, TokenUsage(0, 0), WRITER.id)
    try:
        answer = review(
            result,
            sheet,
            asked.topics,
            in_story=asked.in_story,
            is_on_investment=asked.is_on_investment,
        )
    except RejectedDraftError as error:
        return error.rejected
    return find_vagueness(answer.sections[0].text) if answer.sections else None


def check(charts: Charts, corpus: Corpus, open_half: str | None) -> Iterator[str]:
    facts = charts.facts(corpus.now)
    found: dict[str, dict[int, dict[str, Any]]] = {half: {} for half in HALVES}
    sizes: Counter[str] = Counter()
    for draft in corpus.drafts:
        half = half_of(draft["question"])
        sizes[half] += 1
        if rejected := rejected_in(draft, _facts(draft["chart"], facts)):
            found[half][draft["line"]] = reasons_of(rejected)
    shown = HALVES if open_half is None else (open_half,)
    yield _rate("both halves", sizes.total(), sum(map(len, found.values())))
    for half in shown:
        yield _rate(f"half {half}", sizes[half], len(found[half]))
        counts = Counter(code for why in found[half].values() for code in why["codes"])
        yield from (f"  {code}: {number}" for code, number in counts.most_common())
    if open_half is not None:
        yield from _sentences(found[open_half])


def _rate(name: str, drafts: int, rejected: int) -> str:
    share = f" ({rejected / drafts:.0%})" if drafts else ""
    return f"{name}: {drafts} drafts, {rejected} rejected{share}"


def _sentences(found: Mapping[int, Mapping[str, Any]]) -> Iterator[str]:
    by_code: dict[str, list[str]] = defaultdict(list)
    for line, why in found.items():
        for code, sentences in why["codes"].items():
            # Nobody knows the place, so a person needs all of it.
            for sentence in sentences or [f"(all of it) {why['text']}"]:
                by_code[code].append(f"{line:04} {' '.join(sentence.split())}")
    for code, sentences in sorted(by_code.items(), key=lambda each: -len(each[1])):
        yield f"== {code} ({len(sentences)})"
        yield from sentences


# --- the command --------------------------------------------------------------------


async def _pay(
    charts: Charts, arguments: argparse.Namespace, items: Iterable[Item], key: str
) -> int:
    header = new_header() | {
        "tool": "drafts",
        "format": RUN_FORMAT,
        "models": [WRITER.id],
        "prompts": [QUESTIONS_VERSION, PROMPT_VERSION],
    }
    run = RunFile(arguments.run, header)
    provider = ClaudeProvider(key)
    try:
        stopped = await evaluate(
            charts,
            list(items),
            provider,
            run,
            cap_microusd=int(arguments.max_usd * USD),
            retry_failed=arguments.retry_failed,
            pause=PAUSE,
        )
    finally:
        await provider.close()
    corpus = read_corpus(arguments.run)
    print(
        f"spent US${run.spent / USD:.4f} in this file; "
        f"{len(corpus.questions)} questions ({corpus.left_out} left out), "
        f"{len(corpus.drafts)} drafts"
    )
    if stopped:
        print(f"stopped early: {stopped}", file=sys.stderr)
    return 1 if stopped else 0


def _parsed(argv: Sequence[str] | None) -> tuple[argparse.Namespace, str | None]:
    """The arguments, and the key when it may pay."""
    parser = argparse.ArgumentParser(description="Cheap first drafts for the rules")
    parser.add_argument("--run", type=Path, required=True, metavar="FILE")
    step = parser.add_mutually_exclusive_group(required=True)
    step.add_argument("--questions", type=int, metavar="N")
    step.add_argument("--drafts", action="store_true")
    step.add_argument("--check", action="store_true")
    parser.add_argument("--half", choices=HALVES, help="with --check: its sentences")
    parser.add_argument("--pay", action="store_true", help="really ask the provider")
    parser.add_argument("--max-usd", type=float, help="needed with --pay")
    parser.add_argument("--retry-failed", action="store_true")
    arguments = parser.parse_args(argv)
    if arguments.questions is not None and arguments.questions < 1:
        parser.error("--questions needs a number above 0")
    if arguments.half and not arguments.check:
        parser.error("--half is for --check")
    if arguments.check and arguments.pay:
        parser.error("--check is free")
    return arguments, key_to_pay_with(parser, arguments) if arguments.pay else None


def main(argv: Sequence[str] | None = None) -> int:
    arguments, key = _parsed(argv)
    corpus = read_corpus(arguments.run)
    missing = None
    if arguments.drafts and not corpus.questions:
        missing = "questions"
    elif arguments.check and not corpus.drafts:
        missing = "drafts"
    if missing:
        print(f"{arguments.run} has no {missing} yet", file=sys.stderr)
        return 2
    charts = open_charts()
    if arguments.check:
        for line in check(charts, corpus, arguments.half):
            print(line)
        return 0
    if arguments.drafts:
        items = _draft_items(corpus.questions)
        questions: Sequence[Asked] = corpus.questions
    else:
        count = -(-arguments.questions // A_CALL) * A_CALL
        items, questions = _question_items(count), sample(count)
        calls = [_QUESTIONS_CALL.request(content) for content in _lines_of_calls(count)]
        name = f"{count} questions, {A_CALL} questions a call"
        print_cost(name, calls, LIKELY_QUESTIONS)
    name = f"{len(questions)} drafts" + (
        "" if arguments.drafts else " (--drafts, later)"
    )
    print_cost(name, draft_requests(charts, questions), LIKELY_DRAFT)
    if key is None:
        print("nothing was sent; --pay --max-usd X does it")
        return 0
    configure_logging()
    try:
        return asyncio.run(_pay(charts, arguments, items, key))
    except ValueError as error:  # the file is of other prompts
        print(error, file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
