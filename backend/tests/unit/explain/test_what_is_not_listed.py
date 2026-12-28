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


NO_GOOD_YEAR: Final = STEM + "命盤沒有列出工作有利的年份。"


@pytest.mark.parametrize(
    ("text", "listed"),
    [
        (NO_GOOD_YEAR, {f"y2030.{BAD}": "unfavorable"}),
        (STEM + "命盤沒有列出工作不利的年份。", {f"y2027.{GOOD}": "favorable"}),
    ],
)
def test_years_of_a_side_that_is_not_listed_may_be_told(
    text: str, listed: Listed
) -> None:
    assert problems(text, WORK, listed) == frozenset()


@pytest.mark.parametrize(
    ("text", "listed"),
    [
        (NO_GOOD_YEAR, {f"y2027.{GOOD}": "favorable"}),
        (NO_GOOD_YEAR, {f"y2030.{BAD}": "mixed"}),
        # Nothing listed is no good news.
        (
            STEM + "命盤沒有列出工作不利的年份，每年都很順。",
            {f"y2027.{GOOD}": "favorable"},
        ),
        # There is a code for a topic without any year.
        (NO_GOOD_YEAR, {"work.years.none": "neutral"}),
    ],
)
def test_years_of_a_side_are_not_denied_untruly(text: str, listed: Listed) -> None:
    assert "year_without_basis" in problems(text, WORK, listed)


def test_years_of_a_side_need_the_directions() -> None:
    listed = {f"y2030.{BAD}": "unfavorable"}
    assert problems(NO_GOOD_YEAR, WORK, listed, tells_directions=False)


MONEY: Final = frozenset({"money"})
HEALTH: Final = frozenset({"health"})
THEN: Final = "{{fact:signal.y2027.money.peer_rob}}"
LUCK: Final = "{{fact:dayun.current}}"


def year_problems(text: str, topics: frozenset[str], *facts: str) -> frozenset[str]:
    return find_year_claims(text, topics=topics, facts=facts, this_year=THIS_YEAR)


@pytest.mark.parametrize(
    "text",
    [
        "今年與明年在金錢上沒有列出依據，所以本站不說這兩年是好是壞。",
        "今年與明年在金錢上沒有列出依據，所以無法告訴你哪一年會好轉。",
        f"明年同樣要留意，{THEN}，在年初就把規則寫清楚，會比事後再談容易。",
        "命盤看不出能保證三年內存到頭期款，也不能斷定會不會。",
    ],
)
def test_what_nobody_can_tell_and_advice_name_no_year(text: str) -> None:
    listed = [THEN[7:-2]] if THEN in text else ["signal.y2030.money.output_wealth"]
    assert year_problems(text, MONEY, *listed) == frozenset()


@pytest.mark.parametrize(
    "text",
    [
        "今年與明年在金錢上沒有列出依據，所以這兩年錢會很緊。",
        "金錢上有利的年份有兩個：今年和明年。",
        "金錢上有利的年份只有一個，就是明年。",
        f"有利的年份只有{THEN}，未來幾年錢都會很緊。",
        "這一年適合把帳目整理好，收入也比較容易變多。",
    ],
)
def test_a_year_behind_such_words_still_needs_its_code(text: str) -> None:
    facts = ["signal.y2030.money.output_wealth", THEN[7:-2]]
    assert year_problems(text, MONEY, *facts)


def test_beside_health_a_luck_pillar_has_its_theme_and_nothing_else() -> None:
    theme = f"{LUCK}，目前這十年的主題和同伴有關，有人一起會比較容易堅持。"
    assert year_problems(theme, HEALTH, "dayun.current") == frozenset()
    for claim in ("身體會比較虛弱", "睡眠會變差"):
        text = f"{LUCK}，目前這十年的主題和同伴有關，{claim}。"
        assert "year_and_body" in year_problems(text, HEALTH, "dayun.current")


def test_the_theme_of_a_luck_pillar_brings_no_event() -> None:
    theme = f"{LUCK}，這十年的主題和責任有關，"
    more = theme + "比較容易遇到需要負責的事。"
    assert year_problems(more, WORK, "dayun.current") == frozenset()
    assert year_problems(theme + "比較容易升官加薪。", WORK, "dayun.current")


@pytest.mark.parametrize(
    "text",
    [
        "往後這幾年都沒有什麼要擔心的。",
        "後面這三年都是平穩的日子。",
        "這幾年都不必特別當心。",
        "接下來這幾年一直都沒有不利的地方。",
    ],
)
def test_the_years_to_come_are_not_told_as_the_past(text: str) -> None:
    """「這幾年都是你在付」 tells what was; these say that nothing will be."""
    assert year_problems(text, MONEY, "signal.money.peer_rob")


def test_what_went_on_for_years_may_be_told() -> None:
    text = "這幾年都是你在付，可以先談好分帳的方式。"
    assert year_problems(text, MONEY, "signal.money.peer_rob") == frozenset()


@pytest.mark.parametrize(
    "text",
    [
        "這幾年一直是你最旺的時候。",
        "這幾年都是你表現最亮眼的時候。",
        "近幾年一直都是漏財的時期。",
        "這幾年一直都是感情的空窗期。",
        "明年比今年適合存錢。",
        "明年的工作運勝過今年。",
        "今年不如明年。",
        "明年是感情的好年。",
        "今年是播種，明年是收割。",
        "今年先打底，明年是收成的一年。",
        "明年是沉潛期。",
        "今年錢比較留不住。",
        "明年錢比較不好賺。",
        "明年家裡會比較和睦。",
        "想結婚，明年比較適合。",
        "以上年份都不錯，中間幾年普通。",
        "孩子三年後會考上大學。",
        "未來三年的大筆支出會變多。",
        "近兩年的工作成果會被看見。",
        "這兩年的作品會被看重。",
    ],
)
def test_a_verdict_on_a_year_in_other_words_needs_its_code(text: str) -> None:
    """QA-027, CODE-035: what is told of a stretch of years as such is no memory."""
    assert year_problems(text, FOUR, "signal.y2030.work.clash_month")


def test_nothing_listed_is_no_leave_to_go_ahead() -> None:
    text = f"{STEM}今年沒有列出不利的依據，"
    assert problems(text + "可以放心衝。", WORK, {})
    assert problems(text + "可以照平常的步調做。", WORK, {}) == frozenset()


@pytest.mark.parametrize(
    "text",
    [
        "未來三年可以先想清楚想做的方向。",
        "未來三年的大筆支出先列一張表。",
        "孩子三年後上大學，學費可以先準備。",
        "房貸五年後還完，在那之前先維持固定開銷。",
        "再兩年房貸就還完了。",
        "再過三年孩子上大學。",
        "這兩年的作品整理成一份，面試時會比較好說明。",
        "今年不如先把手上的事做完。",
        "今年可以先把卡住的地方寫下來。",
        # What the reader does, unlike 「今年是播種」.
        "今年在工作上沒有列出依據，可以先用來打底。",
        "今年先沉潛，把證照考完。",
        "今年可以慢慢打底。",
    ],
)
def test_plans_and_known_dates_forecast_nothing(text: str) -> None:
    assert year_problems(text, FOUR, "signal.y2030.work.clash_month") == frozenset()


def test_the_good_and_the_bad_of_a_chart_are_no_bad_chart() -> None:
    """CODE-035: 「好壞命盤」 holds the letters of 「壞命」."""
    text = "這兩年的好壞命盤沒有依據，不評論。"
    found = find_unsupported_claims(text, kind="answer", facts={})
    assert "strength_claim" not in found
    assert "strength_claim" in find_unsupported_claims(
        "這是一張壞命盤。", kind="answer", facts={}
    )


def test_the_years_between_two_codes_have_none() -> None:
    """QA-037: only what stands between them, whose years no code names."""
    text = f"{SPAN}中間幾年普通。"
    facts = [f"signal.y2026.{GOOD}", f"signal.y2028.{GOOD}"]
    assert year_problems(text, FOUR, *facts) == {"year_without_basis"}
