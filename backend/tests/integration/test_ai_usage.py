"""Usage records and spending caps (003 T014, T016; FR-017, FR-019; R-09, R-11).

The behaviour tests run against both stores; the `postgres` half uses the real database
of `conftest.py` through an account that only has the rights of `hbof_app`.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta
from threading import Barrier
from typing import Any

import psycopg
import pytest
from fastapi.testclient import TestClient

from hbof.calendar import CalendarService
from hbof.explain.domain.budget import (
    HourlyBudgetReachedError,
    MonthlyBudgetReachedError,
)
from hbof.explain.infrastructure import usage
from hbof.explain.infrastructure.usage import (
    MemoryUsageStore,
    PostgresUsageStore,
    Purpose,
    UsageStore,
    open_usage_store,
)
from hbof.main import create_app
from hbof.shared.config import AppSettings, Environment, load_settings
from hbof.shared.database.connection import DatabaseError
from hbof.shared.llm.provider import TokenUsage
from tests.integration.conftest import Database

#: 10:59:30 in Taipei: thirty seconds before the hour.
START = datetime(2026, 12, 25, 2, 59, 30, tzinfo=UTC)
UNREACHABLE = "postgresql://hbof_app:synthetic-secret-91@127.0.0.1:1/hbof"


@dataclass
class Clock:
    now: datetime = START

    def __call__(self) -> datetime:
        return self.now

    def advance(self, **delta: int) -> None:
        self.now += timedelta(**delta)


@pytest.fixture
def clock() -> Clock:
    return Clock()


type OpenStore = Callable[..., UsageStore]


@pytest.fixture(params=["memory", "postgres"])
def open_store(request: pytest.FixtureRequest, clock: Clock) -> OpenStore:
    """Opens a store with the given caps; `postgres` ones share one database."""

    def options(monthly: int, hourly: int) -> dict[str, int]:
        return {"monthly_cap_microusd": monthly, "hourly_cap_microusd": hourly}

    if request.param == "memory":
        return lambda monthly=1000, hourly=1000: MemoryUsageStore(
            **options(monthly, hourly), clock=clock
        )
    database: Database = request.getfixturevalue("database")
    return lambda monthly=1000, hourly=1000: PostgresUsageStore(
        database.app_url, **options(monthly, hourly), clock=clock
    )


def reserve(store: UsageStore, amount: int, purpose: Purpose = Purpose.QUESTION) -> int:
    return store.reserve(
        provider="mock",
        model="mock-1",
        prompt_version="1",
        purpose=purpose,
        amount_microusd=amount,
    )


def settle(store: UsageStore, reservation: int, actual: int) -> None:
    store.settle(
        reservation,
        actual_microusd=actual,
        usage=TokenUsage(input_tokens=12, output_tokens=34),
        duration_ms=1500,
        outcome="answer",
    )


# --- monthly and hourly caps --------------------------------------------------------


def test_reservations_fit_exactly_up_to_the_monthly_cap(open_store: OpenStore) -> None:
    store = open_store(monthly=100)
    reserve(store, 60)
    reserve(store, 40)
    with pytest.raises(MonthlyBudgetReachedError):
        reserve(store, 1)


def test_hourly_cap_tells_when_to_retry_and_recovers_on_the_hour(
    open_store: OpenStore, clock: Clock
) -> None:
    store = open_store(monthly=1000, hourly=100)
    reserve(store, 100)
    with pytest.raises(HourlyBudgetReachedError) as excinfo:
        reserve(store, 1)
    assert excinfo.value.retry_after_seconds == 30
    clock.advance(seconds=29)
    with pytest.raises(HourlyBudgetReachedError) as excinfo:
        reserve(store, 1)
    assert excinfo.value.retry_after_seconds == 1
    clock.advance(seconds=1)
    reserve(store, 100)


def test_the_monthly_cap_wins_when_both_are_reached(open_store: OpenStore) -> None:
    store = open_store(monthly=100, hourly=100)
    reserve(store, 100)
    with pytest.raises(MonthlyBudgetReachedError):
        reserve(store, 1)


def test_monthly_spending_adds_up_across_hours(
    open_store: OpenStore, clock: Clock
) -> None:
    store = open_store(monthly=150, hourly=100)
    reserve(store, 100)
    clock.advance(hours=1)
    with pytest.raises(MonthlyBudgetReachedError):
        reserve(store, 51)
    reserve(store, 50)


def test_a_new_month_starts_at_midnight_in_taipei(
    open_store: OpenStore, clock: Clock
) -> None:
    clock.now = datetime(2026, 12, 31, 15, 59, 59, tzinfo=UTC)
    store = open_store(monthly=100)
    december = reserve(store, 100)
    with pytest.raises(MonthlyBudgetReachedError):
        reserve(store, 1)
    clock.advance(seconds=1)
    reserve(store, 100)
    # Settled in January, still December's spending: January stays full.
    settle(store, december, 10)
    with pytest.raises(MonthlyBudgetReachedError):
        reserve(store, 1)


# --- what a reservation turns into --------------------------------------------------


def test_settling_replaces_the_reservation_by_the_actual_cost(
    open_store: OpenStore,
) -> None:
    store = open_store(monthly=100)
    settle(store, reserve(store, 100), 30)
    with pytest.raises(MonthlyBudgetReachedError):
        reserve(store, 71)
    reserve(store, 70)


def test_an_explicit_error_releases_the_reservation(open_store: OpenStore) -> None:
    store = open_store(monthly=100)
    store.release(reserve(store, 100), duration_ms=20, outcome="provider_error")
    reserve(store, 100)


def test_an_unknown_result_keeps_the_reservation(open_store: OpenStore) -> None:
    store = open_store(monthly=100)
    store.mark_uncertain(reserve(store, 100), duration_ms=40_000, outcome="timeout")
    with pytest.raises(MonthlyBudgetReachedError):
        reserve(store, 1)


def test_a_rewrite_that_does_not_fit_leaves_the_first_call_settled(
    open_store: OpenStore,
) -> None:
    store = open_store(monthly=100)
    settle(store, reserve(store, 60), 50)
    with pytest.raises(MonthlyBudgetReachedError):
        reserve(store, 60)
    # The refused reservation left nothing behind.
    reserve(store, 50)


def test_a_reservation_ends_only_once(open_store: OpenStore) -> None:
    store = open_store()
    reservation = reserve(store, 10)
    settle(store, reservation, 5)
    with pytest.raises(ValueError, match="not open"):
        store.release(reservation, duration_ms=1, outcome="provider_error")
    with pytest.raises(ValueError, match="not open"):
        settle(store, 987_654, 5)


# --- concurrency --------------------------------------------------------------------


@pytest.mark.parametrize(
    ("monthly", "hourly", "error"),
    [
        (70, 1000, MonthlyBudgetReachedError),
        (1000, 70, HourlyBudgetReachedError),
    ],
)
def test_parallel_requests_never_exceed_a_cap(
    open_store: OpenStore,
    monkeypatch: pytest.MonkeyPatch,
    monthly: int,
    hourly: int,
    error: type[Exception],
) -> None:
    # A pause between reading the spending and writing the reservation: without a lock,
    # every request would see the same spending and all twenty would be accepted.
    check_budget = usage.check_budget

    def slow_check(amount: int, **state: Any) -> None:
        time.sleep(0.05)
        check_budget(amount, **state)

    monkeypatch.setattr(usage, "check_budget", slow_check)
    store = open_store(monthly=monthly, hourly=hourly)
    workers = 20
    barrier = Barrier(workers)

    def attempt(_: int) -> bool:
        barrier.wait(timeout=30)
        try:
            reserve(store, 10)
        except error:
            return False
        return True

    with ThreadPoolExecutor(workers) as pool:
        accepted = list(pool.map(attempt, range(workers)))
    assert accepted.count(True) == 7


# --- PostgreSQL only ----------------------------------------------------------------


def postgres_store(database: Database, clock: Clock, cap: int) -> PostgresUsageStore:
    return PostgresUsageStore(
        database.app_url,
        monthly_cap_microusd=cap,
        hourly_cap_microusd=cap,
        clock=clock,
    )


def rows(database: Database, columns: str) -> list[tuple[object, ...]]:
    query = f"SELECT {columns} FROM ai_usage ORDER BY id"  # noqa: S608
    with psycopg.connect(database.owner_url) as connection:
        return connection.execute(query.encode()).fetchall()


def test_records_hold_the_documented_values(database: Database, clock: Clock) -> None:
    store = postgres_store(database, clock, 1000)
    settle(store, reserve(store, 50, Purpose.REPORT), 30)
    store.release(reserve(store, 7), duration_ms=3, outcome="provider_error")
    reserve(store, 9)
    assert rows(
        database,
        "created_at, month, provider, model, prompt_version, purpose, status, "
        "reserved_microusd, actual_microusd, input_tokens, output_tokens, "
        "duration_ms, outcome",
    ) == [
        (START, "2026-12", "mock", "mock-1", "1", "report", "settled")
        + (50, 30, 12, 34, 1500, "answer"),
        (START, "2026-12", "mock", "mock-1", "1", "question", "released")
        + (7, 0, None, None, 3, "provider_error"),
        (START, "2026-12", "mock", "mock-1", "1", "question", "reserved")
        + (9, 0, None, None, None, None),
    ]


def test_spending_survives_a_restart(database: Database, clock: Clock) -> None:
    first = postgres_store(database, clock, 100)
    settle(first, reserve(first, 60), 60)
    reserve(first, 40)
    restarted = postgres_store(database, clock, 100)
    with pytest.raises(MonthlyBudgetReachedError):
        reserve(restarted, 1)


def test_interrupted_reservations_become_uncertain(
    database: Database, clock: Clock
) -> None:
    store = postgres_store(database, clock, 100)
    reserve(store, 60)
    clock.advance(seconds=1)
    reserve(store, 30)
    clock.now = START + timedelta(minutes=5, seconds=1)
    store.recover_interrupted()
    # Only the one older than five minutes; the other may still be running.
    assert rows(database, "status") == [("uncertain",), ("reserved",)]
    with pytest.raises(MonthlyBudgetReachedError):
        reserve(store, 11)


def test_table_has_no_column_for_content_or_people(database: Database) -> None:
    query = (
        "SELECT column_name FROM information_schema.columns "
        "WHERE table_name = 'ai_usage'"
    )
    with psycopg.connect(database.owner_url) as connection:
        columns = {name for (name,) in connection.execute(query)}
    assert columns == {
        "id",
        "created_at",
        "month",
        "provider",
        "model",
        "prompt_version",
        "purpose",
        "status",
        "reserved_microusd",
        "actual_microusd",
        "input_tokens",
        "output_tokens",
        "duration_ms",
        "outcome",
    }


def test_outcome_accepts_codes_only(database: Database, clock: Clock) -> None:
    store = postgres_store(database, clock, 100)
    reservation = reserve(store, 10)
    with pytest.raises(DatabaseError) as excinfo:
        store.release(reservation, duration_ms=1, outcome="我五月要換工作")
    assert "工作" not in str(excinfo.value)


@pytest.mark.parametrize(
    "statement",
    [
        "DELETE FROM ai_usage",
        "TRUNCATE ai_usage",
        "DROP TABLE ai_usage",
        "ALTER TABLE ai_usage ADD COLUMN question text",
        "CREATE TABLE extra (id int)",
        "UPDATE schema_migrations SET version = 9",
    ],
)
def test_runtime_account_cannot_delete_or_change_the_structure(
    database: Database, statement: str
) -> None:
    with (
        psycopg.connect(database.app_url) as connection,
        pytest.raises(psycopg.errors.InsufficientPrivilege),
    ):
        connection.execute(statement.encode())


# --- start-up -----------------------------------------------------------------------


def ai_app_settings(
    env: str = "production", key: str = "synthetic-key", url: str | None = None
) -> AppSettings:
    settings = load_settings(
        {
            "HBOF_ENV": env,
            "HBOF_AI_ENABLED": "true",
            "HBOF_AI_PROVIDER": "anthropic",
            "HBOF_AI_MODEL": "claude-opus-5-6",
            "ANTHROPIC_API_KEY": key,
        }
    )
    assert settings.ai is not None
    return replace(settings, ai=replace(settings.ai, database_url=url))


def test_database_store_is_opened_and_recovers(
    database: Database, clock: Clock
) -> None:
    clock.now = datetime.now(UTC) - timedelta(minutes=6)
    reserve(postgres_store(database, clock, 100), 60)
    store = open_usage_store(ai_app_settings(url=database.app_url))
    assert isinstance(store, PostgresUsageStore)
    assert rows(database, "status") == [("uncertain",)]


def test_only_development_may_count_in_memory(caplog: pytest.LogCaptureFixture) -> None:
    assert isinstance(
        open_usage_store(ai_app_settings("development")), MemoryUsageStore
    )
    assert [r.levelno for r in caplog.records] == [logging.WARNING]


@pytest.mark.parametrize("env", ["test", "production"])
def test_no_database_disables_ai_elsewhere(env: str) -> None:
    assert open_usage_store(ai_app_settings(env)) is None


def test_ai_that_is_off_or_has_no_key_never_connects(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def refuse(*_: object, **__: object) -> None:
        pytest.fail("connected to the database")

    monkeypatch.setattr(usage, "PostgresUsageStore", refuse)
    monkeypatch.setattr(usage, "MemoryUsageStore", refuse)
    for env in ("development", "production"):
        assert open_usage_store(AppSettings(env=Environment(env))) is None
        assert open_usage_store(ai_app_settings(env, key="", url=UNREACHABLE)) is None


def test_schema_version_mismatch_disables_ai(empty_database: Database) -> None:
    assert open_usage_store(ai_app_settings(url=empty_database.owner_url)) is None


def test_unreachable_database_disables_ai_but_not_the_site(
    calendar_service: CalendarService, caplog: pytest.LogCaptureFixture
) -> None:
    settings = ai_app_settings("development", url=UNREACHABLE)
    app = create_app(settings, calendar_service=calendar_service)
    with TestClient(app) as client:
        assert app.state.usage_store is None
        assert client.get("/healthz").status_code == 200
    assert [r.levelname for r in caplog.records if "AI" in r.getMessage()] == ["ERROR"]
    assert "synthetic-secret-91" not in caplog.text
