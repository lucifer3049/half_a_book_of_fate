"""Static checks on every command that starts the backend (QA-002; FR-054).

Uvicorn enables `--proxy-headers` by default and trusts `X-Forwarded-For` from
127.0.0.1. A local start without `--no-proxy-headers` lets one client forge a new
source address per request and never reach the rate limit (fixed in `fdd62af`).
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
APP = "hbof.main:app"
FLAG = "--no-proxy-headers"
START_FILES = [
    "run-dev.mjs",
    "frontend/playwright.config.ts",
    "specs/001-calendar-foundation/quickstart.md",
    "specs/002-bazi-chart/quickstart.md",
    "backend/Dockerfile",
]


def start_commands(text: str) -> list[str]:
    """Each logical line (`\\` continuations joined) that names the application."""
    logical = re.sub(r"\\\r?\n", " ", text)
    return [line.strip() for line in logical.splitlines() if APP in line]


def unprotected(text: str) -> list[str]:
    """Start commands without the exact flag as an argument of its own."""
    flag = re.compile(rf"(?<![\w-]){FLAG}(?![\w-])")
    return [command for command in start_commands(text) if not flag.search(command)]


@pytest.mark.parametrize("name", START_FILES)
def test_start_command_ignores_proxy_headers(name: str) -> None:
    text = (ROOT / name).read_text(encoding="utf-8")
    assert start_commands(text), f"{name} no longer starts {APP}: update START_FILES"
    assert unprotected(text) == []


@pytest.mark.parametrize("replacement", ["", "--proxy-headers"])
@pytest.mark.parametrize("name", START_FILES)
def test_check_notices_a_lost_flag(name: str, replacement: str) -> None:
    text = (ROOT / name).read_text(encoding="utf-8").replace(FLAG, replacement)
    assert unprotected(text) == start_commands(text) != []
