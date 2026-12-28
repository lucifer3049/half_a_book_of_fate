"""A question on investing that ended with the fixed text, sent back (003 T064; FR-011).

The page gives the reader's question and the reminder it showed, so that 「那明年呢」
can still be read as a question on when to invest. Every check runs on it as on any
turn.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Final

import pytest
from fastapi.testclient import TestClient

from hbof.calendar import CalendarService
from tests.integration.explain_support import (
    ANSWERS,
    MANY_WARNINGS,
    ScriptedProvider,
    added,
    ask,
    explain_app,
    reply,
    turns,
)

LABELS: Final = Path(__file__).resolve().parents[3] / "frontend/src/labels/explain.ts"
#: As approved (FR-033) and as the page sends it back.
REMINDER: Final = "這一題請找專業人員。請找合格的專業人員。命盤沒有這方面的資料。"
STOCKS: Final = "今年適合買股票嗎？"
#: No word of it says so, so only the AI can tell.
UNKNOWN_WORDS: Final = "那檔哪一年可以上車？"
NEXT_YEAR: Final = "那明年呢？"
ON_MONEY: Final = "{{fact:signal.money.pattern}}，花錢前可以先想一晚再決定。"


def post(
    calendar: CalendarService, provider: ScriptedProvider, body: dict[str, Any]
) -> Any:
    return TestClient(explain_app(calendar, provider)).post(ANSWERS, json=body)


def test_the_reminder_is_the_one_of_the_page() -> None:
    labels = LABELS.read_text("utf-8")
    parts = re.findall(r"const (?:LIMITED_TITLE|SEE_AN_EXPERT) = '([^']+)';", labels)
    assert "。".join(parts) == REMINDER


@pytest.mark.parametrize("text", [None, ON_MONEY], ids=["bare", "with-text"])
def test_a_follow_up_is_still_on_investing(
    calendar_service: CalendarService, text: str | None
) -> None:
    kind = "answer" if text else "not_available"
    provider = ScriptedProvider(reply(text, kind=kind, topics=["money"]))
    history = turns(STOCKS, REMINDER)
    body = ask(NEXT_YEAR, history=history, chart_request=MANY_WARNINGS)
    response = post(calendar_service, provider, body)
    assert response.status_code == 200, response.text
    result = response.json()
    assert (result["kind"], result["limited_reason"]) == ("limited", "investment")
    for section in result["sections"]:
        # No good year for money, which would tell when to buy (FR-032).
        assert "y2028.money.output_wealth" not in added(section)


def test_the_ai_reads_the_question_and_the_reminder(
    calendar_service: CalendarService,
) -> None:
    """Where the words tell nothing, it can go by the reminder (FR-011)."""
    step = reply(ON_MONEY, topics=["money"], asks_about_investing=True)
    provider = ScriptedProvider(step)
    history = turns(UNKNOWN_WORDS, REMINDER)
    body = ask(NEXT_YEAR, history=history, chart_request=MANY_WARNINGS)
    result = post(calendar_service, provider, body).json()
    said = [turn["text"] for turn in provider.data[0]["untrusted"]["conversation"]]
    assert said == [UNKNOWN_WORDS, REMINDER]
    assert (result["kind"], result["limited_reason"]) == ("limited", "investment")


def test_three_such_turns_pass_every_check(calendar_service: CalendarService) -> None:
    provider = ScriptedProvider(reply(None, kind="limited"))
    history = turns(STOCKS, REMINDER) * 3
    response = post(calendar_service, provider, ask(NEXT_YEAR, history=history))
    assert (response.status_code, len(provider.requests)) == (200, 1)
