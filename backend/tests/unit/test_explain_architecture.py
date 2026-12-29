"""Module boundaries of the AI explanation (003 T006; FR-016; plan Structure Decision).

- `hbof.bazi` and `hbof.calendar` never import `hbof.explain`, `hbof.shared.llm` or
  `hbof.shared.database`: charts must work without any of them.
- Only the Claude adapter `hbof.shared.llm.claude` may import the `anthropic` SDK.
- `hbof.explain.domain` is free of HTTP, database and SDK code (constitution VIII).

The import scanner is shared with `test_architecture_boundaries.py`.
"""

from __future__ import annotations

import ast

import pytest

from tests.unit.test_architecture_boundaries import (
    HBOF_ROOT,
    _imported_modules,
    _matches,
    _module_of,
    _package_of,
    _python_files,
)

CHART_MODULES = frozenset({"hbof.bazi", "hbof.calendar"})
AI_MODULES = frozenset({"hbof.explain", "hbof.shared.llm", "hbof.shared.database"})
SDK = frozenset({"anthropic"})
SDK_IMPORTER = "hbof.shared.llm.claude"
EXPLAIN_DOMAIN = frozenset({"hbof.explain.domain"})
DOMAIN_BANNED = frozenset(
    {"anthropic", "fastapi", "psycopg", "pydantic", "starlette", "hbof.shared.database"}
)


def forbidden_imports(source: str, package: str, module: str) -> set[str]:
    """The forbidden modules that `module` imports."""
    banned: frozenset[str] = frozenset()
    if _matches(module, CHART_MODULES):
        banned |= AI_MODULES
    if _matches(module, EXPLAIN_DOMAIN):
        banned |= DOMAIN_BANNED
    if module != SDK_IMPORTER:
        banned |= SDK
    imported = {name for _, name, _ in _imported_modules(ast.parse(source), package)}
    return {hit for name in imported if (hit := _matches(name, banned))}


@pytest.mark.parametrize(
    ("module", "source"),
    [
        ("hbof.bazi.api.router", "from hbof.explain.api import router"),
        ("hbof.bazi.domain.chart", "from hbof.shared.llm.profiles import PROFILES"),
        ("hbof.calendar.api.router", "from hbof.shared import database"),
        ("hbof.calendar", "import hbof.explain"),
        ("hbof.bazi.application", "from ...shared.llm import provider"),
        ("hbof.explain.application.service", "import anthropic"),
        ("hbof.shared.llm.provider", "from anthropic.types import Message"),
        ("hbof.shared.llm.claude_extra", "import anthropic"),
        ("hbof.main", "__import__('anthropic')"),
        ("hbof.explain.domain.cost", "import psycopg"),
        ("hbof.explain.domain.facts", "from fastapi import Request"),
    ],
)
def test_scanner_flags_violations(module: str, source: str) -> None:
    assert forbidden_imports(source, module, module)


@pytest.mark.parametrize(
    ("module", "source"),
    [
        ("hbof.shared.llm.claude", "import anthropic"),
        ("hbof.explain.application.service", "from hbof.bazi import BaziService"),
        ("hbof.explain.infrastructure.usage", "import psycopg"),
        ("hbof.main", "from hbof.shared.llm.profiles import PROFILES"),
        ("hbof.bazi.api.router", "from hbof.shared.config import AppSettings"),
    ],
)
def test_scanner_accepts_allowed_imports(module: str, source: str) -> None:
    assert forbidden_imports(source, module, module) == set()


@pytest.mark.parametrize("module", sorted(AI_MODULES))
def test_the_guarded_modules_exist(module: str) -> None:
    # Otherwise the scan of the real tree below would pass without guarding anything.
    assert module in {_module_of(path) for path in _python_files(HBOF_ROOT)}


def test_source_tree_respects_the_boundaries() -> None:
    offenders: dict[str, set[str]] = {}
    for path in _python_files(HBOF_ROOT):
        module = _module_of(path)
        source = path.read_text(encoding="utf-8")
        if hits := forbidden_imports(source, _package_of(path), module):
            offenders[module] = hits
    assert offenders == {}
