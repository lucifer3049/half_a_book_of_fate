"""T139: `POST /api/v1/bazi/chart` partial & candidate HTTP contracts (US5 #1–#4).

Traceability: FR-004, FR-037–FR-039; SC-008, SC-012; US5 #1–#4, #6; SPEC-001;
data-model §0.2, §2.4, §2.5, §2.22, §2.23, §2.24.

Follows `tests/contract/test_contract_bazi_chart.py`'s `client` and
`response_validator` setup: every 200 body validates strictly against
`BaziChartResponse`, and every 422 error body validates against `ErrorResponse`.

Expected value provenance (never derived from `hbof.bazi`):
- 阿哲 (`1996-06-18` unknown time, Asia/Taipei, male): `li-fa-he-xin.md` §8.1,
  spec US5 #1 & `sexagenary_cases.csv` (`lifa_s8_1_azhe`):
  丙子 (12), 甲午 (30), 丙戌 (22), hour = null; 日主 丙 (2); 月刃格 (`yueren_ge`).
- Grade B (`2024-02-04` 未時, Asia/Taipei, female; US5 #6):
  癸卯 (39), 乙丑 (1), 戊戌 (34), 己未 (55) (五鼠遁 戊日壬子起 -> 未=己未).
- Grade B DST ambiguous hour (`1979-08-15` 辰時, Asia/Taipei, male; T138 BF-17):
  己未 (55), 壬申 (8), 甲寅 (50), hour = null (`HOUR_AMBIGUOUS_UNDER_DST`).
- Candidates (`2024-02-04` unknown time, Asia/Taipei, male; US5 #2):
  - `before_transition`: 癸卯 (39) 乙丑 (1) 戊戌 (34), hour = null.
  - `after_transition`: 甲辰 (40) 丙寅 (2) 戊戌 (34), hour = null.
  - Transition instant (`2024-02-04T08:27:00Z`) read independently from
    `backend/tests/reference/fixtures/solar_terms.csv` via `tests.reference._fixtures`.
  - Its local clock time and offset: Taiwan is at UTC+8 all day, so 08:27Z is 16:27.
- Day pillar undetermined (`1979-08-15` unknown time, Asia/Taipei,
  `late_zi_day = no_advance`, male; US5 #3, SPEC-001; 001 `DST_REQUESTS["b"]`):
  - Year 1979 = `(1979 - 4) % 60 = 55` 己未
    (納音 `tian_shang_huo`, 甲寅旬空子丑 [0, 1]);
  - Month 1979-08-15 (post-立秋 1979-08-08) = 申月, 己年五虎遁丙寅起 -> 壬申 (8)
    (納音 `jian_feng_jin`);
  - Day = null (`DATE_AMBIGUOUS_UNDER_DST`), Hour = null (`HOUR_UNKNOWN`);
  - Dayun (己陰男逆) 10 steps backward from 壬申 (8):
    `[7, 6, 5, 4, 3, 2, 1, 0, 59, 58]`;
  - Liunian starts at 1979 (index 55), each entry `ganzhi.index == (year - 4) % 60`;
  - All `dayun.steps[*].stem_ten_god`, `dayun.steps[*].hidden_stems[*].ten_god`,
    `liunian[*].stem_ten_god` and `liunian[*].hidden_stem_ten_gods[*].ten_god`
    are `null` while `ganzhi` is emitted normally.
- US5 #4 (`CAL_ZI_HOUR_UNSPECIFIED`): 422 `ErrorResponse` passed through verbatim
  from 001 with zero chart fields.

All inputs are synthetic or from published material examples (constitution VII).
"""

from __future__ import annotations

import copy
from collections.abc import Callable
from typing import Any, Final

import pytest
from fastapi.testclient import TestClient

from hbof.bazi.api.schemas import BaziChartResponse
from hbof.calendar import CalendarService
from hbof.main import create_app
from hbof.shared.config import AppSettings, Environment
from hbof.shared.errors import ErrorResponse
from tests.reference._fixtures import solar_terms

Validator = Callable[[type[Any], str | bytes], Any]

CHART_PATH: Final = "/api/v1/bazi/chart"
BIRTH_MOMENT_PATH: Final = "/api/v1/calendar/birth-moment"
CHART_KEYS: Final = frozenset(
    {
        "result_kind",
        "calendar",
        "meta",
        "chart",
        "candidates",
        "window_end_utc_offset",
        "true_solar_time_comparison",
    }
)
SETTINGS: Final = AppSettings(
    env=Environment.DEVELOPMENT, rate_limit_per_minute=10_000, rate_limit_burst=10_000
)

# --- Synthetic / material 001 birth-moment payloads ----------------------------------

AZHE_MOMENT: Final[dict[str, Any]] = {
    "calendar": "gregorian",
    "gregorian_date": {"year": 1996, "month": 6, "day": 18},
    "time": {"precision": "unknown"},
    "timezone": "Asia/Taipei",
}

GRADE_B_WEI_MOMENT: Final[dict[str, Any]] = {
    "calendar": "gregorian",
    "gregorian_date": {"year": 2024, "month": 2, "day": 4},
    "time": {"precision": "shichen", "branch": 7},
    "timezone": "Asia/Taipei",
}

GRADE_B_DST_CHEN_MOMENT: Final[dict[str, Any]] = {
    "calendar": "gregorian",
    "gregorian_date": {"year": 1979, "month": 8, "day": 15},
    "time": {"precision": "shichen", "branch": 4},
    "timezone": "Asia/Taipei",
}

CANDIDATES_LICHUN_MOMENT: Final[dict[str, Any]] = {
    "calendar": "gregorian",
    "gregorian_date": {"year": 2024, "month": 2, "day": 4},
    "time": {"precision": "unknown"},
    "timezone": "Asia/Taipei",
}

# 001 `DST_REQUESTS["b"]`: triggers `DATE_AMBIGUOUS_UNDER_DST` with `day_pillar = null`
# while `year_pillar = 己未 (55)` and `month_pillar = 壬申 (8)` remain determined.
DST_DAY_UNDETERMINED_MOMENT: Final[dict[str, Any]] = {
    "calendar": "gregorian",
    "gregorian_date": {"year": 1979, "month": 8, "day": 15},
    "time": {"precision": "unknown"},
    "timezone": "Asia/Taipei",
    "settings": {"late_zi_day": "no_advance"},
}

ZI_UNSPECIFIED_MOMENTS: Final[dict[str, dict[str, Any]]] = {
    "omitted-zi-part": {
        "calendar": "gregorian",
        "gregorian_date": {"year": 2024, "month": 6, "day": 18},
        "time": {"precision": "shichen", "branch": 0},
        "timezone": "Asia/Taipei",
    },
    "null-zi-part": {
        "calendar": "gregorian",
        "gregorian_date": {"year": 2024, "month": 6, "day": 18},
        "time": {"precision": "shichen", "branch": 0, "zi_part": None},
        "timezone": "Asia/Taipei",
    },
}


@pytest.fixture
def client(calendar_service: CalendarService) -> TestClient:
    return TestClient(create_app(SETTINGS, calendar_service=calendar_service))


def _bazi_body(
    moment: dict[str, Any],
    *,
    gender: str = "male",
    bazi_settings: dict[str, Any] | None = None,
) -> dict[str, Any]:
    body = copy.deepcopy(moment)
    settings = body.pop("settings", None)
    if settings is not None:
        body["calendar_settings"] = settings
    body["gender"] = gender
    if bazi_settings is not None:
        body["bazi_settings"] = bazi_settings
    return body


def _ref_lichun_2024_iso() -> str:
    row = next(r for r in solar_terms() if r.year == 2024 and r.term_code == "lichun")
    assert row.rounding_ambiguous is False
    assert row.rounded_minute_utc is not None
    return row.rounded_minute_utc.strftime("%Y-%m-%dT%H:%M:%SZ")


def _assert_200_contract(
    client: TestClient,
    response_validator: Validator,
    moment: dict[str, Any],
    *,
    gender: str = "male",
    bazi_settings: dict[str, Any] | None = None,
) -> dict[str, Any]:
    cal_resp = client.post(BIRTH_MOMENT_PATH, json=moment)
    assert cal_resp.status_code == 200, cal_resp.text

    response = client.post(
        CHART_PATH,
        json=_bazi_body(moment, gender=gender, bazi_settings=bazi_settings),
    )
    assert response.status_code == 200, response.text
    assert response.headers["content-type"] == "application/json"
    assert response.headers["cache-control"] == "no-store"
    response_validator(BaziChartResponse, response.content)

    body: dict[str, Any] = response.json()
    assert body["calendar"] == cal_resp.json()
    assert body["meta"]["calendar_rule"] == cal_resp.json()["rule"]
    return body


# --- Partial charts: Grade C (阿哲) and Grade B (只知時辰) ----------------------------


def test_partial_azhe_grade_c_matches_contract(
    client: TestClient, response_validator: Validator
) -> None:
    """US5 #1: 阿哲 1996-06-18 unknown time answers 200 and validates against schema."""
    body = _assert_200_contract(client, response_validator, AZHE_MOMENT, gender="male")
    assert body["result_kind"] == "chart"
    assert body["candidates"] is None
    chart = body["chart"]
    assert chart is not None
    assert chart["data_quality_grade"] == "C"
    assert chart["is_partial"] is True
    assert chart["partial_basis"] == ["WITHOUT_HOUR_PILLAR"]

    # US5 #1 literals: 丙子 (12), 甲午 (30), 丙戌 (22), hour = null.
    assert [
        chart["pillars"][p]["ganzhi"]["index"] for p in ("year", "month", "day")
    ] == [12, 30, 22]
    assert chart["pillars"]["hour"] is None
    # T290 (US5 #1): 自坐（胎、死、墓）、柱空亡與第十九輪四項神煞。
    assert [
        chart["pillars"][p]["own_growth_stage"] for p in ("year", "month", "day")
    ] == ["tai", "si", "mu"]
    assert [
        chart["pillars"][p]["pillar_void"]["void_branches"]
        for p in ("year", "month", "day")
    ] == [[8, 9], [4, 5], [6, 7]]
    assert {
        "fuxing_guiren",
        "dexiu_guiren",
        "feiren",
        "liujia_kongwang",
    } <= {hit["code"] for hit in chart["shensha"]["hits"]}
    assert chart["day_master"]["stem"] == 2  # 丙
    assert chart["geju"]["month_order"]["names"] == ["yueren_ge"]
    assert len(chart["dayun"]["steps"]) == 10
    assert chart["liunian"]
    assert any(
        u["path"] == "/pillars/hour" and u["reason"] == "HOUR_PILLAR_UNDETERMINED"
        for u in chart["undetermined_fields"]
    )


def test_partial_grade_b_shichen_four_pillars_matches_contract(
    client: TestClient, response_validator: Validator
) -> None:
    """US5 #6: Grade B (2024-02-04 未時, female) answers 200 and passes contract."""
    body = _assert_200_contract(
        client, response_validator, GRADE_B_WEI_MOMENT, gender="female"
    )
    assert body["result_kind"] == "chart"
    assert body["candidates"] is None
    chart = body["chart"]
    assert chart is not None
    assert chart["data_quality_grade"] == "B"
    assert chart["partial_basis"] == []
    assert [
        chart["pillars"][p]["ganzhi"]["index"] for p in ("year", "month", "day", "hour")
    ] == [39, 1, 34, 55]
    assert chart["day_master"]["stem"] == 4  # 戊
    assert chart["geju"] is not None
    assert len(chart["dayun"]["steps"]) == 10
    assert chart["liunian"]


@pytest.mark.parametrize(
    ("time", "expected"),
    [
        # 01:00 EDT to 03:00 EST: clocks went back at 02:00 (first Sunday of November).
        pytest.param({"precision": "shichen", "branch": 1}, "-05:00", id="shichen"),
        pytest.param({"precision": "unknown"}, "-05:00", id="unknown"),
        pytest.param(
            {"precision": "minute", "hour": 12, "minute": 0}, None, id="exact"
        ),
    ],
)
def test_window_end_offset_matches_contract(
    client: TestClient,
    response_validator: Validator,
    time: dict[str, Any],
    expected: str | None,
) -> None:
    """CODE-001: the top level carries it; the 001 section keeps the first offset."""
    moment = {
        "calendar": "gregorian",
        "gregorian_date": {"year": 2024, "month": 11, "day": 3},
        "time": time,
        "timezone": "America/New_York",
    }
    body = _assert_200_contract(client, response_validator, moment)
    assert set(body) == CHART_KEYS
    assert body["window_end_utc_offset"] == expected
    first_offset = "-05:00" if expected is None else "-04:00"
    assert body["calendar"]["moment"]["utc_offset"] == first_offset
    assert "window_end_utc_offset" not in body["calendar"]["moment"]


def test_partial_grade_b_dst_ambiguous_hour_matches_contract(
    client: TestClient, response_validator: Validator
) -> None:
    """Grade B with DST ambiguous hour (1979-08-15 辰時) answers 200 and validates."""
    body = _assert_200_contract(
        client, response_validator, GRADE_B_DST_CHEN_MOMENT, gender="male"
    )
    assert body["result_kind"] == "chart"
    assert body["candidates"] is None
    chart = body["chart"]
    assert chart is not None
    assert chart["data_quality_grade"] == "B"
    assert chart["is_partial"] is True
    assert chart["partial_basis"] == ["WITHOUT_HOUR_PILLAR"]
    assert [
        chart["pillars"][p]["ganzhi"]["index"] for p in ("year", "month", "day")
    ] == [55, 8, 50]
    assert chart["pillars"]["hour"] is None
    assert any(
        u["path"] == "/pillars/hour"
        and u["reason"] == "HOUR_PILLAR_UNDETERMINED"
        and u["upstream_code"] == "HOUR_AMBIGUOUS_UNDER_DST"
        for u in chart["undetermined_fields"]
    )
    assert chart["xiaoyun"] is None
    assert chart["undetermined_fields"][-1] == {
        "path": "/xiaoyun",
        "reason": "HOUR_PILLAR_UNDETERMINED",
        "upstream_code": "HOUR_AMBIGUOUS_UNDER_DST",
    }


def test_commander_boundary_within_the_window_matches_contract(
    client: TestClient, response_validator: Validator
) -> None:
    """US10 #6: 1988-04-13 亥時, nine days after 清明 at 21:39 (material §19.0.1 Q8)."""
    moment = {
        "calendar": "gregorian",
        "gregorian_date": {"year": 1988, "month": 4, "day": 13},
        "time": {"precision": "shichen", "branch": 11},
        "timezone": "Asia/Taipei",
    }
    chart = _assert_200_contract(client, response_validator, moment)["chart"]
    assert chart["month_commander"]["current"] == [0, 1]
    assert chart["month_commander"]["elapsed_days"] is None
    assert chart["undetermined_fields"][-1] == {
        "path": "/month_commander",
        "reason": "COMMANDER_BOUNDARY_WITHIN_WINDOW",
        "upstream_code": "MINUTE_UNKNOWN",
    }


def test_zhongqi_within_the_window_matches_contract(
    client: TestClient, response_validator: Validator
) -> None:
    """US8 #5: 1996-04-20 寅時; 穀雨 at 03:10 (`zhongqi_1996_guyu_shouxing.csv`)."""
    moment = {
        "calendar": "gregorian",
        "gregorian_date": {"year": 1996, "month": 4, "day": 20},
        "time": {"precision": "shichen", "branch": 2},
        "timezone": "Asia/Taipei",
    }
    chart = _assert_200_contract(client, response_validator, moment)["chart"]
    assert chart["is_partial"] is True
    # The sun signs change at the same 中氣 (FR-079); round 18 comes last.
    assert chart["undetermined_fields"][-2:] == [
        {
            "path": path,
            "reason": "ZHONGQI_WITHIN_WINDOW",
            "upstream_code": "MINUTE_UNKNOWN",
        }
        for path in ("/auxiliary_pillars/palaces", "/sun_signs")
    ]
    assert chart["sun_signs"] == [0, 1]
    auxiliary = chart["auxiliary_pillars"]
    assert auxiliary["palaces"] is None
    candidates = auxiliary["palace_candidates"]
    assert candidates["transition"] == {
        "term_code": "guyu",
        "instant_utc": "1996-04-19T19:10:00Z",
        "clock_local": "1996-04-20T03:10:00+08:00",
        "utc_offset": "+08:00",
    }
    # 己亥 → 戊戌 (material §19.0).
    assert candidates["before_transition"]["ming_gong"]["ganzhi"]["index"] == 35
    assert candidates["after_transition"]["ming_gong"]["ganzhi"]["index"] == 34


# --- Candidate charts (US5 #2) -------------------------------------------------------


def test_candidates_lichun_day_matches_contract(
    client: TestClient, response_validator: Validator
) -> None:
    """US5 #2: 2024-02-04 unknown time answers 200 with two validated candidates."""
    expected_lichun_iso = _ref_lichun_2024_iso()
    assert expected_lichun_iso == "2024-02-04T08:27:00Z"

    body = _assert_200_contract(
        client, response_validator, CANDIDATES_LICHUN_MOMENT, gender="male"
    )
    assert body["result_kind"] == "candidates"
    assert body["chart"] is None
    candidates = body["candidates"]
    assert candidates is not None and len(candidates) == 2
    assert [c["condition"] for c in candidates] == [
        "before_transition",
        "after_transition",
    ]

    for cand in candidates:
        assert cand["transition"] == {
            "term_code": "lichun",
            "instant_utc": expected_lichun_iso,
            "clock_local": "2024-02-04T16:27:00+08:00",
            "utc_offset": "+08:00",
        }
        assert cand["chart"]["geju"] is not None
        assert len(cand["chart"]["dayun"]["steps"]) == 10
        assert cand["chart"]["liunian"]
        assert cand["chart"]["pillars"]["hour"] is None

    before, after = candidates[0]["chart"], candidates[1]["chart"]
    assert [
        before["pillars"][p]["ganzhi"]["index"] for p in ("year", "month", "day")
    ] == [39, 1, 34]
    assert [
        after["pillars"][p]["ganzhi"]["index"] for p in ("year", "month", "day")
    ] == [40, 2, 34]


def test_candidates_transition_after_a_clock_change_matches_contract(
    client: TestClient, response_validator: Validator
) -> None:
    """CODE-001: local clocks read 14:37 EDT, not 13:37 by the day's first offset.

    US clocks went from UTC-5 to UTC-4 at 02:00 on 1993-04-04 (first Sunday of April).
    The 001 calendar section keeps its shape and its start-of-window offset.
    """
    row = next(r for r in solar_terms() if (r.year, r.term_code) == (1993, "qingming"))
    assert row.rounded_minute_utc is not None
    assert row.rounded_minute_utc.isoformat() == "1993-04-04T18:37:00+00:00"
    moment = {
        "calendar": "gregorian",
        "gregorian_date": {"year": 1993, "month": 4, "day": 4},
        "time": {"precision": "unknown"},
        "timezone": "America/New_York",
    }

    body = _assert_200_contract(client, response_validator, moment)

    unchanged = {"term_code": "qingming", "instant_utc": "1993-04-04T18:37:00Z"}
    assert [candidate["transition"] for candidate in body["candidates"]] == [
        {
            **unchanged,
            "clock_local": "1993-04-04T14:37:00-04:00",
            "utc_offset": "-04:00",
        }
    ] * 2
    assert [c["transition"] for c in body["calendar"]["candidates"]] == [unchanged] * 2
    assert body["calendar"]["moment"]["utc_offset"] == "-05:00"


# --- Day pillar undetermined: DATE_AMBIGUOUS_UNDER_DST (US5 #3, SPEC-001) ------------


def test_day_pillar_undetermined_under_dst_matches_contract_and_nulls_ten_gods(
    client: TestClient, response_validator: Validator
) -> None:
    """US5 #3 & SPEC-001: day pillar null nulls Dayun/Liunian ten_gods, keeps ganzhi."""
    body = _assert_200_contract(
        client, response_validator, DST_DAY_UNDETERMINED_MOMENT, gender="male"
    )

    # Confirm 001 indeed flagged DATE_AMBIGUOUS_UNDER_DST with null day_pillar.
    cal_lim_codes = {lim["code"] for lim in body["calendar"]["limitations"]}
    assert "DATE_AMBIGUOUS_UNDER_DST" in cal_lim_codes
    assert body["calendar"]["day_pillar"] is None

    assert body["result_kind"] == "chart"
    assert body["candidates"] is None
    chart = body["chart"]
    assert chart is not None
    assert chart["data_quality_grade"] == "C"
    assert chart["is_partial"] is True
    assert set(chart["partial_basis"]) == {
        "WITHOUT_HOUR_PILLAR",
        "WITHOUT_DAY_MASTER",
    }

    # Year (己未 55) & Month (壬申 8) present; Day & Hour null.
    assert chart["pillars"]["day"] is None
    assert chart["pillars"]["hour"] is None
    year_p = chart["pillars"]["year"]
    month_p = chart["pillars"]["month"]
    assert year_p is not None and month_p is not None
    assert year_p["ganzhi"]["index"] == 55  # 己未
    assert year_p["nayin"]["code"] == "tian_shang_huo"
    assert month_p["ganzhi"]["index"] == 8  # 壬申
    assert month_p["nayin"]["code"] == "jian_feng_jin"
    for pillar in (year_p, month_p):
        assert pillar["stem_ten_god"] is None
        assert pillar["growth_stage"] is None
        assert pillar["growth_stage_evidence"] is None
        assert pillar["in_void"]["day_xun"] is None
        assert pillar["in_void"]["year_xun"] is False
        assert all(h["ten_god"] is None for h in pillar["hidden_stems"])
    # T290 (US5 #3): 日柱不可判定時，已知柱的自坐與柱空亡照常輸出。
    assert year_p["own_growth_stage"] == "guandai"
    assert year_p["pillar_void"] == {"xun_head_index": 50, "void_branches": [0, 1]}
    assert month_p["own_growth_stage"] == "changsheng"
    assert month_p["pillar_void"] == {"xun_head_index": 0, "void_branches": [10, 11]}

    # Day-master-dependent sections are null.
    assert chart["day_master"] is None
    assert chart["day_master_roots"] is None
    assert chart["ten_god_counts"] is None
    assert chart["geju"] is None

    # Non-day-master sections remain computed on (year, month).
    assert chart["five_element_distribution"]["basis_positions"] == ["year", "month"]
    assert chart["relations"]["basis_positions"] == ["year", "month"]
    assert chart["void"] is not None
    assert chart["void"]["day_xun"] is None
    assert chart["void"]["year_xun"]["xun_head_index"] == 50  # 甲寅旬
    assert chart["void"]["year_xun"]["void_branches"] == [0, 1]  # 子、丑

    # US5 #3 & SPEC-001: Dayun keeps direction + ganzhi, nulls all ten_gods.
    dayun = chart["dayun"]
    assert dayun is not None
    assert dayun["direction"] == "backward"  # 己陰男逆
    assert len(dayun["steps"]) == 10
    assert [step["ganzhi"]["index"] for step in dayun["steps"]] == [
        7,
        6,
        5,
        4,
        3,
        2,
        1,
        0,
        59,
        58,
    ]
    for step in dayun["steps"]:
        assert step["stem_ten_god"] is None
        assert step["hidden_stems"]
        assert all(h["ten_god"] is None for h in step["hidden_stems"])

    # US5 #3 & SPEC-001: Liunian keeps ganzhi, nulls all ten_gods.
    liunian = chart["liunian"]
    assert liunian is not None and len(liunian) > 0
    assert liunian[0]["year"] == 1979
    for entry in liunian:
        assert entry["ganzhi"]["index"] == (entry["year"] - 4) % 60
        assert entry["stem_ten_god"] is None
        assert entry["hidden_stem_ten_gods"]
        assert all(h["ten_god"] is None for h in entry["hidden_stem_ten_gods"])

    # Undetermined fields cite DAY_PILLAR_UNDETERMINED with DATE_AMBIGUOUS_UNDER_DST.
    assert any(
        u["path"] == "/pillars/day"
        and u["reason"] == "DAY_PILLAR_UNDETERMINED"
        and u["upstream_code"] == "DATE_AMBIGUOUS_UNDER_DST"
        for u in chart["undetermined_fields"]
    )
    assert any(
        u["path"] == "/day_master"
        and u["reason"] == "DAY_PILLAR_UNDETERMINED"
        and u["upstream_code"] == "DATE_AMBIGUOUS_UNDER_DST"
        for u in chart["undetermined_fields"]
    )


# --- US5 #4: CAL_ZI_HOUR_UNSPECIFIED verbatim passthrough ----------------------------


@pytest.mark.parametrize(
    "case_id",
    list(ZI_UNSPECIFIED_MOMENTS),
)
def test_us5_4_zi_hour_unspecified_passes_through_verbatim(
    client: TestClient, response_validator: Validator, case_id: str
) -> None:
    """US5 #4: CAL_ZI_HOUR_UNSPECIFIED is returned verbatim with no chart fields."""
    moment = ZI_UNSPECIFIED_MOMENTS[case_id]
    cal_resp = client.post(BIRTH_MOMENT_PATH, json=moment)
    assert cal_resp.status_code == 422, cal_resp.text
    cal_error = cal_resp.json()["error"]
    assert cal_error["code"] == "CAL_ZI_HOUR_UNSPECIFIED"

    response = client.post(CHART_PATH, json=_bazi_body(moment, gender="male"))
    assert response.status_code == 422, response.text
    assert response.headers["cache-control"] == "no-store"
    parsed = response_validator(ErrorResponse, response.content)
    assert parsed.error.code.value == "CAL_ZI_HOUR_UNSPECIFIED"

    raw: dict[str, Any] = response.json()
    assert set(raw.keys()) == {"error"}
    assert not (set(raw.keys()) & CHART_KEYS)
    assert raw["error"]["code"] == cal_error["code"]
    assert raw["error"]["details"] == cal_error["details"]
    for forbidden in ("2024-06-18", "Asia/Taipei", "male"):
        assert forbidden not in response.text
