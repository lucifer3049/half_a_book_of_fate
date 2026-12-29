"""Cost of a call and the site-wide spending caps (003 T015; FR-019; research R-09).

Money is an integer number of micro-dollars. Months and hours follow `Asia/Taipei`.
"""

from __future__ import annotations

import json
import math
from datetime import datetime, timedelta
from typing import Final
from zoneinfo import ZoneInfo

from hbof.shared.llm.profiles import ModelProfile, ReviewModel
from hbof.shared.llm.provider import LlmRequest, TokenUsage

ACCOUNTING_ZONE: Final = ZoneInfo("Asia/Taipei")
#: Tokens a provider may add around the texts of a request.
INPUT_MARGIN_TOKENS: Final = 2_000


type PricedModel = ModelProfile | ReviewModel


class MonthlyBudgetReachedError(Exception):
    """The amount does not fit under this month's cap."""


class HourlyBudgetReachedError(Exception):
    """The amount does not fit under this hour's cap; the next hour starts afresh."""

    def __init__(self, retry_after_seconds: int) -> None:
        super().__init__(retry_after_seconds)
        self.retry_after_seconds = retry_after_seconds


def max_cost_microusd(model: PricedModel, request: LlmRequest) -> int:
    """The most a request can cost: a token never covers less than one UTF-8 byte."""
    schema = json.dumps(request.output_schema, ensure_ascii=False)
    texts = (request.system, request.user_content, schema)
    # A lone surrogate from a JSON escape must not break the estimate.
    size = sum(len(text.encode("utf-8", "surrogatepass")) for text in texts)
    return actual_cost_microusd(
        model, TokenUsage(size + INPUT_MARGIN_TOKENS, request.max_output_tokens)
    )


def actual_cost_microusd(model: PricedModel, usage: TokenUsage) -> int:
    """Rounded up to a whole micro-dollar."""
    millionths = (
        usage.input_tokens * model.input_price
        + usage.output_tokens * model.output_price
    )
    return -(-millionths // 1_000_000)


def month_of(now: datetime) -> str:
    return now.astimezone(ACCOUNTING_ZONE).strftime("%Y-%m")


def hour_start(now: datetime) -> datetime:
    local = now.astimezone(ACCOUNTING_ZONE)
    return local.replace(minute=0, second=0, microsecond=0)


def check_budget(
    amount: int,
    *,
    month_spent: int,
    hour_spent: int,
    monthly_cap: int,
    hourly_cap: int,
    now: datetime,
) -> None:
    """Raise unless `amount` fits under both caps."""
    if month_spent + amount > monthly_cap:
        raise MonthlyBudgetReachedError
    if hour_spent + amount > hourly_cap:
        next_hour = hour_start(now) + timedelta(hours=1)
        raise HourlyBudgetReachedError(math.ceil((next_hour - now).total_seconds()))
