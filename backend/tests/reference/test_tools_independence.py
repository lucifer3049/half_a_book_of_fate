"""Reference-fixture tools stay independent of the system under test (tasks T040).

Every script under `tests/reference/tools/**` is scanned with `ast`. None of them may
import `hbof`, `skyfield` or `jplephem` in any form — `import x`, `from x import y`,
`importlib.import_module("x")` or `__import__("x")` — with no exemption list (SPEC-014,
plan R3-14, research R-13, constitution V). A dynamic import whose module name is not a
string literal is also rejected, because the scanner could not prove it clean.

The scanner is first checked against synthetic violating and clean snippets, so a clean
result on the real tree cannot be a vacuous pass.

T166 names the SC-003 generator explicitly, so a renamed or missing script fails here
instead of silently leaving the scan.
"""

from __future__ import annotations

import ast
import sys
from pathlib import Path

import pytest

TOOLS_ROOT = Path(__file__).resolve().parent / "tools"
BANNED_TOP_LEVEL = frozenset({"hbof", "skyfield", "jplephem"})
_DYNAMIC_IMPORTERS = frozenset({"import_module", "__import__"})


def _banned(module: str) -> bool:
    return module.split(".", 1)[0] in BANNED_TOP_LEVEL


def _dynamic_import_name(call: ast.Call) -> str | None:
    """Callee name when `call` is `importlib.import_module(...)` / `__import__(...)`."""
    func = call.func
    if isinstance(func, ast.Name) and func.id in _DYNAMIC_IMPORTERS:
        return func.id
    if isinstance(func, ast.Attribute) and func.attr in _DYNAMIC_IMPORTERS:
        return func.attr
    return None


def find_violations(source: str) -> list[str]:
    """List every banned (or unprovable dynamic) import in `source`."""
    violations: list[str] = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            violations.extend(
                f"line {node.lineno}: import {alias.name}"
                for alias in node.names
                if _banned(alias.name)
            )
        elif isinstance(node, ast.ImportFrom):
            if node.level == 0 and node.module is not None and _banned(node.module):
                violations.append(f"line {node.lineno}: from {node.module} import ...")
        elif isinstance(node, ast.Call):
            callee = _dynamic_import_name(node)
            if callee is None:
                continue
            first = node.args[0] if node.args else None
            if not (isinstance(first, ast.Constant) and isinstance(first.value, str)):
                violations.append(
                    f"line {node.lineno}: {callee}() with a non-literal module name"
                )
            elif _banned(first.value):
                violations.append(f"line {node.lineno}: {callee}({first.value!r})")
    return violations


@pytest.mark.parametrize(
    "snippet",
    [
        "import hbof",
        "import hbof.calendar.astronomy.events as ev",
        "from hbof.calendar import CalendarService",
        "import skyfield.api",
        "from skyfield.api import load",
        "import jplephem",
        "from jplephem.spk import SPK",
        "import os, skyfield",
        "import importlib\nimportlib.import_module('jplephem')",
        "import importlib\nimportlib.import_module('skyfield.api')",
        "from importlib import import_module\nimport_module('hbof')",
        "__import__('skyfield')",
        "__import__('hbof.calendar')",
        "import importlib\nname = 'sky' + 'field'\nimportlib.import_module(name)",
        "def f():\n    import hbof\n",
    ],
)
def test_scanner_flags_banned_imports(snippet: str) -> None:
    assert find_violations(snippet), f"scanner missed a violation in: {snippet!r}"


@pytest.mark.parametrize(
    "snippet",
    [
        "import csv\nimport json\nfrom pathlib import Path",
        "import http.client\nimport hashlib",
        "from lunar_python import Lunar\nfrom lunar_python.util import ShouXingUtil",
        "import ephem\nsun = ephem.Sun()",
        "import importlib\nimportlib.import_module('lunar_python')",
        "import _provenance\nfrom _provenance import write_provenance",
        "from . import _provenance",
        "skyfield_free = 'hbof is only mentioned in a string'",
    ],
)
def test_scanner_passes_clean_snippets(snippet: str) -> None:
    assert find_violations(snippet) == []


def _tool_scripts() -> list[Path]:
    return sorted(TOOLS_ROOT.rglob("*.py"))


def test_tools_directory_is_not_empty() -> None:
    assert _tool_scripts(), f"no tool scripts found under {TOOLS_ROOT}"


@pytest.mark.parametrize(
    "script",
    _tool_scripts(),
    ids=lambda path: path.relative_to(TOOLS_ROOT).as_posix(),
)
def test_tool_script_imports_no_system_under_test(script: Path) -> None:
    violations = find_violations(script.read_text(encoding="utf-8"))
    assert violations == [], (
        f"{script.name} breaks reference independence: {violations}"
    )


def test_bazi_shouxing_tool_is_scanned_and_uses_only_lunar_python() -> None:
    """T166 (SC-003, R-13): the generator exists and its only library is the source."""
    script = TOOLS_ROOT / "build_bazi_cases_shouxing.py"
    assert script in _tool_scripts(), f"{script.name} does not exist"
    source = script.read_text(encoding="utf-8")
    assert find_violations(source) == []
    imported: set[str] = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            imported.update(alias.name.split(".", 1)[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            assert node.level == 0 and node.module is not None
            imported.add(node.module.split(".", 1)[0])
    third_party = imported - sys.stdlib_module_names - {"_provenance"}
    assert third_party == {"lunar_python"}
