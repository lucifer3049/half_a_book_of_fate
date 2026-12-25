"""Export the BaZi UI fixtures for the frontend component tests (R-18).

Tasks T110, T145, T159, T206 and T268.

Each scenario is charted by the real `BaziService` (the same `BaziChartRequest`
conversion and `serialize_bazi_chart_result` serializer as the HTTP endpoint) and
written to `frontend/tests/fixtures/<name>.json`. `tests/integration/
test_bazi_ui_fixtures_drift.py` re-runs `export_chart_fixtures` in memory and requires
the committed files to match byte for byte.

Inputs are material or synthetic cases only (FR-052, constitution VII); each scenario
names the literal case it copies (in `backend/tests/reference/bazi_material_cases.py`,
or in the drift test for T206 and T268), and the drift test checks the copy field by
field.

Output format is deterministic and matches what Prettier (frontend `.prettierrc`:
`printWidth` 100, two-space indent) leaves unchanged, so `pnpm format:check` passes
on the generated files:

- object keys keep the serializer's (contract) order; non-empty objects are always
  expanded, one property per line;
- an array is printed on one line when it fits in 100 columns, otherwise one element
  per line (an array of numbers is filled line by line, as Prettier does); an array of
  two or more objects or arrays that each have two or more entries always breaks;
- UTF-8 without BOM, LF line endings, exactly one trailing newline.

The hand-written error responses in `frontend/tests/fixtures/errors/` are not produced
here.

Usage (in `backend/`): `uv run python scripts/export_bazi_ui_fixtures.py`
(`--ephemeris PATH` or `HBOF_EPHEMERIS_PATH`, default `.cache/ephemeris/de440s.bsp`).
"""

from __future__ import annotations

import argparse
import json
import os
import unicodedata
from collections.abc import Mapping, Sequence, Sized
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Final, cast

from hbof.bazi import BaziService, build_bazi_service
from hbof.bazi.api.schemas import BaziChartRequest, serialize_bazi_chart_result
from hbof.calendar.api.router import build_service
from hbof.shared.config import AppSettings, Environment

BACKEND_DIR: Final = Path(__file__).resolve().parents[1]
FIXTURE_DIR: Final = BACKEND_DIR.parent / "frontend" / "tests" / "fixtures"
DEFAULT_EPHEMERIS: Final = BACKEND_DIR / ".cache" / "ephemeris" / "de440s.bsp"
EPHEMERIS_ENV: Final = "HBOF_EPHEMERIS_PATH"

PRINT_WIDTH: Final = 100
INDENT: Final = "  "


@dataclass(frozen=True, slots=True)
class Scenario:
    """One exported chart: file name, source case id and the request body."""

    file_name: str
    case_id: str
    body: Mapping[str, Any]


_DEMO_INPUT: Final[Mapping[str, Any]] = {
    "calendar": "gregorian",
    "gregorian_date": {"year": 1990, "month": 5, "day": 15},
    "time": {"precision": "minute", "hour": 10, "minute": 30},
    "timezone": "Asia/Taipei",
    "gender": "male",
}

TAICHUNG_LONGITUDE: Final = 120.68


def _taichung_body(
    date: tuple[int, int, int], time: Mapping[str, Any]
) -> Mapping[str, Any]:
    """What the form sends for a man born in Taichung: time zone and longitude."""
    year, month, day = date
    return {
        "calendar": "gregorian",
        "gregorian_date": {"year": year, "month": month, "day": day},
        "time": time,
        "timezone": "Asia/Taipei",
        "longitude": TAICHUNG_LONGITUDE,
        "gender": "male",
    }


def _minute(hour: int, minute: int) -> Mapping[str, Any]:
    return {"precision": "minute", "hour": hour, "minute": minute}


SCENARIOS: Final[tuple[Scenario, ...]] = (
    # Material §18.1 demo chart with default settings (spec US1 #1, US4 #1).
    Scenario("bazi-18-1-default.json", "material-18.1-demo", _DEMO_INPUT),
    # Spec US2 #10 / US4 #11: §18.1 with the extended set and 童子煞 on.
    Scenario(
        "bazi-18-1-extended-tongzi.json",
        "spec-us2-10",
        {
            **_DEMO_INPUT,
            "bazi_settings": {"shensha_set": "extended", "tongzi_sha": "on"},
        },
    ),
    # Material §19 case 3: 2024-02-10 23:30 Asia/Taipei, late Zi hour (晚子時).
    Scenario(
        "bazi-late-zi-2024-02-10.json",
        "material-19-case-3",
        {
            "calendar": "gregorian",
            "gregorian_date": {"year": 2024, "month": 2, "day": 10},
            "time": {"precision": "minute", "hour": 23, "minute": 30},
            "timezone": "Asia/Taipei",
            "gender": "male",
        },
    ),
    # Spec US6 #17 synthetic chart 甲子 己巳 丙子 己丑 (undetermined main follower);
    # synthetic wall-clock input of tasks T094 (UTC).
    Scenario(
        "bazi-us6-17-undetermined-main.json",
        "spec-us6-17",
        {
            "calendar": "gregorian",
            "gregorian_date": {"year": 2044, "month": 5, "day": 27},
            "time": {"precision": "minute", "hour": 2, "minute": 0},
            "timezone": "UTC",
            "gender": "male",
        },
    ),
    # Spec US5 #1, material li-fa-he-xin §8.1 (阿哲): unknown time, no hour pillar.
    Scenario(
        "bazi-us5-1-hour-unknown.json",
        "spec-us5-1",
        {
            "calendar": "gregorian",
            "gregorian_date": {"year": 1996, "month": 6, "day": 18},
            "time": {"precision": "unknown"},
            "timezone": "Asia/Taipei",
            "gender": "male",
        },
    ),
    # Spec US5 #2: unknown time on the 2024 立春 day, two candidate charts.
    Scenario(
        "bazi-us5-2-lichun-candidates.json",
        "spec-us5-2",
        {
            "calendar": "gregorian",
            "gregorian_date": {"year": 2024, "month": 2, "day": 4},
            "time": {"precision": "unknown"},
            "timezone": "Asia/Taipei",
            "gender": "male",
        },
    ),
    # CODE-001, synthetic input: US clocks go forward at 02:00 on the 1993 清明 day, so
    # the transition (14:37, UTC-4) is not at the offset the day starts with (UTC-5).
    Scenario(
        "bazi-us5-2-clock-change-candidates.json",
        "spec-us5-2-clock-change",
        {
            "calendar": "gregorian",
            "gregorian_date": {"year": 1993, "month": 4, "day": 4},
            "time": {"precision": "unknown"},
            "timezone": "America/New_York",
            "gender": "male",
        },
    ),
    # Spec US5 #3, synthetic input: under Taiwan's DST the civil day covers two standard
    # dates and `no_advance` keeps both, so the day pillar is undetermined.
    Scenario(
        "bazi-us5-3-day-undetermined.json",
        "spec-us5-3-day-undetermined",
        {
            "calendar": "gregorian",
            "gregorian_date": {"year": 1979, "month": 8, "day": 15},
            "time": {"precision": "unknown"},
            "timezone": "Asia/Taipei",
            "gender": "male",
            "calendar_settings": {"late_zi_day": "no_advance"},
        },
    ),
    # Spec US5 #3 and the ruling of 2026-12-22, synthetic input: the same in Sydney on
    # the lunar new year's day, which is also the year boundary; only the month pillar
    # is left.
    Scenario(
        "bazi-us5-3-month-pillar-only.json",
        "spec-us5-3-month-pillar-only",
        {
            "calendar": "gregorian",
            "gregorian_date": {"year": 2024, "month": 2, "day": 10},
            "time": {"precision": "unknown"},
            "timezone": "Australia/Sydney",
            "gender": "male",
            "calendar_settings": {
                "late_zi_day": "no_advance",
                "year_boundary": "lunar_new_year",
            },
        },
    ),
    # Spec US5 #6: only the hour branch 未 is known, Qiyun by the shichen method; four
    # pillars, but the Jiaoyun instants are not unique.
    Scenario(
        "bazi-us5-6-shichen-only.json",
        "spec-us5-6",
        {
            "calendar": "gregorian",
            "gregorian_date": {"year": 2024, "month": 2, "day": 4},
            "time": {"precision": "shichen", "branch": 7},
            "timezone": "Asia/Taipei",
            "gender": "female",
            "bazi_settings": {"qiyun_conversion": "shichen"},
        },
    ),
    # Spec US7 #9: after the 2025 lunar new year, before 立春 (year boundaries differ).
    Scenario(
        "bazi-us7-9-year-boundary.json",
        "spec-us7-9",
        {
            "calendar": "gregorian",
            "gregorian_date": {"year": 2025, "month": 1, "day": 30},
            "time": {"precision": "minute", "hour": 12, "minute": 0},
            "timezone": "Asia/Taipei",
            "gender": "male",
        },
    ),
    # Spec US7 #9, second part: the same input with the lunar new year boundary.
    Scenario(
        "bazi-us7-9-lunar-new-year.json",
        "spec-us7-9-lunar-new-year",
        {
            "calendar": "gregorian",
            "gregorian_date": {"year": 2025, "month": 1, "day": 30},
            "time": {"precision": "minute", "hour": 12, "minute": 0},
            "timezone": "Asia/Taipei",
            "gender": "male",
            "calendar_settings": {"year_boundary": "lunar_new_year"},
        },
    ),
    # Spec US7 #4: §18.1 with the book hidden stem order (巳 丙戊庚).
    Scenario(
        "bazi-us7-4-hidden-stem-book.json",
        "spec-us7-4",
        {**_DEMO_INPUT, "bazi_settings": {"hidden_stem_order": "book"}},
    ),
    # Spec US7 #2: 乙 day master (material §19 case 3 input), Yangren by 帝旺說.
    Scenario(
        "bazi-us7-2-yangren-diwang.json",
        "spec-us7-2-diwang",
        {
            "calendar": "gregorian",
            "gregorian_date": {"year": 2024, "month": 2, "day": 10},
            "time": {"precision": "minute", "hour": 23, "minute": 30},
            "timezone": "Asia/Taipei",
            "gender": "male",
            "bazi_settings": {"yangren_method": "diwang"},
        },
    ),
    # Material §19.0 P1 (US8 #1): the four auxiliary pillars.
    Scenario(
        "bazi-us8-1-auxiliary-p1.json",
        "material-19.0-p1",
        _taichung_body((1988, 4, 25), _minute(6, 30)),
    ),
    # Spec US9 #3: true solar time moves the hour pillar only.
    Scenario(
        "bazi-us9-3-true-solar-hour.json",
        "spec-us9-3-hour",
        _taichung_body((1988, 4, 25), _minute(6, 58)),
    ),
    # Spec US9 #3: across midnight, early and late Zi of the same day; no pillar moves.
    Scenario(
        "bazi-us9-3-true-solar-midnight.json",
        "spec-us9-3-midnight",
        _taichung_body((1990, 2, 11), _minute(0, 5)),
    ),
    # Spec US9 #3: across 23:00, the day and hour pillars move.
    Scenario(
        "bazi-us9-3-true-solar-day.json",
        "spec-us9-3-day",
        _taichung_body((1990, 11, 3), _minute(22, 50)),
    ),
    # Spec US9 #3: Taiwan's summer time, so the uncorrected side is not the wall clock.
    Scenario(
        "bazi-us9-3-true-solar-summer-time.json",
        "spec-us9-3-summer-time",
        _taichung_body((1979, 9, 20), _minute(7, 56)),
    ),
    # Spec US8 #2: five minutes before 穀雨 (1996-04-19T19:10Z).
    Scenario(
        "bazi-us8-2-near-zhongqi.json",
        "spec-us8-2-near-zhongqi",
        _taichung_body((1996, 4, 20), _minute(3, 5)),
    ),
    # Spec US8 #4: only the hour branch 寅 is known and 穀雨 falls inside it.
    Scenario(
        "bazi-us8-4-zhongqi-in-window.json",
        "spec-us8-4-zhongqi-in-window",
        _taichung_body((1996, 4, 20), {"precision": "shichen", "branch": 2}),
    ),
    # FR-058: 正官 and 正印 appear neither in the stems nor in the hidden stems.
    Scenario(
        "bazi-fr058-absent-ten-gods.json",
        "fr-058-absent-ten-gods",
        _taichung_body((2002, 3, 22), _minute(15, 30)),
    ),
    # Spec US10 #6: 穀雨 falls inside the hour branch 寅, so there are two sun signs.
    Scenario(
        "bazi-us10-6-zhongqi-in-window.json",
        "spec-us10-6-zhongqi-in-window",
        _taichung_body((1988, 4, 20), {"precision": "shichen", "branch": 2}),
    ),
    # Spec US10 #6: the month commander changes inside the hour branch 亥.
    Scenario(
        "bazi-us10-6-commander-in-window.json",
        "spec-us10-6-commander-in-window",
        _taichung_body((1988, 4, 13), {"precision": "shichen", "branch": 11}),
    ),
    # Spec US2 #15: 甲子 癸酉 甲寅 庚午, nine of the ten round 19 Shensha.
    Scenario(
        "bazi-us2-15-extended-shensha.json",
        "spec-us2-15",
        {
            **_DEMO_INPUT,
            "gregorian_date": {"year": 1984, "month": 9, "day": 17},
            "time": _minute(12, 0),
        },
    ),
    # Spec US2 #16: the same day at 未, 天官貴人 from both the year and the day stem.
    Scenario(
        "bazi-us2-16-tianguan.json",
        "spec-us2-16",
        {
            **_DEMO_INPUT,
            "gregorian_date": {"year": 1984, "month": 9, "day": 17},
            "time": _minute(14, 0),
        },
    ),
    # Spec US7 #3: §18.1 with self-seat Shensha counted as hits.
    Scenario(
        "bazi-us7-3-self-seat-include.json",
        "spec-us7-3",
        {**_DEMO_INPUT, "bazi_settings": {"shensha_self_seat": "include"}},
    ),
    # Spec US2 #1: §18.1 with the core set.
    Scenario(
        "bazi-us2-1-core-shensha.json",
        "spec-us2-1",
        {**_DEMO_INPUT, "bazi_settings": {"shensha_set": "core"}},
    ),
)


# --- Prettier-compatible JSON -------------------------------------------------------


def _width(text: str) -> int:
    return sum(2 if unicodedata.east_asian_width(ch) in "WF" else 1 for ch in text)


def _scalar(value: Any) -> str:
    if isinstance(value, float) and ("e" in repr(value) or "n" in repr(value)):
        # Prettier rewrites exponents; such values never occur in a chart response.
        raise ValueError(f"unsupported float for fixture output: {value!r}")
    return json.dumps(value, ensure_ascii=False)


def _is_number(value: Any) -> bool:
    return isinstance(value, int | float) and not isinstance(value, bool)


def _flat(value: Any) -> str | None:
    """Single-line form, or None when the value must break (non-empty object)."""
    if isinstance(value, dict):
        return "{}" if not value else None
    if isinstance(value, list):
        parts = [_flat(item) for item in cast(list[Any], value)]
        if any(part is None for part in parts):
            return None
        return "[" + ", ".join(part for part in parts if part is not None) + "]"
    return _scalar(value)


def _must_break(items: Sequence[Any]) -> bool:
    if len(items) < 2:
        return False
    first_type: type = type(cast(object, items[0]))
    return all(_is_multi_entry(item, first_type) for item in items)


def _is_multi_entry(item: object, first_type: type) -> bool:
    """An object or array with more than one entry, of the same kind as the first."""
    return (
        type(item) is first_type
        and isinstance(item, dict | list)
        and len(cast(Sized, item)) > 1
    )


def _render(value: Any, level: int, head: int, tail: int) -> str:
    """Render `value` whose first line already holds `head` columns.

    `tail` is the number of columns printed right after the value on its last line
    (a separating comma).
    """
    inner = INDENT * (level + 1)
    closing = INDENT * level
    if isinstance(value, dict):
        if not value:
            return "{}"
        lines: list[str] = []
        entries = list(cast(dict[str, Any], value).items())
        for index, (key, item) in enumerate(entries):
            prefix = f"{inner}{json.dumps(key, ensure_ascii=False)}: "
            comma = "," if index < len(entries) - 1 else ""
            body = _render(item, level + 1, _width(prefix), len(comma))
            lines.append(f"{prefix}{body}{comma}")
        return "{\n" + "\n".join(lines) + "\n" + closing + "}"
    if isinstance(value, list):
        items = cast(list[Any], value)
        if not items:
            return "[]"
        flat = _flat(items)
        if (
            flat is not None
            and not _must_break(items)
            and head + _width(flat) + tail <= PRINT_WIDTH
        ):
            return flat
        if len(items) > 1 and all(_is_number(item) for item in items):
            return _fill(items, inner, closing)
        lines = []
        for index, item in enumerate(items):
            comma = "," if index < len(items) - 1 else ""
            body = _render(item, level + 1, _width(inner), len(comma))
            lines.append(f"{inner}{body}{comma}")
        return "[\n" + "\n".join(lines) + "\n" + closing + "]"
    return _scalar(value)


def _fill(items: Sequence[Any], inner: str, closing: str) -> str:
    lines: list[str] = []
    current = ""
    for index, item in enumerate(items):
        text = _scalar(item) + ("," if index < len(items) - 1 else "")
        if not current:
            current = inner + text
        elif _width(current) + 1 + _width(text) <= PRINT_WIDTH:
            current = f"{current} {text}"
        else:
            lines.append(current)
            current = inner + text
    lines.append(current)
    return "[\n" + "\n".join(lines) + "\n" + closing + "]"


def format_fixture(document: Any) -> bytes:
    """Deterministic, Prettier-stable JSON bytes with one trailing newline."""
    return (_render(document, 0, 0, 0) + "\n").encode("utf-8")


# --- Export -------------------------------------------------------------------------


def export_chart_fixtures(service: BaziService) -> dict[str, bytes]:
    """Chart every scenario and return `{file name: fixture bytes}` (sorted keys)."""
    exported: dict[str, bytes] = {}
    for scenario in SCENARIOS:
        request = BaziChartRequest.model_validate_json(json.dumps(scenario.body))
        payload = serialize_bazi_chart_result(service.chart(request.to_domain()))
        exported[scenario.file_name] = format_fixture(json.loads(payload))
    return dict(sorted(exported.items()))


def _service(ephemeris: Path) -> BaziService:
    settings = AppSettings(env=Environment.DEVELOPMENT, ephemeris_path=ephemeris)
    return build_bazi_service(build_service(settings))


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument(
        "--ephemeris",
        type=Path,
        default=Path(os.environ.get(EPHEMERIS_ENV) or DEFAULT_EPHEMERIS),
        help=f"DE440s file (default: ${EPHEMERIS_ENV} or {DEFAULT_EPHEMERIS})",
    )
    parser.add_argument(
        "--out", type=Path, default=FIXTURE_DIR, help="output directory"
    )
    args = parser.parse_args(argv)
    out: Path = args.out
    out.mkdir(parents=True, exist_ok=True)
    for name, content in export_chart_fixtures(_service(args.ephemeris)).items():
        (out / name).write_bytes(content)
        print(f"wrote {out / name} ({len(content)} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
