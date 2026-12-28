"""Which sentences the checks rejected in the calls of one item (003 T052).

Part of `explain_evaluation.py`. The usage records of the site have only codes, and a
rewrite that is rejected too leaves no text at all, so the checks are asked again here.
"""

from __future__ import annotations

import json
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from typing import Any, Final

from explain_evaluation_run import Exchange, purpose_of

from hbof.explain.application.ai_review import objections_of
from hbof.explain.application.draft import RejectedDraftError, review
from hbof.explain.application.models import ReportKey
from hbof.explain.application.report import check_report
from hbof.explain.application.rewrite import Rejected, mark_quotes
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
    is_on_investment = asked is not None and asked.is_on_investment
    for request, result in exchanges:
        by = PROGRAM
        rejected: Mapping[str, Rejected] = {}
        match purpose_of(request):
            case Purpose.REVIEW:
                by, rejected = REVIEWER, _by_the_reviewer(request, result)
            case Purpose.REPORT:
                keys = [ReportKey(key) for key in _content(request)["report_sections"]]
                attempts.update(keys)
                if checked := check_report(result, keys, sheet):
                    rejected = {key.value: why for key, why in checked.rejected.items()}
            case Purpose.QUESTION:
                attempts["body"] += 1
                topics = asked.topics if asked else ()
                try:
                    answer = review(
                        result, sheet, topics, is_on_investment=is_on_investment
                    )
                    is_on_investment |= answer.is_on_investment
                except RejectedDraftError as error:
                    rejected = {"body": error.rejected}
                    is_on_investment |= error.is_on_investment
        found += [
            {"section": key, "attempt": attempts[key], "by": by} | _reasons(why)
            for key, why in rejected.items()
        ]
    return found


def _content(request: LlmRequest) -> Any:
    return json.loads(request.user_content)


def _by_the_reviewer(
    request: LlmRequest, result: ProviderResult
) -> Mapping[str, Rejected]:
    texts = {part["key"]: part["text"] for part in _content(request)["sections"]}
    objections = objections_of(result, texts)
    return {key: mark_quotes(texts[key], quotes) for key, quotes in objections.items()}


def _reasons(rejected: Rejected) -> dict[str, Any]:
    """The sentences of each code, and the whole text where a code has none."""
    codes: dict[str, Sequence[str]] = {
        code: [part.text for part in rejected.passages if code in part.codes]
        for code in sorted(rejected.codes)
    }
    is_located = all(codes.values())
    text = "" if is_located else "".join(part.text for part in rejected.passages)
    return {"codes": codes, "text": text}
