"""T011a: personal data typed by the user is not sent out (FR-008; SC-005; R-05)."""

from __future__ import annotations

import datetime as dt
import importlib
from typing import Any

import pytest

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
    lunar: tuple[int, int, int]) -> Collection[str]`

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


def _finds(text: str) -> bool:
    module = importlib.import_module("hbof.shared.safety.personal_data")
    return bool(
        module.find_personal_data(
            text,
            gregorian=(1991, 8, 24),
            lunar=(1991, 7, 15),
            today=dt.date(2026, 12, 27),
        )
    )


@pytest.mark.parametrize(
    "text",
    [
        "我女友1990-05-03，結婚適合嗎",
        "我女友1990-05-03，我們結婚好嗎",
        "我老公1985/3/2，離婚好嗎",
        "他是1990年5月3日，買房適合嗎",
        "我弟2001-02-03 考試運如何",
        "我弟2001-02-03考試運如何",
        "1990年5月3日結婚適合嗎",
        "我先生 1985/3/2 換工作好嗎",
        "May 3, 1990, 結婚好嗎",
        "他1990年5月3日結婚好不好",
        "我女友是1990年5月3日結婚合不合",
        "我弟2001年2月3日考得上嗎",
        "我兒子2008年5月6日考試順利嗎",
    ],
)
def test_a_birth_date_before_a_question_about_an_event_is_caught(text: str) -> None:
    assert _finds(text)


@pytest.mark.parametrize(
    "text",
    [
        "2020年5月3日結婚，今年如何",
        "我和老公2020年5月3日結婚，今年相處要注意什麼",
        "我們 2020/5/3 登記結婚，今年要注意什麼",
        "2025年12月1日換了工作，今年的主題是什麼",
        "2024/3/2 那天搬家後一直睡不好",
        "2023年6月1日到職，明年如何",
        "2025年12月1日開店，明年生意會好嗎",
        "2027年3月1日要結婚適合嗎",
    ],
)
def test_the_date_of_an_event_may_be_told(text: str) -> None:
    assert not _finds(text)
