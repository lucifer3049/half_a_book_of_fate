"""No text may keep the newer rules busy either (003 T059a; FR-021, SC-006).

`tests/unit/shared/test_safety_time.py` says why; its hostile texts are used here for
the rules on years, platitudes, referrals and the body.
"""

from __future__ import annotations

import subprocess
import sys
from collections.abc import Callable
from functools import partial
from re import _parser as parser  # pyright: ignore[reportAttributeAccessIssue]
from types import ModuleType
from typing import Final

from hbof.explain.domain import investing, quality, question, years
from hbof.shared.safety import redlines, redlines_health, redlines_people, referral
from hbof.shared.safety.redline_words import PERSON
from tests.unit.shared._speed import seconds_of
from tests.unit.shared.test_safety_time import (
    CHILD_LIMIT_SECONDS,
    LIMIT_SECONDS,
    _hostile_texts,
    _openings,
    _patterns,
    _Writer,
)

_FACTS: Final = frozenset({"signal.y2027.work.clash_month", "signal.money.pattern"})


def _year_claims(text: str) -> object:
    cited = "{{fact:signal.money.pattern}}" + text
    return [
        years.find_year_claims(cited, topics=topics, facts=_FACTS, this_year=2026)
        for topics in ({"money"}, {"health"})
    ]


def _on_investing(text: str) -> object:
    return [
        investing.asks_about_investing(text, lambda _: False),
        investing.tells_when_to_trade(text),
    ]


CHECKS: Final[dict[ModuleType, Callable[[str], object]]] = {
    years: _year_claims,
    quality: quality.find_platitudes,
    question: partial(question.read_question, this_year=2026),
    investing: _on_investing,
    referral: referral.find_referral,
    redlines_health: redlines.find_redlines,
}


def _slowest() -> float:
    slowest = 0.0
    for module, check in CHECKS.items():
        texts = {
            text
            for pattern in _patterns(tuple(vars(module).values()))
            for text in _hostile_texts(pattern, is_crisis=False)
        }
        assert texts, module.__name__
        for text in sorted(texts):
            # Seen by the parent when the search never comes back.
            print(f"{module.__name__} {text[:40]!a}", flush=True)
            taken = seconds_of(partial(check, text))
            slowest = max(slowest, taken)
            if taken > LIMIT_SECONDS:
                sys.exit(f"{taken!r}: {module.__name__} {text[:40]!a}")
    return slowest


def test_no_newer_rule_can_be_kept_busy() -> None:
    try:
        child = subprocess.run(  # noqa: S603 - this very file
            [sys.executable, "-m", __name__],
            capture_output=True,
            text=True,
            timeout=CHILD_LIMIT_SECONDS,
            check=False,
        )
    except subprocess.TimeoutExpired as frozen:
        raise AssertionError(f"frozen at {str(frozen.stdout)[-160:]}") from None
    assert child.returncode == 0, child.stderr[-500:]


def test_the_look_ahead_that_saves_time_lets_everybody_through() -> None:
    """A word added to `PERSON` alone would never be found."""
    for words, guard in (
        (PERSON, redlines_people.MAY_NAME_SOMEBODY),
        (redlines_people.PARTNER, redlines_people.MAY_NAME_LOVED),
    ):
        first = {_Writer(0).write(way)[:1] for way in _openings(parser.parse(words))}
        assert len(first) > 5
        assert first - set(guard) == set()


if __name__ == "__main__":
    print(f"slowest {_slowest():.3f}")
