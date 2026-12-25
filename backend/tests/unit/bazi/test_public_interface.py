"""`hbof.bazi` public Python interface contract (tasks T038; FR-053).

`hbof.bazi.__all__` is compared directly against the parsed `__all__` block of
`specs/002-bazi-chart/contracts/python-interface.md` §1 (matching 001 T082).
"""

from __future__ import annotations

import ast
import dataclasses
import inspect
import multiprocessing
import re
from pathlib import Path
from typing import Any

import pytest

import hbof.bazi
from hbof.bazi import (
    BaziChartInput,
    BaziError,
    BaziErrorCode,
    BaziRuleSettings,
    BaziService,
    build_bazi_service,
)
from hbof.calendar import (
    BirthMomentInput,
    CalendarService,
    GregorianDateParts,
    MinuteTime,
)

CONTRACT = (
    Path(__file__).resolve().parents[4]
    / "specs"
    / "002-bazi-chart"
    / "contracts"
    / "python-interface.md"
)
CANARY = "zz_canary_bazi_9c12"


def _contract_exports() -> list[str]:
    """Parse `__all__ = [...]` from `contracts/python-interface.md` §1."""
    text = CONTRACT.read_text(encoding="utf-8")
    section = text.split("## 1.", 1)[1].split("## 2.", 1)[0]
    match = re.search(r"```python\n(.*?)```", section, re.DOTALL)
    assert match is not None, "python-interface §1 has no python code block"
    tree = ast.parse(match.group(1))
    assigns = [node for node in tree.body if isinstance(node, ast.Assign)]
    assert len(assigns) == 1
    names = ast.literal_eval(assigns[0].value)
    assert isinstance(names, list)
    assert all(isinstance(name, str) for name in names)
    return names


def test_all_equals_contract_exactly() -> None:
    contract_names = _contract_exports()
    exported = list(hbof.bazi.__all__)
    assert len(contract_names) == len(set(contract_names))
    assert len(exported) == len(set(exported))
    assert sorted(exported) == sorted(contract_names)


def test_every_export_resolves() -> None:
    for name in _contract_exports():
        assert getattr(hbof.bazi, name, None) is not None, name


def test_bazi_service_signatures_and_metadata_methods(
    calendar_service: CalendarService,
) -> None:
    service = build_bazi_service(calendar_service)
    assert isinstance(service, BaziService)

    chart_sig = inspect.signature(BaziService.chart)
    assert list(chart_sig.parameters) == ["self", "inp"]
    rv_sig = inspect.signature(BaziService.rule_version)
    assert list(rv_sig.parameters) == ["self"]
    ds_sig = inspect.signature(BaziService.default_settings)
    assert list(ds_sig.parameters) == ["self"]

    assert service.rule_version() == "1.2.0"
    defaults = service.default_settings()
    assert isinstance(defaults, BaziRuleSettings)
    assert len(dataclasses.fields(defaults)) == 20


def test_bazi_chart_input_shape_and_immutability() -> None:
    fields = dataclasses.fields(BaziChartInput)
    assert [f.name for f in fields] == ["moment", "gender", "bazi_settings"]
    moment = BirthMomentInput(
        calendar="gregorian",
        gregorian_date=GregorianDateParts(1990, 5, 15),
        time=MinuteTime(hour=10, minute=30),
        timezone="Asia/Taipei",
    )
    inp = BaziChartInput(moment=moment, gender="male")
    assert inp.moment is moment
    assert inp.gender == "male"
    assert inp.bazi_settings is None
    with pytest.raises(dataclasses.FrozenInstanceError):
        inp.gender = "female"  # type: ignore[misc]


def test_bazi_error_has_code_fixed_message_and_whitelisted_details() -> None:
    err = BaziError(BaziErrorCode.GENDER_REQUIRED, {"field": "gender"})
    assert err.code is BaziErrorCode.GENDER_REQUIRED
    assert dict(err.details) == {"field": "gender"}
    assert "BAZI_GENDER_REQUIRED" in str(err)

    unknown = BaziError(
        BaziErrorCode.UNKNOWN_RULE_SETTING,
        {"field": "<unknown>", "allowed_values": ["earth_growth", "xiaoyun"]},
    )
    assert unknown.details["field"] == "<unknown>"
    assert unknown.details["allowed_values"] == ("earth_growth", "xiaoyun")

    with pytest.raises(TypeError):
        unknown.details["field"] = "earth_growth"  # type: ignore[index]


@pytest.mark.parametrize(
    "bad_details",
    [
        {"birth_datetime": "1990-05-15T10:30"},
        {"longitude": 121.5},
        {"field": CANARY},
        {"allowed_values": [CANARY]},
        {"allowed_values": "male"},
        {CANARY: "x"},
    ],
)
def test_bazi_error_rejects_non_whitelisted_details_without_leaking(
    bad_details: dict[str, Any],
) -> None:
    with pytest.raises(ValueError) as excinfo:
        BaziError(BaziErrorCode.UNKNOWN_RULE_SETTING, bad_details)
    assert CANARY not in str(excinfo.value)


def _probe_import(queue: multiprocessing.Queue[list[str]]) -> None:
    import importlib
    import sys

    importlib.import_module("hbof.bazi")
    queue.put(
        sorted(
            name
            for name in sys.modules
            if name.split(".")[0] in {"fastapi", "starlette"}
        )
    )


def test_import_does_not_load_fastapi() -> None:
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
