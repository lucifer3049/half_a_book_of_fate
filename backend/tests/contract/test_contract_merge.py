"""Feature 002 T024, R-12. Strict composition of the frozen module contracts."""

import pytest

from tests.contract.conftest import load_bazi_contract, load_contract, merge_contracts


def test_duplicate_operation_is_rejected() -> None:
    calendar, bazi = load_contract(), load_bazi_contract()
    bazi["paths"]["/healthz"] = calendar["paths"]["/healthz"]
    with pytest.raises(ValueError, match="/healthz"):
        merge_contracts(calendar, bazi)


def test_different_methods_can_share_a_path() -> None:
    calendar, bazi = load_contract(), load_bazi_contract()
    bazi["paths"]["/healthz"] = {"post": {}}
    merged = merge_contracts(calendar, bazi)
    assert set(merged["paths"]["/healthz"]) == {"get", "post"}
    assert set(calendar["paths"]["/healthz"]) == {"get"}


def test_conflicting_schema_is_rejected_even_for_documentation() -> None:
    bazi = load_bazi_contract()
    bazi["components"]["schemas"]["GanZhi"]["description"] = "changed"
    with pytest.raises(ValueError, match="GanZhi"):
        merge_contracts(load_contract(), bazi)


def test_missing_calendar_code_is_rejected() -> None:
    bazi = load_bazi_contract()
    bazi["components"]["schemas"]["ErrorCode"]["enum"].remove("CAL_RATE_LIMITED")
    with pytest.raises(ValueError, match="ErrorCode"):
        merge_contracts(load_contract(), bazi)


@pytest.mark.parametrize("change", ["remove", "redefine", "require"])
def test_error_details_must_be_backward_compatible(change: str) -> None:
    bazi = load_bazi_contract()
    details = bazi["components"]["schemas"]["ErrorDetails"]
    if change == "remove":
        del details["properties"]["field"]
    elif change == "redefine":
        details["properties"]["field"] = {"type": "integer"}
    else:
        details["required"] = ["field"]
    with pytest.raises(ValueError, match="ErrorDetails"):
        merge_contracts(load_contract(), bazi)


def test_frozen_contract_union() -> None:
    calendar, bazi = load_contract(), load_bazi_contract()
    merged = merge_contracts(calendar, bazi)
    assert set(merged["paths"]) == calendar["paths"].keys() | bazi["paths"].keys()
    assert sum(map(len, merged["paths"].values())) == 7
    old = calendar["components"]["schemas"]
    new = bazi["components"]["schemas"]
    schemas = merged["components"]["schemas"]
    shared = old.keys() & new.keys()
    assert len(shared) == 36
    assert {k for k in shared if old[k] != new[k]} == {"ErrorCode", "ErrorDetails"}
    assert schemas.keys() == old.keys() | new.keys()
    assert schemas["ErrorCode"] == new["ErrorCode"]
    assert schemas["ErrorDetails"] == new["ErrorDetails"]
    codes = schemas["ErrorCode"]["enum"]
    assert len(old["ErrorCode"]["enum"]) == 21
    assert len(codes) == 25
    assert set(codes) == set(old["ErrorCode"]["enum"]) | {
        "BAZI_GENDER_REQUIRED",
        "BAZI_GENDER_INVALID",
        "BAZI_UNKNOWN_RULE_SETTING",
        "BAZI_RATE_LIMITED",
    }
