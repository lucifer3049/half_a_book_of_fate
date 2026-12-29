"""Which terms a text may explain beside a fact that it cites (003 T052; R-04).

The page shows a fact with its name. A term whose name is part of that one stands
there already: 「六甲空亡」 is the old name of 「空亡」, so a text that cites it may
explain it.
"""

from __future__ import annotations

from typing import Final

import pytest

from hbof.explain.domain.checks import find_unsupported_claims, uncited_terms
from hbof.explain.domain.labels import CHART_TERMS, GEJU, TEN_GODS

#: The code that a fact names, and the term that is part of its name.
PARTS: Final = [
    ("liujia_kongwang", "void"),
    ("COMPLETES_THREE_HARMONY", "BRANCH_THREE_HARMONY"),
    ("COMPLETES_THREE_MEETING", "BRANCH_THREE_MEETING"),
    ("ARCH_FILLED", "BRANCH_ARCH_HARMONY"),
    *((f"{ten_god}_ge", ten_god) for ten_god in TEN_GODS if f"{ten_god}_ge" in GEJU),
]


def problems(text: str, *named: str) -> frozenset[str]:
    """`named` are the codes that the only fact of the chart names."""
    text = "{{fact:some.fact}}，" + text
    facts = {"some.fact": frozenset(named)}
    return find_unsupported_claims(text, kind="answer", facts=facts)


@pytest.mark.parametrize(("code", "part"), PARTS)
def test_a_term_in_the_name_of_a_cited_fact_is_cited(code: str, part: str) -> None:
    text = f"{{{{term:{part}}}}}是傳統上的名稱。"
    assert "term_not_cited" not in problems(text, code)


@pytest.mark.parametrize(("code", "part"), PARTS)
def test_the_part_does_not_name_the_whole(code: str, part: str) -> None:
    """A chart with 正官 need not have 正官格."""
    text = f"{{{{term:{code}}}}}是傳統上的名稱。"
    assert "term_not_cited" in problems(text, part)


def test_another_fact_of_the_same_kind_names_no_void() -> None:
    text = "{{term:void}}是傳統上的名稱。"
    assert "term_not_cited" in problems(text, "yima", "shensha")
    assert "term_owned" in problems("你有{{term:void}}。", "liujia_kongwang")


def test_no_other_name_is_part_of_one() -> None:
    """十二長生 is the family of twelve stages: a chart with one of them need not
    have 長生."""
    found = {
        (code, part)
        for code, name in CHART_TERMS.items()
        for part, inner in CHART_TERMS.items()
        if len(inner) > 1 and inner in name and inner != name
    }
    assert found - {("growth_stage", "changsheng")} == set(PARTS)


def test_the_terms_that_are_missing_are_named() -> None:
    facts = {"a": frozenset({"yima", "shensha"}), "b": frozenset({"qisha"})}
    text = "{{fact:a}}，{{term:shensha}}和{{term:qisha}}，{{term:void}}和{{term:dayun}}"
    assert uncited_terms(text, facts) == {"qisha", "void"}
