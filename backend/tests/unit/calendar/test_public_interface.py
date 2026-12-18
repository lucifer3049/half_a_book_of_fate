"""T082: `hbof.calendar` public exports (FR-033; SPEC-008, plan R3-08).

`hbof.calendar.__all__` must equal the import list of `contracts/python-interface.md`
§1 exactly — parsed from the contract itself, so the two cannot drift — including
`EphemerisIntegrityError` and the 15 public sub-types and enums added on 2026-12-16.
Importing `hbof.calendar` must not load FastAPI (python-interface §1).
"""

from __future__ import annotations

import ast
import multiprocessing
import re
from pathlib import Path

import hbof.calendar
from hbof.calendar.astronomy.ephemeris import (
    EphemerisIntegrityError as AdapterIntegrityError,
)
from hbof.calendar.domain import errors as domain_errors
from hbof.calendar.domain import models as domain_models

CONTRACT = (
    Path(__file__).resolve().parents[4]
    / "specs"
    / "001-calendar-foundation"
    / "contracts"
    / "python-interface.md"
)

SPEC_008_ADDITIONS = frozenset(
    {
        "EphemerisIntegrityError",
        "DataQualityGrade",
        "NormalizedMoment",
        "TrueSolarTimeCorrection",
        "JieInterval",
        "ShichenResult",
        "CandidateSet",
        "Limitation",
        "Evidence",
        "RuleManifest",
        "CalendarRuleSettings",
        "SolarTermCode",
        "ShichenCode",
        "BoundaryFlagCode",
        "LimitationCode",
        "LunarMonth",
    }
)


def _contract_exports() -> list[str]:
    """Names imported by the §1 `from hbof.calendar import (...)` code block."""
    text = CONTRACT.read_text(encoding="utf-8")
    section = text.split("## 1.", 1)[1].split("## 2.", 1)[0]
    match = re.search(r"```python\n(.*?)```", section, re.DOTALL)
    assert match is not None, "python-interface §1 has no python code block"
    tree = ast.parse(match.group(1))
    imports = [node for node in tree.body if isinstance(node, ast.ImportFrom)]
    assert len(imports) == 1 and imports[0].module == "hbof.calendar"
    return [alias.name for alias in imports[0].names]


def test_contract_list_is_parsed() -> None:
    names = _contract_exports()
    assert len(names) == len(set(names)) == 41
    assert SPEC_008_ADDITIONS <= set(names)


def test_all_equals_the_contract_exactly() -> None:
    exported = list(hbof.calendar.__all__)
    assert len(exported) == len(set(exported))
    assert sorted(exported) == sorted(_contract_exports())


def test_every_export_resolves() -> None:
    for name in hbof.calendar.__all__:
        assert getattr(hbof.calendar, name, None) is not None, name


def test_spec_008_additions_are_exported() -> None:
    assert SPEC_008_ADDITIONS <= set(hbof.calendar.__all__)


def test_exports_are_the_single_implementations() -> None:
    exported = vars(hbof.calendar)
    assert exported.get("EphemerisIntegrityError") is AdapterIntegrityError
    assert exported.get("CalendarError") is domain_errors.CalendarError
    assert exported.get("CalendarErrorCode") is domain_errors.CalendarErrorCode
    for name in sorted(SPEC_008_ADDITIONS - {"EphemerisIntegrityError"}):
        assert exported.get(name) is getattr(domain_models, name), name
    assert exported.get("CALENDAR_RULE_VERSION") == "1.0.0"


def _probe_import(queue: multiprocessing.Queue[list[str]]) -> None:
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


def test_import_does_not_load_fastapi() -> None:
    # A fresh interpreter: this test session has FastAPI loaded already.
    context = multiprocessing.get_context("spawn")
    queue: multiprocessing.Queue[list[str]] = context.Queue()
    process = context.Process(target=_probe_import, args=(queue,))
    process.start()
    try:
        loaded = queue.get(timeout=60)
    finally:
        process.join(timeout=60)
    assert process.exitcode == 0
    assert loaded == []
