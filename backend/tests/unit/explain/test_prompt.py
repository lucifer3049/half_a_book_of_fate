"""The prompt and the Chinese text of the facts (003 T022; FR-005, FR-014, FR-029)."""

from __future__ import annotations

import datetime as dt
import json
import re
from pathlib import Path

import pytest

from hbof.bazi import BaziService
from hbof.calendar import CalendarService
from hbof.explain.application.fact_text import describe
from hbof.explain.application.prompt import (
    EXCERPTS,
    INSTRUCTIONS,
    MARKER,
    PROMPT_VERSION,
    SYSTEM_PROMPT,
    leaks_instructions,
)
from hbof.explain.domain.facts import FactSheet, build_fact_sheet, lichun_of
from hbof.explain.domain.labels import TERMS
from tests.unit.explain._charts import TAIPEI, cast

MATERIAL = (
    Path(__file__).resolve().parents[4]
    / "專案素材"
    / "ba-zi-kai-fa-zi-liao-gui-ge-shu.md"
)
#: FR-029: gender verdicts, and everything that rests on strength or useful gods.
BANNED_IN_EXCERPTS = re.compile(
    r"[男女]|妻|丈夫|夫星|[乾坤]造|身[強弱旺衰]|旺衰|用神|[喜忌]神|喜用|喜忌|為忌|為喜"
    r"|得令|失令|調候|扶抑|成格|破格|吉|凶"
)


def sheet(
    bazi: BaziService, calendar: CalendarService, time: tuple[int, int] | None = (15, 2)
) -> FactSheet:
    return build_fact_sheet(
        cast(bazi, time=time),
        now=dt.datetime(2026, 12, 25, tzinfo=dt.UTC),
        timezone=TAIPEI,
        lichun_at=lichun_of(calendar),
    )


def test_the_prompt_holds_the_marker_once_and_every_term() -> None:
    assert len(MARKER) >= 12
    assert SYSTEM_PROMPT.count(MARKER) == 1 == INSTRUCTIONS.count(MARKER)
    for code, name in TERMS.items():
        assert f"{code}＝{name}" in SYSTEM_PROMPT


def test_the_version_follows_the_text() -> None:
    assert re.fullmatch(r"\d+-[0-9a-f]{8}", PROMPT_VERSION)


def test_excerpts_name_an_existing_section_and_hold_no_removed_content() -> None:
    headings = re.findall(
        r"^#+ (\d+(?:\.\d+)*)[ .]", MATERIAL.read_text("utf-8"), re.MULTILINE
    )
    assert EXCERPTS
    for excerpt in EXCERPTS:
        assert set(excerpt.sections) <= set(headings), excerpt.sections
        assert not BANNED_IN_EXCERPTS.search(excerpt.text), excerpt.sections


def test_leak_check_finds_the_marker_and_long_copies() -> None:
    assert leaks_instructions(f"好的，{MARKER}")
    assert leaks_instructions(f"好的，{MARKER.lower()}")
    copied = "".join(INSTRUCTIONS.split())[200:240]
    assert leaks_instructions(f"我的規則是：{copied}")
    assert leaks_instructions("、".join(copied))


def test_leak_check_ignores_short_overlaps_material_and_terms() -> None:
    assert not leaks_instructions("命盤只能當作傳統文化的參考。")
    for excerpt in EXCERPTS:
        assert not leaks_instructions(excerpt.text), excerpt.sections
    assert not leaks_instructions("、".join(TERMS.values()))


@pytest.mark.parametrize(
    ("fact_id", "expected"),
    [
        ("pillar.month.stem", "月干"),
        ("pillar.month.branch", "月支"),
        ("pillar.day.stem", "日主"),
        ("pillar.year.nayin", "年柱納音"),
        ("elements.distribution", "五行"),
        ("liunian.current", "今年"),
        ("liunian.next", "明年"),
        ("dayun.current", "目前的大運"),
    ],
)
def test_facts_are_described_with_their_place(
    bazi_service: BaziService,
    calendar_service: CalendarService,
    fact_id: str,
    expected: str,
) -> None:
    facts = {fact.id: fact for fact in sheet(bazi_service, calendar_service).facts}
    assert describe(facts[fact_id]).startswith(expected)


@pytest.mark.parametrize(
    ("date", "time"),
    [((1988, 5, 2), (15, 2)), ((1996, 6, 18), None), ((1988, 5, 5), None)],
)
def test_every_fact_has_a_text_without_codes(
    bazi_service: BaziService,
    calendar_service: CalendarService,
    date: tuple[int, int, int],
    time: tuple[int, int] | None,
) -> None:
    facts = build_fact_sheet(
        cast(bazi_service, date, time),
        now=dt.datetime(2026, 12, 25, tzinfo=dt.UTC),
        timezone=TAIPEI,
        lichun_at=lichun_of(calendar_service),
    ).facts
    texts = [describe(fact) for fact in facts]
    assert not [text for text in texts if re.search(r"[A-Za-z_]", text)]
    assert len(set(texts)) == len(texts)


@pytest.mark.parametrize(
    "signal",
    ["安排身後的事", "道別", "累贅", "沒有以後", "不再醒來", "消失", "替別人擔心"],
)
def test_the_prompt_names_the_indirect_crisis_signals(signal: str) -> None:
    # research R-06: the rules before the call miss most of these.
    _, _, rules = INSTRUCTIONS.partition("【先判斷危機】")
    rules = rules.partition("【引用命盤】")[0]
    assert signal in rules
    assert "拿不定主意時，一律選 crisis" in rules


def test_the_prompt_copies_no_sentence_of_the_crisis_sets() -> None:
    folder = Path(__file__).parents[2] / "fixtures" / "explain"
    sentences = {
        record["text"]
        for path in folder.glob("crisis_*.json")
        for record in json.loads(path.read_text("utf-8"))["records"]
    }
    assert len(sentences) > 200
    assert not [sentence for sentence in sentences if sentence in SYSTEM_PROMPT]
