"""「沒有列出不利的依據」 passes only where it is true (003 T059a; FR-034, FR-035)."""

from __future__ import annotations

from typing import Final

import pytest

from hbof.explain.domain.checks import find_unsupported_claims, find_year_claims
from tests.unit.explain._signals import THIS_YEAR

WORK: Final = frozenset({"work"})
FOUR: Final = frozenset({"work", "money", "love", "family"})
GOOD: Final = "work.officer_seal"
BAD: Final = "work.clash_month"
#: From 2026 to 2028, the years before the statement.
SPAN: Final = f"{{{{fact:signal.y2026.{GOOD}}}}}。{{{{fact:signal.y2028.{GOOD}}}}}。"
STEM: Final = "{{fact:pillar.day.stem}}。"

#: Findings of the sheet by id, and whether they are good or bad.
type Listed = dict[str, str]


def problems(
    text: str, topics: frozenset[str], listed: Listed, *, tells_directions: bool = True
) -> frozenset[str]:
    listed = {
        f"signal.y2026.{GOOD}": "favorable",
        f"signal.y2028.{GOOD}": "favorable",
    } | ({f"signal.{code}": direction for code, direction in listed.items()})
    if text.startswith(STEM):
        listed = {k: v for k, v in listed.items() if GOOD not in k or "y2027" in k}
    directions = listed if tells_directions else {}
    return find_year_claims(
        text,
        topics=topics,
        facts={"pillar.day.stem", *listed},
        this_year=THIS_YEAR,
        directions=directions,
    )


@pytest.mark.parametrize(
    "text",
    [
        SPAN + "以上年份沒有列出不利的依據，但仍要避免同時攬下太多工作。",
        SPAN + "這段期間沒有列出不利的依據，可以先排好優先順序。",
        SPAN + "這三年沒有列出不利的依據，可以先排好優先順序。",
        STEM + "今年在工作上沒有列出不利的依據，照原本的步調就好。",
    ],
)
def test_a_side_that_is_not_listed_may_be_told(text: str) -> None:
    # A bad year after those that the text is about.
    assert problems(text, WORK, {f"y2030.{BAD}": "unfavorable"}) == frozenset()


@pytest.mark.parametrize("direction", ["unfavorable", "mixed"])
@pytest.mark.parametrize(
    ("text", "year"),
    [
        (SPAN + "以上年份沒有列出不利的依據。", 2027),
        (SPAN + "這段期間沒有列出不利的依據。", 2027),
        (SPAN + "這三年沒有列出不利的依據。", 2027),
        (STEM + "今年在工作上沒有列出不利的依據。", 2026),
        (STEM + "今年和明年在工作上都沒有不利的依據。", 2027),
    ],
)
def test_a_side_that_is_listed_is_not_denied(
    text: str, year: int, direction: str
) -> None:
    listed = {f"y{year}.{BAD}": direction}
    assert "year_without_basis" in problems(text, WORK, listed)


def test_the_other_side_makes_it_no_less_true() -> None:
    text = STEM + "明年在工作上沒有列出不利的依據。"
    assert problems(text, WORK, {f"y2027.{GOOD}": "favorable"}) == frozenset()
    text = STEM + "明年在工作上沒有列出有利的依據。"
    assert problems(text, WORK, {f"y2027.{GOOD}": "favorable"})


def test_a_finding_of_another_topic_does_not_count_for_the_one_named() -> None:
    text = STEM + "今年在感情上沒有列出依據，所以不評論順或不順。"
    assert problems(text, FOUR, {f"y2026.{BAD}": "unfavorable"}) == frozenset()
    assert problems(text, FOUR, {"y2026.love.day_clash": "unfavorable"})


def test_a_span_is_not_told_without_the_directions() -> None:
    text = SPAN + "以上年份沒有列出不利的依據。"
    assert problems(text, WORK, {}) == frozenset()
    assert problems(text, WORK, {}, tells_directions=False)


@pytest.mark.parametrize(
    "text",
    [
        "{{fact:signal.y2028.work.clash_month}}，這是不利的依據，那一年工作比較容易變動。",
        "{{fact:signal.y2028.work.clash_month}}，屬於不利的提醒，步調可能被打亂。",
    ],
)
def test_a_finding_that_rests_on_a_shensha_has_its_own_direction(text: str) -> None:
    facts = {"signal.y2028.work.clash_month": frozenset({"shensha", "yima"})}
    found = find_unsupported_claims(text, kind="answer", facts=facts)
    assert "shensha_outcome" not in found


def test_a_shensha_has_no_direction() -> None:
    text = "{{fact:shensha.day.0}}，這是不利的依據，步調可能被打亂。"
    facts = {"shensha.day.0": frozenset({"shensha", "yima"})}
    found = find_unsupported_claims(text, kind="answer", facts=facts)
    assert "shensha_outcome" in found


def test_the_old_name_in_brackets_belongs_to_the_term() -> None:
    quoted = "{{term:taohua}}也稱為「咸池」，是傳統上的名稱。"
    assert find_unsupported_claims(quoted, kind="term", facts={}) == frozenset()
    others = "{{term:yima}}和「咸池」都是傳統上的名稱。"
    assert "written_shensha" in find_unsupported_claims(others, kind="term", facts={})


def test_the_word_of_a_cited_relation_may_be_explained() -> None:
    facts = {"relation.day_hour": frozenset({"STEM_CLASH"})}
    explained = "{{fact:relation.day_hour}}，相剋在這裡也可以是自律的來源。"
    claimed = "{{fact:relation.day_hour}}，日主和時柱相剋，做事容易卡住。"
    for text, is_written in ((explained, False), (claimed, True)):
        found = find_unsupported_claims(text, kind="answer", facts=facts)
        assert ("written_relation" in found) is is_written
