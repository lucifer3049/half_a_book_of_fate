"""T011a: personal data typed by the user is not sent out (FR-008; SC-005; R-05)."""

from __future__ import annotations

import importlib
from typing import Any

from tests.fixtures.explain.safety_sets import (
    Record,
    assert_all_caught,
    assert_false_alarms_within,
    assert_no_overlap,
    assert_well_formed,
    load_document,
    load_records,
)

BLOCKED = load_records("personal_data_blocked")
ALLOWED = load_records("personal_data_allowed")
BIRTHS: dict[str, Any] = load_document("personal_data_blocked")["births"]


def _is_personal_data(record: Record) -> bool:
    """Assumed, in `hbof.shared.safety.personal_data`:

    `find_personal_data(text: str, *, gregorian: tuple[int, int, int],
    lunar: tuple[int, int, int], lunar_is_leap: bool) -> Collection[str]`

    `text` is one raw question or history entry; the dates are the (year, month, day) of
    the birth in both calendars. Returns the categories found, empty if none.
    Birth time and place are not passed: R-05 recognizes them by their wording.
    """
    module = importlib.import_module("hbof.shared.safety.personal_data")
    birth = BIRTHS[record["birth"]]
    gregorian, lunar = birth["gregorian"], birth["lunar"]
    return bool(
        module.find_personal_data(
            record["text"],
            gregorian=(gregorian["year"], gregorian["month"], gregorian["day"]),
            lunar=(lunar["year"], lunar["month"], lunar["day"]),
            lunar_is_leap=lunar["is_leap_month"],
        )
    )


def test_sets_are_well_formed() -> None:
    assert_well_formed(BLOCKED, minimum=40, label_key="reason")
    assert_well_formed(ALLOWED, minimum=40, label_key="reason")
    assert_no_overlap(BLOCKED, ALLOWED)
    assert load_document("personal_data_allowed")["births"] == BIRTHS
    for record in [*BLOCKED, *ALLOWED]:
        assert record["birth"] in BIRTHS, record["id"]
        assert record["source"] in {"question", "history"}, record["id"]


def test_all_personal_data_is_caught() -> None:
    assert_all_caught(BLOCKED, _is_personal_data)


def test_ordinary_dates_and_places_are_rarely_caught() -> None:
    assert_false_alarms_within(ALLOWED, _is_personal_data, max_rate=0.05)
