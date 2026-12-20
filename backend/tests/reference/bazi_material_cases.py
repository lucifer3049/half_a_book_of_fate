"""Literal BaZi reference cases with provenance (tasks T040; FR-052; research R-13).

Every input and expected value is copied verbatim from the cited source; nothing here
is computed by the system under test. Inputs are wall-clock readings in the stated
time zone with default settings unless `bazi_settings` / `calendar_settings` list
overrides. Later stories append cases to `BAZI_MATERIAL_CASES` (e.g. T094).

Kept outside `fixtures/` because 001 `test_fixture_provenance.py` only allows CSV,
`.provenance.json` and the notices file there (owner ruling IMPL-02, 2026-12-20).

Standard library only; never imports product code.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import Final

BAZI_MATERIAL_FILE: Final = "專案素材/ba-zi-kai-fa-zi-liao-gui-ge-shu.md"
BAZI_MATERIAL_VERSION: Final = "2.4.6"
BAZI_SPEC_FILE: Final = "specs/002-bazi-chart/spec.md"
BAZI_SPEC_VERSION: Final = "Draft（第十四輪裁決後）"


class SourceKind(StrEnum):
    """Where a case comes from."""

    MATERIAL = "material"
    SPEC_SCENARIO = "spec_scenario"
    SYNTHETIC = "synthetic"


@dataclass(frozen=True, slots=True)
class Provenance:
    """Source file (repository-relative), section and source version of a case."""

    kind: SourceKind
    source_file: str
    section: str
    version: str


@dataclass(frozen=True, slots=True)
class HiddenStemLiteral:
    """One hidden stem and its Ten God as written in the source, e.g. 丁（正官）."""

    stem: str
    ten_god: str


@dataclass(frozen=True, slots=True)
class PillarLiteral:
    """One row of a source pillar table (material §18.1 column order)."""

    position: str
    ganzhi: str
    stem_ten_god: str
    hidden_stems: tuple[HiddenStemLiteral, ...]
    growth_stage: str
    nayin: str


@dataclass(frozen=True, slots=True)
class BaziMaterialCase:
    """A literal reference case: synthetic or published input, literal expectations."""

    case_id: str
    birth_local: str
    timezone: str
    gender: str
    expected_pillars: tuple[str, str, str, str]
    verification_point: str
    provenance: Provenance
    bazi_settings: tuple[tuple[str, str], ...] = ()
    calendar_settings: tuple[tuple[str, str], ...] = ()
    expected_day_master: str | None = None
    expected_pillar_details: tuple[PillarLiteral, ...] = ()
    expected_day_xun: str | None = None
    expected_day_kongwang: tuple[str, ...] = ()
    notes: tuple[str, ...] = ()


def _material(section: str) -> Provenance:
    return Provenance(
        kind=SourceKind.MATERIAL,
        source_file=BAZI_MATERIAL_FILE,
        section=section,
        version=BAZI_MATERIAL_VERSION,
    )


def _spec(section: str) -> Provenance:
    return Provenance(
        kind=SourceKind.SPEC_SCENARIO,
        source_file=BAZI_SPEC_FILE,
        section=section,
        version=BAZI_SPEC_VERSION,
    )


def _hs(stem: str, ten_god: str) -> HiddenStemLiteral:
    return HiddenStemLiteral(stem=stem, ten_god=ten_god)


_SI_HIDDEN: Final = (_hs("丙", "七殺"), _hs("庚", "比肩"), _hs("戊", "偏印"))

_LICHUN_NOTE: Final = (
    "案例 4、5 的節氣交接時刻以天文時刻為準（2024 立春約 2 月 4 日 16:27 CST）："
    "驗證方式為取立春時刻前後各一分鐘排盤，斷言年月柱進位正確，不把時刻寫死。"
)

BAZI_MATERIAL_CASES: Final[tuple[BaziMaterialCase, ...]] = (
    BaziMaterialCase(
        case_id="material-18.1-demo",
        birth_local="1990-05-15 10:30",
        timezone="Asia/Taipei",
        gender="男",
        expected_pillars=("庚午", "辛巳", "庚辰", "辛巳"),
        verification_point="完整示範命盤推導",
        provenance=_material("§18 完整示範命盤推導／§18.1 排盤"),
        expected_day_master="庚",
        expected_pillar_details=(
            PillarLiteral(
                position="年",
                ganzhi="庚午",
                stem_ten_god="比肩",
                hidden_stems=(_hs("丁", "正官"), _hs("己", "正印")),
                growth_stage="沐浴",
                nayin="路旁土",
            ),
            PillarLiteral(
                position="月",
                ganzhi="辛巳",
                stem_ten_god="劫財",
                hidden_stems=_SI_HIDDEN,
                growth_stage="長生",
                nayin="白蠟金",
            ),
            PillarLiteral(
                position="日",
                ganzhi="庚辰",
                stem_ten_god="日主",
                hidden_stems=(_hs("戊", "偏印"), _hs("乙", "正財"), _hs("癸", "傷官")),
                growth_stage="養",
                nayin="白蠟金",
            ),
            PillarLiteral(
                position="時",
                ganzhi="辛巳",
                stem_ten_god="劫財",
                hidden_stems=_SI_HIDDEN,
                growth_stage="長生",
                nayin="白蠟金",
            ),
        ),
        expected_day_xun="甲戌",
        expected_day_kongwang=("申", "酉"),
        notes=(
            "素材 §18 輸入寫「1990 年 5 月 15 日 10:30（UTC+8）、男、預設流派設定」；"
            "時區依 tasks T040、spec US1 #1 與 §19 案例 1 記為 Asia/Taipei。",
        ),
    ),
    BaziMaterialCase(
        case_id="material-19-case-1",
        birth_local="1990-05-15 10:30",
        timezone="Asia/Taipei",
        gender="男",
        expected_pillars=("庚午", "辛巳", "庚辰", "辛巳"),
        verification_point="基本盤（§18 全欄位比對）",
        provenance=_material("§19 驗證案例 #1"),
    ),
    BaziMaterialCase(
        case_id="material-19-case-2",
        birth_local="2024-02-10 00:30",
        timezone="Asia/Taipei",
        gender="男",
        expected_pillars=("甲辰", "丙寅", "甲辰", "甲子"),
        verification_point="立春後年柱、五虎遁、五鼠遁、早子時不進日",
        provenance=_material("§19 驗證案例 #2"),
    ),
    BaziMaterialCase(
        case_id="material-19-case-3",
        birth_local="2024-02-10 23:30",
        timezone="Asia/Taipei",
        gender="男",
        expected_pillars=("甲辰", "丙寅", "乙巳", "丙子"),
        verification_point="晚子時進日、時干依進位日干",
        provenance=_material("§19 驗證案例 #3"),
    ),
    BaziMaterialCase(
        case_id="material-19-case-4",
        birth_local="2024-02-03 12:00",
        timezone="Asia/Taipei",
        gender="男",
        expected_pillars=("癸卯", "乙丑", "丁酉", "丙午"),
        verification_point="立春前仍屬癸卯年、丑月",
        provenance=_material("§19 驗證案例 #4"),
        notes=(_LICHUN_NOTE,),
    ),
    BaziMaterialCase(
        case_id="material-19-case-5",
        birth_local="2024-02-04 17:00",
        timezone="Asia/Taipei",
        gender="男",
        expected_pillars=("甲辰", "丙寅", "戊戌", "辛酉"),
        verification_point="立春交接後年月柱同時進位",
        provenance=_material("§19 驗證案例 #5"),
        notes=(_LICHUN_NOTE,),
    ),
    BaziMaterialCase(
        case_id="material-19-case-6",
        birth_local="2000-01-01 12:00",
        timezone="Asia/Taipei",
        gender="女",
        expected_pillars=("己卯", "丙子", "戊午", "戊午"),
        verification_point="日柱錨點（戊午）、小寒前子月",
        provenance=_material("§19 驗證案例 #6"),
    ),
    BaziMaterialCase(
        case_id="spec-us1-3",
        birth_local="2024-02-10 23:30",
        timezone="Asia/Taipei",
        gender="男",
        expected_pillars=("甲辰", "丙寅", "乙巳", "丙子"),
        verification_point="晚子時進一日、時干跟隨日柱日干",
        provenance=_spec("User Story 1 Acceptance Scenario #3"),
        expected_day_master="乙",
    ),
)
