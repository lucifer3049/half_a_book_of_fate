"""One conversion of `CalendarError` for both routers (CODE-003; 002 FR-004).

The BaZi endpoint must answer a calendar error exactly as the calendar API does. Both
routers therefore share one converter; the expected bodies below are written out by
hand from the `ErrorDetails` contract.
"""

from __future__ import annotations

import ast
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from hbof.bazi.api import router as bazi_router
from hbof.calendar import CalendarError
from hbof.calendar.api import router as calendar_router
from hbof.calendar.domain import errors
from hbof.calendar.domain.errors import CalendarErrorCode
from hbof.shared.errors import install_exception_handlers

BIRTH: dict[str, Any] = {
    "calendar": "gregorian",
    "gregorian_date": {"year": 1990, "month": 5, "day": 15},
    "time": {"precision": "minute", "hour": 10, "minute": 30},
    "timezone": "Asia/Taipei",
}

CASES: dict[str, tuple[CalendarErrorCode, dict[str, Any] | None, dict[str, Any]]] = {
    "no-details": (CalendarErrorCode.TIMEZONE_MISSING, None, {}),
    "gap": (
        CalendarErrorCode.NONEXISTENT_LOCAL_TIME,
        {"offset_before": "+08:00", "offset_after": "+09:00", "gap_minutes": 60},
        {"offset_before": "+08:00", "offset_after": "+09:00", "gap_minutes": 60},
    ),
    "candidates": (
        CalendarErrorCode.AMBIGUOUS_LOCAL_TIME,
        {
            "candidates": [
                {"occurrence": "first", "utc_offset": "-04:00", "is_dst": True},
                {"occurrence": "second", "utc_offset": "-05:00", "is_dst": False},
            ]
        },
        {
            "candidates": [
                {"occurrence": "first", "utc_offset": "-04:00", "is_dst": True},
                {"occurrence": "second", "utc_offset": "-05:00", "is_dst": False},
            ]
        },
    ),
    "setting": (
        CalendarErrorCode.UNKNOWN_RULE_SETTING,
        {"field": "late_zi_day", "allowed_values": ["advance", "no_advance"]},
        {"field": "late_zi_day", "allowed_values": ["advance", "no_advance"]},
    ),
}


def _answer(
    code: CalendarErrorCode, details: dict[str, Any] | None, path: str
) -> tuple[int, dict[str, Any]]:
    def fail(*_: object, **__: object) -> None:
        raise CalendarError(code, details)

    app = FastAPI()
    install_exception_handlers(app)
    app.include_router(bazi_router.router)
    app.include_router(calendar_router.router)
    app.state.bazi_service = SimpleNamespace(chart=fail)
    app.state.calendar_service = SimpleNamespace(resolve_birth_moment=fail)
    body = {**BIRTH, "gender": "male"} if "bazi" in path else BIRTH
    response = TestClient(app).post(path, json=body)
    return response.status_code, response.json()["error"]


@pytest.mark.parametrize("case", CASES)
@pytest.mark.parametrize(
    "path", ["/api/v1/calendar/birth-moment", "/api/v1/bazi/chart"]
)
def test_both_routers_answer_every_detail_of_a_calendar_error(
    case: str, path: str
) -> None:
    code, details, expected = CASES[case]
    status, error = _answer(code, details, path)
    assert status == 422
    assert error["code"] == code.value
    assert error["details"] == expected


def test_cases_cover_every_whitelisted_detail_key() -> None:
    """A new detail key needs a case here, so the converter cannot drop it."""
    covered = {key for _, _, expected in CASES.values() for key in expected}
    assert covered == set(errors._DETAIL_KEYS)


def _mentioned_names(source: str) -> set[str]:
    """Names, attributes and imported names (before any `as` alias) in `source`."""
    names: set[str] = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Name):
            names.add(node.id)
        elif isinstance(node, ast.Attribute):
            names.add(node.attr)
        elif isinstance(node, ast.alias):
            names.add(node.name)
    return names


@pytest.mark.parametrize("module", [bazi_router, calendar_router])
def test_routers_do_not_build_error_details_themselves(module: Any) -> None:
    source = Path(module.__file__).read_text(encoding="utf-8")
    assert "ErrorDetails" not in _mentioned_names(source)


@pytest.mark.parametrize(
    "source",
    [
        "ErrorDetails()",
        "from hbof.shared import errors as e\ne.ErrorDetails()",
        "from hbof.shared.errors import ErrorDetails as X\nX()",
    ],
)
def test_the_router_check_sees_every_way_to_name_the_model(source: str) -> None:
    assert "ErrorDetails" in _mentioned_names(source)
