"""Every literal BaZi reference case carries complete provenance (tasks T040; FR-052).

Structural self-check of `bazi_material_cases.py` (no Red required, tasks T041):

* case ids are unique and every required field is filled in;
* provenance names an existing repository file, a section and a version; material
  cases cite material version 2.11.0, the `version` at the top of the material file;
* the literal inputs and expectations of `BAZI_MATERIAL_CASES` appear verbatim in the
  cited source file, so a hand-edited literal fails here (the UI fixture drift test
  checks those of `BAZI_UI_INCOMPLETE_CASES`, T145);
* no case structure has a field that could hold real personal data (FR-052).
"""

from __future__ import annotations

import dataclasses
import re
from functools import cache
from pathlib import Path
from typing import Final

import pytest

from tests.reference.bazi_material_cases import (
    BAZI_MATERIAL_CASES,
    BAZI_MATERIAL_FILE,
    BAZI_MATERIAL_VERSION,
    BAZI_UI_INCOMPLETE_CASES,
    BaziMaterialCase,
    BaziUiIncompleteCase,
    HiddenStemLiteral,
    PillarLiteral,
    Provenance,
    SourceKind,
)

REPO_ROOT: Final = Path(__file__).resolve().parents[3]
BIRTH_LOCAL: Final = re.compile(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}")
BIRTH_DATE: Final = re.compile(r"\d{4}-\d{2}-\d{2}")
GANZHI: Final = re.compile(r"[甲乙丙丁戊己庚辛壬癸][子丑寅卯辰巳午未申酉戌亥]")
GENDERS: Final = frozenset({"男", "女"})
PILLAR_POSITIONS: Final = ("年", "月", "日", "時")
PII_FIELD_MARKERS: Final = (
    "name",
    "姓名",
    "名字",
    "email",
    "mail",
    "phone",
    "mobile",
    "tel",
    "address",
    "地址",
    "birthplace",
    "birth_place",
    "id_number",
    "national_id",
    "user",
    "ip_",
)
CASE_TYPES: Final = (
    BaziMaterialCase,
    BaziUiIncompleteCase,
    Provenance,
    PillarLiteral,
    HiddenStemLiteral,
)


@cache
def _source_text(source_file: str) -> str:
    return (REPO_ROOT / source_file).read_text(encoding="utf-8")


def _ids() -> list[str]:
    return [case.case_id for case in BAZI_MATERIAL_CASES]


def test_cases_are_an_immutable_tuple_of_frozen_records() -> None:
    assert isinstance(BAZI_MATERIAL_CASES, tuple)
    assert BAZI_MATERIAL_CASES, "no BaZi reference case"
    for case_type in CASE_TYPES:
        params = getattr(case_type, "__dataclass_params__", None)
        assert params is not None and params.frozen, case_type.__name__


def test_case_ids_are_unique() -> None:
    ids = [*_ids(), *(case.case_id for case in BAZI_UI_INCOMPLETE_CASES)]
    duplicates = sorted({case_id for case_id in ids if ids.count(case_id) > 1})
    assert duplicates == [], f"duplicate case ids: {duplicates}"


def test_no_field_can_hold_personal_data() -> None:
    offending = [
        f"{case_type.__name__}.{field.name}"
        for case_type in CASE_TYPES
        for field in dataclasses.fields(case_type)
        if any(marker in field.name.lower() for marker in PII_FIELD_MARKERS)
    ]
    assert offending == [], f"fields that could hold personal data: {offending}"


@pytest.mark.parametrize("case", BAZI_MATERIAL_CASES, ids=_ids())
def test_required_fields_are_complete(case: BaziMaterialCase) -> None:
    assert case.case_id.strip()
    assert BIRTH_LOCAL.fullmatch(case.birth_local), case.birth_local
    assert case.timezone.strip()
    assert case.gender in GENDERS
    assert len(case.expected_pillars) == 4
    for pillar in case.expected_pillars:
        assert GANZHI.fullmatch(pillar), pillar
    assert case.verification_point.strip()
    for key, value in (*case.bazi_settings, *case.calendar_settings):
        assert key.strip()
        assert value.strip()
    if case.expected_pillar_details:
        positions = tuple(p.position for p in case.expected_pillar_details)
        assert positions == PILLAR_POSITIONS
        ganzhi = tuple(p.ganzhi for p in case.expected_pillar_details)
        assert ganzhi == case.expected_pillars
        for pillar in case.expected_pillar_details:
            assert pillar.stem_ten_god.strip()
            assert pillar.hidden_stems
            assert all(
                h.stem.strip() and h.ten_god.strip() for h in pillar.hidden_stems
            )
            assert pillar.growth_stage.strip()
            assert pillar.nayin.strip()
            assert pillar.own_growth_stage.strip()
            assert len(pillar.pillar_void) == 2


@pytest.mark.parametrize("case", BAZI_UI_INCOMPLETE_CASES, ids=lambda c: c.case_id)
def test_incomplete_case_fields_are_complete(case: BaziUiIncompleteCase) -> None:
    assert case.case_id.strip()
    assert BIRTH_DATE.fullmatch(case.birth_date), case.birth_date
    assert case.time_precision in {"unknown", "shichen"}
    assert (case.shichen_branch is not None) == (case.time_precision == "shichen")
    assert case.timezone.strip()
    assert case.gender in GENDERS
    assert len(case.expected_pillars) in {1, 2}
    for pillars in case.expected_pillars:
        assert len(pillars) == 4
        for pillar in pillars:
            assert pillar is None or GANZHI.fullmatch(pillar), pillar
    for key, value in (*case.bazi_settings, *case.calendar_settings):
        assert key.strip()
        assert value.strip()


@pytest.mark.parametrize(
    "case",
    (*BAZI_MATERIAL_CASES, *BAZI_UI_INCOMPLETE_CASES),
    ids=lambda c: c.case_id,
)
def test_provenance_is_complete(case: BaziMaterialCase | BaziUiIncompleteCase) -> None:
    provenance = case.provenance
    assert isinstance(provenance.kind, SourceKind)
    assert provenance.section.strip()
    assert provenance.version.strip()
    if provenance.kind is SourceKind.SYNTHETIC:
        return
    assert provenance.source_file.strip()
    assert (REPO_ROOT / provenance.source_file).is_file(), provenance.source_file
    if provenance.kind is SourceKind.MATERIAL:
        assert provenance.source_file == BAZI_MATERIAL_FILE
        assert provenance.version == BAZI_MATERIAL_VERSION


def test_material_version_is_the_one_of_the_material_file() -> None:
    front_matter = _source_text(BAZI_MATERIAL_FILE).split("---", 2)[1]
    assert re.findall(r"^version: (.+)$", front_matter, re.M) == [BAZI_MATERIAL_VERSION]


@pytest.mark.parametrize("case", BAZI_MATERIAL_CASES, ids=_ids())
def test_literals_appear_verbatim_in_source(case: BaziMaterialCase) -> None:
    if case.provenance.kind is SourceKind.SYNTHETIC:
        return
    text = _source_text(case.provenance.source_file)
    assert case.birth_local in text
    assert " ".join(case.expected_pillars) in text
    assert case.verification_point in text
    if case.expected_day_master is not None:
        master = case.expected_day_master
        assert f"日主{master}" in text or f"日主為{master}" in text
    if case.expected_day_xun is not None:
        assert f"屬{case.expected_day_xun}旬" in text
    if case.expected_day_kongwang:
        assert f"空亡{''.join(case.expected_day_kongwang)}" in text
    for pillar in case.expected_pillar_details:
        hidden = "、".join(f"{h.stem}（{h.ten_god}）" for h in pillar.hidden_stems)
        row = (
            f"| {pillar.position} | {pillar.ganzhi} | {pillar.stem_ten_god} | "
            f"{hidden} | {pillar.growth_stage} | {pillar.nayin} |"
        )
        assert row in text, row
    if case.expected_pillar_details:
        details = case.expected_pillar_details
        own = "、".join(pillar.own_growth_stage for pillar in details)
        voids = "、".join("".join(pillar.pillar_void) for pillar in details)
        assert f"各柱自坐依序為{own}；柱空亡依序為{voids}" in text
