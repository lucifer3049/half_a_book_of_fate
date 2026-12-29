"""Cost estimates and accounting periods (003 T014; research R-09; FR-019)."""

from __future__ import annotations

from datetime import UTC, date, datetime

import pytest

from hbof.explain.domain.budget import (
    actual_cost_microusd,
    max_cost_microusd,
    month_of,
)
from hbof.shared.llm.profiles import ModelProfile, ReviewModel
from hbof.shared.llm.provider import LlmRequest, TokenUsage


def model(input_price: int, output_price: int) -> ModelProfile:
    checked = date(2026, 12, 25)
    reviewer = ReviewModel("r", input_price, output_price, checked)
    return ModelProfile("m", input_price, output_price, checked, "", "", "", reviewer)


OPUS = model(4_000_000, 20_000_000)


def request(text: str, max_output_tokens: int = 6_000) -> LlmRequest:
    return LlmRequest(
        model=OPUS.id,
        system="rules",
        user_content=text,
        output_schema={"type": "object"},
        max_output_tokens=max_output_tokens,
    )


def test_actual_cost_uses_both_prices() -> None:
    # The estimate of research R-01: 5,000 in and 1,500 out is about US$0.05.
    assert actual_cost_microusd(OPUS, TokenUsage(5_000, 1_500)) == 50_000


def test_a_fraction_of_a_micro_dollar_is_rounded_up() -> None:
    assert actual_cost_microusd(model(100_000, 500_000), TokenUsage(1, 0)) == 1
    assert actual_cost_microusd(OPUS, TokenUsage(0, 0)) == 0


def test_reservation_counts_utf8_bytes_margin_and_full_output() -> None:
    # "rules" 5 + "命盤" 6 + the 18 bytes of {"type": "object"} + 2,000 = 2,029.
    assert max_cost_microusd(OPUS, request("命盤")) == 2_029 * 4 + 6_000 * 20


@pytest.mark.parametrize(
    "text", ["", "a", "工作", "𠮷野家👩‍👩‍👧", "\ud800", "命" * 4_000]
)
def test_reservation_is_an_upper_bound(text: str) -> None:
    sent = request(text)
    # A token never covers less than one byte, so bytes bound the tokens of the texts.
    most_input = len("rules") + len(text.encode("utf-8", "surrogatepass")) + 18 + 2_000
    worst = TokenUsage(most_input, sent.max_output_tokens)
    assert max_cost_microusd(OPUS, sent) >= actual_cost_microusd(OPUS, worst) > 0


@pytest.mark.parametrize(
    ("instant", "month"),
    [
        (datetime(2026, 12, 31, 15, 59, 59, tzinfo=UTC), "2026-12"),
        (datetime(2026, 12, 31, 16, 0, 0, tzinfo=UTC), "2027-01"),
    ],
)
def test_months_follow_taipei_time(instant: datetime, month: str) -> None:
    assert month_of(instant) == month
