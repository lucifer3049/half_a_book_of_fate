"""The report in nine sections (003 T030, T059b; US4, FR-023; contracts/explain-api.md).

Two provider calls at the same time write one half each (research R-16). Every section
passes or fails alone; one whose data the chart cannot decide is never asked for.
"""

from __future__ import annotations

from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Final, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from hbof.explain.application.changes import (
    ReportChanges,
    changed_texts,
    read_changes,
)
from hbof.explain.application.draft import (
    DATED_TOPICS,
    UNREADABLE,
    basis_of,
    find_rejection,
    luck_context,
)
from hbof.explain.application.left_out import leave_out
from hbof.explain.application.models import (
    AnswerKind,
    Report,
    ReportKey,
    ReportSection,
    Section,
    UnavailableCode,
)
from hbof.explain.application.rewrite import Rejected, find_vagueness
from hbof.explain.domain.errors import ExplainError, ExplainErrorCode
from hbof.explain.domain.facts import FactSheet
from hbof.explain.domain.reading import Topic
from hbof.shared.llm.provider import FinishReason, ProviderResult

#: Characters of AI text in one section.
MAX_SECTION_LENGTH: Final = 400
#: What each of the two calls writes.
REPORT_HALVES: Final = (
    (
        ReportKey.SUMMARY,
        ReportKey.PERSONALITY,
        ReportKey.WORK,
        ReportKey.MONEY,
        ReportKey.CURRENT_LUCK,
    ),
    (
        ReportKey.RELATIONSHIPS,
        ReportKey.LOVE,
        ReportKey.FAMILY,
        ReportKey.WELLBEING,
    ),
)
#: The sections about one topic; `summary` and the others may speak of any (data-model
#: §1.3).
TOPIC_OF: Final[Mapping[ReportKey, Topic]] = {
    ReportKey.WORK: "work",
    ReportKey.MONEY: "money",
    ReportKey.LOVE: "love",
    ReportKey.FAMILY: "family",
    ReportKey.WELLBEING: "health",
}
#: Which reason a report without any text gives (contract, table of the halves).
_FIRST_REASONS: Final = (
    ExplainErrorCode.BUDGET_REACHED,
    ExplainErrorCode.HOURLY_BUDGET_REACHED,
    ExplainErrorCode.DISABLED,
    ExplainErrorCode.PROVIDER_UNAVAILABLE,
)


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, hide_input_in_errors=True)


class ReportDraftSection(_Model):
    # The short `key` comes last: an array may stop after an item ending in long text.
    text: str = Field(repr=False)
    key: ReportKey


class ReportDraft(_Model):
    sections: list[ReportDraftSection]


REPORT_SCHEMA: Final[dict[str, Any]] = ReportDraft.model_json_schema()


@dataclass(frozen=True, slots=True)
class CheckedReport:
    """The sections that passed, and what is wrong with the others."""

    sections: Mapping[ReportKey, Section]
    rejected: Mapping[ReportKey, Rejected]

    @property
    def problems(self) -> Mapping[ReportKey, frozenset[str]]:
        return {key: rejected.codes for key, rejected in self.rejected.items()}

    @property
    def faults(self) -> Mapping[ReportKey, Rejected]:
        """What a rewrite should do better, words that fit anybody included."""
        vague = {
            key: fault
            for key, section in self.sections.items()
            if (fault := find_vagueness(section.text))
        }
        return {**vague, **self.rejected}

    def without(self, verdict: Mapping[str, Rejected]) -> CheckedReport:
        """Without the sections that the reviewer model rejects."""
        rejected = {key: verdict[key] for key in self.sections if key in verdict}
        return CheckedReport(
            {key: s for key, s in self.sections.items() if key not in verdict},
            {**self.rejected, **rejected},
        )

    def or_from(self, earlier: CheckedReport) -> CheckedReport:
        """These sections, and the earlier ones where these did not pass.

        One that is still vague gives way to an earlier one too.
        """
        kept = {k: s for k, s in earlier.sections.items() if k in self.faults}
        sections = {**earlier.sections, **self.sections, **kept}
        rejected = {k: why for k, why in self.rejected.items() if k not in sections}
        return CheckedReport(sections, rejected)

    def without_bad_sentences(self, sheet: FactSheet) -> CheckedReport:
        """The rejected sections that pass without their only bad sentence (FR-013).

        Nobody has reviewed them; those that passed before are left out here.
        """
        texts = {key: leave_out(why) for key, why in self.rejected.items()}
        rests = {key: text for key, text in texts.items() if text}
        passed = _check_texts(rests, rests, sheet).sections
        rejected = {k: why for k, why in self.rejected.items() if k not in passed}
        return CheckedReport(passed, rejected)


def writable_keys(sheet: FactSheet) -> tuple[ReportKey, ...]:
    """The sections the chart has data for.

    `family` rests on the pillars of the year and the month, `current_luck` on this
    decade or this year, and the others on the day stem. When only a part is known, the
    prompt has the text say so.
    """
    ids = {fact.id for fact in sheet.facts}
    has_day = "pillar.day.stem" in ids
    has_data = {
        ReportKey.FAMILY: {"pillar.year.stem", "pillar.month.stem"} <= ids,
        ReportKey.CURRENT_LUCK: any(
            name == "liunian.current" or name.startswith("dayun.current")
            for name in ids
        ),
    }
    return tuple(key for key in ReportKey if has_data.get(key, has_day))


def halves_of(keys: Collection[ReportKey]) -> tuple[tuple[ReportKey, ...], ...]:
    """The calls that write `keys`; a half without any of them is not sent."""
    halves = [tuple(key for key in half if key in keys) for half in REPORT_HALVES]
    return tuple(filter(None, halves))


def check_report(
    result: ProviderResult, keys: Collection[ReportKey], sheet: FactSheet
) -> CheckedReport | None:
    """The program checks, section by section; `None` when the provider refused.

    There are no kinds here: a provider that reports one, such as a crisis, did not
    keep the structure, and none of its text is used.
    """
    if result.finish_reason is FinishReason.REFUSED:
        return None
    return _check_texts(_texts(result, keys), keys, sheet)


def check_changes(
    result: ProviderResult, rejected: Mapping[ReportKey, Rejected], sheet: FactSheet
) -> CheckedReport | None:
    """The same for new passages in the rejected sections (R-16)."""
    if result.finish_reason is FinishReason.REFUSED:
        return None
    reply = read_changes(result, ReportChanges)
    texts = changed_texts(reply.changes, rejected) if reply else None
    return _check_texts(texts or {}, rejected, sheet)


def _check_texts(
    texts: Mapping[ReportKey, str], keys: Collection[ReportKey], sheet: FactSheet
) -> CheckedReport:
    """A text that is missing is rejected as well."""
    sections: dict[ReportKey, Section] = {}
    rejected: dict[ReportKey, Rejected] = {}
    for key in keys:
        text = texts.get(key, "")
        found = (
            find_rejection(
                text, AnswerKind.ANSWER, sheet, MAX_SECTION_LENGTH, _topics_of(key)
            )
            if text
            else UNREADABLE
        )
        if found:
            rejected[key] = found
        else:
            sections[key] = Section(text, basis_of(text, sheet))
    return CheckedReport(sections, rejected)


def _topics_of(key: ReportKey) -> frozenset[Topic]:
    return frozenset({TOPIC_OF[key]}) if key in TOPIC_OF else DATED_TOPICS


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


@dataclass(frozen=True, slots=True)
class WrittenHalf:
    """What came of one of the two calls."""

    keys: Collection[ReportKey]
    #: The sections that may be shown; the others were replaced.
    passed: Mapping[ReportKey, Section] = field(
        default_factory=dict[ReportKey, Section]
    )
    #: Why there is no text at all: the provider refused, or the call failed.
    failed: Literal[AnswerKind.DECLINED] | ExplainError | None = None


def combine(halves: Sequence[WrittenHalf], sheet: FactSheet) -> Report:
    """The table of the contract; `ExplainError` when neither half was written."""
    keys = [key for half in halves for key in half.keys]
    passed = {key: section for half in halves for key, section in half.passed.items()}
    failures = [half.failed for half in halves]
    if not passed:
        if None in failures:
            return _without_text(AnswerKind.SAFE_FALLBACK, keys)
        errors = [failed for failed in failures if isinstance(failed, ExplainError)]
        if not errors:
            return _without_text(AnswerKind.DECLINED, keys)
        raise min(errors, key=lambda error: _FIRST_REASONS.index(error.code))
    unavailable: dict[ReportKey, UnavailableCode] = {
        key: _code_of(half.failed)
        for half in halves
        if half.failed is not None
        for key in half.keys
    }
    return assemble(keys, passed, sheet, unavailable)


def _code_of(failed: AnswerKind | ExplainError) -> UnavailableCode:
    if isinstance(failed, ExplainError):
        # `metered` raises no other codes.
        return next(reason for reason in _FIRST_REASONS if reason is failed.code)
    return AnswerKind.DECLINED


def _without_text(
    kind: Literal[AnswerKind.DECLINED, AnswerKind.SAFE_FALLBACK],
    keys: Collection[ReportKey],
) -> Report:
    """Only the section on the body, which has the finding on health to show."""
    key = ReportKey.WELLBEING
    if key not in keys:
        section = ReportSection(key, "undetermined")
    elif kind is AnswerKind.DECLINED:
        section = ReportSection(key, "unavailable", unavailable_code=kind)
    else:
        section = ReportSection(key, "replaced")
    return Report(kind, sections=(section,))


def assemble(
    keys: Collection[ReportKey],
    passed: Mapping[ReportKey, Section],
    sheet: FactSheet,
    unavailable: Mapping[ReportKey, UnavailableCode] | None = None,
) -> Report:
    """All sections in order: `keys` were asked for and `passed` may be shown."""

    def section(key: ReportKey) -> ReportSection:
        if key not in keys:
            return ReportSection(key, "undetermined")
        if unavailable and key in unavailable:
            return ReportSection(key, "unavailable", unavailable_code=unavailable[key])
        content = passed.get(key)
        return ReportSection(key, "ok" if content else "replaced", content)

    reference_date, year_note = luck_context(passed.values(), sheet)
    return Report(
        AnswerKind.ANSWER,
        sections=tuple(section(key) for key in ReportKey),
        reference_date=reference_date,
        year_note=year_note,
    )
