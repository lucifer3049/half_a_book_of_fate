"""When the application builds the Claude client, and that it closes it (003 T032)."""

from __future__ import annotations

from typing import Any

import pytest
from fastapi.testclient import TestClient

import hbof.main
from hbof.calendar import CalendarService
from hbof.shared.config import load_settings

AI_ON = {
    "HBOF_ENV": "development",
    "HBOF_AI_ENABLED": "true",
    "HBOF_AI_PROVIDER": "anthropic",
    "HBOF_AI_MODEL": "claude-opus-5-6",
}
KEY = {"ANTHROPIC_API_KEY": "synthetic-key-91c4"}


@pytest.fixture
def events(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    events: list[str] = []

    class FakeClaude:
        def __init__(self, api_key: str) -> None:
            events.append(f"built with {api_key}")

        async def close(self) -> None:
            events.append("closed")

    monkeypatch.setattr(hbof.main, "ClaudeProvider", FakeClaude)
    return events


def enabled_after_start(environ: dict[str, str], calendar: CalendarService) -> Any:
    app = hbof.main.create_app(load_settings(environ), calendar_service=calendar)
    with TestClient(app) as client:
        return client.get("/api/v1/explain/status").json()["enabled"]


def test_a_key_builds_one_client_and_shutdown_closes_it(
    events: list[str], calendar_service: CalendarService
) -> None:
    assert enabled_after_start(AI_ON | KEY, calendar_service) is True
    assert events == ["built with synthetic-key-91c4", "closed"]


@pytest.mark.parametrize(
    "environ",
    [
        AI_ON,
        KEY | {"HBOF_ENV": "development"},
        AI_ON | KEY | {"HBOF_ENV": "test"},  # no usage store
    ],
    ids=["no key", "AI off", "no store"],
)
def test_otherwise_no_client_exists(
    environ: dict[str, str], events: list[str], calendar_service: CalendarService
) -> None:
    assert enabled_after_start(environ, calendar_service) is False
    assert events == []
