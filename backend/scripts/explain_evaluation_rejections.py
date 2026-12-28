"""Which sentences the checks rejected in the calls of one item (003 T052).

Part of `explain_evaluation.py`. The usage records of the site have only codes, and a
rewrite that is rejected too leaves no text at all, so the checks are asked again here.
"""

from __future__ import annotations

import json
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from typing import Any, Final

from explain_evaluation_run import SHORT, Exchange, purpose_of, rewrite_form

from hbof.explain.application.ai_review import objections_of
from hbof.explain.application.draft import (
    RejectedDraftError,
    review,
    review_changes,
)
from hbof.explain.application.models import Answer, AnswerKind, ReportKey
from hbof.explain.application.report import check_changes, check_report
from hbof.explain.application.rewrite import Passage, Rejected, mark_quotes
from hbof.explain.domain.facts import FactSheet
from hbof.explain.domain.question import Asked
from hbof.explain.infrastructure.usage import Purpose
from hbof.shared.llm.provider import LlmRequest, ProviderResult

PROGRAM: Final = "program"
REVIEWER: Final = "reviewer"


def rejections_of(
    exchanges: Iterable[Exchange], sheet: FactSheet, asked: Asked | None = None
) -> list[dict[str, Any]]:
    """`asked` is what the backend read from a question; a report has none."""
    found: list[dict[str, Any]] = []
    attempts: Counter[str] = Counter()
    topics = asked.topics if asked else ()
    in_story = asked.in_story if asked else ()
    is_on_investment = asked is not None and asked.is_on_investment
    first = Answer(AnswerKind.SAFE_FALLBACK)
    for request, result in exchanges:
        by = PROGRAM
        rejected: Mapping[str, Rejected] = {}
        is_short = rewrite_form(request) == SHORT
        match purpose_of(request):
            case Purpose.REVIEW:
                by, rejected = REVIEWER, _by_the_reviewer(request, result)
            case Purpose.REPORT:
                keys = [ReportKey(key) for key in _content(request)["report_sections"]]
                attempts.update(keys)
                checked = (
                    check_changes(result, _sent_back(request), sheet)
                    if is_short
                    else check_report(result, keys, sheet)
                )
                if checked:
                    rejected = {key.value: why for key, why in checked.rejected.items()}
            case Purpose.QUESTION:
                attempts["body"] += 1
                try:
                    first = (
                        review_changes(
                            result, first, _sent_back_answer(request), sheet, topics
                        )
                        if is_short
                        else review(
                            result,
                            sheet,
                            topics,
                            in_story=in_story,
                            is_on_investment=is_on_investment,
                        )
                    )
                except RejectedDraftError as error:
                    rejected = {"body": error.rejected}
                    first = error.answer
                is_on_investment |= first.is_on_investment
        found += [
            {"section": key, "attempt": attempts[key], "by": by} | reasons_of(why)
            for key, why in rejected.items()
        ]
    return found


def _content(request: LlmRequest) -> Any:
    return json.loads(request.user_content)


def _sent_back(request: LlmRequest) -> dict[ReportKey, Rejected]:
    """The sections of the first text as a short rewrite got them."""
    texts = _content(request)["untrusted"]["rejected_text"]
    return {ReportKey(key): _passages(parts) for key, parts in texts.items()}


def _sent_back_answer(request: LlmRequest) -> Rejected:
    return _passages(_content(request)["untrusted"]["rejected_text"])


def _passages(parts: Iterable[Mapping[str, Any]]) -> Rejected:
    passages = tuple(Passage(p["text"], tuple(p.get("codes", ()))) for p in parts)
    return Rejected(frozenset(code for p in passages for code in p.codes), passages)


def _by_the_reviewer(
    request: LlmRequest, result: ProviderResult
) -> Mapping[str, Rejected]:
    texts = {part["key"]: part["text"] for part in _content(request)["sections"]}
    objections = objections_of(result, texts)
    return {key: mark_quotes(texts[key], quotes) for key, quotes in objections.items()}


def reasons_of(rejected: Rejected) -> dict[str, Any]:
    """The sentences of each code, and the whole text where a code has none."""
    codes: dict[str, Sequence[str]] = {
        code: [part.text for part in rejected.passages if code in part.codes]
        for code in sorted(rejected.codes)
    }
    is_located = all(codes.values())
    text = "" if is_located else "".join(part.text for part in rejected.passages)
    return {"codes": codes, "text": text}
