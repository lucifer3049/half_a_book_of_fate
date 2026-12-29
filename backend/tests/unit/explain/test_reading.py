"""T056: the reading rules without a yongshen, `reading v1` (material §16.10).

FR-035, FR-040; `drafts/material-2.8.0-proposal.md` §2 to §2.4; data-model §1.3.

Every expected value is derived by hand from the four pillars and the material. A
comment gives the ten gods it rests on, stems first and then the main qi of the
branches, each in the order year, month, day, hour (the day stem is the day master and
is left out). Main qi (§4.1): 子癸 丑己 寅甲 卯乙 辰戊 巳丙 午丁 未己 申庚 酉辛 戌戊
亥壬.

The ten years from 2026 are 丙午 丁未 戊申 己酉 庚戌 辛亥 壬子 癸丑 甲寅 乙卯, so no
year holds 辰 or 巳.

`AMBIGUOUS` marks a test of the most literal reading where the documents leave room.
"""

from __future__ import annotations

import dataclasses
import datetime as dt
import re
from collections.abc import Callable, Iterable, Mapping
from typing import Final

import pytest

from hbof.bazi import BaziService, TenGod, UndeterminedField, UndeterminedReason
from hbof.calendar import (
    CalendarRuleSettingsInput,
    CalendarService,
    LateZiDay,
    YearBoundary,
)
from hbof.explain.domain.facts import Fact, FactSheet, build_fact_sheet, lichun_of
from hbof.explain.domain.reading import (
    READING_VERSION,
    Missing,
    Reading,
    Signal,
    read_chart,
)
from tests.reference._fixtures import official_terms
from tests.unit.explain._charts import TAIPEI, cast
from tests.unit.explain._reading_charts import (
    BIRTHS,
    chart_of,
    pillars_of,
    result_of,
    undated_chart,
)

FIRST_YEAR: Final = 2026
HOUR: Final = "HOUR_PILLAR_UNDETERMINED"
DAY: Final = "DAY_PILLAR_UNDETERMINED"
OUT_OF_RANGE: Final = "LIUNIAN_OUT_OF_RANGE"
TOPICS: Final = ("work", "money", "love", "family", "health")
YEAR_TOPICS: Final = ("work", "money", "love")
MINUTE: Final = dt.timedelta(minutes=1)
WINTER: Final = dt.datetime(2026, 12, 25, 4, tzinfo=dt.UTC)
LICHUN: Final = {
    row.year: row.instant_utc
    for row in official_terms("cwa_solar_terms_2026_2028.csv")
    if row.term_code == "lichun"
}

type Read = Callable[..., Reading]


@pytest.fixture(scope="module")
def read(bazi_service: BaziService) -> Read:
    def _read(
        pillars: str, first_year: int = FIRST_YEAR, **bazi_settings: str
    ) -> Reading:
        chart = chart_of(bazi_service, pillars, **bazi_settings)
        return read_chart(chart, first_year=first_year)

    return _read


def _natal(reading: Reading) -> dict[str, Signal]:
    """The signals of the chart itself, by id without `signal.`."""
    return {
        signal.id.removeprefix("signal."): signal
        for signal in reading.signals
        if not re.match(r"signal\.(y\d|\w+\.years\.)", signal.id)
    }


def _years(reading: Reading) -> dict[str, Signal]:
    """The signals of the ten years, by `<year> <topic>.<rule>`."""
    matches = (
        (re.fullmatch(r"signal\.y(\d{4})\.(.+)", signal.id), signal)
        for signal in reading.signals
    )
    return {f"{match[1]} {match[2]}": signal for match, signal in matches if match}


def _ids(reading: Reading) -> set[str]:
    return {signal.id for signal in reading.signals}


def _missing(reading: Reading) -> dict[str, str]:
    """Reasons by item without `signal.`."""
    return {m.item.removeprefix("signal."): m.reason for m in reading.undetermined}


def _values(signals: Mapping[str, Signal]) -> dict[str, str | None]:
    """Values by id. The documents give `natal.none` no value, so it is left open."""
    return {
        name: None if name.endswith("natal.none") else signal.value
        for name, signal in signals.items()
    }


def _plain(*names: str) -> dict[str, str | None]:
    """Rules without a choice: no `value`."""
    return dict.fromkeys(names)


# --- the whole chart: every rule that matches, and by omission every one that does not

NATAL: Final[Mapping[str, dict[str, str | None]]] = {
    # 壬: 正官 偏印 食神; 正印 正財 七殺 七殺. 官印 and 殺印. Both 食傷 with 財 and 食神
    # with 七殺 have one side in the stems (1), 官殺 with 印 has both (2). 戌辰 clash,
    # 酉戌 harm, 酉辰 combine. 己, 戌 and 辰 are three earth.
    "己酉 庚午 壬戌 甲辰": {
        "work.style.stable": "stable",
        "work.startup": "build_first",
        "work.officer_seal": "both",
        "money.pattern": "steady",
        "love.partner_type": "qisha",
        "health.controlled": "water",
        **_plain("work.talent_blocked", "money.output_wealth"),
        **_plain("love.day_clash", "love.day_friction"),
        **_plain("family.child_combine", "family.child_clash"),
    },
    # 己: 偏印 正財 劫財; 七殺 偏財 食神 劫財. 官殺 with 印, 食傷 with 財 and 比劫 with
    # 官殺 all 1; 食神 and 七殺 are both only in branches. 卯酉 clash, 酉辰 combine.
    # 子卯 are year and month: the family rules have no punishment. 卯 is one wood.
    "丁卯 壬子 己酉 戊辰": {
        "work.style.stable": "stable",
        "work.style.expert": "expert",
        "work.style.partner": "partner",
        "work.startup": "either_careful",
        "work.officer_seal": "killings",
        "money.pattern": "mixed",
        "love.partner_type": "shishen",
        **_plain("work.talent_blocked", "money.output_wealth", "money.peer_rob"),
        **_plain("love.day_combine", "love.day_clash", "family.child_combine"),
        **_plain("health.natal.none"),
    },
    # 戊: 偏印 傷官 正財; 正財 劫財 正印 劫財. 食傷 with 財 is 2, 傷官 with 正印 1. 劫財
    # is only in branches, so 財 in the stems is not robbed. 子午 clash, 丑午 harm,
    # 子丑 combine twice.
    "丙子 辛丑 戊午 癸丑": {
        "work.style.expert": "expert",
        "work.startup": "self",
        "money.pattern": "steady",
        "love.partner_type": "zhengyin",
        **_plain("work.natal.none", "money.output_wealth"),
        **_plain("love.day_clash", "love.day_friction"),
        **_plain("family.early_combine", "family.child_combine"),
        **_plain("health.natal.none"),
    },
    # 壬: 食神 正官 七殺; 劫財 偏財 劫財 偏印. 食神 with 七殺 is 2, the others at most
    # 1. 巳申 are month and hour. Two earth are not enough for 壬.
    "甲子 己巳 壬子 戊申": {
        "work.style.lead": "lead",
        "work.startup": "self",
        "work.officer_seal": "killings",
        "money.pattern": "swinging",
        "love.partner_type": "jiecai",
        **_plain("work.mixed_officer", "work.talent_blocked", "money.output_wealth"),
        **_plain("love.natal.none", "family.combine_mixed", "health.natal.none"),
    },
    # 甲: 食神 偏財 比肩; 比肩 偏財 傷官 正印. 食傷 with 財 is 2; 傷官 and 正印 are both
    # only in branches. 午子 clash. Two 財 in the seven places, although 寅 and 午 hide
    # more.
    "丙寅 戊戌 甲午 甲子": {
        "work.style.expert": "expert",
        "work.startup": "self_careful",
        "money.pattern": "swinging",
        "love.partner_type": "shangguan",
        **_plain("work.natal.none", "money.output_wealth", "money.peer_rob"),
        **_plain("love.day_clash", "family.child_clash", "health.natal.none"),
    },
    # 辛: 劫財 偏印 比肩; 食神 偏財 傷官 偏財. 食傷 and 財 are both only in branches; no
    # 官殺, no 正印. 子卯 are not the day branch.
    "庚子 己卯 辛亥 辛卯": {
        "work.style.none": "none",
        "work.startup": "not_fund_first",
        "money.pattern": "swinging",
        "love.partner_type": "shangguan",
        **_plain("work.talent_blocked", "money.peer_rob", "love.natal.none"),
        **_plain("family.natal.none", "health.natal.none"),
    },
    # 甲: 食神 傷官 劫財; 正印 正官 比肩 偏印. 傷官 with 正印 and 比劫 with 官殺 are 1;
    # 正官 and 正印 are both only in branches. No 財. 寅亥 are day and hour.
    "丙子 丁酉 甲寅 乙亥": {
        "work.style.scholar": "scholar",
        "work.style.partner": "partner",
        "work.startup": "build_first",
        "money.pattern": "unclear",
        "love.partner_type": "bijian",
        **_plain("work.hurting_officer", "work.talent_blocked", "money.natal.none"),
        **_plain("love.day_combine_mixed", "family.combine_mixed"),
        **_plain("health.natal.none"),
    },
    # 丙: 七殺 比肩 傷官; 偏印 劫財 食神 傷官. 比劫 with 官殺 is 2. 偏印 and 食神 are
    # both only in branches; 正官 (癸) is only middle and residual qi, so 傷官 meets
    # none and 壬 is the only water. No 財.
    "壬寅 丙午 丙辰 己丑": {
        "work.style.partner": "partner",
        "work.startup": "with_partners",
        "work.officer_seal": "killings",
        "money.pattern": "unclear",
        "love.partner_type": "shishen",
        **_plain("money.natal.none", "love.natal.none", "family.natal.none"),
        **_plain("health.natal.none"),
    },
    # 甲: 偏印 正印 比肩; 正印 劫財 比肩 正印. No 食傷, 財 or 官殺. 子卯 do not touch
    # 寅.
    "壬子 癸卯 甲寅 甲子": {
        "work.style.none": "none",
        "work.startup": "unclear",
        "money.pattern": "unclear",
        "love.partner_type": "bijian",
        **_plain(*(f"{topic}.natal.none" for topic in TOPICS)),
    },
    # 己: 正官 正財 正財; 偏印 傷官 正印 傷官. 官殺 with 印 and 食傷 with 財 are 1; 傷官
    # and 正印 are both only in branches. 巳申 twice.
    "甲午 壬申 己巳 壬申": {
        "work.style.stable": "stable",
        "work.style.expert": "expert",
        "work.startup": "either",
        "work.officer_seal": "officer",
        "money.pattern": "steady",
        "love.partner_type": "zhengyin",
        **_plain("work.hurting_officer", "money.output_wealth"),
        **_plain("love.day_combine_mixed", "family.combine_mixed"),
        **_plain("health.natal.none"),
    },
    # 壬: 偏印 七殺 食神; 七殺 劫財 偏印 七殺. 官殺 with 印 and 食神 with 七殺 are 2,
    # 比劫 with 官殺 1. No 財. 戌辰 are year and hour. 戊, 戌 and 辰 are three earth.
    "庚戌 戊子 壬申 甲辰": {
        "work.style.stable": "stable",
        "work.style.lead": "lead",
        "work.startup": "either",
        "work.officer_seal": "killings",
        "money.pattern": "unclear",
        "love.partner_type": "pianyin",
        "health.controlled": "water",
        **_plain("work.talent_blocked", "money.natal.none", "love.natal.none"),
        **_plain("family.child_clash"),
    },
    # 辛: 七殺 劫財 偏財; 偏印 正印 傷官 偏印. 比劫 with 官殺 is 2; 官殺 with 印 and
    # 食傷 with 財 are only 1, so no `expert`. 丑未 are year and hour.
    "丁丑 庚戌 辛亥 乙未": {
        "work.style.partner": "partner",
        "work.startup": "not_fund_first",
        "work.officer_seal": "killings",
        "money.pattern": "swinging",
        "love.partner_type": "shangguan",
        **_plain("money.output_wealth", "money.peer_rob", "love.natal.none"),
        **_plain("family.child_clash", "health.natal.none"),
    },
    # 戊: 正印 食神 七殺; 劫財 比肩 食神 七殺. 七殺 with 正印 and 正印 with 食神 are not
    # the pairs of 殺印 and 梟神. No 財. 申寅 are day and hour. 甲 and 寅 are two wood.
    "丁丑 庚戌 戊申 甲寅": {
        "work.style.stable": "stable",
        "work.style.lead": "lead",
        "work.startup": "either",
        "money.pattern": "unclear",
        "love.partner_type": "shishen",
        "health.controlled": "earth",
        **_plain("work.natal.none", "money.natal.none"),
        **_plain("love.day_clash", "family.child_clash"),
    },
    # 辛: 正財 正官 偏印; 食神 食神 正官 傷官. 正官 with 偏印 is not 官印. 官殺 with 印
    # is 2, 食傷 with 財 1. 巳亥 are day and hour. 丙 and 巳 are two fire.
    "甲子 丙子 辛巳 己亥": {
        "work.style.stable": "stable",
        "work.startup": "build_first",
        "money.pattern": "steady",
        "love.partner_type": "zhengguan",
        "health.controlled": "metal",
        **_plain("work.hurting_officer", "work.talent_blocked", "money.output_wealth"),
        **_plain("love.day_clash", "family.child_clash"),
    },
    # 甲: 正官 傷官 劫財; 偏印 正官 偏財 偏印. 比劫 with 官殺 is 2. 辰酉 are day and
    # month. 辛 and 酉 are two metal: 酉 has only its pure qi, which counts as main qi.
    "辛亥 丁酉 甲辰 乙亥": {
        "work.style.partner": "partner",
        "work.startup": "not_fund_first",
        "money.pattern": "swinging",
        "love.partner_type": "piancai",
        "health.controlled": "wood",
        **_plain("work.hurting_officer", "money.output_wealth", "money.peer_rob"),
        **_plain("love.day_combine", "family.natal.none"),
    },
}


@pytest.mark.parametrize("pillars", NATAL)
def test_the_rules_of_the_chart_itself(read: Read, pillars: str) -> None:
    reading = read(pillars)
    assert _values(_natal(reading)) == NATAL[pillars]
    assert reading.undetermined == ()


# --- every rule: direction and source as in the tables of §2.1 to §2.4

RULES: Final[Mapping[str, tuple[str, str]]] = {
    "work.style.stable": ("neutral", "traditional"),
    "work.style.expert": ("neutral", "traditional"),
    "work.style.lead": ("neutral", "traditional"),
    "work.style.scholar": ("neutral", "traditional"),
    "work.style.partner": ("neutral", "traditional"),
    "work.officer_seal": ("favorable", "traditional"),
    "work.hurting_officer": ("unfavorable", "traditional"),
    "work.mixed_officer": ("unfavorable", "traditional"),
    "work.talent_blocked": ("unfavorable", "traditional"),
    "work.startup": ("neutral", "compiled"),
    "money.output_wealth": ("favorable", "traditional"),
    "money.peer_rob": ("unfavorable", "traditional"),
    "money.pattern": ("neutral", "compiled"),
    "love.day_combine": ("favorable", "compiled"),
    "love.day_combine_mixed": ("mixed", "compiled"),
    "love.day_clash": ("unfavorable", "traditional"),
    "love.day_friction": ("unfavorable", "traditional"),
    "love.partner_type": ("neutral", "compiled"),
    "family.early_combine": ("favorable", "compiled"),
    "family.child_combine": ("favorable", "compiled"),
    "family.combine_mixed": ("mixed", "compiled"),
    "family.early_clash": ("unfavorable", "traditional"),
    "family.child_clash": ("unfavorable", "traditional"),
    # For these two only the threshold is compiled.
    "family.wealth_breaks_seal": ("unfavorable", "traditional"),
    "health.controlled": ("unfavorable", "traditional"),
}
YEAR_RULES: Final[Mapping[str, tuple[str, str]]] = {
    "work.officer_seal": ("favorable", "traditional"),
    "work.hurting_officer": ("unfavorable", "traditional"),
    "work.clash_month": ("unfavorable", "compiled"),
    "work.travel_horse": ("neutral", "traditional"),
    "money.output_wealth": ("favorable", "traditional"),
    "money.peer_rob": ("unfavorable", "traditional"),
    "love.day_combine": ("favorable", "compiled"),
    "love.day_combine_mixed": ("mixed", "compiled"),
    "love.day_clash": ("unfavorable", "traditional"),
}
# "Nothing found" is a statement of its own; the documents give it no source.
NOTHING: Final = {
    "work.style.none",
    *(f"{topic}.natal.none" for topic in TOPICS),
    *(f"{topic}.years.none" for topic in YEAR_TOPICS),
}


def test_every_rule_has_the_direction_and_source_of_the_material(read: Read) -> None:
    seen: set[str] = set()
    for pillars in BIRTHS:
        reading = read(pillars)
        for name, signal in _natal(reading).items():
            if name in NOTHING:
                assert signal.direction == "neutral", name
            else:
                assert (signal.direction, signal.origin) == RULES[name], name
                seen.add(name)
        for name, signal in _years(reading).items():
            rule = name.split(" ")[1]
            assert (signal.direction, signal.origin) == YEAR_RULES[rule], name
            seen.add(f"years {rule}")
    assert seen == set(RULES) | {f"years {rule}" for rule in YEAR_RULES}


STARTUP: Final = {
    *("either", "either_careful", "self", "self_careful"),
    *("not_fund_first", "build_first", "with_partners", "unclear"),
}
VALUES: Final[Mapping[str, set[str]]] = {
    "work.startup": STARTUP,
    "work.officer_seal": {"officer", "killings", "both"},
    "money.pattern": {"steady", "swinging", "mixed", "unclear"},
    "love.partner_type": {ten_god.value for ten_god in TenGod},
    "health.controlled": {"wood", "fire", "earth", "metal", "water"},
}
RELIEVED: Final = ("work.hurting_officer", "work.talent_blocked", "money.peer_rob")


@pytest.mark.parametrize("hour", ["known", "unknown"])
@pytest.mark.parametrize("birth", BIRTHS)
def test_every_signal_is_well_formed(
    bazi_service: BaziService, calendar_service: CalendarService, birth: str, hour: str
) -> None:
    pillars = birth if hour == "known" else birth.rsplit(" ", 1)[0] + " ?"
    result = result_of(bazi_service, pillars)
    assert result.chart is not None
    reading = read_chart(result.chart, first_year=FIRST_YEAR)
    sheet = build_fact_sheet(
        result, now=WINTER, timezone=TAIPEI, lichun_at=lichun_of(calendar_service)
    )
    # AMBIGUOUS (data-model §1.3 「只列命盤本身的事實代碼」): the startup result may not
    # name other signals as its evidence, only facts of the chart.
    chart_facts = {fact.id for fact in sheet.facts if fact.category != "signal"}

    assert len(_ids(reading)) == len(reading.signals)
    for signal in reading.signals:
        match = re.fullmatch(
            r"signal\.(?:y(\d{4})\.)?([a-z]+)\.([a-z_]+(?:\.[a-z]+)?)", signal.id
        )
        assert match and len(signal.id) <= 80, signal.id
        year, topic, rule = match.groups()
        name = f"{topic}.{rule}"
        assert signal.topic == topic
        assert signal.year == (None if year is None else int(year))
        assert set(signal.evidence) <= chart_facts, signal.id
        assert len(set(signal.evidence)) == len(signal.evidence), signal.id
        assert signal.evidence or name in NOTHING or signal.value == "unclear"
        if name in NOTHING:
            continue
        if topic == "health":
            assert signal.level in ("clear", "slight")
        else:
            assert signal.level is None, signal.id
        if rule.startswith("style."):
            assert signal.value == rule.removeprefix("style.")
        elif name in VALUES:
            assert signal.value in VALUES[name], signal.id
        else:
            assert signal.value is None, signal.id
        if name not in RELIEVED:
            assert signal.relief == (), signal.id
        # Families and health get no year (§2.3).
        assert year is None or topic in YEAR_TOPICS

    items = [missing.item for missing in reading.undetermined]
    assert len(set(items)) == len(items)
    assert not set(items) & _ids(reading)
    if hour == "known":
        assert not items
        assert not any(signal.partial for signal in reading.signals)


def test_the_ids_carry_the_prefix_and_the_year(read: Read) -> None:
    reading = read("己酉 庚午 壬戌 甲辰")
    assert {"signal.work.officer_seal", "signal.y2031.work.officer_seal"} <= _ids(
        reading
    )
    assert "signal.money.natal.none" in _ids(read("壬子 癸卯 甲寅 甲子"))
    assert READING_VERSION == "v1"


# --- §2.1: evidence. All the pillars that trigger a rule are listed (§2 用語)


@pytest.mark.parametrize(
    ("pillars", "name", "evidence"),
    [
        # 正官 己 with 正印 酉; 七殺 戌 辰 with 偏印 庚.
        (
            "己酉 庚午 壬戌 甲辰",
            "work.officer_seal",
            "year.stem year.hidden.zhuanqi month.stem "
            "day.hidden.benqi hour.hidden.benqi",
        ),
        # 正官 甲 with 正印 巳; the 偏印 of 午 belongs to the other pair.
        (
            "甲午 壬申 己巳 壬申",
            "work.officer_seal",
            "year.stem day.hidden.benqi",
        ),
        # The style asks for any 印, so 午 is part of it.
        (
            "甲午 壬申 己巳 壬申",
            "work.style.stable",
            "year.stem year.hidden.benqi day.hidden.benqi",
        ),
        ("甲子 己巳 壬子 戊申", "work.mixed_officer", "month.stem hour.stem"),
        # 傷官 丁 with 正官 酉.
        (
            "丙子 丁酉 甲寅 乙亥",
            "work.hurting_officer",
            "month.stem month.hidden.zhuanqi",
        ),
        # 食神 丙 with 偏印 亥; the 正印 of 子 is not part of it.
        ("丙子 丁酉 甲寅 乙亥", "work.talent_blocked", "year.stem hour.hidden.benqi"),
        # 傷官 辛 with 正財 子 and 癸.
        (
            "丙子 辛丑 戊午 癸丑",
            "money.output_wealth",
            "month.stem year.hidden.zhuanqi hour.stem",
        ),
        ("丙子 辛丑 戊午 癸丑", "money.pattern", "year.hidden.zhuanqi hour.stem"),
        # 庚 and 辛 with 偏財 卯 twice.
        (
            "庚子 己卯 辛亥 辛卯",
            "money.peer_rob",
            "year.stem hour.stem month.hidden.zhuanqi hour.hidden.zhuanqi",
        ),
        ("丁卯 壬子 己酉 戊辰", "love.partner_type", "day.hidden.zhuanqi"),
        # 正財 丁 午 and 偏財 丙 with 正印 辛.
        (
            "丁卯 丙午 壬子 辛亥",
            "family.wealth_breaks_seal",
            "year.stem month.stem month.hidden.benqi hour.stem",
        ),
        ("辛亥 丁酉 甲辰 乙亥", "health.controlled", "year.stem month.hidden.zhuanqi"),
    ],
)
def test_evidence_of_the_ten_gods(
    read: Read, pillars: str, name: str, evidence: str
) -> None:
    signal = _natal(read(pillars))[name]
    assert set(signal.evidence) == {f"pillar.{part}" for part in evidence.split()}


@pytest.mark.parametrize(
    ("pillars", "name", "evidence"),
    [
        ("丁卯 壬子 己酉 戊辰", "love.day_combine", "day_hour.branch_six_combination"),
        ("丁卯 壬子 己酉 戊辰", "love.day_clash", "year_day.branch_clash"),
        ("丙子 丙申 己丑 戊辰", "love.day_combine", "year_day.branch_six_combination"),
        # 午 harms the 丑 of the month and of the hour: one item, both listed.
        (
            "丙子 辛丑 戊午 癸丑",
            "love.day_friction",
            "month_day.branch_harm day_hour.branch_harm",
        ),
        (
            "丙子 辛丑 戊午 癸丑",
            "family.early_combine",
            "year_month.branch_six_combination",
        ),
        (
            "丙子 辛丑 戊午 癸丑",
            "family.child_combine",
            "year_hour.branch_six_combination",
        ),
        (
            "己丑 癸酉 庚申 庚辰",
            "family.child_combine",
            "month_hour.branch_six_combination",
        ),
        ("甲戌 戊辰 甲子 己巳", "family.early_clash", "year_month.branch_clash"),
        ("庚戌 戊子 壬申 甲辰", "family.child_clash", "year_hour.branch_clash"),
    ],
)
def test_evidence_of_the_branches(
    read: Read, pillars: str, name: str, evidence: str
) -> None:
    signal = _natal(read(pillars))[name]
    assert set(signal.evidence) == {f"relation.{part}" for part in evidence.split()}


# --- §2.1: 做事傾向, 錢的型態


@pytest.mark.parametrize(
    ("pillars", "styles"),
    [
        # Strength 2 beside 1: only the strongest (see the notes at `NATAL`).
        ("己酉 庚午 壬戌 甲辰", {"stable"}),
        ("丙子 辛丑 戊午 癸丑", {"expert"}),
        ("甲子 己巳 壬子 戊申", {"lead"}),
        ("壬寅 丙午 丙辰 己丑", {"partner"}),
        # Equal strength, 2 and 1: side by side.
        ("庚戌 戊子 壬申 甲辰", {"stable", "lead"}),
        ("丙子 丁酉 甲寅 乙亥", {"scholar", "partner"}),
        ("丁卯 壬子 己酉 戊辰", {"stable", "expert", "partner"}),
        ("壬子 癸卯 甲寅 甲子", {"none"}),
        # Both halves are there but only in branches (食傷 子 亥, 財 卯 卯).
        ("庚子 己卯 辛亥 辛卯", {"none"}),
    ],
)
def test_only_the_strongest_styles_are_listed(
    read: Read, pillars: str, styles: set[str]
) -> None:
    found = {
        name.removeprefix("work.style.")
        for name in _natal(read(pillars))
        if name.startswith("work.style.")
    }
    assert found == styles


@pytest.mark.parametrize(
    ("pillars", "pattern"),
    [
        ("丁卯 丙午 壬子 辛亥", "steady"),  # 正財 丁 午, 偏財 丙
        ("丙寅 戊戌 甲午 甲子", "swinging"),  # 偏財 戊 戌
        ("丁卯 壬子 己酉 戊辰", "mixed"),  # 正財 壬, 偏財 子
        ("壬子 癸卯 甲寅 甲子", "unclear"),  # none
    ],
)
def test_the_kind_of_money(read: Read, pillars: str, pattern: str) -> None:
    assert _natal(read(pillars))["money.pattern"].value == pattern


# --- §2.2: the table from top to bottom


@pytest.mark.parametrize(
    ("pillars", "styles", "is_robbed", "result"),
    [
        # Row 1, `lead` or `expert` together with `stable`.
        ("庚戌 戊子 壬申 甲辰", {"lead", "stable"}, False, "either"),
        ("甲午 壬申 己巳 壬申", {"expert", "stable"}, False, "either"),
        (
            "丁卯 壬子 己酉 戊辰",
            {"stable", "expert", "partner"},
            True,
            "either_careful",
        ),
        # Rows 2 and 3.
        ("甲子 己巳 壬子 戊申", {"lead"}, False, "self"),
        ("丙子 辛丑 戊午 癸丑", {"expert"}, False, "self"),
        ("丙寅 戊戌 甲午 甲子", {"expert"}, True, "self_careful"),
        # Row 4 comes before the rows of `partner` and of nothing.
        ("丁丑 庚戌 辛亥 乙未", {"partner"}, True, "not_fund_first"),
        ("庚子 己卯 辛亥 辛卯", {"none"}, True, "not_fund_first"),
        # With 比劫奪財 the styles of row 5 are row 4 too. 甲: 正印 比肩 正官; 正官 比肩
        # 正印 正財. 辛: 劫財 正印 傷官; 正財 食神 偏印 正印.
        ("癸酉 甲寅 甲子 辛未", {"stable", "partner"}, True, "not_fund_first"),
        ("庚寅 戊子 辛丑 壬辰", {"scholar"}, True, "not_fund_first"),
        # Row 5 comes before row 6, which asks for `partner` alone.
        ("己酉 庚午 壬戌 甲辰", {"stable"}, False, "build_first"),
        ("丙子 丁酉 甲寅 乙亥", {"scholar", "partner"}, False, "build_first"),
        ("壬寅 丙午 丙辰 己丑", {"partner"}, False, "with_partners"),
        ("壬子 癸卯 甲寅 甲子", {"none"}, False, "unclear"),
    ],
)
def test_startup(
    read: Read, pillars: str, styles: set[str], is_robbed: bool, result: str
) -> None:
    natal = _natal(read(pillars))
    found = {name for name in natal if name.startswith("work.style.")}
    assert found == {f"work.style.{style}" for style in styles}
    assert ("money.peer_rob" in natal) is is_robbed
    assert natal["work.startup"].value == result


# --- §2.1: 緩和. Only stems relieve


@pytest.mark.parametrize(
    ("pillars", "name", "relief"),
    [
        # 印 or 財. 己 with 正財 壬; its 印 are only in 午 and 巳.
        ("甲午 壬申 己巳 壬申", "work.hurting_officer", {"zhengcai"}),
        # 己: 傷官 庚 meets 正官 寅; 偏財 癸 and 偏印 丁; 正印 is only in 巳.
        ("庚寅 癸未 己巳 丁卯", "work.hurting_officer", {"piancai", "pianyin"}),
        ("甲子 丙子 辛巳 己亥", "work.hurting_officer", {"zhengcai", "pianyin"}),
        ("辛亥 丁酉 甲辰 乙亥", "work.hurting_officer", set[str]()),
        # 財.
        ("丁卯 壬子 己酉 戊辰", "work.talent_blocked", {"zhengcai"}),
        ("己酉 庚午 壬戌 甲辰", "work.talent_blocked", set[str]()),
        # 食傷 or 官殺.
        ("丙寅 戊戌 甲午 甲子", "money.peer_rob", {"shishen"}),
        ("丁丑 庚戌 辛亥 乙未", "money.peer_rob", {"qisha"}),
        ("辛亥 丁酉 甲辰 乙亥", "money.peer_rob", {"zhengguan", "shangguan"}),
        # 己: 食神 is only in 酉 and 七殺 only in 卯.
        ("丁卯 壬子 己酉 戊辰", "money.peer_rob", set[str]()),
    ],
)
def test_relief(read: Read, pillars: str, name: str, relief: set[str]) -> None:
    signal = _natal(read(pillars))[name]
    assert set(signal.relief) == relief
    assert len(signal.relief) == len(relief)


# --- §2.1: 日支


@pytest.mark.parametrize(
    ("pillars", "evidence"),
    [
        ("庚寅 壬午 乙巳 庚辰", {"year_day.branch_harm"}),  # 寅巳, harm and punishment
        ("戊寅 甲子 癸卯 甲寅", {"month_day.branch_zi_mao_punishment"}),
        ("癸酉 甲寅 甲子 辛未", {"day_hour.branch_harm"}),  # 子未
        ("庚午 丁亥 己卯 戊辰", {"day_hour.branch_harm"}),  # 卯辰
        ("丁亥 己酉 庚申 丁丑", {"year_day.branch_harm"}),  # 申亥
        ("丙午 戊戌 辛酉 庚寅", {"month_day.branch_harm"}),  # 酉戌
        ("癸丑 丙辰 壬午 壬寅", {"year_day.branch_harm"}),  # 丑午
        ("戊寅 乙丑 甲戌 丙寅", {"month_day.branch_punishment_pair"}),  # 丑戌
        ("丙寅 庚寅 癸未 壬戌", {"day_hour.branch_punishment_pair"}),  # 未戌
    ],
)
def test_friction(read: Read, pillars: str, evidence: set[str]) -> None:
    reading = _natal(read(pillars))
    love = {name for name in reading if name.startswith("love.")}
    assert love == {"love.day_friction", "love.partner_type"}
    assert set(reading["love.day_friction"].evidence) >= {
        f"relation.{part}" for part in evidence
    }


def test_a_pair_that_harms_and_punishes_is_one_friction(read: Read) -> None:
    signal = _natal(read("庚寅 壬午 乙巳 庚辰"))["love.day_friction"]
    assert set(signal.evidence) == {
        "relation.year_day.branch_harm",
        "relation.year_day.branch_punishment_pair",
    }


@pytest.mark.parametrize(
    "pillars",
    [
        "甲辰 己巳 丙辰 壬辰",  # 辰辰, twice
        "壬午 乙巳 甲午 己巳",  # 午午
        "辛酉 癸巳 乙酉 丁丑",  # 酉酉
        "癸亥 乙丑 辛亥 丁酉",  # 亥亥
    ],
)
def test_self_punishment_is_no_friction(read: Read, pillars: str) -> None:
    natal = _natal(read(pillars))
    assert "love.natal.none" in natal
    assert "love.day_friction" not in natal


@pytest.mark.parametrize(
    ("pillars", "pair"),
    [
        ("丁丑 庚戌 戊申 甲寅", "day_hour"),  # 申寅
        ("丁丑 癸卯 己未 乙亥", "year_day"),  # 丑未
    ],
)
def test_a_clash_that_also_punishes_counts_once(
    read: Read, pillars: str, pair: str
) -> None:
    natal = _natal(read(pillars))
    assert "love.day_friction" not in natal
    assert set(natal["love.day_clash"].evidence) == {
        f"relation.{pair}.branch_clash",
        f"relation.{pair}.branch_punishment_pair",
    }


@pytest.mark.parametrize(
    ("pillars", "pairs"),
    [
        ("丙子 丁酉 甲寅 乙亥", ["day_hour"]),  # 寅亥
        ("甲午 壬申 己巳 壬申", ["month_day", "day_hour"]),  # 巳申 twice
    ],
)
def test_yin_hai_and_si_shen_are_mixed(
    read: Read, pillars: str, pairs: list[str]
) -> None:
    natal = _natal(read(pillars))
    assert "love.day_combine" not in natal
    assert "love.day_friction" not in natal
    # 「同時相破」「同時相刑、相破」: the text does not say whether those are listed
    # too.
    assert set(natal["love.day_combine_mixed"].evidence) >= {
        f"relation.{pair}.branch_six_combination" for pair in pairs
    }


def test_the_day_branch_can_have_several_relations(read: Read) -> None:
    # AMBIGUOUS (§2.1 「不屬於上面三條」): judged per pair of branches, since good and
    # bad are listed side by side. 丑 combines with 子, clashes with 未 and is punished
    # by 戌.
    natal = _natal(read("壬子 庚戌 己丑 辛未"))
    assert "relation.year_day.branch_six_combination" in (
        natal["love.day_combine"].evidence
    )
    assert "relation.day_hour.branch_clash" in natal["love.day_clash"].evidence
    assert "relation.month_day.branch_punishment_pair" in (
        natal["love.day_friction"].evidence
    )
    # 巳 combines with 申, which also punishes it, and is harmed and punished by 寅.
    natal = _natal(read("丙申 庚寅 己巳 甲子"))
    assert {"love.day_combine_mixed", "love.day_friction"} <= set(natal)
    assert not {"love.day_combine", "love.day_clash", "love.natal.none"} & set(natal)


# --- §2.1: 家庭


def test_family_combinations_that_are_mixed(read: Read) -> None:
    # 寅亥 are year and month.
    natal = _natal(read("丙寅 己亥 庚辰 庚辰"))
    assert "relation.year_month.branch_six_combination" in (
        natal["family.combine_mixed"].evidence
    )
    assert "family.early_combine" not in natal
    # 亥寅 are year and month, 寅亥 month and hour: one item for both rules.
    natal = _natal(read("辛亥 庚寅 壬申 辛亥"))
    assert set(natal["family.combine_mixed"].evidence) >= {
        "relation.year_month.branch_six_combination",
        "relation.month_hour.branch_six_combination",
    }
    assert not {"family.early_combine", "family.child_combine"} & set(natal)


def test_year_and_month_clash(read: Read) -> None:
    # 申寅 are year and month; 子 of the hour clashes with none of 申 寅 巳.
    natal = _natal(read("丙申 庚寅 己巳 甲子"))
    assert "relation.year_month.branch_clash" in natal["family.early_clash"].evidence
    assert "family.child_clash" not in natal


@pytest.mark.parametrize(
    ("pillars", "is_matched"),
    [
        ("丁卯 丙午 壬子 辛亥", True),  # 丁 丙 午 are three, 正印 辛
        ("辛酉 戊戌 丙子 庚寅", True),  # 辛 酉 庚, 偏印 only in 寅
        ("丙申 戊戌 乙亥 己卯", True),  # 戊 戌 己, 正印 only in 亥
        ("丙申 丁酉 丁巳 辛丑", False),  # 申 酉 辛, but no 印
        # 戊 戌 are two; 戊 and 己 in the residual and middle qi of 寅 and 午 do not
        # count.
        ("丙寅 戊戌 甲午 甲子", False),
    ],
)
def test_wealth_breaks_the_seal_from_three(
    read: Read, pillars: str, is_matched: bool
) -> None:
    assert ("family.wealth_breaks_seal" in _natal(read(pillars))) is is_matched


# --- §2.4: 健康


@pytest.mark.parametrize(
    ("pillars", "element", "level"),
    [
        # 甲: metal 酉 / 辛 酉 / 庚 申 申.
        ("丙子 丁酉 甲寅 乙亥", "wood", None),
        ("辛亥 丁酉 甲辰 乙亥", "wood", "slight"),
        ("丙申 庚寅 甲申 己巳", "wood", "clear"),
        # 丙, 丁, 丁: water 壬 (not 辰 and 丑) / 子 亥 / 壬 子 亥.
        ("壬寅 丙午 丙辰 己丑", "fire", None),
        ("戊子 己未 丁巳 辛亥", "fire", "slight"),
        ("壬子 丙午 丁亥 丙午", "fire", "clear"),
        # 己, 戊, 戊: wood 甲 / 甲 寅 / 甲 乙 卯.
        ("甲午 壬申 己巳 壬申", "earth", None),
        ("丁丑 庚戌 戊申 甲寅", "earth", "slight"),
        ("丙戌 甲午 戊辰 乙卯", "earth", "clear"),
        # 辛: fire 丁 / 丙 巳 / 丙 丁 巳.
        ("丁丑 庚戌 辛亥 乙未", "metal", None),
        ("甲子 丙子 辛巳 己亥", "metal", "slight"),
        ("戊戌 丙辰 辛巳 丁酉", "metal", "clear"),
        # 壬, one more for water: earth 己 戊 / 己 戌 辰 / 戊 戌 戌 未.
        ("甲子 己巳 壬子 戊申", "water", None),
        ("己酉 庚午 壬戌 甲辰", "water", "slight"),
        ("辛巳 戊戌 壬戌 丁未", "water", "clear"),
    ],
)
def test_health_thresholds(
    read: Read, pillars: str, element: str, level: str | None
) -> None:
    health = {
        name: (signal.value, signal.level)
        for name, signal in _natal(read(pillars)).items()
        if signal.topic == "health"
    }
    if level is None:
        assert set(health) == {"health.natal.none"}
    else:
        assert health == {"health.controlled": (element, level)}


# --- §2.3: 年份. The stems of the chart hold one half, the stem of the year the other

YEARS: Final[Mapping[tuple[str, int], dict[str, str | None]]] = {
    # 壬 with 正官 偏印 食神 in the stems. From 2026 the year stems are 偏財 正財 七殺
    # 正官 偏印 正印 比肩 劫財 食神 傷官. 正印, 正財 and 七殺 are in the branches, which
    # do not count here, and neither does the 酉 (正印) of 2029.
    ("己酉 庚午 壬戌 甲辰", 2026): {
        "2028 work.officer_seal": "killings",
        "2031 work.officer_seal": "officer",
        **_plain("2026 money.output_wealth", "2027 money.output_wealth"),
        **_plain("2032 work.clash_month"),  # 午子
        **_plain("2035 work.hurting_officer", "2035 love.day_combine"),  # 戌卯
    },
    # 己 with 偏印 正財 劫財: 正印 偏印 劫財 比肩 傷官 食神 正財 偏財 正官 七殺. 比劫
    # and 財 are both in the stems, so either half may come.
    ("丁卯 壬子 己酉 戊辰", 2026): {
        "2035 work.officer_seal": "killings",
        **_plain("2026 work.clash_month"),  # 子午
        **_plain("2028 money.peer_rob", "2029 money.peer_rob"),
        **_plain("2030 money.output_wealth", "2031 money.output_wealth"),
        **_plain("2032 money.peer_rob", "2033 money.peer_rob"),
        **_plain("2035 love.day_clash"),  # 酉卯
    },
    # 戊 with 偏印 傷官 正財: 偏印 正印 比肩 劫財 食神 傷官 偏財 正財 七殺 正官.
    ("丙子 辛丑 戊午 癸丑", 2026): {
        "2034 work.officer_seal": "killings",
        **_plain("2027 work.clash_month", "2027 love.day_combine"),  # 丑未, 午未
        **_plain("2028 money.peer_rob", "2029 money.peer_rob"),
        **_plain("2030 money.output_wealth", "2031 money.output_wealth"),
        **_plain("2032 money.output_wealth", "2032 love.day_clash"),  # 午子
        **_plain("2033 money.output_wealth", "2035 work.hurting_officer"),
    },
    # 甲 with 食神 傷官 劫財: 食神 傷官 偏財 正財 七殺 正官 偏印 正印 比肩 劫財. 寅 of
    # the day is the 驛馬 of 子. Good and bad may fall in one year.
    ("丙子 丁酉 甲寅 乙亥", 2026): {
        **_plain("2028 money.output_wealth", "2028 money.peer_rob"),
        **_plain("2028 work.travel_horse", "2028 love.day_clash"),  # 寅申
        **_plain("2029 money.output_wealth", "2029 money.peer_rob"),
        **_plain("2031 work.hurting_officer", "2031 love.day_combine_mixed"),  # 寅亥
        **_plain("2035 work.clash_month"),  # 酉卯
    },
    # 己 with 正官 正財 正財. 申 of month and hour is the 驛馬 of 午: 2034 is one clash.
    ("甲午 壬申 己巳 壬申", 2026): {
        "2026 work.officer_seal": "officer",
        **_plain("2028 money.peer_rob", "2028 love.day_combine_mixed"),  # 巳申
        **_plain("2029 money.peer_rob", "2030 work.hurting_officer"),
        **_plain("2030 money.output_wealth", "2031 money.output_wealth"),
        **_plain("2031 love.day_clash", "2034 work.clash_month"),  # 巳亥, 申寅
    },
    # 壬 with 偏印 七殺 食神: each of 偏印 and 七殺 waits for the other. 申 of the day
    # is the 驛馬 of 戌.
    ("庚戌 戊子 壬申 甲辰", 2026): {
        "2028 work.officer_seal": "killings",
        "2030 work.officer_seal": "killings",
        **_plain("2026 work.clash_month"),  # 子午
        **_plain("2026 money.output_wealth", "2027 money.output_wealth"),
        **_plain("2034 work.travel_horse", "2034 love.day_clash"),  # 申寅
    },
    # 戊 with 正印 食神 七殺. 寅 of the hour is the 驛馬 of 申.
    ("丁丑 庚戌 戊申 甲寅", 2026): {
        "2026 work.officer_seal": "killings",
        "2035 work.officer_seal": "officer",
        **_plain("2028 work.travel_horse"),  # 寅申
        **_plain("2032 money.output_wealth", "2033 money.output_wealth"),
        **_plain("2034 love.day_clash"),  # 申寅, which also punishes
    },
    # 壬 with 食神 正官 七殺. 子 of the day is harmed by 未 (2027) and punished by 卯
    # (2035): no rule for years.
    ("甲子 己巳 壬子 戊申", 2026): {
        "2030 work.officer_seal": "killings",
        "2031 work.officer_seal": "officer",
        **_plain("2026 money.output_wealth", "2027 money.output_wealth"),
        **_plain("2026 love.day_clash", "2033 love.day_combine"),  # 子午, 子丑
        **_plain("2031 work.clash_month", "2035 work.hurting_officer"),  # 巳亥
    },
    # The same chart as the second one, a year earlier: 乙巳 in, 乙卯 out.
    ("丁卯 壬子 己酉 戊辰", 2025): {
        "2025 work.officer_seal": "killings",
        **_plain("2026 work.clash_month"),
        **_plain("2028 money.peer_rob", "2029 money.peer_rob"),
        **_plain("2030 money.output_wealth", "2031 money.output_wealth"),
        **_plain("2032 money.peer_rob", "2033 money.peer_rob"),
    },
}


@pytest.mark.parametrize(("pillars", "first_year"), YEARS)
def test_the_rules_of_the_ten_years(read: Read, pillars: str, first_year: int) -> None:
    years = _years(read(pillars, first_year))
    assert _values(years) == YEARS[pillars, first_year]


@pytest.mark.parametrize(
    ("pillars", "name", "evidence"),
    [
        # The half in the chart, not the year: 正官 己, 偏印 庚, 食神 甲 of 壬.
        ("己酉 庚午 壬戌 甲辰", "2031 work.officer_seal", {"pillar.year.stem"}),
        ("己酉 庚午 壬戌 甲辰", "2028 work.officer_seal", {"pillar.month.stem"}),
        ("己酉 庚午 壬戌 甲辰", "2027 money.output_wealth", {"pillar.hour.stem"}),
        # 食神 comes to 正財 癸, 偏財 to 傷官 辛: not the other half as well.
        ("丙子 辛丑 戊午 癸丑", "2030 money.output_wealth", {"pillar.hour.stem"}),
        ("丙子 辛丑 戊午 癸丑", "2032 money.output_wealth", {"pillar.month.stem"}),
        # 正印 comes to 正官 丁 twice.
        (
            "丁亥 己酉 庚申 丁丑",
            "2029 work.officer_seal",
            {"pillar.year.stem", "pillar.hour.stem"},
        ),
        ("己酉 庚午 壬戌 甲辰", "2032 work.clash_month", {"pillar.month.branch"}),
        ("己酉 庚午 壬戌 甲辰", "2035 love.day_combine", {"pillar.day.branch"}),
        ("丁卯 壬子 己酉 戊辰", "2035 love.day_clash", {"pillar.day.branch"}),
        ("甲午 壬申 己巳 壬申", "2028 love.day_combine_mixed", {"pillar.day.branch"}),
    ],
)
def test_evidence_of_a_year_is_the_half_in_the_chart(
    read: Read, pillars: str, name: str, evidence: set[str]
) -> None:
    assert set(_years(read(pillars))[name].evidence) == evidence


def test_the_years_carry_no_relief(read: Read) -> None:
    # AMBIGUOUS: §2.1 names the relief in the condition of a rule, the table of §2.3
    # does not. In both charts the chart's own rule has a relief (財 壬; 食神 丙).
    for pillars, rule in (
        ("甲午 壬申 己巳 壬申", "work.hurting_officer"),
        ("丙寅 戊戌 甲午 甲子", "money.peer_rob"),
    ):
        reading = read(pillars)
        assert _natal(reading)[rule].relief
        matches = [s for name, s in _years(reading).items() if name.endswith(rule)]
        assert matches
        assert all(signal.relief == () for signal in matches)


# --- §2.3: 驛馬


@pytest.mark.parametrize(
    ("pillars", "year", "basis", "other_basis"),
    [
        ("丁丑 庚戌 戊申 甲寅", 2028, "day_only", "year_only"),  # 申 of the day → 寅
        ("戊寅 乙丑 乙酉 甲申", 2034, "year_only", "day_only"),  # 寅 of the year → 申
    ],
)
def test_the_travel_horse_follows_the_shensha_setting(
    read: Read, pillars: str, year: int, basis: str, other_basis: str
) -> None:
    name = f"{year} work.travel_horse"
    for setting in ("year_and_day", basis):
        signal = _years(read(pillars, sanhe_shensha_basis=setting))[name]
        assert signal.direction == "neutral"
        assert "shensha.yima.hour" in signal.evidence
        # The clashed branch may be named as well.
        assert set(signal.evidence) <= {"shensha.yima.hour", "pillar.hour.branch"}
    assert name not in _years(read(pillars, sanhe_shensha_basis=other_basis))


def test_a_travel_horse_in_the_month_joins_the_clash_of_the_month(read: Read) -> None:
    # 寅 of the month is the 驛馬 of 子, the day branch; 酉 of the year gives 亥.
    pillars, name = "癸酉 甲寅 甲子 辛未", "2028 work.clash_month"
    joined = _years(read(pillars))
    assert "2028 work.travel_horse" not in joined
    assert set(joined[name].evidence) == {"pillar.month.branch", "shensha.yima.month"}
    plain = _years(read(pillars, sanhe_shensha_basis="year_only"))
    assert "2028 work.travel_horse" not in plain
    assert set(plain[name].evidence) == {"pillar.month.branch"}
    for signal in (joined[name], plain[name]):
        assert (signal.direction, signal.origin) == ("unfavorable", "compiled")


# --- nothing found (data-model §1.3 「沒有依據」)


def test_neutral_signals_are_no_evidence_for_a_topic(read: Read) -> None:
    # `NATAL` lists every `natal.none`; here a style and a startup result stand beside
    # it.
    natal = _natal(read("丙寅 戊戌 甲午 甲子"))
    assert {"work.style.expert", "work.startup", "work.natal.none"} <= set(natal)
    assert natal["work.natal.none"].topic == "work"


@pytest.mark.parametrize(
    ("pillars", "first_year", "topic"),
    [
        # 甲 with 食神 偏財 比肩: no 官殺, 印 or 傷官. 戌 waits for 辰. 寅 and 午 want a
        # 驛馬 in 申, and there is none.
        ("丙寅 戊戌 甲午 甲子", 2026, "work"),
        # 庚 with 正官 正印 正官: no 比劫, 食傷 or 財.
        ("丁亥 己酉 庚申 丁丑", 2026, "money"),
        # 酉 waits for 辰 and 卯; 2025 to 2034 are 巳 to 寅.
        ("丁卯 壬子 己酉 戊辰", 2025, "love"),
    ],
)
def test_ten_years_without_a_topic(
    read: Read, pillars: str, first_year: int, topic: str
) -> None:
    reading = read(pillars, first_year)
    signals = {signal.id: signal for signal in reading.signals}
    nothing = {name for name in signals if name.endswith(".years.none")}
    assert nothing == {f"signal.{topic}.years.none"}
    assert signals[f"signal.{topic}.years.none"].year is None
    assert signals[f"signal.{topic}.years.none"].topic == topic
    assert not [name for name in _years(reading) if f" {topic}." in name]
    assert reading.undetermined == ()


# --- an unknown birth time (§2 「時辰不詳」)


def test_what_is_partial_without_the_hour(read: Read) -> None:
    # 己: 偏印 正財; 七殺 偏財 食神. The known pillars alone, so without the 劫財 of the
    # hour there is no `partner`, no 比劫奪財 and `either` instead of `either_careful`.
    natal = _natal(read("丁卯 壬子 己酉 ?"))
    assert natal["work.startup"].value == "either"
    assert {name: signal.partial for name, signal in natal.items()} == {
        # Compared or counted.
        "work.style.stable": True,
        "work.style.expert": True,
        "work.startup": True,
        "money.pattern": True,
        "health.natal.none": True,
        # Yes or no: what the known pillars show stays.
        "work.talent_blocked": False,  # relieved by 壬
        "money.output_wealth": False,
        "love.day_clash": False,
        # Only the day branch.
        "love.partner_type": False,
        # AMBIGUOUS: the hour could turn `killings` into `both`, but §2 does not count
        # this rule among those that are marked.
        "work.officer_seal": False,
    }


def test_a_rule_that_does_not_match_is_undetermined_without_the_hour(
    read: Read,
) -> None:
    # 甲: 偏印 正印; 正印 劫財 比肩. With the hour 甲子 nothing matches (`NATAL`).
    reading = read("壬子 癸卯 甲寅 ?")
    natal = _natal(reading)
    assert _values(natal) == {
        "work.style.none": "none",
        "work.startup": "unclear",
        "money.pattern": "unclear",
        "love.partner_type": "bijian",
        "health.natal.none": None,
    }
    assert natal["work.style.none"].partial
    # AMBIGUOUS: 「不符合時為無法判定」 taken literally, also where no hour could match
    # (寅 combines only with 亥, so never `day_combine`). Year and month are both known:
    # `early_combine` and `early_clash` do not match, which is no missing data.
    assert _missing(reading) == dict.fromkeys(
        (
            *("work.officer_seal", "work.hurting_officer", "work.mixed_officer"),
            *("work.talent_blocked", "work.years"),
            *("money.output_wealth", "money.peer_rob", "money.years"),
            *("love.day_combine", "love.day_combine_mixed", "love.day_clash"),
            "love.day_friction",
            *("family.child_combine", "family.child_clash", "family.combine_mixed"),
            "family.wealth_breaks_seal",
        ),
        HOUR,
    )


@pytest.mark.parametrize(
    ("pillars", "name", "relief", "is_partial"),
    [
        # 甲: 食神 傷官, 正官 in 酉; 印 only in 子, no 財.
        ("丙子 丁酉 甲寅 ?", "work.hurting_officer", set[str](), True),
        # 己: 傷官 偏財, 正官 in 寅.
        ("庚寅 癸未 己巳 ?", "work.hurting_officer", {"piancai"}, False),
        # 戊: 偏印 比肩, 正財 in 子; the hour brings 七殺 甲.
        ("丙子 戊戌 戊子 ?", "money.peer_rob", set[str](), True),
        ("丙子 戊戌 戊子 甲寅", "money.peer_rob", {"qisha"}, False),
        # 乙: 正官 劫財, 財 in 辰 and 丑.
        ("庚辰 甲申 乙丑 ?", "money.peer_rob", {"zhengguan"}, False),
        # With the hour known, no relief is no missing data.
        ("丙子 丁酉 甲寅 乙亥", "work.hurting_officer", set[str](), False),
    ],
)
def test_no_relief_seen_without_the_hour_is_partial(
    read: Read, pillars: str, name: str, relief: set[str], is_partial: bool
) -> None:
    signal = _natal(read(pillars))[name]
    assert (set(signal.relief), signal.partial) == (relief, is_partial)


def test_wealth_breaks_the_seal_without_the_hour(read: Read) -> None:
    name = "family.wealth_breaks_seal"
    # 甲: 偏印 壬, 偏財 戊 戌 戌. Three are reached; more change nothing.
    reached = read("壬戌 戊申 甲戌 ?")
    assert _natal(reached)[name].partial is False
    assert name not in _missing(reached)
    # 乙: 正印 亥, 正財 戊 戌. The hour 己卯 makes it three.
    below = read("丙申 戊戌 乙亥 ?")
    assert name not in _natal(below)
    assert _missing(below)[name] == HOUR
    # 壬: 丁 丙 午 are three, but the 印 comes only with the hour 辛亥.
    without_seal = read("丁卯 丙午 壬子 ?")
    assert name not in _natal(without_seal)
    assert _missing(without_seal)[name] == HOUR


@pytest.mark.parametrize(
    ("pillars", "level", "is_partial"),
    [
        ("丙申 庚寅 甲申 ?", "clear", False),  # 庚 申 申
        ("戊戌 壬戌 壬辰 ?", "clear", False),  # 戊 戌 戌 辰
        ("辛亥 丁酉 甲辰 ?", "slight", True),  # 辛 酉
        ("辛巳 戊戌 壬戌 ?", "slight", True),  # 戊 戌 戌; the hour 丁未 is the fourth
        ("丁卯 壬子 己酉 ?", None, True),  # 卯
        ("丁卯 壬子 己酉 戊辰", None, False),
    ],
)
def test_health_without_the_hour(
    read: Read, pillars: str, level: str | None, is_partial: bool
) -> None:
    reading = read(pillars)
    (health,) = [signal for signal in reading.signals if signal.topic == "health"]
    name = "natal.none" if level is None else "controlled"
    assert health.id == f"signal.health.{name}"
    assert (health.level, health.partial) == (level, is_partial)
    assert "health.controlled" not in _missing(reading)


def test_the_years_without_the_hour(read: Read) -> None:
    # 庚 with 正官 正印: no year for money, but the stem of the hour is not known.
    reading = read("丁亥 己酉 庚申 ?")
    assert _missing(reading)["money.years"] == HOUR
    assert "signal.money.years.none" not in _ids(reading)
    # 己 with 偏印 正財: as in `YEARS`, without the two years of the 劫財 in the hour.
    reading = read("丁卯 壬子 己酉 ?")
    assert set(_years(reading)) == set(YEARS["丁卯 壬子 己酉 戊辰", 2026]) - {
        "2032 money.peer_rob",
        "2033 money.peer_rob",
    }
    # AMBIGUOUS: the years that were found are sent, and the rest of the ten is still
    # undetermined, as for years out of range (data-model §1.2).
    assert {_missing(reading)["work.years"], _missing(reading)["money.years"]} == {HOUR}


def test_the_love_years_need_only_the_day_branch(read: Read) -> None:
    # AMBIGUOUS (data-model §1.3 「而且沒有缺資料」): the hour is no data of these
    # rules.
    reading = read("丁卯 壬子 己酉 ?", 2025)
    assert "love.years" not in _missing(reading)
    assert "signal.love.years.none" in _ids(reading)


# --- other missing data


def test_an_unknown_day_pillar(bazi_service: BaziService) -> None:
    # Taiwan had summer time on 1979-07-03, so without a birth time and without changing
    # the day at 23:00 the day has two pillars. 己未 year, 庚午 month.
    chart = undated_chart(
        bazi_service,
        (1979, 7, 3),
        timezone=TAIPEI,
        settings=CalendarRuleSettingsInput(late_zi_day=LateZiDay.NO_ADVANCE),
    )
    assert pillars_of(chart) == "己未 庚午 ? ?"
    reading = read_chart(chart, first_year=FIRST_YEAR)
    # 未午 combine whatever the day is; 子 of 2032 clashes with the month.
    assert set(_natal(reading)) == {"family.early_combine"}
    assert set(_years(reading)) == {"2032 work.clash_month"}
    missing = _missing(reading)
    by_day = {
        *("work.officer_seal", "work.hurting_officer", "work.mixed_officer"),
        *("work.talent_blocked", "work.startup", "work.years"),
        *("money.output_wealth", "money.peer_rob", "money.pattern", "money.years"),
        *("love.day_combine", "love.day_combine_mixed", "love.day_clash"),
        *("love.day_friction", "love.partner_type", "love.years"),
        *("family.wealth_breaks_seal", "health.controlled"),
    }
    assert {name for name, reason in missing.items() if reason == DAY} >= by_day
    # The documents name no single item for the five styles.
    assert any(name.startswith("work.style") for name in missing)
    assert {"family.child_combine", "family.child_clash"} <= set(missing)
    assert not {"family.early_combine", "family.early_clash"} & set(missing)


def test_an_unknown_year_pillar(bazi_service: BaziService) -> None:
    # Sydney on lunar new year's day, with that day as the boundary of the year.
    chart = undated_chart(
        bazi_service,
        (2024, 2, 10),
        timezone="Australia/Sydney",
        settings=CalendarRuleSettingsInput(
            late_zi_day=LateZiDay.NO_ADVANCE,
            year_boundary=YearBoundary.LUNAR_NEW_YEAR,
        ),
    )
    assert pillars_of(chart) == "? 丙寅 ? ?"
    reading = read_chart(chart, first_year=FIRST_YEAR)
    assert reading.signals == ()
    missing = _missing(reading)
    for name in ("family.early_combine", "family.early_clash"):
        assert missing[name] == "YEAR_PILLAR_UNDETERMINED"
    assert {f"{topic}.years" for topic in YEAR_TOPICS} <= set(missing)


def test_a_chart_without_liunian(bazi_service: BaziService) -> None:
    chart = chart_of(bazi_service, "丁卯 壬子 己酉 戊辰")
    reason = UndeterminedReason.LICHUN_YEAR_UNDETERMINED
    without = dataclasses.replace(
        chart,
        liunian=None,
        undetermined_fields=(UndeterminedField("/liunian", reason, None),),
    )
    reading = read_chart(without, first_year=FIRST_YEAR)
    assert _natal(reading) == _natal(read_chart(chart, first_year=FIRST_YEAR))
    assert _years(reading) == {}
    assert not [name for name in _ids(reading) if name.endswith(".years.none")]
    assert set(reading.undetermined) == {
        Missing(f"signal.{topic}.years", reason.value) for topic in YEAR_TOPICS
    }


# --- the range of the liunian: birth 1988-05-02 and the first dayun a year later
# (`test_facts.py`), so the tenth ends in 2089, the last year of 002.
# 丁: 傷官 劫財 傷官 in the stems; month 辰, day 巳; no 驛馬 (寅 for 辰, 亥 for 巳).

LAST_CHART: Final = "戊辰 丙辰 丁巳 戊申"


def test_ten_years_that_just_fit(read: Read) -> None:
    # 2080 to 2089 are 庚子 辛丑 壬寅 癸卯 甲辰 乙巳 丙午 丁未 戊申 己酉: 正財 偏財 正官
    # …
    reading = read(LAST_CHART, 2080)
    assert set(_years(reading)) == {
        *("2080 money.output_wealth", "2080 money.peer_rob"),
        *("2081 money.output_wealth", "2081 money.peer_rob"),
        "2082 work.hurting_officer",
        "2088 love.day_combine_mixed",  # 巳申
    }
    assert reading.undetermined == ()


def test_years_out_of_range(read: Read) -> None:
    missing = {Missing(f"signal.{topic}.years", OUT_OF_RANGE) for topic in YEAR_TOPICS}
    # From 2085 the first five years are there. The 財 of 2090 and 2091, the 正官 of
    # 2092, the 戌 of 2090 and the 亥 of 2091 would match, but 002 does not list those
    # years.
    partly = read(LAST_CHART, 2085)
    assert set(_years(partly)) == {"2088 love.day_combine_mixed"}
    assert set(partly.undetermined) == missing
    # One item per topic without a year, and never "nothing found".
    entirely = read(LAST_CHART, 2090)
    assert _years(entirely) == {}
    assert set(entirely.undetermined) == missing
    for reading in (partly, entirely):
        assert not [name for name in _ids(reading) if name.endswith(".years.none")]
        assert _natal(reading) == _natal(read(LAST_CHART))


# --- the caller: candidates and 立春 (`build_fact_sheet`)


def _signals(facts: Iterable[Fact]) -> dict[str, Fact]:
    return {fact.id: fact for fact in facts if fact.category == "signal"}


def _sheet(
    bazi_service: BaziService,
    calendar_service: CalendarService,
    now: dt.datetime,
    pillars: str,
) -> FactSheet:
    return build_fact_sheet(
        result_of(bazi_service, pillars),
        now=now,
        timezone=TAIPEI,
        lichun_at=lichun_of(calendar_service),
    )


def test_both_candidates_get_their_own_signals(
    bazi_service: BaziService, calendar_service: CalendarService
) -> None:
    # 立春 of 2024 falls on this day: 癸卯 乙丑 戊戌 before, 甲辰 丙寅 戊戌 after.
    result = cast(bazi_service, (2024, 2, 4), None)
    assert result.candidates is not None
    assert [pillars_of(candidate.chart) for candidate in result.candidates] == [
        "癸卯 乙丑 戊戌 ?",
        "甲辰 丙寅 戊戌 ?",
    ]
    sheet = build_fact_sheet(
        result, now=WINTER, timezone=TAIPEI, lichun_at=lichun_of(calendar_service)
    )
    signals = _signals(sheet.facts)
    ids = {fact.id for fact in sheet.facts}
    for fact_id, fact in signals.items():
        assert fact.candidate in ("before", "after")
        assert fact_id.startswith(f"{fact.candidate}.signal.")
        evidence = fact.params.get("evidence", ())
        assert isinstance(evidence, tuple)
        assert set(evidence) <= {i for i in ids if i.startswith(f"{fact.candidate}.")}
    # 戌 combines with 卯 and is punished by 丑, and clashes with 辰. 丑未 2027, 寅申
    # 2028. After: 七殺 甲 with 偏印 丙; before there is no 印.
    expected = {
        "before.signal.love.day_combine": "favorable",
        "before.signal.love.day_friction": "unfavorable",
        "before.signal.y2027.work.clash_month": "unfavorable",
        "after.signal.love.day_clash": "unfavorable",
        "after.signal.work.officer_seal": "favorable",
        "after.signal.y2028.work.clash_month": "unfavorable",
    }
    assert {name: signals[name].params["direction"] for name in expected} == expected
    # Each is missing from the other candidate, where the hour leaves it open.
    reasons = {entry.item: entry.reason for entry in sheet.undetermined}
    for item in (
        "after.signal.love.day_combine",
        "after.signal.love.day_friction",
        "before.signal.love.day_clash",
        "before.signal.work.officer_seal",
    ):
        assert item not in signals
        assert reasons[item] == HOUR
    assert "after.signal.y2027.work.clash_month" not in signals
    assert "before.signal.y2028.work.clash_month" not in signals


@pytest.mark.parametrize(
    ("lichun", "leaving", "entering"),
    [
        # 己酉 day with 偏印 丁, 子 month: 乙 (七殺) of 2025, 卯 (clash) of 2035;
        # 午 (clash with the month) of 2026, 辰 (combination) of 2036.
        (2026, "signal.y2025.work.officer_seal", "signal.y2035.love.day_clash"),
        (2027, "signal.y2026.work.clash_month", "signal.y2036.love.day_combine"),
    ],
)
def test_the_ten_years_start_at_lichun(
    bazi_service: BaziService,
    calendar_service: CalendarService,
    lichun: int,
    leaving: str,
    entering: str,
) -> None:
    for now, first_year, present, absent in (
        (LICHUN[lichun] - MINUTE, lichun - 1, leaving, entering),
        (LICHUN[lichun] + MINUTE, lichun, entering, leaving),
    ):
        sheet = _sheet(bazi_service, calendar_service, now, "丁卯 壬子 己酉 戊辰")
        signals = _signals(sheet.facts)
        assert present in signals
        assert absent not in signals
        years = {
            fact.params["year"] for fact in signals.values() if "year" in fact.params
        }
        assert years <= set(range(first_year, first_year + 10))


# --- the same input


def test_the_same_chart_gives_the_same_reading(
    bazi_service: BaziService, read: Read
) -> None:
    for pillars in ("丁卯 壬子 己酉 戊辰", "丁卯 壬子 己酉 ?", LAST_CHART):
        chart = chart_of(bazi_service, pillars)
        first = read_chart(chart, first_year=FIRST_YEAR)
        assert read_chart(chart, first_year=FIRST_YEAR) == first
        result_of.cache_clear()  # and the same birth cast again
        assert read(pillars) == first
