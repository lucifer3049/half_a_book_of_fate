"""The Claude adapter (003 T032; FR-016 to FR-018; research R-02, R-07, R-09, R-14).

The only module that may import `anthropic`. It sends one request without retrying and
translates the reply. No other model may answer instead: users agreed to the named ones.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from http import HTTPStatus
from typing import Final, Literal

import httpx2
from anthropic import APIStatusError, AsyncAnthropic
from anthropic.types import Message, Usage

from hbof.shared.llm.provider import (
    FinishReason,
    LlmRequest,
    ProviderNotReachedError,
    ProviderOutcomeUnknownError,
    ProviderRejectedError,
    ProviderResult,
    TokenUsage,
)

_BASE_URL: Final = "https://api.anthropic.com"
#: Prices in percent of the input price: writing to the 5-minute cache.
_CACHE_WRITE_PERCENT: Final = 125
_OVERLOADED: Final = 529

_logger = logging.getLogger("hbof.llm")


@dataclass(frozen=True, slots=True)
class _ModelSettings:
    effort: Literal["low", "medium", "high"]
    #: Price of reading from the cache in percent of the input price.
    cache_read_percent: int


_MODELS: Final = {
    # Thinking cannot be turned off; `medium` is where the provider says to start.
    "claude-opus-5-6": _ModelSettings("medium", cache_read_percent=5),
    # A safety check: at `low` this model is more likely to skip a step, and `high`
    # may not fit the 15 seconds of a review.
    "claude-haiku-5-5": _ModelSettings("medium", cache_read_percent=10),
}


class ClaudeProvider:
    """Has no time limit of its own: the caller cancels a call that takes too long."""

    def __init__(
        self, api_key: str, *, http_client: httpx2.AsyncClient | None = None
    ) -> None:
        # At debug level the SDK logs whole requests; this overrides ANTHROPIC_LOG.
        for name in ("anthropic", "httpx2"):
            logging.getLogger(name).setLevel(logging.WARNING)
        self._client = AsyncAnthropic(
            api_key=api_key,
            base_url=_BASE_URL,  # not from the environment
            timeout=None,
            max_retries=0,
            open_telemetry=False,  # traces could carry the content
            http_client=http_client,
        )

    async def close(self) -> None:
        await self._client.close()

    async def generate(self, request: LlmRequest) -> ProviderResult:
        error: Exception
        try:
            return _result(await self._send(request), request.model)
        except APIStatusError as failure:
            _logger.warning(
                "Claude answered with an error", extra={"status": failure.status_code}
            )
            error = (
                ProviderRejectedError()
                if _is_rejection(failure.status_code)
                else ProviderOutcomeUnknownError()
            )
        except Exception as failure:
            _logger.warning(
                "Claude gave no usable reply",
                extra={"exc_type": type(failure).__name__},
            )
            # Raised while connecting only, before anything of the request is written.
            is_offline = isinstance(
                failure.__cause__, httpx2.ConnectError | httpx2.ConnectTimeout
            )
            error = (
                ProviderNotReachedError()
                if is_offline
                else ProviderOutcomeUnknownError()
            )
        # Raised out here so that it does not carry the SDK error, which holds the
        # request and the key.
        raise error

    async def _send(self, request: LlmRequest) -> Message:
        return await self._client.messages.create(
            model=request.model,
            max_tokens=request.max_output_tokens,
            system=[
                {
                    "type": "text",
                    "text": request.system,
                    "cache_control": {"type": "ephemeral"},
                }
            ],
            messages=[{"role": "user", "content": request.user_content}],
            output_config={
                "effort": _MODELS[request.model].effort,
                "format": {
                    "type": "json_schema",
                    "schema": dict(request.output_schema),
                },
            },
        )


def _is_rejection(status: int) -> bool:
    """Refused before the model ran. Other errors may come after it did."""
    return status == _OVERLOADED or (
        status < HTTPStatus.INTERNAL_SERVER_ERROR
        and status != HTTPStatus.REQUEST_TIMEOUT
    )


def _result(message: Message, model: str) -> ProviderResult:
    if message.model != model:
        raise ValueError("another model answered")
    texts = [block.text for block in message.content if block.type == "text"]
    return ProviderResult(
        text=texts[-1] if texts else "",
        finish_reason=_finish_reason(message.stop_reason),
        usage=_usage(message.usage, _MODELS[model].cache_read_percent),
        model=message.model,
    )


def _finish_reason(stop_reason: str | None) -> FinishReason:
    match stop_reason:
        case "end_turn":
            return FinishReason.COMPLETED
        case "refusal":
            return FinishReason.REFUSED
        case _:  # cut off, `schema_enforcement_failed`, or a reason added later
            return FinishReason.INCOMPLETE


def _usage(usage: Usage, cache_read_percent: int) -> TokenUsage:
    """Cached tokens count as the input tokens that would cost the same, rounded up."""
    written = usage.cache_creation_input_tokens or 0
    read = usage.cache_read_input_tokens or 0
    percent = written * _CACHE_WRITE_PERCENT + read * cache_read_percent
    return TokenUsage(
        input_tokens=usage.input_tokens - (-percent // 100),
        output_tokens=usage.output_tokens,
    )
