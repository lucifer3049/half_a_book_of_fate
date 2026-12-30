"""T198, T263, T289, T314, T349, T368: responses differ from the baseline only as here.

SC-006, SC-023, SC-029, SC-032; FR-014, FR-042, FR-072, FR-084; R-24, R-41, R-42, R-46
and R-48.

`bazi_round15_baseline.json` holds 534 requests and the SHA-256 of the response that
the backend of commit `c364dec` gave, without what later rounds add or re-version. The
same request must give the same digest today. The baseline is the system's own output,
so this is a regression check only, never evidence of correctness (constitution V).

Round 19 made `extended` the default Shensha set, so a request that names no set is sent
with `core`, the default when the baseline was made. Round 22 changed the default
Xueren method, so a request that names none is sent with `month_branch_common`.

Round 20 changed one value: a ten god that does not occur is no longer hidden only. Each
raw response is checked against that rule first; then `normalised_response` puts the old
value back, for those ten gods only, and the digest is compared.

`normalised_response` lives in the script that made the baseline, so both sides are
normalised alike; its own behaviour is checked here with planted errors.
"""

from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
from collections import Counter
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
    """Name the round-15 defaults that later rounds changed, unless the request names
    its own: the core set (R-41) and Xueren by the month branch (R-46)."""
    body = copy.deepcopy(dict(request))
    settings = dict(body.get("bazi_settings") or {})
    settings.setdefault("shensha_set", "core")
    settings.setdefault("xueren_method", "month_branch_common")
    body["bazi_settings"] = settings
    return body


def _charts(body: dict[str, Any]) -> list[dict[str, Any]]:
    """The single chart of a response, or its candidate charts."""
    charts = [body["chart"]] if body["chart"] is not None else []
    return charts + [candidate["chart"] for candidate in body["candidates"] or ()]


def _ten_gods(chart: dict[str, Any]) -> list[dict[str, Any]]:
    counts = chart["ten_god_counts"]
    return [] if counts is None else counts["items"]


def _is_partial_is_right(payload: bytes) -> bool:
    """Whether each chart's own `is_partial` says if it has undetermined fields.

    The digest cannot tell: normalisation replaces `is_partial` with a computed value.
    """
    return all(
        chart["is_partial"] is bool(chart["undetermined_fields"])
        for chart in _charts(json.loads(payload))
    )


def _hidden_only_is_right(payload: bytes) -> bool:
    """Whether a ten god is hidden only just when it occurs without being transparent.

    The digest cannot tell for a ten god that does not occur: normalisation puts its old
    value back (R-42). A chart with a day master must have all ten to check.
    """
    return all(
        len(_ten_gods(chart)) == (0 if chart["day_master"] is None else 10)
        and all(
            item["is_hidden_only"] is (item["count"] > 0 and not item["is_transparent"])
            for item in _ten_gods(chart)
        )
        for chart in _charts(json.loads(payload))
    )


def _equals_baseline(script: ModuleType, payload: bytes, digest: str) -> bool:
    return (
        _is_partial_is_right(payload)
        and _hidden_only_is_right(payload)
        and script.response_digest(payload) == digest
    )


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
    changed: list[str] = []
    ten_gods_checked: Counter[int] = Counter()
    for case in baseline["cases"]:
        payload = script.chart_payload(service, _round15_request(case["request"]))
        if not _equals_baseline(script, payload, case["sha256"]):
            changed.append(case["id"])
        charts = _charts(json.loads(payload))
        ten_gods_checked[sum(len(_ten_gods(chart)) for chart in charts)] += 1
    assert changed == []
    # All 534 responses. Two hold two candidate charts (spec US5 #2); two have no day
    # pillar, so no ten gods (spec US5 #3).
    assert ten_gods_checked == Counter({10: 530, 20: 2, 0: 2})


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


def _unchanged_case(
    script: ModuleType, baseline: dict[str, Any], service: BaziService, case_id: str
) -> tuple[bytes, str]:
    """A response that equals the baseline, to plant an error in, and its digest."""
    case = next(case for case in baseline["cases"] if case["id"] == case_id)
    payload = script.chart_payload(service, _round15_request(case["request"]))
    assert _equals_baseline(script, payload, case["sha256"])
    return payload, case["sha256"]


@pytest.fixture(scope="module")
def planted_case(
    script: ModuleType, baseline: dict[str, Any], service: BaziService
) -> tuple[bytes, str]:
    return _unchanged_case(script, baseline, service, PLANTED_IN)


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
    payload, digest = _unchanged_case(script, baseline, service, CANDIDATES_IN)
    body = json.loads(payload)
    assert body["candidates"][candidate]["chart"]["is_partial"] is True
    body["candidates"][candidate]["chart"]["is_partial"] = False
    assert not _equals_baseline(script, json.dumps(body).encode(), digest)


def _call_an_absent_ten_god_hidden_only(chart: dict[str, Any]) -> None:
    absent = next(item for item in _ten_gods(chart) if item["count"] == 0)
    absent["is_hidden_only"] = True


def _flip_hidden_only_of_a_present_ten_god(chart: dict[str, Any]) -> None:
    present = next(item for item in _ten_gods(chart) if item["count"] > 0)
    present["is_hidden_only"] = not present["is_hidden_only"]


def _call_an_absent_ten_god_floating(chart: dict[str, Any]) -> None:
    absent = next(item for item in _ten_gods(chart) if item["count"] == 0)
    absent["is_floating"] = True


@pytest.mark.parametrize(
    "plant",
    [
        _call_an_absent_ten_god_hidden_only,
        _flip_hidden_only_of_a_present_ten_god,
        _call_an_absent_ten_god_floating,
    ],
)
@pytest.mark.parametrize(
    ("case_id", "chart_index"),
    [(PLANTED_IN, 0), (CANDIDATES_IN, 0), (CANDIDATES_IN, 1)],
)
def test_a_wrong_ten_god_is_found(
    script: ModuleType,
    baseline: dict[str, Any],
    service: BaziService,
    case_id: str,
    chart_index: int,
    plant: Callable[[dict[str, Any]], None],
) -> None:
    payload, digest = _unchanged_case(script, baseline, service, case_id)
    body = json.loads(payload)
    plant(_charts(body)[chart_index])
    assert not _equals_baseline(script, json.dumps(body).encode(), digest)


def test_missing_ten_gods_do_not_pass_as_right(planted_case: tuple[bytes, str]) -> None:
    """The day master is known, so nothing to check is wrong, not right (R-42)."""
    body = json.loads(planted_case[0])
    del _ten_gods(body["chart"])[0]
    assert not _hidden_only_is_right(json.dumps(body).encode())
    body["chart"]["ten_god_counts"] = None
    assert not _hidden_only_is_right(json.dumps(body).encode())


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


def test_the_shensha_of_round_24_is_removed(
    script: ModuleType, planted_case: tuple[bytes, str]
) -> None:
    """R-48: 災煞 joins the codes of round 19, whichever pillar it is in."""
    payload, digest = planted_case
    body = json.loads(payload)
    body["chart"]["shensha"]["hits"] += [
        {"code": "zaisha", "position": position} for position in ("year", "hour")
    ]
    assert script.response_digest(json.dumps(body).encode()) == digest


def test_only_the_round_20_value_is_put_back(
    script: ModuleType, planted_case: tuple[bytes, str]
) -> None:
    """R-42: `is_hidden_only` of 食神 and 偏財, absent in §18.1, and no other."""
    payload, digest = planted_case
    body = json.loads(payload)
    ten_gods = {item["ten_god"]: item for item in _ten_gods(body["chart"])}
    ten_gods["shishen"]["is_hidden_only"] = True
    ten_gods["piancai"]["is_hidden_only"] = True
    assert script.response_digest(json.dumps(body).encode()) == digest

    ten_gods["qisha"]["is_hidden_only"] = False
    assert script.response_digest(json.dumps(body).encode()) != digest
