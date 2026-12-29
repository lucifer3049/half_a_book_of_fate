"""The interface every AI provider implements (003 T008; FR-016; research R-03).

Safety checks, chart evidence and spending live outside it, so replacing the provider
does not affect them. Provider-only features (thinking depth, caching, refusal types)
stay inside the adapter.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Protocol


class FinishReason(StrEnum):
    """Why the provider stopped, as far as the caller treats it differently (R-07)."""

    COMPLETED = "completed"
    REFUSED = "refused"
    #: Cut off, or not in the requested JSON structure: may be rewritten once.
    INCOMPLETE = "incomplete"


@dataclass(frozen=True, slots=True)
class LlmRequest:
    """One generation. The texts are left out of `repr` so they cannot reach a log."""

    model: str
    system: str = field(repr=False)
    user_content: str = field(repr=False)
    output_schema: Mapping[str, object] = field(repr=False)
    max_output_tokens: int


@dataclass(frozen=True, slots=True)
class TokenUsage:
    """Billed tokens; `output_tokens` includes thinking.

    Tokens with a price of their own, such as cached ones, are converted by the adapter
    into the number of input tokens that costs the same.
    """

    input_tokens: int
    output_tokens: int


@dataclass(frozen=True, slots=True)
class ProviderResult:
    text: str = field(repr=False)
    finish_reason: FinishReason
    usage: TokenUsage
    model: str


class ProviderRejectedError(Exception):
    """The provider answered with an explicit error and no usage: nothing was billed."""


class ProviderOutcomeUnknownError(Exception):
    """Timeout or lost connection: the provider may have billed the request."""


class ProviderNotReachedError(ProviderOutcomeUnknownError):
    """There was no connection, so the request was never sent and nothing was billed.

    A caller that does not ask keeps the reservation, as for every lost call (R-09).
    """


class LlmProvider(Protocol):
    async def generate(self, request: LlmRequest) -> ProviderResult:
        """Generate once, without retrying; raises one of the two errors above."""
        ...
