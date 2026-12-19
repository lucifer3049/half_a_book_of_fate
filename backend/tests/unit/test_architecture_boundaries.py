"""Architecture boundaries enforced by AST scanning (tasks T025).

- `hbof/calendar/domain/**` is pure: it imports none of fastapi, starlette, pydantic,
  skyfield, jplephem, numpy, zoneinfo, tzdata (nor the calendar adapter / service / API
  subpackages), and does not read the clock, randomness or the environment
  (`datetime.now`, `time.time`, `random`, `os.environ`) — constitution II and VIII,
  python-interface §4, research R-15.
- Only `hbof/calendar/astronomy/**` may import skyfield (plan Project Structure).
- Modules outside `hbof/calendar/**` import only the public `hbof.calendar` interface:
  never `domain`, `astronomy`, `timezone`, `application` or `data`; the calendar HTTP
  layer `hbof.calendar.api` is mounted by `hbof.main` only (python-interface §1; the
  same internals are banned by Ruff `TID251` in `pyproject.toml`; T171 ruling R-011).
- Importing `hbof.calendar` does not load FastAPI (python-interface §1).

The scanner is checked against synthetic violating snippets first, so a clean result on
the real tree cannot be a vacuous pass.
"""

from __future__ import annotations

import ast
import multiprocessing
import tomllib
from dataclasses import dataclass
from pathlib import Path

import pytest

import hbof

HBOF_ROOT = Path(hbof.__file__).resolve().parent
CALENDAR_ROOT = HBOF_ROOT / "calendar"
DOMAIN_ROOT = CALENDAR_ROOT / "domain"
ASTRONOMY_ROOT = CALENDAR_ROOT / "astronomy"
PYPROJECT = HBOF_ROOT.parents[1] / "pyproject.toml"

#: Calendar internals no module outside `hbof.calendar` may import (python-interface
#: §1).
CALENDAR_INTERNAL_MODULES = frozenset(
    {
        "hbof.calendar.domain",
        "hbof.calendar.astronomy",
        "hbof.calendar.timezone",
        "hbof.calendar.application",
        "hbof.calendar.data",
    }
)
#: The calendar HTTP layer and the only module that may mount it.
CALENDAR_API_MODULE = "hbof.calendar.api"
CALENDAR_API_IMPORTERS = frozenset({"hbof.main"})

DOMAIN_BANNED_MODULES = frozenset(
    {
        "fastapi",
        "starlette",
        "pydantic",
        "skyfield",
        "jplephem",
        "numpy",
        "zoneinfo",
        "tzdata",
        "random",
        "hbof.calendar.astronomy",
        "hbof.calendar.timezone",
        "hbof.calendar.application",
        "hbof.calendar.api",
    }
)
# (module, attribute) pairs that read the clock or the environment.
DOMAIN_BANNED_ATTRIBUTES = frozenset(
    {
        ("datetime", "now"),
        ("datetime", "utcnow"),
        ("datetime", "today"),
        ("date", "today"),
        ("time", "time"),
        ("time", "time_ns"),
        ("os", "environ"),
        ("os", "getenv"),
        ("os", "environb"),
        ("os", "getenvb"),
    }
)
# `from <module> import <name>` forms of the same reads.
DOMAIN_BANNED_FROM_IMPORTS = frozenset(
    {
        ("time", "time"),
        ("time", "time_ns"),
        ("os", "environ"),
        ("os", "getenv"),
        ("os", "environb"),
        ("os", "getenvb"),
    }
)


@dataclass(frozen=True, slots=True)
class Violation:
    line: int
    detail: str


def _resolve_relative(module: str | None, level: int, package: str) -> str:
    if level == 0:
        return module or ""
    parts = package.split(".")
    base = parts[: len(parts) - (level - 1)]
    return ".".join([*base, module] if module else base)


def _imported_modules(tree: ast.AST, package: str) -> list[tuple[int, str, str | None]]:
    """Return (line, absolute module, imported name or None) for every import form."""
    found: list[tuple[int, str, str | None]] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found.extend((node.lineno, alias.name, None) for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            module = _resolve_relative(node.module, node.level, package)
            for alias in node.names:
                found.append((node.lineno, module, alias.name))
                # `from hbof.calendar import astronomy` imports a submodule.
                found.append((node.lineno, f"{module}.{alias.name}", None))
        elif isinstance(node, ast.Call):
            func = node.func
            is_dynamic = (isinstance(func, ast.Name) and func.id == "__import__") or (
                isinstance(func, ast.Attribute)
                and func.attr == "import_module"
                and isinstance(func.value, ast.Name)
                and func.value.id == "importlib"
            )
            if is_dynamic and node.args:
                first = node.args[0]
                if isinstance(first, ast.Constant) and isinstance(first.value, str):
                    found.append((node.lineno, first.value, None))
    return found


def _matches(module: str, banned: frozenset[str]) -> str | None:
    for name in banned:
        if module == name or module.startswith(name + "."):
            return name
    return None


def _attribute_chain(node: ast.Attribute) -> list[str]:
    chain = [node.attr]
    current: ast.expr = node.value
    while isinstance(current, ast.Attribute):
        chain.append(current.attr)
        current = current.value
    if isinstance(current, ast.Name):
        chain.append(current.id)
    return list(reversed(chain))


def scan_domain_source(
    source: str, package: str = "hbof.calendar.domain"
) -> list[Violation]:
    tree = ast.parse(source)
    violations: list[Violation] = []
    for line, module, name in _imported_modules(tree, package):
        banned = _matches(module, DOMAIN_BANNED_MODULES)
        if banned is not None:
            violations.append(Violation(line, f"imports {banned}"))
        if name is not None and (module, name) in DOMAIN_BANNED_FROM_IMPORTS:
            violations.append(Violation(line, f"imports {module}.{name}"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute):
            chain = _attribute_chain(node)
            pairs = zip(chain, chain[1:], strict=False)
            for pair in pairs:
                if pair in DOMAIN_BANNED_ATTRIBUTES:
                    violations.append(
                        Violation(node.lineno, f"uses {pair[0]}.{pair[1]}")
                    )
    return violations


def scan_skyfield_imports(source: str, package: str) -> list[Violation]:
    tree = ast.parse(source)
    return [
        Violation(line, f"imports {module}")
        for line, module, _ in _imported_modules(tree, package)
        if _matches(module, frozenset({"skyfield"})) is not None
    ]


def scan_calendar_boundary(source: str, package: str, module: str) -> list[Violation]:
    """Imports of calendar internals by `module`, a module outside `hbof.calendar`."""
    violations: list[Violation] = []
    bazi_api = _matches(module, frozenset({"hbof.bazi.api"})) is not None
    imports = iter(_imported_modules(ast.parse(source), package))
    for line, imported, name in imports:
        if bazi_api and imported == "hbof.calendar.api.schemas":
            # A from-import also emits a synthetic module.symbol entry.
            if name is not None:
                next(imports)
            continue
        if bazi_api and imported == CALENDAR_API_MODULE and name == "schemas":
            continue  # the following entry is the exact schemas module
        banned = _matches(imported, CALENDAR_INTERNAL_MODULES)
        if banned is not None:
            violations.append(Violation(line, f"imports {banned}"))
        elif (
            _matches(imported, frozenset({CALENDAR_API_MODULE})) is not None
            and module not in CALENDAR_API_IMPORTERS
        ):
            violations.append(Violation(line, f"imports {CALENDAR_API_MODULE}"))
    return violations


def _package_of(path: Path) -> str:
    """Package that relative imports in `path` resolve against (same for `__init__`)."""
    return ".".join(path.relative_to(HBOF_ROOT.parent).parent.parts)


def _module_of(path: Path) -> str:
    parts = path.relative_to(HBOF_ROOT.parent).with_suffix("").parts
    return ".".join(parts[:-1] if parts[-1] == "__init__" else parts)


def _python_files(root: Path) -> list[Path]:
    return sorted(
        path for path in root.rglob("*.py") if "__pycache__" not in path.parts
    )


# --- Scanner self-checks (synthetic snippets) ----------------------------------------


@pytest.mark.parametrize(
    "snippet",
    [
        "import fastapi",
        "from starlette.requests import Request",
        "import pydantic.dataclasses",
        "from skyfield.api import load",
        "import jplephem.spk",
        "import numpy as np",
        "from zoneinfo import ZoneInfo",
        "import tzdata",
        "import random",
        "from random import choice",
        "import importlib\nimportlib.import_module('skyfield.api')",
        "__import__('numpy')",
        "from ..astronomy import events",
        "from hbof.calendar.timezone import resolver",
        "from hbof.calendar import api",
        "import datetime\nx = datetime.datetime.now()",
        "from datetime import datetime\nx = datetime.now()",
        "from datetime import datetime, UTC\nx = datetime.now(UTC)",
        "from datetime import date\nx = date.today()",
        "import time\nx = time.time()",
        "from time import time",
        "import os\nx = os.environ['TZ']",
        "import os\nx = os.getenv('TZ')",
        "from os import environ",
    ],
)
def test_domain_scanner_flags_violations(snippet: str) -> None:
    assert scan_domain_source(snippet) != []


@pytest.mark.parametrize(
    "snippet",
    [
        "from __future__ import annotations\nimport dataclasses\nimport enum",
        "import datetime as dt\nx = dt.date(2024, 2, 4)",
        "from datetime import UTC, datetime\nx = datetime(2024, 2, 4, tzinfo=UTC)",
        "from collections.abc import Mapping\nimport re\nimport types",
        "from .models import GanZhi\nfrom . import errors",
        "from hbof.calendar.domain.models import GanZhi",
    ],
)
def test_domain_scanner_accepts_clean_code(snippet: str) -> None:
    assert scan_domain_source(snippet) == []


def test_skyfield_scanner_self_check() -> None:
    assert scan_skyfield_imports("from skyfield.api import load", "hbof.calendar") != []
    assert scan_skyfield_imports("import skyfield", "hbof.shared") != []
    assert scan_skyfield_imports("import jplephem", "hbof.calendar") == []


@pytest.mark.parametrize(
    ("snippet", "module"),
    [
        ("from hbof.calendar.domain import models", "hbof.bazi.chart"),
        ("import hbof.calendar.astronomy.events", "hbof.bazi.chart"),
        ("from hbof.calendar.timezone.resolver import resolve", "hbof.bazi.chart"),
        ("from hbof.calendar.application.service import X", "hbof.bazi.chart"),
        ("import hbof.calendar.application", "hbof.bazi.chart"),
        ("from hbof.calendar.data import local_lunar_table_regions", "hbof.bazi"),
        ("from hbof.calendar import data", "hbof.bazi.chart"),
        ("from ..calendar.application import service", "hbof.bazi.chart"),
        ("__import__('hbof.calendar.data')", "hbof.shared.config"),
        ("from hbof.calendar.domain import models", "hbof.main"),
        ("from hbof.calendar.api.router import router", "hbof.bazi.chart"),
        ("from hbof.calendar import api", "hbof.shared.errors"),
    ],
)
def test_calendar_boundary_scanner_flags_violations(snippet: str, module: str) -> None:
    package = module.rsplit(".", 1)[0] if module.count(".") > 1 else module
    assert scan_calendar_boundary(snippet, package, module) != []


@pytest.mark.parametrize(
    ("snippet", "module"),
    [
        ("from hbof.calendar import CalendarService, GanZhi", "hbof.bazi.chart"),
        ("import hbof.calendar", "hbof.bazi.chart"),
        ("from hbof.calendar.api.router import router", "hbof.main"),
        ("from hbof.shared.errors import ApiError", "hbof.bazi.chart"),
    ],
)
def test_calendar_boundary_scanner_accepts_public_imports(
    snippet: str, module: str
) -> None:
    assert scan_calendar_boundary(snippet, "hbof.bazi", module) == []


# --- Real source tree ----------------------------------------------------------------


def test_domain_package_is_not_empty() -> None:
    names = {path.name for path in _python_files(DOMAIN_ROOT)}
    assert {"models.py", "errors.py", "settings.py", "rule_version.py"} <= names


@pytest.mark.parametrize(
    "path",
    _python_files(DOMAIN_ROOT),
    ids=lambda path: path.relative_to(HBOF_ROOT).as_posix(),
)
def test_domain_module_is_pure(path: Path) -> None:
    source = path.read_text(encoding="utf-8")
    assert scan_domain_source(source, _package_of(path)) == []


def test_only_astronomy_imports_skyfield() -> None:
    offenders: dict[str, list[Violation]] = {}
    for path in _python_files(HBOF_ROOT):
        if ASTRONOMY_ROOT in path.parents:
            continue
        violations = scan_skyfield_imports(
            path.read_text(encoding="utf-8"), _package_of(path)
        )
        if violations:
            offenders[path.relative_to(HBOF_ROOT).as_posix()] = violations
    assert offenders == {}


def test_non_calendar_packages_import_only_public_calendar_interface() -> None:
    scanned: list[str] = []
    offenders: dict[str, list[Violation]] = {}
    for path in _python_files(HBOF_ROOT):
        if CALENDAR_ROOT in path.parents:
            continue
        module = _module_of(path)
        scanned.append(module)
        violations = scan_calendar_boundary(
            path.read_text(encoding="utf-8"), _package_of(path), module
        )
        if violations:
            offenders[path.relative_to(HBOF_ROOT).as_posix()] = violations
    assert "hbof.main" in scanned  # the scan covered the app factory
    assert offenders == {}


def test_ruff_banned_api_covers_every_calendar_internal() -> None:
    """The lint rule and this test ban the same internals (pyproject `TID251`)."""
    config = tomllib.loads(PYPROJECT.read_text(encoding="utf-8"))
    lint = config["tool"]["ruff"]["lint"]
    banned = set(lint["flake8-tidy-imports"]["banned-api"])
    assert banned == CALENDAR_INTERNAL_MODULES
    assert "TID251" in lint["select"]
    assert lint["per-file-ignores"]["src/hbof/calendar/**"] == ["TID251"]


# --- Runtime import check ------------------------------------------------------------


def _probe_calendar_import(queue: multiprocessing.Queue[list[str]]) -> None:
    import importlib
    import sys

    importlib.import_module("hbof.calendar")
    queue.put(
        sorted(
            name
            for name in sys.modules
            if name.split(".")[0] in {"fastapi", "starlette"}
        )
    )


def test_importing_hbof_calendar_does_not_load_fastapi() -> None:
    # A fresh interpreter: the parent test session may already have FastAPI loaded.
    context = multiprocessing.get_context("spawn")
    queue: multiprocessing.Queue[list[str]] = context.Queue()
    process = context.Process(target=_probe_calendar_import, args=(queue,))
    process.start()
    try:
        loaded = queue.get(timeout=60)
    finally:
        process.join(timeout=60)
    assert process.exitcode == 0
    assert loaded == []


# --- Feature 002 (R-01, OD-01) ------------------------------------------------------


def scan_bazi_boundary(source: str, package: str, module: str) -> list[Violation]:
    violations: list[Violation] = []
    if _matches(module, frozenset({"hbof.bazi"})):
        violations.extend(scan_calendar_boundary(source, package, module))
        if _matches(module, frozenset({"hbof.bazi.domain"})):
            violations.extend(scan_domain_source(source, package))
        if _matches(module, frozenset({"hbof.bazi.application"})):
            for line, imported, _ in _imported_modules(ast.parse(source), package):
                if _matches(imported, frozenset({"fastapi", "starlette", "pydantic"})):
                    violations.append(Violation(line, f"imports {imported}"))
        return violations

    imports = iter(_imported_modules(ast.parse(source), package))
    for line, imported, name in imports:
        if imported == "hbof.bazi" and name is not None:
            # Distinguish a re-exported public symbol from a child module.
            child = HBOF_ROOT / "bazi" / name
            if not (child.is_dir() or child.with_suffix(".py").is_file()):
                next(imports)
        if not imported.startswith("hbof.bazi."):
            continue
        if module == "hbof.main" and _matches(imported, frozenset({"hbof.bazi.api"})):
            continue
        violations.append(Violation(line, f"imports {imported}"))
    return violations


@pytest.mark.parametrize(
    "source",
    [
        "import hbof.calendar.api.schemas",
        "from hbof.calendar.api.schemas import CalendarResult",
        "from hbof.calendar.api import schemas",
    ],
)
def test_bazi_api_can_reuse_calendar_schemas(source: str) -> None:
    assert CALENDAR_API_IMPORTERS == {"hbof.main"}
    for module in ("hbof.bazi.api", "hbof.bazi.api.schemas"):
        assert scan_calendar_boundary(source, "hbof.bazi.api", module) == []
        assert scan_bazi_boundary(source, "hbof.bazi.api", module) == []


@pytest.mark.parametrize(
    ("module", "source"),
    [
        ("hbof.bazi.api", "import hbof.calendar.api.router"),
        ("hbof.bazi.api", "import hbof.calendar.api"),
        ("hbof.bazi.api", "from hbof.calendar.api import router"),
        ("hbof.bazi.api", "import hbof.calendar.api.schemas.extra"),
        ("hbof.bazi.api", "from hbof.calendar import domain"),
        ("hbof.bazi.domain", "import hbof.calendar.api.schemas"),
        ("hbof.bazi.application", "from hbof.calendar.api.schemas import GanZhi"),
        ("hbof.bazi.api_extra", "import hbof.calendar.api.schemas"),
    ],
)
def test_calendar_schema_exception_is_exact(module: str, source: str) -> None:
    assert scan_calendar_boundary(source, module, module)
    assert scan_bazi_boundary(source, module, module)


@pytest.mark.parametrize(
    "source",
    [
        "import fastapi",
        "from pydantic import BaseModel",
        "import starlette.requests",
        "from skyfield.api import load",
        "from zoneinfo import ZoneInfo",
        "from hbof.calendar import domain",
        "import hbof.calendar.astronomy",
        "from ...calendar.timezone import resolver",
        "import hbof.calendar.application",
        "__import__('hbof.calendar.data')",
    ],
)
def test_bazi_domain_rejects_dependencies(source: str) -> None:
    assert scan_bazi_boundary(source, "hbof.bazi.domain", "hbof.bazi.domain.chart")


@pytest.mark.parametrize(
    ("module", "source"),
    [
        ("hbof.shared.config", "import hbof.bazi.domain"),
        ("hbof.calendar", "from hbof.bazi import application"),
        ("hbof.main", "from hbof.bazi.domain import codes"),
        ("hbof.shared.errors", "from ..bazi.api.router import router"),
        ("hbof.shared.errors", "from hbof.bazi import api"),
        ("hbof.shared.errors", "import hbof.bazi.other"),
    ],
)
def test_external_bazi_imports_are_restricted(module: str, source: str) -> None:
    assert scan_bazi_boundary(source, module.rsplit(".", 1)[0], module)


@pytest.mark.parametrize(
    ("module", "source"),
    [
        ("hbof.main", "from hbof.bazi.api.router import router"),
        ("hbof.shared.config", "import hbof.bazi"),
        ("hbof.other", "from hbof.bazi import BaziService"),
        ("hbof.bazi.domain", "from hbof.calendar import GanZhi"),
        ("hbof.bazi.application", "from hbof.bazi.domain import codes"),
    ],
)
def test_bazi_boundary_accepts_public_imports(module: str, source: str) -> None:
    assert scan_bazi_boundary(source, module, module) == []


def test_bazi_boundaries_in_source_tree() -> None:
    paths = _python_files(HBOF_ROOT)
    assert HBOF_ROOT / "bazi" / "__init__.py" in paths
    for path in paths:
        assert (
            scan_bazi_boundary(
                path.read_text(encoding="utf-8"), _package_of(path), _module_of(path)
            )
            == []
        ), path


def _probe_bazi_import(queue: multiprocessing.Queue[list[str]]) -> None:
    import importlib
    import sys

    importlib.import_module("hbof.bazi")
    queue.put(sorted({"fastapi", "starlette"}.intersection(sys.modules)))


def test_importing_hbof_bazi_does_not_load_fastapi() -> None:
    context = multiprocessing.get_context("spawn")
    queue: multiprocessing.Queue[list[str]] = context.Queue()
    process = context.Process(target=_probe_bazi_import, args=(queue,))
    process.start()
    try:
        loaded = queue.get(timeout=60)
    finally:
        process.join(timeout=60)
    assert process.exitcode == 0
    assert loaded == []
