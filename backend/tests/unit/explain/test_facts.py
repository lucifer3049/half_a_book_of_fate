"""T011: the fact sheet of full, partial and candidate charts.

FR-003, FR-008, FR-030; SC-004, SC-005; data-model §1.1, §1.2. Expected values:

- 立春: Central Weather Administration (`cwa_solar_terms_2026_2028.csv`).
- Dayun of the 1988-05-02 15:02 birth: counted by hand from 立夏 1988-05-05 15:02 in
  `solar_terms.csv`. Three days are one year, so the first step starts 1989-05-02 15:00
  and the k-th ten years later each; month pillar 丙辰, forward, hence 丁巳, 戊午, …
"""

from __future__ import annotations

import datetime as dt
import re
from collections.abc import Callable
from typing import Final

import pytest

from hbof.bazi import BaziChart, BaziService, ShenshaCode
from hbof.calendar import CalendarService
from hbof.explain.domain.facts import (
    Fact,
    FactSheet,
    build_fact_sheet,
    lichun_of,
)
from hbof.explain.domain.labels import (
    CONG_LABELS,
    NOW_REASONS,
    TERMS,
    UNDETERMINED_REASONS,
)
from tests.reference._fixtures import official_terms
from tests.unit.explain._charts import TAIPEI, cast

LICHUN: Final = {
    row.year: row.instant_utc
    for row in official_terms("cwa_solar_terms_2026_2028.csv")
    if row.term_code == "lichun"
}
MINUTE: Final = dt.timedelta(minutes=1)
WINTER: Final = dt.datetime(2026, 12, 25, 4, tzinfo=dt.UTC)

type Build = Callable[..., FactSheet]


@pytest.fixture(scope="module")
def build(bazi_service: BaziService, calendar_service: CalendarService) -> Build:
    def _build(now: dt.datetime = WINTER, **birth: object) -> FactSheet:
        return build_fact_sheet(
            cast(bazi_service, **birth),  # type: ignore[arg-type]
            now=now,
            timezone=TAIPEI,
            lichun_at=lichun_of(calendar_service),
        )

    return _build


def _taipei(text: str) -> dt.datetime:
    return dt.datetime.fromisoformat(f"{text}+08:00")


def _by_id(sheet: FactSheet) -> dict[str, Fact]:
    return {fact.id: fact for fact in sheet.facts}


def _luck(sheet: FactSheet, fact_id: str) -> tuple[object, object] | None:
    fact = _by_id(sheet).get(fact_id)
    return None if fact is None else (fact.params["stem"], fact.params["branch"])


def _reasons(sheet: FactSheet) -> dict[str, str]:
    return {entry.item: entry.reason for entry in sheet.undetermined}


# --- 今年 (立春) ---------------------------------------------------------------


@pytest.mark.parametrize("year", [2026, 2027, 2028])
def test_the_year_changes_at_lichun(build: Build, year: int) -> None:
    before = _by_id(build(LICHUN[year] - MINUTE))
    after = _by_id(build(LICHUN[year]))
    assert before["liunian.current"].params["year"] == year - 1
    assert before["liunian.next"].params["year"] == year
    assert after["liunian.current"].params["year"] == year
    assert after["liunian.next"].params["year"] == year + 1


@pytest.mark.parametrize(
    ("now", "current", "is_before_lichun"),
    [
        ("2026-12-31T23:59", 2026, False),
        ("2027-01-01T00:00", 2026, True),
        ("2027-01-20T12:00", 2026, True),
        ("2027-02-04T09:45", 2026, True),
        ("2027-02-04T09:46", 2027, False),
    ],
)
def test_new_year_to_lichun(
    build: Build, now: str, current: int, is_before_lichun: bool
) -> None:
    sheet = build(_taipei(now))
    assert _by_id(sheet)["liunian.current"].params["year"] == current
    assert sheet.is_before_lichun is is_before_lichun
    assert sheet.reference_date == dt.date.fromisoformat(now[:10])


def test_the_pillars_of_2026_and_2027(build: Build) -> None:
    sheet = build(_taipei("2027-01-20T12:00"))
    assert _luck(sheet, "liunian.current") == (2, 6)  # 丙午
    assert _luck(sheet, "liunian.next") == (3, 7)  # 丁未


# --- 目前的大運 ----------------------------------------------------------------


@pytest.mark.parametrize(
    ("now", "current", "following"),
    [
        ("2026-12-25T12:00", (6, 8), (7, 9)),  # step 4 庚申, 辛酉
        ("2029-05-02T14:59", (6, 8), (7, 9)),
        ("2029-05-02T15:00", (7, 9), (8, 10)),  # step 5 辛酉, 壬戌
        ("1989-05-02T14:59", None, (3, 5)),  # not started; step 1 丁巳
        ("1989-05-02T15:00", (3, 5), (4, 6)),
        ("2089-05-02T14:59", (2, 2), None),  # step 10 丙寅
        ("2089-05-02T15:00", None, None),
    ],
)
def test_current_dayun(
    build: Build,
    now: str,
    current: tuple[int, int] | None,
    following: tuple[int, int] | None,
) -> None:
    sheet = build(_taipei(now))
    assert _luck(sheet, "dayun.current") == current
    assert _luck(sheet, "dayun.next") == following


def test_before_the_first_and_after_the_tenth_dayun(build: Build) -> None:
    early = _reasons(build(_taipei("1989-05-02T14:59")))
    assert early["dayun.current"] == "DAYUN_NOT_STARTED"
    assert "dayun.next" not in early
    late = _reasons(build(_taipei("2095-06-01T00:00")))
    assert late["dayun.current"] == late["dayun.next"] == "DAYUN_OUT_OF_RANGE"
    assert late["liunian.current"] == late["liunian.next"] == "LIUNIAN_OUT_OF_RANGE"


def test_an_undetermined_change_lists_both_possibilities(build: Build) -> None:
    # Without a birth time the change into step 5 spans months around 2029-05-02.
    sheet = build(_taipei("2029-05-02T15:00"), time=None)
    facts = _by_id(sheet)
    assert "dayun.current" not in facts
    assert _luck(sheet, "dayun.current.not_yet_changed") == (6, 8)
    assert _luck(sheet, "dayun.current.already_changed") == (7, 9)
    assert _luck(sheet, "dayun.next.not_yet_changed") == (7, 9)
    assert _luck(sheet, "dayun.next.already_changed") == (8, 10)
    assert _reasons(sheet)["dayun.current"] == "JIAOYUN_INSTANT_NOT_UNIQUE"


def test_the_dayun_uses_the_clock_of_the_chart(build: Build) -> None:
    # 07:00Z is 15:00 in Taipei.
    assert _luck(build(dt.datetime(2029, 5, 2, 7, tzinfo=dt.UTC)), "dayun.current") == (
        7,
        9,
    )


def test_the_same_step_as_the_segments_of_002(
    bazi_service: BaziService, build: Build
) -> None:
    chart = cast(bazi_service, time=None).chart
    assert chart is not None and chart.liunian is not None and chart.dayun is not None
    for entry in chart.liunian:
        for segment in entry.segments:
            sheet = build(
                segment.start.replace(tzinfo=dt.timezone(dt.timedelta(hours=8))),
                time=None,
            )
            steps = {
                (step.ganzhi.stem, step.ganzhi.branch)
                for attribution in segment.attributions
                for step in chart.dayun.steps
                if step.step == attribution.attribution.step
            }
            current = {
                (fact.params["stem"], fact.params["branch"])
                for fact in sheet.facts
                if fact.id.startswith("dayun.current")
            }
            assert current == steps, segment.start


# --- content ----------------------------------------------------------------


def test_facts_equal_the_chart(bazi_service: BaziService, build: Build) -> None:
    chart = cast(bazi_service).chart
    assert chart is not None
    facts = _by_id(build())
    for position in ("year", "month", "day", "hour"):
        detail = getattr(chart.pillars, position)
        stem = facts[f"pillar.{position}.stem"].params
        assert (stem["stem"], stem["ten_god"]) == (
            detail.ganzhi.stem,
            detail.stem_ten_god,
        )
        assert (
            facts[f"pillar.{position}.branch"].params["branch"] == detail.ganzhi.branch
        )
        assert facts[f"pillar.{position}.nayin"].params["nayin"] == detail.nayin.code
        hidden = [f for f in facts if f.startswith(f"pillar.{position}.hidden.")]
        assert len(hidden) == len(detail.hidden_stems)
    assert {
        (fact.params["shensha"], fact.params["pillar"])
        for fact in facts.values()
        if fact.category == "shensha"
    } == {(hit.code, hit.position) for hit in chart.shensha.hits}
    assert sum(fact.category == "relation" for fact in facts.values()) == len(
        chart.relations.items
    ) + len(chart.fuyin_marks)


def _all_births() -> list[tuple[tuple[int, int, int], tuple[int, int]]]:
    return [
        ((1950 + 5 * i, 1 + 7 * i % 12, 2 + i), (5 * i % 24, 20)) for i in range(16)
    ]


@pytest.mark.parametrize(("date", "time"), _all_births())
def test_ids_and_codes_are_well_formed(
    build: Build, date: tuple[int, int, int], time: tuple[int, int]
) -> None:
    sheet = build(date=date, time=time)
    ids = [fact.id for fact in sheet.facts]
    assert len(set(ids)) == len(ids) > 20
    for fact in sheet.facts:
        assert re.fullmatch(r"[a-z0-9_.]{1,60}", fact.id), fact.id
        assert fact.terms <= set(TERMS)
        if fact.category == "shensha":
            assert fact.params["shensha"] in set(ShenshaCode)
    reasons = {entry.reason for entry in sheet.undetermined}
    assert reasons <= set(UNDETERMINED_REASONS) | set(NOW_REASONS)


def test_geju_facts_say_whether_they_are_candidates(build: Build) -> None:
    seen: set[object] = set()
    for date, time in _all_births():
        for fact in build(date=date, time=time).facts:
            if fact.category == "geju":
                seen.add(fact.params["is_candidate"])
                is_candidate = fact.id.startswith("geju.candidate.")
                assert fact.params["is_candidate"] is is_candidate
                assert fact.params.get("label", "true_cong_candidate") in CONG_LABELS
    assert seen == {True, False}


def test_partial_chart(build: Build) -> None:
    sheet = build(time=None)
    assert not any("hour" in fact.id for fact in sheet.facts)
    assert _reasons(sheet)["pillar.hour"] == "HOUR_PILLAR_UNDETERMINED"


def test_candidates_never_mix(bazi_service: BaziService, build: Build) -> None:
    birth = {"date": (2024, 2, 4), "time": None}
    result = cast(bazi_service, (2024, 2, 4), None)
    assert result.candidates is not None
    sheet = build(**birth)
    for fact in [*sheet.facts]:
        assert fact.candidate in ("before", "after")
        assert fact.id.startswith(f"{fact.candidate}.")
    for entry in sheet.undetermined:
        assert entry.item.startswith(f"{entry.candidate}.")
    for prefix, candidate in zip(("before", "after"), result.candidates, strict=True):
        chart: BaziChart = candidate.chart
        assert chart.pillars.month is not None
        assert _luck_stem(sheet, f"{prefix}.pillar.month.stem") == (
            chart.pillars.month.ganzhi.stem
        )
    # 癸卯年乙丑月 before, 甲辰年丙寅月 after.
    assert _luck_stem(sheet, "before.pillar.month.stem") == 1
    assert _luck_stem(sheet, "after.pillar.month.stem") == 2


def _luck_stem(sheet: FactSheet, fact_id: str) -> object:
    return _by_id(sheet)[fact_id].params["stem"]


def test_no_birth_data_in_the_sheet(build: Build) -> None:
    for birth in ({}, {"time": None}, {"date": (2024, 2, 4), "time": None}):
        sheet = build(**birth)
        text = repr((sheet.facts, sheet.undetermined))
        assert not re.search(r"\d{4}-\d{2}|\d{1,2}:\d{2}|datetime|Asia|\+08|male", text)
        dated = [fact for fact in sheet.facts if "year" in fact.params]
        # A reading names its own year, one of the ten from this one on (T059).
        of_readings = {f.params["year"] for f in dated if f.category == "signal"}
        assert of_readings <= set(range(2026, 2036))
        years = {f.params["year"] for f in dated if f.category != "signal"}
        assert years == {2026, 2027}
        found = {int(year) for year in re.findall(r"\b(?:19|20)\d{2}\b", text)}
        assert found == years | of_readings
