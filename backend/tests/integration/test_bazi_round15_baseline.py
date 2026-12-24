"""T198: round 16 changes no existing field, value or order (SC-023; FR-072; R-24).

`bazi_round15_baseline.json` holds 534 requests and the SHA-256 of the response that
the backend of commit `c364dec` gave, without what round 16 adds or re-versions. The
same request must give the same digest today. The baseline is the system's own output,
so this is a regression check only, never evidence of correctness (constitution V).

`normalised_response` lives in the script that made the baseline, so both sides are
normalised alike; its own behaviour is checked here with planted errors.
"""

from __future__ import annotations

import importlib.util
import json
from collections.abc import Callable
from pathlib import Path
from types import ModuleType
from typing import Any, Final

import pytest

from hbof.bazi import BaziService, build_bazi_service
from hbof.calendar import CalendarService

BACKEND: Final = Path(__file__).resolve().parents[2]
SCRIPT: Final = BACKEND / "scripts" / "export_bazi_round15_baseline.py"
CASE_COUNT: Final = 534
PLANTED_IN: Final = "ui/material-18.1-demo"


def _load_script() -> ModuleType:
    spec = importlib.util.spec_from_file_location(SCRIPT.stem, SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def script() -> ModuleType:
    return _load_script()


@pytest.fixture(scope="module")
def baseline(script: ModuleType) -> dict[str, Any]:
    document: dict[str, Any] = json.loads(script.BASELINE.read_bytes())
    return document


@pytest.fixture(scope="module")
def service(calendar_service: CalendarService) -> BaziService:
    return build_bazi_service(calendar_service)


def test_baseline_is_the_frozen_one(baseline: dict[str, Any]) -> None:
    assert baseline["commit"] == "c364dec"
    ids = [case["id"] for case in baseline["cases"]]
    assert len(ids) == len(set(ids)) == CASE_COUNT
    assert sum(1 for name in ids if name.startswith("shouxing/")) == 520
    assert sum(1 for name in ids if name.startswith("ui/")) == 14


def test_existing_fields_equal_the_baseline(
    script: ModuleType, baseline: dict[str, Any], service: BaziService
) -> None:
    changed = [
        case["id"]
        for case in baseline["cases"]
        if script.response_digest(script.chart_payload(service, case["request"]))
        != case["sha256"]
    ]
    assert changed == []


# --- The comparison can fail ----------------------------------------------------------


def _change_a_value(body: dict[str, Any]) -> None:
    body["chart"]["day_master"]["element"] += 1


def _reorder_list_entries(body: dict[str, Any]) -> None:
    body["chart"]["shensha"]["hits"].reverse()


def _reorder_fields(body: dict[str, Any]) -> None:
    body["chart"] = dict(reversed(body["chart"].items()))


def _drop_an_entry(body: dict[str, Any]) -> None:
    del body["chart"]["liunian"][0]


def _add_an_unknown_field(body: dict[str, Any]) -> None:
    body["chart"]["surprise"] = None


@pytest.fixture(scope="module")
def planted_case(
    script: ModuleType, baseline: dict[str, Any], service: BaziService
) -> tuple[bytes, str]:
    case = next(case for case in baseline["cases"] if case["id"] == PLANTED_IN)
    payload = script.chart_payload(service, case["request"])
    assert script.response_digest(payload) == case["sha256"]
    return payload, case["sha256"]


@pytest.mark.parametrize(
    "plant",
    [
        _change_a_value,
        _reorder_list_entries,
        _reorder_fields,
        _drop_an_entry,
        _add_an_unknown_field,
    ],
)
def test_a_planted_change_is_found(
    script: ModuleType,
    planted_case: tuple[bytes, str],
    plant: Callable[[dict[str, Any]], None],
) -> None:
    payload, digest = planted_case
    body = json.loads(payload)
    plant(body)
    assert script.response_digest(json.dumps(body).encode()) != digest


def test_only_round_16_additions_are_removed(
    script: ModuleType, planted_case: tuple[bytes, str]
) -> None:
    """The additions of R-24, written by hand, leave the digest unchanged."""
    payload, digest = planted_case
    body = json.loads(payload)
    chart = body["chart"]
    chart["auxiliary_pillars"] = {"palaces": None}
    chart["undetermined_fields"].append({"path": "/auxiliary_pillars/palaces"})
    chart["is_partial"] = True
    for extension in chart["boundary_flag_extensions"]:
        extension["bazi_affected_fields"].append("/auxiliary_pillars/tai_yuan")
    body["true_solar_time_comparison"] = {"uncorrected": {}, "corrected": {}}
    body["meta"]["settings_applied"]["palace_month_change"] = "zhongqi"
    body["meta"]["settings_applied"]["tai_yuan_method"] = "month_pillar"
    body["meta"]["bazi_rule_version"] = "9.9.9"
    body["meta"]["material_version"] = "9.9.9"
    body["meta"]["bazi_version_summary_code"] = "0" * 64
    assert script.response_digest(json.dumps(body).encode()) == digest

    chart["undetermined_fields"].append({"path": "/geju"})
    assert script.response_digest(json.dumps(body).encode()) != digest
