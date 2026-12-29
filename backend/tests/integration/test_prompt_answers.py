"""Whole answers, written as the prompt asks, pass at the first attempt (003 T059b).

The prompt and the checks are written apart. Where they disagree, a good answer costs a
paid rewrite, and a single sentence does not show it.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Final

import pytest
from fastapi.testclient import TestClient

from hbof.calendar import CalendarService
from hbof.explain.application.prompt import leaks_instructions
from tests.integration.explain_support import (
    ANSWERS,
    BIRTH,
    MANY_WARNINGS,
    REPORTS,
    ScriptedProvider,
    ask,
    ask_report,
    explain_app,
    reply,
    report_reply,
)

FILE: Final = Path(__file__).parents[1] / "fixtures" / "explain" / "prompt_answers.json"
WRITTEN: Final[dict[str, Any]] = json.loads(FILE.read_text("utf-8"))
CHARTS: Final = {"BIRTH": BIRTH, "MANY_WARNINGS": MANY_WARNINGS}


@pytest.mark.parametrize("entry", WRITTEN["answers"], ids=lambda each: each["question"])
def test_an_answer_as_the_prompt_asks_for_it_passes(
    calendar_service: CalendarService, entry: dict[str, Any]
) -> None:
    provider = ScriptedProvider(reply(entry["text"], topics=entry["topics"]))
    client = TestClient(explain_app(calendar_service, provider))
    body = ask(entry["question"], chart_request=CHARTS[entry["chart"]])
    answer = client.post(ANSWERS, json=body).json()
    assert answer["kind"] == "answer"
    assert len(provider.requests) == 1
    assert not leaks_instructions(entry["text"])


def test_a_report_as_the_prompt_asks_for_it_passes(
    calendar_service: CalendarService,
) -> None:
    written = WRITTEN["report"]
    provider = ScriptedProvider(report_reply(**written["sections"]))
    client = TestClient(explain_app(calendar_service, provider))
    body = ask_report(chart_request=CHARTS[written["chart"]])
    report = client.post(REPORTS, json=body).json()
    assert {section["key"]: section["status"] for section in report["sections"]} == (
        dict.fromkeys(written["sections"], "ok")
    )
    assert len(provider.requests) == 2
