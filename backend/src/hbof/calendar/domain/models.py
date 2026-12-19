"""Calendar domain models (data-model §0–§2; contracts/openapi.json).

Pure data only: frozen, slotted dataclasses and `StrEnum` code tables. Absolute instants
are timezone-aware UTC `datetime`s, local date-times are naive `datetime`s, civil dates
are `date`s and UTC offsets are `±HH:MM[:SS]` strings (data-model §0).
"""

from __future__ import annotations

import datetime as dt
from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum
from typing import Self


def _require_int(value: object) -> None:
    """Reject `bool` (and other non-ints) where an `int` is expected (SPEC-010)."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError("expected an int (bool is rejected)")


def _require_optional_int(value: object) -> None:
    if value is not None:
        _require_int(value)


def _require_optional_float(value: object) -> None:
    """Reject `bool` where a `float` is expected; range checks are domain errors."""
    if value is not None and (
        isinstance(value, bool) or not isinstance(value, int | float)
    ):
        raise TypeError("expected a float (bool is rejected)")


# --- Code tables (data-model §1) -----------------------------------------------------


class SolarTermKind(StrEnum):
    JIE = "jie"
    ZHONGQI = "zhongqi"


class SolarTermCode(StrEnum):
    """The 24 solar terms in Gregorian-year order (data-model §1.1)."""

    XIAOHAN = "xiaohan"
    DAHAN = "dahan"
    LICHUN = "lichun"
    YUSHUI = "yushui"
    JINGZHE = "jingzhe"
    CHUNFEN = "chunfen"
    QINGMING = "qingming"
    GUYU = "guyu"
    LIXIA = "lixia"
    XIAOMAN = "xiaoman"
    MANGZHONG = "mangzhong"
    XIAZHI = "xiazhi"
    XIAOSHU = "xiaoshu"
    DASHU = "dashu"
    LIQIU = "liqiu"
    CHUSHU = "chushu"
    BAILU = "bailu"
    QIUFEN = "qiufen"
    HANLU = "hanlu"
    SHUANGJIANG = "shuangjiang"
    LIDONG = "lidong"
    XIAOXUE = "xiaoxue"
    DAXUE = "daxue"
    DONGZHI = "dongzhi"

    @property
    def longitude_deg(self) -> int:
        """Apparent geocentric ecliptic longitude of the Sun, in degrees."""
        return _SOLAR_TERM_TABLE[self][0]

    @property
    def kind(self) -> SolarTermKind:
        return _SOLAR_TERM_TABLE[self][1]

    @property
    def month_branch(self) -> int | None:
        """Month branch started by this jie (子=0); `None` for a zhongqi."""
        return _SOLAR_TERM_TABLE[self][2]


class ShichenCode(StrEnum):
    """The 13 shichen codes; intervals are `[start_hour, end_hour)` (§1.2)."""

    LATE_ZI = "late_zi"
    EARLY_ZI = "early_zi"
    CHOU = "chou"
    YIN = "yin"
    MAO = "mao"
    CHEN = "chen"
    SI = "si"
    WU = "wu"
    WEI = "wei"
    SHEN = "shen"
    YOU = "you"
    XU = "xu"
    HAI = "hai"

    @property
    def branch(self) -> int:
        return _SHICHEN_TABLE[self][0]

    @property
    def start_hour(self) -> int:
        return _SHICHEN_TABLE[self][1]

    @property
    def end_hour(self) -> int:
        """Exclusive end hour (24 for late zi)."""
        return _SHICHEN_TABLE[self][2]


_J = SolarTermKind.JIE
_Z = SolarTermKind.ZHONGQI

# data-model §1.1 (li-fa-he-xin.md §2.3, §3.1): code -> (longitude, kind, month branch).
_SOLAR_TERM_TABLE: Mapping[SolarTermCode, tuple[int, SolarTermKind, int | None]] = {
    SolarTermCode.XIAOHAN: (285, _J, 1),
    SolarTermCode.DAHAN: (300, _Z, None),
    SolarTermCode.LICHUN: (315, _J, 2),
    SolarTermCode.YUSHUI: (330, _Z, None),
    SolarTermCode.JINGZHE: (345, _J, 3),
    SolarTermCode.CHUNFEN: (0, _Z, None),
    SolarTermCode.QINGMING: (15, _J, 4),
    SolarTermCode.GUYU: (30, _Z, None),
    SolarTermCode.LIXIA: (45, _J, 5),
    SolarTermCode.XIAOMAN: (60, _Z, None),
    SolarTermCode.MANGZHONG: (75, _J, 6),
    SolarTermCode.XIAZHI: (90, _Z, None),
    SolarTermCode.XIAOSHU: (105, _J, 7),
    SolarTermCode.DASHU: (120, _Z, None),
    SolarTermCode.LIQIU: (135, _J, 8),
    SolarTermCode.CHUSHU: (150, _Z, None),
    SolarTermCode.BAILU: (165, _J, 9),
    SolarTermCode.QIUFEN: (180, _Z, None),
    SolarTermCode.HANLU: (195, _J, 10),
    SolarTermCode.SHUANGJIANG: (210, _Z, None),
    SolarTermCode.LIDONG: (225, _J, 11),
    SolarTermCode.XIAOXUE: (240, _Z, None),
    SolarTermCode.DAXUE: (255, _J, 0),
    SolarTermCode.DONGZHI: (270, _Z, None),
}

# data-model §1.2 (li-fa-he-xin.md §2.6): code -> (branch, start hour, end hour).
_SHICHEN_TABLE: Mapping[ShichenCode, tuple[int, int, int]] = {
    ShichenCode.LATE_ZI: (0, 23, 24),
    ShichenCode.EARLY_ZI: (0, 0, 1),
    ShichenCode.CHOU: (1, 1, 3),
    ShichenCode.YIN: (2, 3, 5),
    ShichenCode.MAO: (3, 5, 7),
    ShichenCode.CHEN: (4, 7, 9),
    ShichenCode.SI: (5, 9, 11),
    ShichenCode.WU: (6, 11, 13),
    ShichenCode.WEI: (7, 13, 15),
    ShichenCode.SHEN: (8, 15, 17),
    ShichenCode.YOU: (9, 17, 19),
    ShichenCode.XU: (10, 19, 21),
    ShichenCode.HAI: (11, 21, 23),
}


class YearBoundary(StrEnum):
    LICHUN = "lichun"
    LUNAR_NEW_YEAR = "lunar_new_year"


class LateZiDay(StrEnum):
    ADVANCE = "advance"
    NO_ADVANCE = "no_advance"


class LateZiHourStemBasis(StrEnum):
    FOLLOW_DAY_PILLAR = "follow_day_pillar"
    NEXT_DAY = "next_day"
    ORIGINAL_DAY = "original_day"


class TrueSolarTime(StrEnum):
    OFF = "off"
    ON = "on"


class LunarTableBasis(StrEnum):
    UTC_PLUS_8 = "utc_plus_8"


class BoundaryFlagCode(StrEnum):
    NEAR_JIE_TRANSITION = "NEAR_JIE_TRANSITION"
    NEAR_SHICHEN_BOUNDARY = "NEAR_SHICHEN_BOUNDARY"
    LATE_ZI_HOUR = "LATE_ZI_HOUR"
    YEAR_BOUNDARY_DIFFERS = "YEAR_BOUNDARY_DIFFERS"
    DST_IN_EFFECT = "DST_IN_EFFECT"
    TRUE_SOLAR_TIME_SENSITIVE = "TRUE_SOLAR_TIME_SENSITIVE"
    LEAP_MONTH = "LEAP_MONTH"
    LOCAL_LUNAR_TABLE_MAY_DIFFER = "LOCAL_LUNAR_TABLE_MAY_DIFFER"


class LimitationCode(StrEnum):
    HOUR_UNKNOWN = "HOUR_UNKNOWN"
    MINUTE_UNKNOWN = "MINUTE_UNKNOWN"
    LATE_ZI_ADVANCE_POSSIBLE = "LATE_ZI_ADVANCE_POSSIBLE"
    TRANSITION_WITHIN_WINDOW = "TRANSITION_WITHIN_WINDOW"
    TRUE_SOLAR_TIME_NOT_APPLIED = "TRUE_SOLAR_TIME_NOT_APPLIED"
    HOUR_AMBIGUOUS_UNDER_DST = "HOUR_AMBIGUOUS_UNDER_DST"
    DATE_AMBIGUOUS_UNDER_DST = "DATE_AMBIGUOUS_UNDER_DST"
    HISTORICAL_TZ_DATA_BASIS = "HISTORICAL_TZ_DATA_BASIS"


class DataQualityGrade(StrEnum):
    """Grades with a result (data-model §2.2); E and F are rejected as input errors."""

    A = "A"
    B = "B"
    C = "C"
    D = "D"


class InputCalendar(StrEnum):
    GREGORIAN = "gregorian"
    LUNAR = "lunar"


class MomentKind(StrEnum):
    INSTANT = "instant"
    WINDOW = "window"


class Occurrence(StrEnum):
    FIRST = "first"
    SECOND = "second"


class ZiPart(StrEnum):
    EARLY = "early"
    LATE = "late"


class JudgmentBasis(StrEnum):
    LOCAL_STANDARD = "local_standard"
    TRUE_SOLAR_TIME = "true_solar_time"
    LOCAL_STANDARD_WINDOW = "local_standard_window"


class LunarMonthSource(StrEnum):
    ASTRONOMICAL = "astronomical"
    AUTHORITY_OVERRIDE = "authority_override"


class CandidateCondition(StrEnum):
    BEFORE_TRANSITION = "before_transition"
    AFTER_TRANSITION = "after_transition"


class TrueSolarTimeNotAppliedReason(StrEnum):
    PRECISION_INSUFFICIENT = "PRECISION_INSUFFICIENT"


# --- Sexagenary pair (data-model §2.7) -----------------------------------------------


@dataclass(frozen=True, slots=True)
class GanZhi:
    """Stem 0–9 (甲=0), branch 0–11 (子=0), index 0–59 (甲子=0)."""

    stem: int
    branch: int
    index: int

    def __post_init__(self) -> None:
        for value in (self.stem, self.branch, self.index):
            _require_int(value)
        if not 0 <= self.index < 60:
            raise ValueError("ganzhi index must be in 0..59")
        if self.stem != self.index % 10 or self.branch != self.index % 12:
            raise ValueError(
                "ganzhi requires index % 10 == stem and index % 12 == branch"
            )

    @classmethod
    def from_index(cls, index: int) -> Self:
        _require_int(index)
        if not 0 <= index < 60:
            raise ValueError("ganzhi index must be in 0..59")
        return cls(stem=index % 10, branch=index % 12, index=index)


# --- Rule settings (data-model §1.3) -------------------------------------------------


@dataclass(frozen=True, slots=True)
class CalendarRuleSettings:
    """Complete, validated settings (`settings_applied`); defaults: `settings.py`."""

    year_boundary: YearBoundary
    late_zi_day: LateZiDay
    late_zi_hour_stem_basis: LateZiHourStemBasis
    true_solar_time: TrueSolarTime
    lunar_table_basis: LunarTableBasis


@dataclass(frozen=True, slots=True, kw_only=True)
class CalendarRuleSettingsInput:
    """Partial settings; `None` means "use the default". The domain validates values."""

    year_boundary: str | None = None
    late_zi_day: str | None = None
    late_zi_hour_stem_basis: str | None = None
    true_solar_time: str | None = None
    lunar_table_basis: str | None = None


# --- Input models (data-model §2.1; python-interface §1) ----------------------------


@dataclass(frozen=True, slots=True)
class GregorianDateParts:
    year: int
    month: int | None = None
    day: int | None = None

    def __post_init__(self) -> None:
        _require_int(self.year)
        _require_optional_int(self.month)
        _require_optional_int(self.day)


@dataclass(frozen=True, slots=True)
class LunarDateParts:
    """Birth-moment lunar date: only `year` is required (missing parts → grade E)."""

    year: int
    month: int | None = None
    is_leap_month: bool | None = None
    day: int | None = None

    def __post_init__(self) -> None:
        _require_int(self.year)
        _require_optional_int(self.month)
        _require_optional_int(self.day)


@dataclass(frozen=True, slots=True)
class LunarDateInput:
    """`lunar_to_gregorian` argument: all four parts required."""

    year: int
    month: int
    is_leap_month: bool
    day: int

    def __post_init__(self) -> None:
        _require_int(self.year)
        _require_int(self.month)
        _require_int(self.day)


@dataclass(frozen=True, slots=True, kw_only=True)
class MinuteTime:
    hour: int
    minute: int

    def __post_init__(self) -> None:
        _require_int(self.hour)
        _require_int(self.minute)


@dataclass(frozen=True, slots=True, kw_only=True)
class ShichenTime:
    """`zi_part` is "early" / "late", required when `branch == 0` (domain-validated)."""

    branch: int
    zi_part: str | None = None

    def __post_init__(self) -> None:
        _require_int(self.branch)


@dataclass(frozen=True, slots=True)
class UnknownTime:
    pass


type TimeInput = MinuteTime | ShichenTime | UnknownTime


@dataclass(frozen=True, slots=True, kw_only=True)
class BirthMomentInput:
    """Sensitive personal data: never stored or logged (FR-032).

    `calendar` and `occurrence` are plain strings validated by the domain (research
    R-10); `settings` also accepts a raw mapping so unknown keys can be rejected.
    """

    calendar: str
    time: TimeInput
    gregorian_date: GregorianDateParts | None = None
    lunar_date: LunarDateParts | None = None
    timezone: str | None = None
    occurrence: str | None = None
    longitude: float | None = None
    date_uncertain: bool = False
    settings: CalendarRuleSettingsInput | Mapping[str, object] | None = None

    def __post_init__(self) -> None:
        # Range and finiteness are domain checks (CAL_LONGITUDE_INVALID).
        _require_optional_float(self.longitude)


# --- Output models (data-model §2.3–§2.14) -------------------------------------------


@dataclass(frozen=True, slots=True, kw_only=True)
class NormalizedMoment:
    """`kind=instant` (grade A) or `kind=window` (grades B/C/D); data-model §2.3."""

    kind: MomentKind
    clock_local: dt.datetime | None
    instant_utc: dt.datetime | None
    window_start_utc: dt.datetime | None
    window_end_utc: dt.datetime | None
    local_standard: dt.datetime | None
    utc_offset: str
    standard_offset: str
    is_dst: bool
    occurrence: Occurrence | None
    tzdb_version: str


@dataclass(frozen=True, slots=True)
class MomentInstant:
    """One real minute of an input (`CalendarService.moment_instants`, OD-01).

    `instant_utc` is aware UTC and keeps its seconds (LMT offsets); `clock_local` is the
    naive local clock reading, second 0. A repeated reading (DST end) appears twice
    with the same `clock_local` and different `instant_utc`; skipped readings never.
    """

    instant_utc: dt.datetime
    clock_local: dt.datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class TrueSolarTimeCorrection:
    applied: bool
    not_applied_reason: TrueSolarTimeNotAppliedReason | None
    longitude: float | None
    longitude_correction_seconds: int | None
    equation_of_time_seconds: int | None
    total_correction_seconds: int | None
    longitude_correction_minutes: float | None
    equation_of_time_minutes: float | None
    total_correction_minutes: float | None
    corrected_local: dt.datetime | None


@dataclass(frozen=True, slots=True, kw_only=True)
class SolarTerm:
    """`instant_utc` is rounded to the minute; `instant_utc_exact` is internal only."""

    code: SolarTermCode
    kind: SolarTermKind
    longitude_deg: int
    instant_utc: dt.datetime
    instant_utc_exact: dt.datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class JieInterval:
    start_jie: SolarTerm
    end_jie: SolarTerm
    month_branch: int
    zhongqi: SolarTerm


@dataclass(frozen=True, slots=True, kw_only=True)
class ShichenResult:
    code: ShichenCode
    branch: int
    zi_part: ZiPart | None
    judgment_basis: JudgmentBasis
    judgment_local: dt.datetime | None
    judgment_date: dt.date
    late_zi_advanced: bool
    effective_date: dt.date
    hour_stem_basis_day: dt.date


@dataclass(frozen=True, slots=True, kw_only=True)
class LunarDate:
    lunar_year: int
    month: int
    is_leap_month: bool
    day: int
    table_basis: LunarTableBasis
    year_ganzhi: GanZhi


@dataclass(frozen=True, slots=True, kw_only=True)
class LunarMonth:
    month: int
    is_leap_month: bool
    start_date: dt.date
    days: int
    source: LunarMonthSource


@dataclass(frozen=True, slots=True, kw_only=True)
class EphemerisManifest:
    name: str
    sha256: str


@dataclass(frozen=True, slots=True, kw_only=True)
class RuleManifest:
    """Rule version content returned with every result (data-model §2.13)."""

    calendar_rule_version: str
    version_summary_code: str
    sensitivity_window_minutes: int
    tzdb_version: str
    ephemeris: EphemerisManifest
    astronomy_engine: str
    time_scale_policy: str
    lunar_override_table_version: str


@dataclass(frozen=True, slots=True, kw_only=True)
class LunarYearInfo:
    lunar_year: int
    first_day_date: dt.date
    leap_month: int | None
    months: tuple[LunarMonth, ...]
    table_basis: LunarTableBasis
    rule: RuleManifest


@dataclass(frozen=True, slots=True, kw_only=True)
class BoundaryFlag:
    code: BoundaryFlagCode
    affected_fields: tuple[str, ...]
    distance_minutes: int | None
    reference_instant_utc: dt.datetime | None
    related_setting: str | None
    note_code: str | None


@dataclass(frozen=True, slots=True, kw_only=True)
class LunarConversion:
    gregorian_date: dt.date
    lunar_date: LunarDate
    lunar_year_info: LunarYearInfo
    boundary_flags: tuple[BoundaryFlag, ...]
    rule: RuleManifest


@dataclass(frozen=True, slots=True, kw_only=True)
class SolarTermTransition:
    term_code: SolarTermCode
    instant_utc: dt.datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class YearPillarByBoundary:
    lichun: GanZhi | None
    lunar_new_year: GanZhi | None


@dataclass(frozen=True, slots=True, kw_only=True)
class CandidateSet:
    condition: CandidateCondition
    transition: SolarTermTransition
    year_pillar: GanZhi | None
    year_pillar_by_boundary: YearPillarByBoundary
    month_pillar: GanZhi


@dataclass(frozen=True, slots=True, kw_only=True)
class Limitation:
    code: LimitationCode
    affected_fields: tuple[str, ...]


DAY_PILLAR_ANCHOR_DATE = dt.date(1949, 10, 1)


@dataclass(frozen=True, slots=True, kw_only=True)
class DayPillarAnchor:
    """Fixed day-pillar anchor: 1949-10-01 is 甲子 (FR-017)."""

    date: dt.date = DAY_PILLAR_ANCHOR_DATE
    index: int = 0


@dataclass(frozen=True, slots=True, kw_only=True)
class Evidence:
    """The five non-duplicated FR-028 intermediate values (data-model §2.12)."""

    lichun_instant_utc: dt.datetime | None
    lunar_new_year_date: dt.date | None
    late_zi_advanced: bool | None
    lunar_month_source: LunarMonthSource | None
    day_pillar_anchor: DayPillarAnchor = DayPillarAnchor()


@dataclass(frozen=True, slots=True, kw_only=True)
class CalendarResult:
    """Deterministic calendar result (data-model §2.14); no timing or request id."""

    input_calendar: InputCalendar
    original_lunar_input: LunarDateInput | None
    data_quality_grade: DataQualityGrade
    is_partial: bool
    undetermined_fields: tuple[str, ...]
    moment: NormalizedMoment
    true_solar_time: TrueSolarTimeCorrection
    shichen: ShichenResult | None
    jie_interval: JieInterval | None
    is_after_lichun: bool | None
    year_pillar: GanZhi | None
    year_pillar_by_boundary: YearPillarByBoundary
    month_pillar: GanZhi | None
    day_pillar: GanZhi | None
    hour_pillar: GanZhi | None
    judgment_date: dt.date | None
    effective_date: dt.date | None
    lunar_date_original: LunarDate | None
    lunar_date_effective: LunarDate | None
    candidates: tuple[CandidateSet, ...]
    boundary_flags: tuple[BoundaryFlag, ...]
    limitations: tuple[Limitation, ...]
    evidence: Evidence
    settings_applied: CalendarRuleSettings
    rule: RuleManifest
