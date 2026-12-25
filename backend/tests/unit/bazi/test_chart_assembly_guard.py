"""T143: `assemble_bazi_chart` assembles partial and candidate charts (US5).

Traceability: FR-034, FR-037–FR-039; SC-007; research R-06, R-07; data-model §0.2,
§1.15, §1.16, §2.4, §2.5, §2.24, §2.25; owner rulings of 2026-12-22. Replaces the T107
entry guard, which raised `NotImplementedError` for everything but one complete grade-A
chart; that §18.1 chart stays as the positive control.

Checked here is what assembly itself decides: the result envelope, `is_partial` and
`partial_basis`, how `undetermined_fields` is put together, and that contradictory
input fails loud. Pillar-caused items are covered by `test_undetermined.py`, candidate
pillars and sub-windows by `test_candidates.py`, and flag extensions by
`tests/reference/test_bazi_material_cases.py` (T138).

Calendar results come from the real 001 service. Expected values are data-model
literals, or worked out by hand from `tests/reference/fixtures/solar_terms.csv`; never
from `hbof.bazi`. Synthetic inputs only.
"""

from __future__ import annotations

import dataclasses
from datetime import UTC, datetime, timedelta
from typing import Any, Final

import pytest

from hbof.bazi.api import schemas
from hbof.bazi.domain.chart import assemble_bazi_chart
from hbof.bazi.domain.codes import Gender, SegmentStatus
from hbof.bazi.domain.models import BaziChart, BaziChartResult
from hbof.bazi.domain.settings import DEFAULT_BAZI_SETTINGS
from hbof.calendar import (
    BirthMomentInput,
    CalendarResult,
    CalendarRuleSettingsInput,
    CalendarService,
    GregorianDateParts,
    JieInterval,
    LunarDateParts,
    MinuteTime,
    MomentInstant,
    ShichenTime,
    UnknownTime,
)

DEMO: Final = BirthMomentInput(
    calendar="gregorian",
    gregorian_date=GregorianDateParts(1990, 5, 15),
    time=MinuteTime(hour=10, minute=30),
    timezone="Asia/Taipei",
)
GRADE_B: Final = dataclasses.replace(DEMO, time=ShichenTime(branch=5))
GRADE_C: Final = dataclasses.replace(DEMO, time=UnknownTime())
GRADE_D: Final = BirthMomentInput(
    calendar="lunar",
    lunar_date=LunarDateParts(2025, 6, True, 8),
    time=UnknownTime(),
    timezone="Asia/Taipei",
)
# Taiwan DST: the civil day covers two standard dates, and `no_advance` keeps both.
NO_DAY_PILLAR: Final = BirthMomentInput(
    calendar="gregorian",
    gregorian_date=GregorianDateParts(1979, 8, 15),
    time=UnknownTime(),
    timezone="Asia/Taipei",
    settings=CalendarRuleSettingsInput(late_zi_day="no_advance"),
)
# The same in Sydney on a lunar new year's day, with that day as the year boundary.
NO_YEAR_PILLAR: Final = BirthMomentInput(
    calendar="gregorian",
    gregorian_date=GregorianDateParts(2024, 2, 10),
    time=UnknownTime(),
    timezone="Australia/Sydney",
    settings=CalendarRuleSettingsInput(
        year_boundary="lunar_new_year", late_zi_day="no_advance"
    ),
)
# 2024-02-04 with unknown time holds the 立春 handover: candidate sets.
CANDIDATES: Final = BirthMomentInput(
    calendar="gregorian",
    gregorian_date=GregorianDateParts(2024, 2, 4),
    time=UnknownTime(),
    timezone="Asia/Taipei",
)
# 辰時 across the 2000 寒露 handover (07:38 local): grade-B candidates.
GRADE_B_CANDIDATES: Final = dataclasses.replace(
    CANDIDATES,
    gregorian_date=GregorianDateParts(2000, 10, 8),
    time=ShichenTime(branch=4),
)
# 2038-02-04 is both the lunar new year and 立春 (05:04 local). Only the minutes before
# 立春 cover two standard dates, so only that candidate has no year pillar; 001 gives
# one day pillar for the whole day, so both lack it.
CANDIDATES_NO_YEAR: Final = dataclasses.replace(
    NO_YEAR_PILLAR, gregorian_date=GregorianDateParts(2038, 2, 4)
)

NO_HOUR: Final = ("WITHOUT_HOUR_PILLAR",)
NO_HOUR_DAY: Final = (*NO_HOUR, "WITHOUT_DAY_MASTER")
NO_HOUR_DAY_YEAR: Final = (*NO_HOUR_DAY, "WITHOUT_YEAR_PILLAR")
#: Input and the `partial_basis` of each resulting chart (§1.16: hour, day, year).
CHARTS: Final[dict[str, tuple[BirthMomentInput, tuple[tuple[str, ...], ...]]]] = {
    "grade-a": (DEMO, ((),)),
    "grade-b": (GRADE_B, ((),)),
    "grade-c": (GRADE_C, (NO_HOUR,)),
    "grade-d": (GRADE_D, (NO_HOUR,)),
    "no-day": (NO_DAY_PILLAR, (NO_HOUR_DAY,)),
    "no-year": (NO_YEAR_PILLAR, (NO_HOUR_DAY_YEAR,)),
    "candidates": (CANDIDATES, (NO_HOUR, NO_HOUR)),
    "candidates-no-year": (CANDIDATES_NO_YEAR, (NO_HOUR_DAY_YEAR, NO_HOUR_DAY)),
}
DST_DATE: Final = "DATE_AMBIGUOUS_UNDER_DST"


def _assemble(
    calendar_service: CalendarService,
    moment: BirthMomentInput,
    result: CalendarResult | None = None,
    instants: tuple[MomentInstant, ...] | None = None,
) -> BaziChartResult:
    return assemble_bazi_chart(
        calendar_result=result or calendar_service.resolve_birth_moment(moment),
        moment=moment,
        instants=(
            calendar_service.moment_instants(moment) if instants is None else instants
        ),
        gender=Gender.MALE,
        settings=DEFAULT_BAZI_SETTINGS,
        jie_interval_at=calendar_service.jie_interval_at,
    )


def charts_of(result: BaziChartResult) -> tuple[BaziChart, ...]:
    """The single chart, or both candidates with no chart at the top level (SC-007)."""
    if result.candidates is None:
        assert result.result_kind == "chart"
        assert result.chart is not None
        return (result.chart,)
    assert result.result_kind == "candidates"
    assert result.chart is None
    return tuple(candidate.chart for candidate in result.candidates)


def chart_document(chart: BaziChart) -> dict[str, Any]:
    """The chart as its API document, the root of every pointer (§0.2, §2.26)."""
    return schemas.BaziChart.from_domain(chart).model_dump(mode="json", by_alias=True)


def resolve_pointer(document: Any, pointer: str) -> Any:
    """RFC 6901 lookup; a null ancestor or an unknown member fails."""
    root, *tokens = pointer.split("/")
    assert root == "" and tokens, pointer
    for token in tokens:
        assert document is not None, (pointer, token)
        document = document[int(token) if isinstance(document, list) else token]
    return document


def test_grade_a_single_chart_is_assembled(calendar_service: CalendarService) -> None:
    result = _assemble(calendar_service, DEMO)
    assert result.result_kind == "chart"


@pytest.mark.parametrize("name", CHARTS)
def test_partial_basis_and_is_partial(
    calendar_service: CalendarService, name: str
) -> None:
    """`partial_basis` names the missing pillars; `is_partial` means a non-empty list.

    Four grade-B pillars still leave 歸屬未定 segments: partial, with an empty
    `partial_basis` (§2.5).
    """
    moment, expected = CHARTS[name]
    charts = charts_of(_assemble(calendar_service, moment))
    assert [chart.partial_basis for chart in charts] == list(expected)
    for chart in charts:
        assert chart.is_partial is bool(chart.undetermined_fields)
        assert chart.is_partial is (chart.data_quality_grade != "A")


@pytest.mark.parametrize("name", [name for name in CHARTS if name != "grade-a"])
def test_undetermined_paths_are_unique_and_resolve(
    calendar_service: CalendarService, name: str
) -> None:
    """§2.25: one entry per path, each resolving in its own chart."""
    moment, _ = CHARTS[name]
    for chart in charts_of(_assemble(calendar_service, moment)):
        paths = [field.path for field in chart.undetermined_fields]
        assert paths
        assert len(set(paths)) == len(paths)
        document = chart_document(chart)
        for path in paths:
            resolve_pointer(document, path)


@pytest.mark.parametrize(
    ("moment", "first_jiaoyun", "upstream_code"),
    [
        # Forward to 芒種 1990-06-05T22:46Z: 1997-08-24 08:00 to 09-03 05:00, listed
        # from 1990.
        pytest.param(GRADE_B, (((7, 1),),), "MINUTE_UNKNOWN", id="grade-b"),
        # The same 芒種: 1997-06-19 21:00 to 10-18 20:00.
        pytest.param(GRADE_C, (((7, 1),),), "HOUR_UNKNOWN", id="grade-c"),
        # Backward to 小暑 2025-07-06T20:05Z: 2033-11-10 14:00 to 2034-03-11 11:00,
        # listed from 2025.
        pytest.param(GRADE_D, (((8, 1), (9, 0)),), "HOUR_UNKNOWN", id="grade-d"),
        # Backward to 小寒 2024-01-05T20:49Z: 2033-09-09 22:00 to 12-02 18:00, listed
        # from 2023. Forward to 驚蟄 2024-03-05T02:23Z: 2033-11-26 23:00 to
        # 2034-01-03 08:00, listed from 2024.
        pytest.param(
            CANDIDATES, (((10, 1),), ((9, 1), (10, 0))), "HOUR_UNKNOWN", id="candidates"
        ),
        # Forward to 寒露 2000-10-07T23:38Z: 2000-10-08 09:00 to 10-11 11:00; to 立冬
        # 2000-11-07T02:48Z: 2010-10-17 10:00 to 10-24 03:00. Both from 2000.
        pytest.param(
            GRADE_B_CANDIDATES,
            (((0, 1),), ((10, 1),)),
            "MINUTE_UNKNOWN",
            id="grade-b-candidates",
        ),
    ],
)
def test_each_undetermined_segment_is_listed_once(
    calendar_service: CalendarService,
    moment: BirthMomentInput,
    first_jiaoyun: tuple[tuple[tuple[int, int], ...], ...],
    upstream_code: str,
) -> None:
    """§0.2, §2.25: `/liunian/{i}/segments/{j}` with the segment's own reason.

    `first_jiaoyun` holds, per chart, the (i, j) of the 歸屬未定 segments around the
    first jiaoyun. The jiaoyun of step k is 10(k-1) years later and the end of step 10
    is 100 years later (FR-030), so the same positions recur every ten entries.
    """
    charts = charts_of(_assemble(calendar_service, moment))
    for chart, positions in zip(charts, first_jiaoyun, strict=True):
        expected = {
            f"/liunian/{i + 10 * decade}/segments/{j}": (
                "JIAOYUN_INSTANT_NOT_UNIQUE" if decade < 10 else "DAYUN_END_NOT_UNIQUE"
            )
            for decade in range(11)
            for i, j in positions
        }
        assert chart.liunian is not None
        assert {
            f"/liunian/{i}/segments/{j}": segment.undetermined_reason
            for i, entry in enumerate(chart.liunian)
            for j, segment in enumerate(entry.segments)
            if segment.status is SegmentStatus.UNDETERMINED
        } == expected
        listed = [
            (field.path, field.reason, field.upstream_code)
            for field in chart.undetermined_fields
            if "/segments/" in field.path
        ]
        assert sorted(listed) == sorted(
            (path, reason, upstream_code) for path, reason in expected.items()
        )


def test_undetermined_year_pillar_leaves_no_timeline(
    calendar_service: CalendarService,
) -> None:
    """FR-028, §2.25: no year pillar, no direction; both take the year pillar's code.

    With neither a day master nor a timeline the whole list is short enough to write
    out: 丙寅 is the only pillar, and 寅 hides three stems.
    """
    (chart,) = charts_of(_assemble(calendar_service, NO_YEAR_PILLAR))
    assert (chart.dayun, chart.liunian) == (None, None)
    listed: dict[tuple[str, str | None], set[str]] = {}
    for field in chart.undetermined_fields:
        listed.setdefault((field.reason, field.upstream_code), set()).add(field.path)
    assert listed == {
        ("YEAR_PILLAR_UNDETERMINED", DST_DATE): {
            "/pillars/year",
            "/pillars/month/in_void/year_xun",
            "/void/year_xun",
        },
        ("DAY_PILLAR_UNDETERMINED", DST_DATE): {
            "/pillars/month/stem_ten_god",
            "/pillars/month/hidden_stems/0/ten_god",
            "/pillars/month/hidden_stems/1/ten_god",
            "/pillars/month/hidden_stems/2/ten_god",
            "/pillars/month/growth_stage",
            "/pillars/month/growth_stage_evidence",
            "/pillars/month/in_void/day_xun",
            "/pillars/day",
            "/day_master",
            "/day_master_roots",
            "/ten_god_counts",
            "/void/day_xun",
            "/geju",
            "/auxiliary_pillars/tai_xi",
        },
        ("HOUR_PILLAR_UNDETERMINED", "HOUR_UNKNOWN"): {
            "/pillars/hour",
            "/auxiliary_pillars/palaces",
            "/xiaoyun",
        },
        ("DIRECTION_UNDETERMINED", DST_DATE): {"/dayun", "/liunian"},
    }


def test_only_the_candidate_without_a_year_pillar_lacks_a_timeline(
    calendar_service: CalendarService,
) -> None:
    """§2.24, §2.25: each candidate's list is relative to its own chart."""
    before, after = charts_of(_assemble(calendar_service, CANDIDATES_NO_YEAR))
    assert (before.dayun, before.liunian) == (None, None)
    assert after.dayun is not None
    assert after.liunian is not None
    missing = {
        "/pillars/year": ("YEAR_PILLAR_UNDETERMINED", DST_DATE),
        "/dayun": ("DIRECTION_UNDETERMINED", DST_DATE),
        "/liunian": ("DIRECTION_UNDETERMINED", DST_DATE),
    }
    before_fields = {
        field.path: (field.reason, field.upstream_code)
        for field in before.undetermined_fields
    }
    assert before_fields.items() >= missing.items()
    assert missing.keys().isdisjoint(field.path for field in after.undetermined_fields)


def _timeline_items(chart: BaziChart) -> list[tuple[str, str, str | None]]:
    return [
        (field.path, field.reason, field.upstream_code)
        for field in chart.undetermined_fields
        if field.path.startswith(("/dayun", "/liunian"))
    ]


def test_undetermined_lichun_year_leaves_only_the_liunian_null(
    calendar_service: CalendarService,
) -> None:
    """§2.25, R-09: only the start year of the Liunian needs the 立春-boundary pillar.

    立春 is a 節, so 001 always splits such a window into candidates that each have
    one; it is taken out by hand here.
    """
    result = calendar_service.resolve_birth_moment(GRADE_C)
    by_boundary = dataclasses.replace(result.year_pillar_by_boundary, lichun=None)
    (chart,) = charts_of(
        _assemble(
            calendar_service,
            GRADE_C,
            dataclasses.replace(result, year_pillar_by_boundary=by_boundary),
        )
    )
    assert chart.dayun is not None
    assert chart.liunian is None
    assert _timeline_items(chart) == [("/liunian", "LICHUN_YEAR_UNDETERMINED", None)]


def test_two_target_jie_in_one_window_leave_no_timeline(
    calendar_service: CalendarService,
) -> None:
    """FR-039, §2.25: no bound is guessed, and no 001 limitation is to blame.

    001 splits such a window into candidates, so the lookup is bent here. 庚 year,
    male runs forward: to 芒種 before local noon and, as the lookup then answers for
    a month later, to 小暑 from noon on.
    """
    noon = datetime(1990, 5, 15, 4, tzinfo=UTC)

    def jie_interval_at(when: datetime) -> JieInterval:
        return calendar_service.jie_interval_at(
            when if when < noon else when + timedelta(days=31)
        )

    (chart,) = charts_of(
        assemble_bazi_chart(
            calendar_result=calendar_service.resolve_birth_moment(GRADE_C),
            moment=GRADE_C,
            instants=calendar_service.moment_instants(GRADE_C),
            gender=Gender.MALE,
            settings=DEFAULT_BAZI_SETTINGS,
            jie_interval_at=jie_interval_at,
        )
    )
    assert (chart.dayun, chart.liunian) == (None, None)
    assert _timeline_items(chart) == [
        ("/dayun", "JIE_UNDETERMINED", None),
        ("/liunian", "JIE_UNDETERMINED", None),
    ]


@pytest.mark.parametrize("name", ["grade-c", "no-year", "candidates"])
def test_window_without_minutes_fails_loud(
    calendar_service: CalendarService, name: str
) -> None:
    """Also without a year pillar, where no timeline would ever read the minutes."""
    moment, _ = CHARTS[name]
    with pytest.raises(ValueError):
        _assemble(calendar_service, moment, instants=())


def test_missing_month_pillar_without_candidates_fails_loud(
    calendar_service: CalendarService,
) -> None:
    """001 always splits a window across a 節 into candidates, so this is a defect."""
    result = calendar_service.resolve_birth_moment(GRADE_C)
    assert result.candidates == ()
    with pytest.raises(ValueError):
        _assemble(
            calendar_service, GRADE_C, dataclasses.replace(result, month_pillar=None)
        )
