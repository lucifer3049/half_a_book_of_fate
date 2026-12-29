"""T059: the Chinese text of the readings for the provider (FR-035, FR-040).

The wording comes from the column 說法 of `drafts/material-2.8.0-proposal.md`, 2.1 to
2.3, copied by hand. Health says only whether the page shows a note: the AI must not
write the parts of the body or the conditions.
"""

from __future__ import annotations

import datetime as dt
import re
from collections.abc import Callable, Mapping
from typing import Final

import pytest

from hbof.bazi import BaziChartResult, BaziService
from hbof.calendar import (
    CalendarRuleSettingsInput,
    CalendarService,
    LateZiDay,
)
from hbof.explain.application.fact_text import (
    describe,
    describe_finding,
    describe_undetermined,
)
from hbof.explain.domain.facts import (
    Fact,
    FactSheet,
    Undetermined,
    build_fact_sheet,
    lichun_of,
)
from hbof.explain.domain.labels import TEN_GODS
from hbof.explain.domain.reading import read_chart
from tests.unit.explain._charts import TAIPEI, cast
from tests.unit.explain._reading_charts import BIRTHS, result_of, undated_chart

WINTER: Final = dt.datetime(2026, 12, 25, 4, tzinfo=dt.UTC)

type Build = Callable[[str | BaziChartResult], FactSheet]


@pytest.fixture(scope="module")
def build(bazi_service: BaziService, calendar_service: CalendarService) -> Build:
    def _build(birth: str | BaziChartResult) -> FactSheet:
        result = result_of(bazi_service, birth) if isinstance(birth, str) else birth
        return build_fact_sheet(
            result, now=WINTER, timezone=TAIPEI, lichun_at=lichun_of(calendar_service)
        )

    return _build


def _signals(sheet: FactSheet) -> dict[str, Fact]:
    return {
        fact.id.removeprefix("signal."): fact
        for fact in sheet.facts
        if fact.category == "signal"
    }


TOPICS: Final[Mapping[str, str]] = {
    "work": "工作",
    "money": "金錢",
    "love": "感情",
    "family": "家庭",
    "health": "健康",
}
DIRECTIONS: Final[Mapping[str, str]] = {
    "favorable": "有利",
    "unfavorable": "不利",
    "mixed": "好壞都有",
    "neutral": "中性",
}
ORIGINS: Final[Mapping[str, str]] = {"traditional": "傳統", "compiled": "本站整理"}

OFFICER: Final = "得長輩、主管提攜，名聲較好"
KILLINGS: Final = "能把壓力變成職權與專業"
# By rule, or by rule and value.
NATAL: Final[Mapping[str, str]] = {
    "work.style.stable": "適合制度清楚的組織，靠資歷與信用往上",
    "work.style.expert": "適合專業技術、接案、自由業",
    "work.style.lead": "適合帶人、管理、開創",
    "work.style.scholar": "適合學術、研究、專業權威",
    "work.style.partner": "適合和人一起做、帶團隊",
    "work.style.none": "看不出明顯的做事傾向",
    "work.officer_seal officer": OFFICER,
    "work.officer_seal killings": KILLINGS,
    "work.hurting_officer": "容易和主管或制度衝突、惹是非",
    "work.mixed_officer": "工作上容易有是非",
    "work.talent_blocked": "想得多、拿出來的少，才華不容易發揮",
    "work.startup either": "上班與自己做都可以，先在職試做",
    "work.startup either_careful": "上班與自己做都可以，先在職試做；合夥與出資要小心",
    "work.startup self": "比較適合自己做",
    "work.startup self_careful": "可以自己做，合夥與出資要小心",
    "work.startup not_fund_first": "比較不適合一開始就自己出資",
    "work.startup build_first": "比較適合先在組織裡累積",
    "work.startup with_partners": "比較適合找人一起做",
    "work.startup unclear": "看不出明顯傾向",
    "money.output_wealth": "手藝、專業或表達能換成收入",
    "money.peer_rob": "錢容易被分走：破財、合夥或借貸糾紛",
    "money.pattern steady": "偏穩定累積",
    "money.pattern swinging": "偏起伏、機會型",
    "money.pattern mixed": "兩種都有",
    "money.pattern unclear": "看不出",
    "love.day_combine": "容易親近、彼此牽引",
    "love.day_combine_mixed": "容易靠近，也容易互相牽制",
    "love.day_clash": "關係或居住容易起伏、變動",
    "love.day_friction": "容易有摩擦、委屈或說不開的事",
    "family.early_combine": "早年和家人較親近",
    "family.child_combine": "和孩子或晚輩較親近",
    "family.combine_mixed": "容易親近，也容易互相干涉",
    "family.early_clash": "早年環境變動，或和父母相處較少",
    "family.child_clash": "和孩子或晚輩相處較少，需要多經營",
    "family.wealth_breaks_seal": (
        "早年學習或家庭環境受影響，和母親或長輩的緣分需要經營"
    ),
    **{f"love.partner_type {code}": name for code, name in TEN_GODS.items()},
}
YEARS: Final[Mapping[str, str]] = {
    "work.officer_seal officer": OFFICER,
    "work.officer_seal killings": KILLINGS,
    "work.hurting_officer": "和主管或制度不合",
    "work.clash_month": "工作或生活環境容易變動",
    "work.travel_horse": "搬遷、出國或職務調動",
    "money.output_wealth": "專業或作品較容易換成收入",
    "money.peer_rob": "開銷、分錢、合夥或借貸糾紛",
    "love.day_combine": "較容易靠近、有進展",
    "love.day_combine_mixed": "容易靠近，也容易互相牽制",
    "love.day_clash": "關係或居住容易變動",
}
# 2.4: what only the page may say, and the elements and organs behind it.
BODY: Final = re.compile(
    r"[木火土金水]|筋骨|肝|膽|痠|痛|關節|心|眼|口|舌|喉|脾|胃|消化|食慾|肺|腸|咳|痰"
    r"|痔|腎|膀胱|腰|泌尿|膝|怕冷|部位|明顯|略有"
)


def _said(code: str, fact: Fact) -> str:
    """The conclusion of the material for a signal that has one."""
    rule = re.sub(r"^y\d{4}\.", "", code)
    texts = YEARS if "year" in fact.params else NATAL
    if rule in texts:
        return texts[rule]
    if fact.params["value"] == "both":
        assert OFFICER in describe(fact)
        return KILLINGS
    return texts[f"{rule} {fact.params['value']}"]


@pytest.mark.parametrize("birth", BIRTHS)
def test_every_signal_says_all_that_the_reader_needs(build: Build, birth: str) -> None:
    for pillars in (birth, birth.rsplit(" ", 1)[0] + " ?"):
        signals = _signals(build(pillars))
        texts = {code: describe(fact) for code, fact in signals.items()}
        assert len(set(texts.values())) == len(texts) > 5
        for code, text in texts.items():
            params = signals[code].params
            assert not re.search(r"[A-Za-z_]", text), code
            assert ("只看了已知的柱" in text) is ("partial" in params), code
            assert re.findall(r"\d{4}", text) == [
                str(params[name]) for name in ("year",) if name in params
            ]
            topic = re.sub(r"^y\d{4}\.", "", code).split(".")[0]
            assert TOPICS[topic] in text
            if topic == "health" or code.endswith((".natal.none", ".years.none")):
                continue
            assert _said(code, signals[code]) in text
            assert DIRECTIONS[str(params["direction"])] in text
            if "origin" in params:
                assert ORIGINS[str(params["origin"])] in text
            relief = params.get("relief", ())
            assert isinstance(relief, tuple)
            assert ("能緩和" in text) is bool(relief), code
            assert all(TEN_GODS[str(ten_god)] in text for ten_god in relief)


def test_the_charts_meet_every_conclusion_of_the_material(build: Build) -> None:
    """Otherwise the test above would leave a wording out without notice."""
    seen: set[str] = set()
    for birth in BIRTHS:
        for code, fact in _signals(build(birth)).items():
            rule = re.sub(r"^y\d{4}\.", "years ", code)
            seen |= {rule, f"{rule} {fact.params.get('value')}"}
    # The ten gods of a partner share one sentence.
    natal = {key for key in NATAL if not key.startswith("love.partner_type")}
    assert natal | {f"years {key}" for key in YEARS} <= seen


# 己: 正官 正財 正財; 偏印 傷官 正印 傷官.
FULL: Final = "甲午 壬申 己巳 壬申"
# 己: 偏印 正財; 七殺 偏財 食神.
PARTIAL: Final = "丁卯 壬子 己酉 ?"


@pytest.mark.parametrize(
    ("pillars", "code", "text"),
    [
        (
            FULL,
            "work.hurting_officer",
            "工作（不利，傳統）：容易和主管或制度衝突、惹是非；能緩和的十神：正財",
        ),
        (
            FULL,
            "work.startup",
            "工作（中性，本站整理）：創業方面，上班與自己做都可以，先在職試做",
        ),
        (
            FULL,
            "love.day_combine_mixed",
            "感情（好壞都有，本站整理）：容易靠近，也容易互相牽制",
        ),
        (
            FULL,
            "love.partner_type",
            "感情（中性，本站整理）：容易遇到或合得來的對象類型，看正印的性情",
        ),
        (
            FULL,
            "y2028.money.peer_rob",
            "2028 年金錢（不利，傳統）：開銷、分錢、合夥或借貸糾紛",
        ),
        (
            "己酉 庚午 壬戌 甲辰",
            "work.officer_seal",
            f"工作（有利，傳統）：{OFFICER}；{KILLINGS}",
        ),
        (
            PARTIAL,
            "work.style.stable",
            "工作（中性，傳統）：適合制度清楚的組織，靠資歷與信用往上；只看了已知的柱",
        ),
        (
            "壬子 癸卯 甲寅 甲子",
            "work.style.none",
            "工作（中性）：看不出明顯的做事傾向",
        ),
        (
            "壬子 癸卯 甲寅 甲子",
            "love.natal.none",
            "感情：命盤本身沒有明顯的有利或不利",
        ),
        (
            "丙寅 戊戌 甲午 甲子",
            "work.years.none",
            "工作：今年起十年沒有這方面的年份依據",
        ),
    ],
)
def test_the_text_of_a_signal(build: Build, pillars: str, code: str, text: str) -> None:
    assert describe(_signals(build(pillars))[code]) == text


def test_the_texts_of_two_candidates_differ(
    build: Build, bazi_service: BaziService
) -> None:
    sheet = build(cast(bazi_service, (2024, 2, 4), None))
    facts = {fact.id: describe(fact) for fact in sheet.facts}
    # 戌 of the day combines with 卯 before and clashes with 辰 after.
    before = facts["before.signal.love.day_combine"]
    after = facts["after.signal.love.day_clash"]
    assert before == "換節前的命盤：感情（有利，本站整理）：容易親近、彼此牽引"
    assert after == "換節後的命盤：感情（不利，傳統）：關係或居住容易起伏、變動"
    assert len(set(facts.values())) == len(facts)


# --- health (FR-040)


@pytest.mark.parametrize(
    ("pillars", "text"),
    [
        ("丙申 庚寅 甲申 己巳", "健康：網站會另外顯示要留意的健康說明"),  # clear
        ("辛亥 丁酉 甲辰 乙亥", "健康：網站會另外顯示要留意的健康說明"),  # slight
        (
            "辛亥 丁酉 甲辰 ?",
            "健康：網站會另外顯示要留意的健康說明；只看了已知的柱",
        ),
        ("丁卯 壬子 己酉 戊辰", "健康：網站不會顯示要留意的健康說明"),
        (PARTIAL, "健康：網站不會顯示要留意的健康說明；只看了已知的柱"),
    ],
)
def test_health_says_only_whether_the_page_shows_a_note(
    build: Build, pillars: str, text: str
) -> None:
    (health,) = [f for c, f in _signals(build(pillars)).items() if c[:6] == "health"]
    assert describe(health) == text


@pytest.mark.parametrize("birth", BIRTHS)
def test_no_part_of_the_body_reaches_the_provider(build: Build, birth: str) -> None:
    for code, fact in _signals(build(birth)).items():
        if code.startswith("health."):
            assert not BODY.search(describe(fact)), code


# --- undetermined


@pytest.mark.parametrize(
    ("item", "text"),
    [
        ("work.style", "工作：做事傾向無法判定"),
        ("work.startup", "工作：適不適合創業無法判定"),
        ("work.hurting_officer", "工作：「容易和主管或制度衝突、惹是非」無法判定"),
        ("work.officer_seal", f"工作：「{OFFICER}；{KILLINGS}」無法判定"),
        ("money.pattern", "金錢：錢的型態無法判定"),
        ("love.partner_type", "感情：對象類型無法判定"),
        ("health.controlled", "健康：要不要留意無法判定"),
        ("work.years", "工作：今年起十年沒有列出的年份無法判定"),
    ],
)
def test_the_text_of_an_undetermined_rule(item: str, text: str) -> None:
    reason = "日柱無法判定，連帶日主無法判定"
    for candidate, prefix, chart in (
        (None, "", ""),
        ("before", "before.", "換節前的命盤："),
    ):
        entry = Undetermined(
            f"{prefix}signal.{item}", "DAY_PILLAR_UNDETERMINED", candidate
        )
        assert describe_undetermined(entry) == f"{chart}{text}：{reason}"


def test_every_undetermined_item_has_a_text(
    build: Build, bazi_service: BaziService
) -> None:
    entries: set[Undetermined] = set()
    for birth in BIRTHS:
        entries |= {*build(birth.rsplit(" ", 1)[0] + " ?").undetermined}
    # An unknown day pillar leaves the rest open: 台灣 had summer time that day.
    undated = undated_chart(
        bazi_service,
        (1979, 7, 3),
        timezone=TAIPEI,
        settings=CalendarRuleSettingsInput(late_zi_day=LateZiDay.NO_ADVANCE),
    )
    entries |= {
        Undetermined(missing.item, missing.reason, None)
        for missing in read_chart(undated, first_year=2026).undetermined
    }
    signals = [entry for entry in entries if entry.item.startswith("signal.")]
    assert len({entry.item for entry in signals}) > 20
    for entry in signals:
        text = describe_undetermined(entry)
        assert not re.search(r"[A-Za-z_]", text), entry.item
        assert "無法判定" in text


def test_a_year_out_of_range_says_so() -> None:
    entry = Undetermined("signal.love.years", "LIUNIAN_OUT_OF_RANGE", None)
    assert describe_undetermined(entry) == (
        "感情：今年起十年沒有列出的年份無法判定：不在命盤列出的流年之內"
    )


# --- the parts of a finding (T059b; the reviewer model gets them, FR-013a) ------------


@pytest.mark.parametrize("chart", BIRTHS)
def test_the_parts_of_a_finding_are_those_of_its_text(build: Build, chart: str) -> None:
    for fact in _signals(build(chart)).values():
        parts = describe_finding(fact)
        name, _, subject = parts.name.partition("，")
        text = describe(fact)
        assert text.startswith(name)
        assert text.endswith(parts.conclusion)
        assert parts.direction == DIRECTIONS[str(fact.params["direction"])]
        between = text.removeprefix(name).removesuffix(parts.conclusion)
        assert between.endswith(f"：{subject}方面，" if subject else "：")


def test_the_name_of_a_finding_tells_its_chart_and_its_year() -> None:
    params = {"direction": "unfavorable", "origin": "traditional", "year": 2029}
    fact = Fact("before.signal.y2029.work.clash_month", "signal", "before", params)
    parts = describe_finding(fact)
    assert parts.name == "換節前的命盤：2029 年工作"
    assert (parts.direction, parts.conclusion) == ("不利", "工作或生活環境容易變動")
