"""T198, T263, T289: rounds 16, 18 and 19 change no existing field, value or order.

SC-006, SC-023, SC-029; FR-042, FR-072, FR-084; R-24, R-41.

`bazi_round15_baseline.json` holds 534 requests and the SHA-256 of the response that
the backend of commit `c364dec` gave, without what those rounds add or re-version. The
same request must give the same digest today. The baseline is the system's own output,
so this is a regression check only, never evidence of correctness (constitution V).

Round 19 made `extended` the default Shensha set, so a request that names no set is sent
with `core`, the default when the baseline was made.

`normalised_response` lives in the script that made the baseline, so both sides are
normalised alike; its own behaviour is checked here with planted errors.
"""

from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
from collections.abc import Callable, Mapping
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
CANDIDATES_IN: Final = "ui/spec-us5-2"
# SHA-256 of `bazi_round15_baseline.json` with LF line ends (never regenerated; T289).
FROZEN_BASELINE_SHA256: Final = (
    "bf71302a1fb5b442aa454ca618078aec9bec9cf9c00fa854bbc965a1c9605435"
)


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


def _round15_request(request: Mapping[str, Any]) -> dict[str, Any]:
    """Request `shensha_set=core` when omitted so round-15 defaults match (R-41)."""
    body = copy.deepcopy(dict(request))
    settings = dict(body.get("bazi_settings") or {})
    settings.setdefault("shensha_set", "core")
    body["bazi_settings"] = settings
    return body


def _is_partial_is_right(payload: bytes) -> bool:
    """Whether each chart's own `is_partial` says if it has undetermined fields.

    The digest cannot tell: normalisation replaces `is_partial` with a computed value.
    """
    body = json.loads(payload)
    charts = [body["chart"]] if body["chart"] is not None else []
    charts += [candidate["chart"] for candidate in body["candidates"] or ()]
    return all(
        chart["is_partial"] is bool(chart["undetermined_fields"]) for chart in charts
    )


def _equals_baseline(script: ModuleType, payload: bytes, digest: str) -> bool:
    return _is_partial_is_right(payload) and script.response_digest(payload) == digest


def test_baseline_is_the_frozen_one(
    script: ModuleType, baseline: dict[str, Any]
) -> None:
    content = script.BASELINE.read_bytes().replace(b"\r\n", b"\n")
    assert hashlib.sha256(content).hexdigest() == FROZEN_BASELINE_SHA256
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
        if not _equals_baseline(
            script,
            script.chart_payload(service, _round15_request(case["request"])),
            case["sha256"],
        )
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


def _flip_is_partial(body: dict[str, Any]) -> None:
    body["chart"]["is_partial"] = not body["chart"]["is_partial"]


def _change_an_existing_shensha(body: dict[str, Any]) -> None:
    body["chart"]["shensha"]["hits"][0]["position"] = "hour"


def _add_an_unknown_field(body: dict[str, Any]) -> None:
    body["chart"]["surprise"] = None


def _add_an_unknown_pillar_field(body: dict[str, Any]) -> None:
    body["chart"]["pillars"]["day"]["surprise"] = None


def _change_a_growth_stage(body: dict[str, Any]) -> None:
    body["chart"]["pillars"]["day"]["growth_stage"] = "changsheng"


def _add_a_pointer_like_a_new_one(body: dict[str, Any]) -> None:
    body["chart"]["undetermined_fields"].append({"path": "/dayun/xiaoyun"})
    body["chart"]["is_partial"] = True


def _add_an_unknown_setting(body: dict[str, Any]) -> None:
    body["meta"]["settings_applied"]["surprise"] = "lichun"


def _change_the_xiaoyun_setting(body: dict[str, Any]) -> None:
    body["meta"]["settings_applied"]["xiaoyun"] = "after_month_pillar"


@pytest.fixture(scope="module")
def planted_case(
    script: ModuleType, baseline: dict[str, Any], service: BaziService
) -> tuple[bytes, str]:
    case = next(case for case in baseline["cases"] if case["id"] == PLANTED_IN)
    payload = script.chart_payload(service, _round15_request(case["request"]))
    assert _equals_baseline(script, payload, case["sha256"])
    return payload, case["sha256"]


@pytest.mark.parametrize(
    "plant",
    [
        _change_a_value,
        _change_an_existing_shensha,
        _reorder_list_entries,
        _reorder_fields,
        _drop_an_entry,
        _add_an_unknown_field,
        _add_an_unknown_pillar_field,
        _change_a_growth_stage,
        _add_a_pointer_like_a_new_one,
        _add_an_unknown_setting,
        _change_the_xiaoyun_setting,
        _flip_is_partial,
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
    assert not _equals_baseline(script, json.dumps(body).encode(), digest)


@pytest.mark.parametrize("candidate", [0, 1])
def test_a_wrong_is_partial_in_a_candidate_is_found(
    script: ModuleType,
    baseline: dict[str, Any],
    service: BaziService,
    candidate: int,
) -> None:
    case = next(case for case in baseline["cases"] if case["id"] == CANDIDATES_IN)
    payload = script.chart_payload(service, _round15_request(case["request"]))
    assert _equals_baseline(script, payload, case["sha256"])
    body = json.loads(payload)
    assert body["candidates"][candidate]["chart"]["is_partial"] is True
    body["candidates"][candidate]["chart"]["is_partial"] = False
    assert not _equals_baseline(script, json.dumps(body).encode(), case["sha256"])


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


def test_only_round_18_additions_are_removed(
    script: ModuleType, planted_case: tuple[bytes, str]
) -> None:
    """The additions of FR-079 to FR-082, written by hand, leave the digest as is."""
    payload, digest = planted_case
    body = json.loads(payload)
    chart = body["chart"]
    additions = {
        "zodiac_branch": 4,
        "sun_signs": [0, 1],
        "seasonal_states": {"month_element": 2},
        "month_commander": {"current": [0, 1]},
        "xiaoyun": [{"year": 1988}],
    }
    chart |= additions
    for pillar in chart["pillars"].values():
        pillar["own_growth_stage"] = "guandai"
    chart["undetermined_fields"] += [{"path": f"/{name}"} for name in additions]
    chart["is_partial"] = True
    for extension in chart["boundary_flag_extensions"]:
        extension["bazi_affected_fields"] += [f"/{name}" for name in additions]
    body["meta"]["settings_applied"] |= {
        "xiaoyun": "after_hour_pillar",
        "zodiac_year_boundary": "lichun",
        "seasonal_earth_months": "whole_month",
        "month_commander_method": "xu_lewu_elapsed",
    }
    assert script.response_digest(json.dumps(body).encode()) == digest

    chart["undetermined_fields"].append({"path": "/geju"})
    assert script.response_digest(json.dumps(body).encode()) != digest


def test_only_round_19_additions_are_removed(
    script: ModuleType, planted_case: tuple[bytes, str]
) -> None:
    """R-41: the void of each pillar and the ten codes, and no other Shensha."""
    payload, digest = planted_case
    body = json.loads(payload)
    chart = body["chart"]
    for pillar in chart["pillars"].values():
        pillar["pillar_void"] = {"xun_head_index": 0, "void_branches": [10, 11]}
    chart["shensha"]["hits"] += [
        {"code": code, "position": "year"}
        for code in """
        fuxing_guiren dexiu_guiren feiren taiji_guiren liujia_kongwang hongyan_sha
        tianguan_guiren bazhuan_ri goujiao_sha liue
        """.split()
    ]
    assert script.response_digest(json.dumps(body).encode()) == digest

    chart["shensha"]["hits"].append({"code": "diaoke", "position": "year"})
    assert script.response_digest(json.dumps(body).encode()) != digest
