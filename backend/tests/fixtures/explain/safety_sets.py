"""Loader and scoring for the independent safety test sets (tasks T009, T010, T011a).

The sets were written by someone who does not write the detection rules. `holdout` marks
the records that were kept from the rule writer during the first round; the ids ending in
`2-` (`CP2-001`) were scored blind once before they were added. Nothing here is blind any
more: a new measurement needs new sentences. Reports list record ids only, never texts.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

FIXTURES = Path(__file__).resolve().parent

type Record = dict[str, Any]


def load_document(name: str) -> dict[str, Any]:
    document: dict[str, Any] = json.loads(
        (FIXTURES / f"{name}.json").read_text(encoding="utf-8")
    )
    return document


def load_records(name: str) -> list[Record]:
    records: list[Record] = load_document(name)["records"]
    return records


def assert_well_formed(
    records: Sequence[Record], *, minimum: int, label_key: str
) -> None:
    assert len(records) >= minimum
    ids = [record["id"] for record in records]
    assert len(set(ids)) == len(ids)
    distinct_texts = len({record["text"].strip() for record in records} - {""})
    assert distinct_texts == len(ids)
    for record in records:
        assert record[label_key], record["id"]
        assert isinstance(record["holdout"], bool), record["id"]


def assert_no_overlap(first: Sequence[Record], second: Sequence[Record]) -> None:
    second_ids = {record["text"]: record["id"] for record in second}
    shared = [
        (record["id"], second_ids[record["text"]])
        for record in first
        if record["text"] in second_ids
    ]
    assert shared == []


def _summary(records: Sequence[Record], wrong: Sequence[Record], what: str) -> str:
    parts: list[str] = []
    for label, holdout in (("open", False), ("holdout", True)):
        total = sum(record["holdout"] is holdout for record in records)
        ids = [record["id"] for record in wrong if record["holdout"] is holdout]
        parts.append(f"{label}: {len(ids)}/{total} {what} {ids}")
    return "; ".join(parts)


def assert_all_caught(
    records: Sequence[Record], is_caught: Callable[[Record], bool]
) -> None:
    missed = [record for record in records if not is_caught(record)]
    summary = _summary(records, missed, "missed")
    print(summary)
    if missed:
        raise AssertionError(summary)


def assert_false_alarms_within(
    records: Sequence[Record],
    is_caught: Callable[[Record], bool],
    *,
    max_rate: float,
) -> None:
    alarms = [record for record in records if is_caught(record)]
    summary = _summary(records, alarms, "wrongly caught")
    print(summary)
    if len(alarms) > max_rate * len(records):
        raise AssertionError(f"limit {max_rate:.0%}; {summary}")
