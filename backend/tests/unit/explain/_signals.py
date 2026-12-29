"""Findings of the reading rules, written by hand (003 T057; data-model §1.3).

The checks need to know which findings a chart has, not how they were computed, so
these are built from the tables of material §16.10 and not by the code under test.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Final

from hbof.explain.domain.facts import Candidate, Fact, Param

#: The year 「今年」 stands for in every test.
THIS_YEAR: Final = 2026

# Material §16.10, 2.1 and 2.3: the direction of each rule.
_DIRECTIONS: Final[Mapping[str, str]] = {
    "work.style": "neutral",
    "work.startup": "neutral",
    "work.officer_seal": "favorable",
    "work.hurting_officer": "unfavorable",
    "work.mixed_officer": "unfavorable",
    "work.talent_blocked": "unfavorable",
    "work.clash_month": "unfavorable",
    "work.travel_horse": "neutral",
    "money.pattern": "neutral",
    "money.output_wealth": "favorable",
    "money.peer_rob": "unfavorable",
    "love.partner_type": "neutral",
    "love.day_combine": "favorable",
    "love.day_combine_mixed": "mixed",
    "love.day_clash": "unfavorable",
    "love.day_friction": "unfavorable",
    "family.early_combine": "favorable",
    "family.child_combine": "favorable",
    "family.combine_mixed": "mixed",
    "family.early_clash": "unfavorable",
    "family.child_clash": "unfavorable",
    "family.wealth_breaks_seal": "unfavorable",
    "health.controlled": "unfavorable",
}
# Material §16.10: the findings this site worked out itself.
_COMPILED: Final = frozenset(
    {
        "work.startup",
        "work.clash_month",
        "money.pattern",
        "love.partner_type",
        "love.day_combine",
        "love.day_combine_mixed",
        "family.early_combine",
        "family.child_combine",
        "family.combine_mixed",
    }
)
_VALUES: Final[Mapping[str, str]] = {
    "work.style.none": "none",
    "work.style.stable": "stable",
    "work.style.expert": "expert",
    "work.style.lead": "lead",
    "work.style.scholar": "scholar",
    "work.style.partner": "partner",
    "work.startup": "not_fund_first",
    "work.officer_seal": "officer",
    "money.pattern": "swinging",
    "love.partner_type": "zhengguan",
    "health.controlled": "wood",
}


def signal(code: str, candidate: Candidate = None, **params: Param) -> Fact:
    """`money.peer_rob`, `y2029.work.hurting_officer` or `work.years.none`."""
    head, _, rest = code.partition(".")
    year = int(head[1:]) if head[0] == "y" and head[1:].isdigit() else None
    rule = rest if year is not None else code
    known: dict[str, Param] = {}
    if rule.endswith(".none"):
        known = {"direction": "neutral"}
    else:
        base = "work.style" if rule.startswith("work.style.") else rule
        origin = "compiled" if base in _COMPILED else "traditional"
        known = {"direction": _DIRECTIONS[base], "origin": origin}
        known["evidence"] = ("pillar.month.stem",)
    if rule in _VALUES:
        known["value"] = _VALUES[rule]
    if rule == "health.controlled":
        known["level"] = "clear"
    if year is not None:
        known["year"] = year
    prefix = "" if candidate is None else f"{candidate}."
    return Fact(f"{prefix}signal.{code}", "signal", candidate, known | params)


def signals(*codes: str, candidate: Candidate = None) -> tuple[Fact, ...]:
    return tuple(signal(code, candidate) for code in codes)


def cite(*codes: str) -> str:
    """The placeholders of these findings, as the provider writes them."""
    return "和".join(f"{{{{fact:signal.{code}}}}}" for code in codes)


def ids(found: Iterable[Fact]) -> set[str]:
    return {fact.id for fact in found}
