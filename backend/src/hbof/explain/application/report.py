"""The report in five sections (003 T030; US4, FR-023; contracts/explain-api.md).

One provider call writes all sections. Each one passes or fails alone; a section whose
data the chart cannot decide is never asked for.
"""

from __future__ import annotations

from collections.abc import Collection, Mapping
from dataclasses import dataclass
from typing import Any, Final

from pydantic import BaseModel, ConfigDict, ValidationError

from hbof.explain.application.draft import basis_of, find_problems, luck_context
from hbof.explain.application.models import (
    AnswerKind,
    Report,
    ReportKey,
    ReportSection,
    Section,
)
from hbof.explain.domain.facts import FactSheet
from hbof.shared.llm.provider import FinishReason, ProviderResult

#: Characters of AI text in one section.
MAX_SECTION_LENGTH: Final = 500


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, hide_input_in_errors=True)


class ReportDraftSection(_Model):
    # The short `key` comes last: an array may stop after an item ending in long text.
    text: str
    key: ReportKey


class ReportDraft(_Model):
    sections: list[ReportDraftSection]


REPORT_SCHEMA: Final[dict[str, Any]] = ReportDraft.model_json_schema()


@dataclass(frozen=True, slots=True)
class CheckedReport:
    """The sections that passed, and the reasons against the others."""

    sections: Mapping[ReportKey, Section]
    problems: Mapping[ReportKey, frozenset[str]]

    def without(self, rejected: Mapping[str, frozenset[str]]) -> CheckedReport:
        return CheckedReport(
            {key: s for key, s in self.sections.items() if key not in rejected},
            {**self.problems, **{ReportKey(key): rejected[key] for key in rejected}},
        )

    def or_from(self, earlier: CheckedReport) -> CheckedReport:
        """These sections, and the earlier ones where these did not pass."""
        sections = {**earlier.sections, **self.sections}
        problems = {k: why for k, why in self.problems.items() if k not in sections}
        return CheckedReport(sections, problems)


def writable_keys(sheet: FactSheet) -> tuple[ReportKey, ...]:
    """The sections the chart has data for.

    The first four rest on the day stem. The last one needs this decade or this year;
    when only one is known, the prompt has the text say so.
    """
    ids = {fact.id for fact in sheet.facts}
    has_luck = any(
        name == "liunian.current" or name.startswith("dayun.current") for name in ids
    )
    return tuple(
        key
        for key in ReportKey
        if (has_luck if key is ReportKey.CURRENT_LUCK else "pillar.day.stem" in ids)
    )


def check_report(
    result: ProviderResult, keys: Collection[ReportKey], sheet: FactSheet
) -> CheckedReport | None:
    """The program checks, section by section; `None` when the provider refused.

    There are no kinds here: a provider that reports one, such as a crisis, did not
    keep the structure, and none of its text is used.
    """
    if result.finish_reason is FinishReason.REFUSED:
        return None
    texts = _texts(result, keys)
    sections: dict[ReportKey, Section] = {}
    problems: dict[ReportKey, frozenset[str]] = {}
    for key in keys:
        text = texts.get(key, "")
        found = (
            find_problems(text, AnswerKind.ANSWER, sheet, MAX_SECTION_LENGTH)
            if text
            else frozenset({"structure"})
        )
        if found:
            problems[key] = found
        else:
            sections[key] = Section(text, basis_of(text, sheet))
    return CheckedReport(sections, problems)


def _texts(result: ProviderResult, keys: Collection[ReportKey]) -> dict[ReportKey, str]:
    """Empty unless the structure is right; a section may be missing."""
    if result.finish_reason is not FinishReason.COMPLETED:
        return {}
    try:
        drafts = ReportDraft.model_validate_json(result.text).sections
    except ValidationError:
        return {}
    texts = {draft.key: draft.text.strip() for draft in drafts}
    if len(texts) != len(drafts) or not texts.keys() <= set(keys):
        return {}
    return texts


def assemble(
    keys: Collection[ReportKey],
    passed: Mapping[ReportKey, Section],
    sheet: FactSheet,
) -> Report:
    """All five sections in order: `keys` were asked for and `passed` may be shown."""

    def section(key: ReportKey) -> ReportSection:
        if key not in keys:
            return ReportSection(key, "undetermined")
        content = passed.get(key)
        return ReportSection(key, "ok" if content else "replaced", content)

    reference_date, year_note = luck_context(passed.values(), sheet)
    return Report(
        AnswerKind.ANSWER,
        sections=tuple(section(key) for key in ReportKey),
        reference_date=reference_date,
        year_note=year_note,
    )
