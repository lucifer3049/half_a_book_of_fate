"""Provider calls with their accounting (003 T022, T023; FR-009, FR-019; R-09).

Every call reserves its highest cost first and closes that reservation exactly once:
settled after an answer, released when nothing was billed, uncertain otherwise. This
also holds when the caller is cancelled in between.
"""

from __future__ import annotations

import asyncio
import logging
import time
from collections.abc import Awaitable, Callable, Mapping
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from typing import Final, cast

from hbof.explain.application.draft import RejectedDraftError
from hbof.explain.domain.budget import (
    HourlyBudgetReachedError,
    MonthlyBudgetReachedError,
    PricedModel,
    actual_cost_microusd,
    max_cost_microusd,
)
from hbof.explain.domain.errors import ExplainError, ExplainErrorCode
from hbof.explain.infrastructure.usage import Purpose, UsageStore
from hbof.shared.config import AiSettings
from hbof.shared.database.connection import DatabaseError
from hbof.shared.llm.provider import (
    LlmProvider,
    LlmRequest,
    ProviderRejectedError,
    ProviderResult,
)

#: How long `unavailable` may repeat its answer instead of reading the store again.
_STATUS_SECONDS: Final = 5.0

_logger = logging.getLogger("hbof.explain")


@dataclass(frozen=True, slots=True)
class PaidCall:
    """What all calls for one purpose have in common."""

    purpose: Purpose
    model: PricedModel
    system: str
    prompt_version: str
    output_schema: Mapping[str, object]
    seconds: float
    max_output_tokens: int

    def request(self, content: str) -> LlmRequest:
        return LlmRequest(
            model=self.model.id,
            system=self.system,
            user_content=content,
            output_schema=self.output_schema,
            max_output_tokens=self.max_output_tokens,
        )


class MeteredProvider:
    def __init__(
        self,
        ai: AiSettings,
        provider: LlmProvider,
        store: UsageStore,
    ) -> None:
        self._ai = ai
        self._provider = provider
        self._store = store
        # The store blocks, so a slow database may only hold these threads.
        self._threads = ThreadPoolExecutor(4, thread_name_prefix="ai-usage")
        self._status: tuple[float, ExplainErrorCode | None] | None = None

    def close(self) -> None:
        self._threads.shutdown(wait=False)

    async def unavailable(self, call: PaidCall) -> ExplainErrorCode | None:
        """Whether this month has no room left for even the shortest `call`."""
        now = time.monotonic()
        if self._status is None or now - self._status[0] >= _STATUS_SECONDS:
            self._status = (now, await self._in_store(lambda: self._read_status(call)))
        return self._status[1]

    def _read_status(self, call: PaidCall) -> ExplainErrorCode | None:
        try:
            spent = self._store.month_spent()
        except DatabaseError:
            return ExplainErrorCode.DISABLED
        smallest = max_cost_microusd(call.model, call.request(""))
        if spent + smallest > self._ai.monthly_cap_microusd:
            return ExplainErrorCode.BUDGET_REACHED
        return None

    async def generate[T](
        self,
        call: PaidCall,
        content: str,
        judge: Callable[[ProviderResult], Awaitable[tuple[T, str]]],
    ) -> T:
        """What `judge` makes of the result; it also names the outcome to record.

        Raises `RejectedDraftError` from `judge`, or `ExplainError`.
        """
        request = call.request(content)
        reservation = await self._reserve(call, request)
        started = time.monotonic()

        def elapsed_ms() -> int:
            return round((time.monotonic() - started) * 1000)

        async def fail(
            close: Callable[..., None], outcome: str, error: Exception | None = None
        ) -> ExplainError:
            _logger.warning(
                "AI call failed: " + outcome,
                extra={"exc_type": type(error).__name__} if error else None,
            )
            duration_ms = elapsed_ms()
            await self._close(
                lambda: close(reservation, duration_ms=duration_ms, outcome=outcome)
            )
            return ExplainError(ExplainErrorCode.PROVIDER_UNAVAILABLE)

        try:
            async with asyncio.timeout(call.seconds):
                result = await self._provider.generate(request)
        except asyncio.CancelledError:
            await fail(self._store.mark_uncertain, "interrupted")
            raise
        except TimeoutError:
            raise await fail(self._store.mark_uncertain, "timeout") from None
        except ProviderRejectedError as error:
            raise await fail(self._store.release, "provider_error", error) from None
        except Exception as error:  # an adapter bug may have been billed as well
            raise await fail(
                self._store.mark_uncertain, "unknown_outcome", error
            ) from None

        duration_ms = elapsed_ms()
        outcome = "internal_error"
        try:
            judged, outcome = await judge(result)
            return judged
        except RejectedDraftError:
            outcome = "rejected"
            raise
        finally:
            await self._close(
                lambda: self._store.settle(
                    reservation,
                    actual_microusd=actual_cost_microusd(call.model, result.usage),
                    usage=result.usage,
                    duration_ms=duration_ms,
                    outcome=outcome,
                )
            )

    async def _reserve(self, call: PaidCall, request: LlmRequest) -> int:
        reserving = self._start(
            lambda: self._store.reserve(
                provider=self._ai.provider.code,
                model=call.model.id,
                prompt_version=call.prompt_version,
                purpose=call.purpose,
                amount_microusd=max_cost_microusd(call.model, request),
            )
        )
        try:
            return (await asyncio.shield(reserving)).get()
        except asyncio.CancelledError:
            await asyncio.wait([reserving])
            if (done := reserving.result()).error is None:
                unused = done.get()
                await self._close(
                    lambda: self._store.release(
                        unused, duration_ms=0, outcome="interrupted"
                    )
                )
            raise
        except MonthlyBudgetReachedError:
            raise ExplainError(ExplainErrorCode.BUDGET_REACHED) from None
        except HourlyBudgetReachedError as error:
            raise ExplainError(
                ExplainErrorCode.HOURLY_BUDGET_REACHED,
                retry_after_seconds=error.retry_after_seconds,
            ) from None
        except DatabaseError:
            _logger.error("AI spending cannot be reserved: the database failed")
            raise ExplainError(ExplainErrorCode.DISABLED) from None

    async def _close(self, close: Callable[[], None]) -> None:
        """A reservation that cannot be closed keeps its full amount."""

        def close_or_log() -> None:
            try:
                close()
            except DatabaseError:
                _logger.error("AI spending cannot be recorded: the database failed")

        await self._in_store(close_or_log)

    async def _in_store[T](self, work: Callable[[], T]) -> T:
        """Runs to the end even when the caller is cancelled meanwhile."""
        running = self._start(work)
        try:
            return (await asyncio.shield(running)).get()
        except asyncio.CancelledError:
            await asyncio.wait([running])
            raise

    def _start[T](self, work: Callable[[], T]) -> asyncio.Future[_Done[T]]:
        def run() -> _Done[T]:
            return _attempt(work)

        loop = asyncio.get_running_loop()
        return asyncio.ensure_future(loop.run_in_executor(self._threads, run))


@dataclass(frozen=True, slots=True)
class _Done[T]:
    """What became of a piece of work: its value or its error.

    asyncio logs the text of an error that a future holds and nobody asks for, and it
    may name a row of the database. Nobody may be left to: a caller who is cancelled
    stops waiting. So the future never holds the error itself.
    """

    value: T | None
    error: Exception | None = None

    def get(self) -> T:
        if self.error is not None:
            raise self.error
        return cast("T", self.value)


def _attempt[T](work: Callable[[], T]) -> _Done[T]:
    try:
        return _Done(work())
    except Exception as error:
        return _Done(None, error)
