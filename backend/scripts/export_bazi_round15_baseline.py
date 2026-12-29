"""Freeze the round-15 BaZi output as a regression baseline (R-24; SC-023; T191).

Charts 534 inputs with the backend of commit `c364dec`, the last one before the four
auxiliary pillars: the 520 inputs of `bazi_cases_shouxing.csv` (SC-003) and the 14
inputs of `export_bazi_ui_fixtures.py`. For each it stores an id, the request body and
the SHA-256 of the normalised response in
`tests/integration/baselines/bazi_round15_baseline.json`.

The baseline is the system's own output: it only shows that existing fields did not
change and is never evidence that they are correct (constitution V), so it is kept apart
from the independent tables in `tests/reference/fixtures/`.

It can be made once. The script refuses to run when the baseline exists, when
`backend/src/` differs from `c364dec` in any way (committed, staged, unstaged or
untracked), or when the imported `hbof` is not the one in `backend/src/`.

`normalised_response` is shared with `tests/integration/test_bazi_round15_baseline.py`,
which hashes the current output the same way.

Usage (in `backend/`): `uv run --no-sync python scripts/export_bazi_round15_baseline.py`
(`HBOF_EPHEMERIS_PATH`, default `.cache/ephemeris/de440s.bsp`).
"""

from __future__ import annotations

import csv
import hashlib
import json
import os
import shutil
import subprocess
from collections.abc import Iterator, Mapping
from datetime import datetime
from pathlib import Path
from typing import Any, Final

import hbof
from hbof.bazi import BaziService, build_bazi_service
from hbof.bazi.api.schemas import BaziChartRequest, serialize_bazi_chart_result
from hbof.calendar.api.router import build_service
from hbof.shared.config import AppSettings, Environment

BACKEND_DIR: Final = Path(__file__).resolve().parents[1]
SOURCE_DIR: Final = BACKEND_DIR / "src"
TESTS_DIR: Final = BACKEND_DIR / "tests"
SHOUXING_CASES: Final = TESTS_DIR / "reference" / "fixtures" / "bazi_cases_shouxing.csv"
BASELINE: Final = TESTS_DIR / "integration" / "baselines" / "bazi_round15_baseline.json"
DEFAULT_EPHEMERIS: Final = BACKEND_DIR / ".cache" / "ephemeris" / "de440s.bsp"

BASELINE_COMMIT: Final = "c364dec"
BASELINE_SCHEMA: Final = "bazi-round15-baseline@1"

# What rounds 16, 18 and 19 add to a chart, with everything below each field.
_NEW_CHART_FIELDS: Final = (
    "auxiliary_pillars",
    "zodiac_branch",
    "sun_signs",
    "seasonal_states",
    "month_commander",
    "xiaoyun",
)
_NEW_PILLAR_FIELDS: Final = ("own_growth_stage", "pillar_void")
_NEW_SETTINGS: Final = (
    "palace_month_change",
    "tai_yuan_method",
    "zodiac_year_boundary",
    "seasonal_earth_months",
    "month_commander_method",
)
_VERSION_FIELDS: Final = (
    "bazi_rule_version",
    "material_version",
    "bazi_version_summary_code",
)
# The ten extended Shensha of round 19 (R-41) and the one of round 24 (R-48).
_NEW_SHENSHA_CODES: Final = frozenset(
    {
        "fuxing_guiren",
        "dexiu_guiren",
        "feiren",
        "taiji_guiren",
        "liujia_kongwang",
        "hongyan_sha",
        "tianguan_guiren",
        "bazhuan_ri",
        "goujiao_sha",
        "liue",
        "zaisha",
    }
)


# --- Normalisation (R-24) -------------------------------------------------------------


def _is_new(pointer: str) -> bool:
    return pointer.split("/")[1] in _NEW_CHART_FIELDS


def _normalise_chart(chart: dict[str, Any]) -> None:
    for name in _NEW_CHART_FIELDS:
        chart.pop(name, None)
    for pillar in chart["pillars"].values():
        if pillar is not None:
            for name in _NEW_PILLAR_FIELDS:
                pillar.pop(name, None)
    chart["shensha"]["hits"] = [
        hit for hit in chart["shensha"]["hits"] if hit["code"] not in _NEW_SHENSHA_CODES
    ]
    # Before round 20, a ten god that does not occur was called hidden only when its
    # element has a root. This hides the value in the response: check that first (R-42).
    if chart["ten_god_counts"] is not None:
        for item in chart["ten_god_counts"]["items"]:
            if item["count"] == 0:
                item["is_hidden_only"] = bool(item["roots"])
    chart["undetermined_fields"] = [
        item for item in chart["undetermined_fields"] if not _is_new(item["path"])
    ]
    # By definition "any undetermined field", so it follows the filtered list.
    chart["is_partial"] = bool(chart["undetermined_fields"])
    for extension in chart["boundary_flag_extensions"]:
        extension["bazi_affected_fields"] = [
            pointer
            for pointer in extension["bazi_affected_fields"]
            if not _is_new(pointer)
        ]


def normalised_response(payload: bytes) -> str:
    """The response without what rounds 16, 18, 19 and 24 add or re-version.

    The one value that round 20 changed is put back: `is_hidden_only` of a ten god that
    does not occur (R-42).

    Compact JSON. Key and list order are kept, so a reordered field or entry changes
    the text.
    """
    body: dict[str, Any] = json.loads(payload)
    body.pop("true_solar_time_comparison", None)
    meta = body["meta"]
    for name in _VERSION_FIELDS:
        del meta[name]
    for name in _NEW_SETTINGS:
        meta["settings_applied"].pop(name, None)
    # Round 18 changed the only value of this fixed setting; any other value stays.
    if meta["settings_applied"]["xiaoyun"] == "after_hour_pillar":
        meta["settings_applied"]["xiaoyun"] = "not_shown"
    if body["chart"] is not None:
        _normalise_chart(body["chart"])
    for candidate in body["candidates"] or ():
        _normalise_chart(candidate["chart"])
    return json.dumps(body, ensure_ascii=False, separators=(",", ":"))


def response_digest(payload: bytes) -> str:
    return hashlib.sha256(normalised_response(payload).encode("utf-8")).hexdigest()


# --- Inputs ---------------------------------------------------------------------------


def _shouxing_body(row: Mapping[str, str]) -> dict[str, Any]:
    clock = datetime.fromisoformat(row["local_datetime"])
    return {
        "calendar": "gregorian",
        "gregorian_date": {
            "year": clock.year,
            "month": clock.month,
            "day": clock.day,
        },
        "time": {"precision": "minute", "hour": clock.hour, "minute": clock.minute},
        "timezone": row["timezone"],
        "gender": row["gender"],
        "calendar_settings": {
            "late_zi_day": row["late_zi_day"],
            "late_zi_hour_stem_basis": row["late_zi_hour_stem_basis"],
        },
    }


def _inputs() -> Iterator[tuple[str, Mapping[str, Any]]]:
    # Imported here: the test loads this module by path, without `scripts` on sys.path.
    from export_bazi_ui_fixtures import SCENARIOS

    with SHOUXING_CASES.open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            yield f"shouxing/{row['case_id']}", _shouxing_body(row)
    for scenario in SCENARIOS:
        yield f"ui/{scenario.case_id}", scenario.body


# --- Guards ---------------------------------------------------------------------------


def _git(*args: str) -> str:
    git = shutil.which("git")
    if git is None:
        raise SystemExit("git is required to check the backend source")
    completed = subprocess.run(  # noqa: S603
        [git, *args], cwd=BACKEND_DIR, check=True, capture_output=True, text=True
    )
    return completed.stdout.strip()


def _refuse_unless_first_run_on_baseline_source() -> None:
    if BASELINE.exists():
        raise SystemExit(f"refused: {BASELINE.name} exists and is made only once")
    changed = _git("diff", "--name-only", BASELINE_COMMIT, "--", "src")
    untracked = _git("ls-files", "--others", "--exclude-standard", "--", "src")
    if changed or untracked:
        raise SystemExit(
            f"refused: backend/src differs from {BASELINE_COMMIT}:\n"
            + "\n".join(filter(None, (changed, untracked)))
        )
    imported = Path(hbof.__file__ or "").resolve()
    if not imported.is_relative_to(SOURCE_DIR):
        raise SystemExit(f"refused: hbof is imported from {imported}")


# --- Export ---------------------------------------------------------------------------


def _service() -> BaziService:
    ephemeris = Path(os.environ.get("HBOF_EPHEMERIS_PATH") or DEFAULT_EPHEMERIS)
    settings = AppSettings(env=Environment.DEVELOPMENT, ephemeris_path=ephemeris)
    return build_bazi_service(build_service(settings))


def chart_payload(service: BaziService, body: Mapping[str, Any]) -> bytes:
    request = BaziChartRequest.model_validate_json(json.dumps(body))
    return serialize_bazi_chart_result(service.chart(request.to_domain()))


def main() -> int:
    _refuse_unless_first_run_on_baseline_source()
    service = _service()
    document = {
        "schema": BASELINE_SCHEMA,
        "commit": BASELINE_COMMIT,
        "purpose": "regression snapshot of the system's own output; not a reference",
        "cases": [
            {
                "id": case_id,
                "request": body,
                "sha256": response_digest(chart_payload(service, body)),
            }
            for case_id, body in _inputs()
        ],
    }
    text = json.dumps(document, ensure_ascii=False, indent=1) + "\n"
    BASELINE.write_bytes(text.encode("utf-8"))
    print(f"wrote {BASELINE} ({len(document['cases'])} cases)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
