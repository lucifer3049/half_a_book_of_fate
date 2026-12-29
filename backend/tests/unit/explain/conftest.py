"""Shared fixtures of the explain unit tests."""

from __future__ import annotations

import pytest

from hbof.bazi import BaziService, build_bazi_service
from hbof.calendar import CalendarService


@pytest.fixture(scope="session")
def bazi_service(calendar_service: CalendarService) -> BaziService:
    return build_bazi_service(calendar_service)
