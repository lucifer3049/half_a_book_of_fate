"""The measure behind the limits on time (003 QA-010)."""

from __future__ import annotations

import pytest

from tests.unit.shared import _speed


@pytest.mark.parametrize(
    ("rounds_there", "pace"), [(1, 1.0), (10**12, 4.0)], ids=["faster", "slower"]
)
def test_the_machine_counts_as_at_most_four_times_slower(
    monkeypatch: pytest.MonkeyPatch, rounds_there: int, pace: float
) -> None:
    """Else a machine that is busy enough would pass any limit."""
    monkeypatch.setattr(_speed, "_ROUNDS_THERE", rounds_there)
    assert _speed._slowness.__wrapped__() == pace


def test_a_failed_limit_shows_the_pace() -> None:
    seconds = _speed.Seconds(3.0, 2.5)
    assert seconds == pytest.approx(1.2)
    with pytest.raises(AssertionError, match=r"1\.200 s .*2\.50x"):
        assert seconds < 1
