"""Why a question cannot be answered (contracts/explain-api.md, error codes)."""

from __future__ import annotations

from collections.abc import Collection
from enum import StrEnum


class ExplainErrorCode(StrEnum):
    INVALID_QUESTION = "EXPLAIN_INVALID_QUESTION"
    PERSONAL_DATA = "EXPLAIN_PERSONAL_DATA"
    CONSENT_REQUIRED = "EXPLAIN_CONSENT_REQUIRED"
    REPORT_NOT_SUPPORTED = "EXPLAIN_REPORT_NOT_SUPPORTED"
    DISABLED = "EXPLAIN_DISABLED"
    BUDGET_REACHED = "EXPLAIN_BUDGET_REACHED"
    HOURLY_BUDGET_REACHED = "EXPLAIN_HOURLY_BUDGET_REACHED"
    RATE_LIMITED = "EXPLAIN_RATE_LIMITED"
    PROVIDER_UNAVAILABLE = "EXPLAIN_PROVIDER_UNAVAILABLE"
    #: Same code as the body limit: the page shows help lines with it.
    TOO_LARGE = "API_PAYLOAD_TOO_LARGE"


class ExplainError(Exception):
    """Carries codes only, never a text the user or the provider wrote."""

    def __init__(
        self,
        code: ExplainErrorCode,
        *,
        field: str | None = None,
        categories: Collection[str] = (),
        retry_after_seconds: int | None = None,
    ) -> None:
        super().__init__(code.value)
        self.code = code
        #: The request field that is not acceptable.
        self.field = field
        #: Categories of personal data found.
        self.categories = tuple(sorted(categories))
        self.retry_after_seconds = retry_after_seconds
