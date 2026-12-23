"""Static checks on `.github/workflows/codeql.yml` (T172; research R-20)."""

from __future__ import annotations

import re

from tests.unit.test_backend_ci_workflow import WORKFLOW as BACKEND_WORKFLOW
from tests.unit.test_backend_ci_workflow import block, top_level_keys

WORKFLOW = BACKEND_WORKFLOW.with_name("codeql.yml")


def text() -> str:
    return WORKFLOW.read_text(encoding="utf-8")


def test_both_languages_are_analysed() -> None:
    found = re.search(r"^\s+language: \[(.+)\]$", text(), re.MULTILINE)
    assert found is not None, "no language matrix"
    assert found[1].split(", ") == ["python", "javascript-typescript"]
    assert "languages: ${{ matrix.language }}" in text()
    # One SARIF category per language, or the second upload replaces the first.
    assert 'category: "/language:${{ matrix.language }}"' in text()


def test_triggers_are_unchanged_and_unfiltered() -> None:
    on = block(text().splitlines(), "on", 0)
    assert top_level_keys(on) == {
        "pull_request",
        "push",
        "schedule",
        "workflow_dispatch",
    }
    assert "paths" not in "\n".join(on)
