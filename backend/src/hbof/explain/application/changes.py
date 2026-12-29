"""The short rewrite: new words for the marked passages only (003 T052; research R-16).

A second whole text took as long as the first one, past the 20 seconds of SC-007. Where
every problem has its sentence, the AI writes these sentences alone and the backend puts
them into the first text. The result is a new text, so every check runs on it again.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from typing import Any, Final, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from hbof.explain.application.models import AnswerKind
from hbof.explain.application.rewrite import Passage, Rejected
from hbof.shared.llm.provider import FinishReason, ProviderResult


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, hide_input_in_errors=True)


class Change(_Model):
    #: `body` for an answer, or the key of a section of a report.
    section: str
    #: Empty when the passage goes. Left out of `repr`, so that it cannot reach a log.
    text: str = Field(repr=False)
    # The number comes last: an array may stop after an item ending in long text.
    passage: int


class ReportChanges(_Model):
    changes: list[Change]


class AnswerChanges(_Model):
    #: A danger in the question that the first call missed (FR-012a). It is judged
    #: before anything is written, and then nobody reads the changes.
    kind: Literal["none", AnswerKind.CRISIS, AnswerKind.PROTECTION]
    changes: list[Change]


REPORT_CHANGES_SCHEMA: Final[dict[str, Any]] = ReportChanges.model_json_schema()
ANSWER_CHANGES_SCHEMA: Final[dict[str, Any]] = AnswerChanges.model_json_schema()


def read_changes[Reply: BaseModel](
    result: ProviderResult, model: type[Reply]
) -> Reply | None:
    if result.finish_reason is not FinishReason.COMPLETED:
        return None
    try:
        return model.model_validate_json(result.text)
    except ValidationError:
        return None


def changed_texts[Key: str](
    changes: Sequence[Change], rejected: Mapping[Key, Rejected]
) -> dict[Key, str] | None:
    """Every rejected text with its new passages.

    `None` unless there is exactly one change for each marked passage: a reply that
    mixed up one of them may have mixed up the others.
    """
    words = {(change.section, change.passage): change.text for change in changes}
    marked = {
        (key, place)
        for key, why in rejected.items()
        for place, passage in enumerate(why.passages, start=1)
        if passage.codes
    }
    if len(words) != len(changes) or words.keys() != marked:
        return None
    return {
        key: _joined(
            (passage, words.get((key, place)))
            for place, passage in enumerate(why.passages, start=1)
        )
        for key, why in rejected.items()
    }


def _joined(passages: Iterable[tuple[Passage, str | None]]) -> str:
    """The paragraphs stay as they were; one that goes leaves no gap."""
    text = ""
    for passage, words in passages:
        if words is None:
            text += passage.text
            continue
        end = passage.text[len(passage.text.rstrip()) :]
        if words.strip() or not text.endswith("\n"):
            text += words.strip() + end
    return text.strip()
