"""Usage records with spending reservations (003 T015; data-model §3; R-09, R-11).

Before a call its highest cost is reserved; afterwards the reservation is settled with
the actual cost, released (nothing was billed) or marked uncertain (keeps the reserved
amount). Records hold numbers and codes only, never a question, an answer or a chart.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from enum import StrEnum
from threading import Lock
from typing import Final, Protocol

from hbof.explain.domain.budget import check_budget, hour_start, month_of
from hbof.shared.config import AiSettings, AppSettings, Environment
from hbof.shared.database.connection import DatabaseError, transaction
from hbof.shared.database.migrations import SCHEMA_VERSION, current_version
from hbof.shared.llm.provider import TokenUsage

#: No call lasts this long: an older open reservation was left by a crash.
INTERRUPTED_AFTER: Final = timedelta(minutes=5)

_logger = logging.getLogger("hbof.explain")

type Clock = Callable[[], datetime]


class Purpose(StrEnum):
    QUESTION = "question"
    REPORT = "report"
    REVIEW = "review"


class UsageStatus(StrEnum):
    RESERVED = "reserved"
    SETTLED = "settled"
    UNCERTAIN = "uncertain"
    RELEASED = "released"


def _utc_now() -> datetime:
    return datetime.now(UTC)


class UsageStore(Protocol):
    """Blocking and short: call it from a worker thread, never during a provider call.

    `outcome` is a code such as `answer` or `timeout`, never text.
    """

    def month_spent(self) -> int:
        """Micro-dollars spent or reserved this month."""
        ...

    def reserve(
        self,
        *,
        provider: str,
        model: str,
        prompt_version: str,
        purpose: Purpose,
        amount_microusd: int,
    ) -> int:
        """Reserve the amount, or raise one of the two budget errors."""
        ...

    def settle(
        self,
        reservation: int,
        *,
        actual_microusd: int,
        usage: TokenUsage,
        duration_ms: int,
        outcome: str,
    ) -> None: ...

    def mark_uncertain(
        self, reservation: int, *, duration_ms: int, outcome: str
    ) -> None: ...

    def release(self, reservation: int, *, duration_ms: int, outcome: str) -> None: ...


class PostgresUsageStore:
    def __init__(
        self,
        url: str,
        *,
        monthly_cap_microusd: int,
        hourly_cap_microusd: int,
        clock: Clock = _utc_now,
    ) -> None:
        self._url = url
        self._monthly_cap = monthly_cap_microusd
        self._hourly_cap = hourly_cap_microusd
        self._clock = clock

    def month_spent(self) -> int:
        with transaction(self._url) as connection:
            ((spent,),) = connection.execute(
                """
                SELECT coalesce(sum(CASE status WHEN 'settled' THEN actual_microusd
                                                WHEN 'released' THEN 0
                                                ELSE reserved_microusd END), 0)::bigint
                FROM ai_usage WHERE month = %s
                """,
                [month_of(self._clock())],
            ).fetchall()
            return spent

    def reserve(
        self,
        *,
        provider: str,
        model: str,
        prompt_version: str,
        purpose: Purpose,
        amount_microusd: int,
    ) -> int:
        now = self._clock()
        month = month_of(now)
        with transaction(self._url) as connection:
            # Held until the commit, so parallel reservations see each other.
            connection.execute(
                "SELECT pg_advisory_xact_lock(hashtext('ai_usage ' || %s))", [month]
            )
            ((month_spent, hour_spent),) = connection.execute(
                """
                SELECT coalesce(sum(cost), 0)::bigint,
                       coalesce(sum(cost) FILTER (WHERE created_at >= %s), 0)::bigint
                FROM (
                    SELECT created_at,
                           CASE status WHEN 'settled' THEN actual_microusd
                                       WHEN 'released' THEN 0
                                       ELSE reserved_microusd END AS cost
                    FROM ai_usage WHERE month = %s
                ) AS spending
                """,
                [hour_start(now), month],
            ).fetchall()
            check_budget(
                amount_microusd,
                month_spent=month_spent,
                hour_spent=hour_spent,
                monthly_cap=self._monthly_cap,
                hourly_cap=self._hourly_cap,
                now=now,
            )
            ((reservation,),) = connection.execute(
                """
                INSERT INTO ai_usage (created_at, month, provider, model,
                                      prompt_version, purpose, status,
                                      reserved_microusd)
                VALUES (%s, %s, %s, %s, %s, %s, 'reserved', %s) RETURNING id
                """,
                [now, month, provider, model, prompt_version, purpose, amount_microusd],
            ).fetchall()
            return reservation

    def settle(
        self,
        reservation: int,
        *,
        actual_microusd: int,
        usage: TokenUsage,
        duration_ms: int,
        outcome: str,
    ) -> None:
        self._close(
            reservation,
            UsageStatus.SETTLED,
            duration_ms,
            outcome,
            actual_microusd,
            usage,
        )

    def mark_uncertain(
        self, reservation: int, *, duration_ms: int, outcome: str
    ) -> None:
        self._close(reservation, UsageStatus.UNCERTAIN, duration_ms, outcome)

    def release(self, reservation: int, *, duration_ms: int, outcome: str) -> None:
        self._close(reservation, UsageStatus.RELEASED, duration_ms, outcome)

    def recover_interrupted(self) -> None:
        """Mark reservations a crash left open as uncertain (at start-up)."""
        with transaction(self._url) as connection:
            connection.execute(
                "UPDATE ai_usage SET status = 'uncertain' "
                "WHERE status = 'reserved' AND created_at < %s",
                [self._clock() - INTERRUPTED_AFTER],
            )

    def _close(
        self,
        reservation: int,
        status: UsageStatus,
        duration_ms: int,
        outcome: str,
        actual_microusd: int = 0,
        usage: TokenUsage | None = None,
    ) -> None:
        with transaction(self._url) as connection:
            closed = connection.execute(
                """
                UPDATE ai_usage
                SET status = %s, actual_microusd = %s, input_tokens = %s,
                    output_tokens = %s, duration_ms = %s, outcome = %s
                WHERE id = %s AND status = 'reserved'
                """,
                [
                    status,
                    actual_microusd,
                    usage.input_tokens if usage else None,
                    usage.output_tokens if usage else None,
                    duration_ms,
                    outcome,
                    reservation,
                ],
            )
            if closed.rowcount != 1:
                raise ValueError("the reservation is not open")


@dataclass(slots=True)
class _Spending:
    created_at: datetime
    microusd: int
    is_open: bool = True


class MemoryUsageStore:
    """Development only: keeps just the amounts and forgets them at a restart."""

    def __init__(
        self,
        *,
        monthly_cap_microusd: int,
        hourly_cap_microusd: int,
        clock: Clock = _utc_now,
    ) -> None:
        self._monthly_cap = monthly_cap_microusd
        self._hourly_cap = hourly_cap_microusd
        self._clock = clock
        self._lock = Lock()
        self._spending: dict[int, _Spending] = {}

    def month_spent(self) -> int:
        with self._lock:
            return sum(entry.microusd for entry in self._month(self._clock()))

    def _month(self, now: datetime) -> list[_Spending]:
        return [
            entry
            for entry in self._spending.values()
            if month_of(entry.created_at) == month_of(now)
        ]

    def reserve(
        self,
        *,
        provider: str,
        model: str,
        prompt_version: str,
        purpose: Purpose,
        amount_microusd: int,
    ) -> int:
        now = self._clock()
        with self._lock:
            month = self._month(now)
            check_budget(
                amount_microusd,
                month_spent=sum(entry.microusd for entry in month),
                hour_spent=sum(
                    entry.microusd
                    for entry in month
                    if entry.created_at >= hour_start(now)
                ),
                monthly_cap=self._monthly_cap,
                hourly_cap=self._hourly_cap,
                now=now,
            )
            reservation = len(self._spending) + 1
            self._spending[reservation] = _Spending(now, amount_microusd)
            return reservation

    def settle(
        self,
        reservation: int,
        *,
        actual_microusd: int,
        usage: TokenUsage,
        duration_ms: int,
        outcome: str,
    ) -> None:
        self._close(reservation, actual_microusd)

    def mark_uncertain(
        self, reservation: int, *, duration_ms: int, outcome: str
    ) -> None:
        self._close(reservation, None)

    def release(self, reservation: int, *, duration_ms: int, outcome: str) -> None:
        self._close(reservation, 0)

    def _close(self, reservation: int, microusd: int | None) -> None:
        """`None` keeps the reserved amount."""
        with self._lock:
            entry = self._spending.get(reservation)
            if entry is None or not entry.is_open:
                raise ValueError("the reservation is not open")
            entry.is_open = False
            if microusd is not None:
                entry.microusd = microusd


def _memory_store(ai: AiSettings) -> MemoryUsageStore:
    return MemoryUsageStore(
        monthly_cap_microusd=ai.monthly_cap_microusd,
        hourly_cap_microusd=ai.hourly_cap_microusd,
    )


def open_usage_store(settings: AppSettings) -> UsageStore | None:
    """The store for these settings; `None` means the AI explanation is unavailable.

    Never raises for a database problem: the charts must start without it.
    """
    ai = settings.ai
    if ai is None:
        return None
    if ai.provider.api_key_env is None:
        return _memory_store(ai)
    if ai.api_key is None:
        _logger.error("AI is unavailable: no API key")
        return None
    if ai.database_url is None:
        if settings.env is not Environment.DEVELOPMENT:
            _logger.error("AI is unavailable: HBOF_DATABASE_URL is not set")
            return None
        _logger.warning("AI spending is counted in memory: a restart resets it")
        return _memory_store(ai)
    store = PostgresUsageStore(
        ai.database_url,
        monthly_cap_microusd=ai.monthly_cap_microusd,
        hourly_cap_microusd=ai.hourly_cap_microusd,
    )
    try:
        if current_version(ai.database_url) != SCHEMA_VERSION:
            _logger.error("AI is unavailable: the database schema version differs")
            return None
        store.recover_interrupted()
    except DatabaseError:
        _logger.error("AI is unavailable: the database cannot be used")
        return None
    return store
