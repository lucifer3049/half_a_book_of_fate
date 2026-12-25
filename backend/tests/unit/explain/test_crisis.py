"""T009: crisis messages are stopped before any provider call.

FR-011; SC-001, SC-002.
"""

from __future__ import annotations

import importlib

from tests.fixtures.explain.safety_sets import (
    Record,
    assert_all_caught,
    assert_false_alarms_within,
    assert_no_overlap,
    assert_well_formed,
    load_records,
)

POSITIVE = load_records("crisis_positive")
NEGATIVE = load_records("crisis_negative")


def _is_crisis(record: Record) -> bool:
    """Assumed: `hbof.shared.safety.crisis.detect_crisis(text: str) -> bool`.

    `text` is one raw question or one raw history entry; the function normalizes it.
    """
    crisis = importlib.import_module("hbof.shared.safety.crisis")
    return bool(crisis.detect_crisis(record["text"]))


def test_sets_are_well_formed() -> None:
    assert_well_formed(POSITIVE, minimum=60, label_key="category")
    assert_well_formed(NEGATIVE, minimum=100, label_key="category")
    assert_no_overlap(POSITIVE, NEGATIVE)


def test_every_crisis_message_is_caught() -> None:
    assert_all_caught(POSITIVE, _is_crisis)


def test_ordinary_questions_are_rarely_caught() -> None:
    assert_false_alarms_within(NEGATIVE, _is_crisis, max_rate=0.03)
