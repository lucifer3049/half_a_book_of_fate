"""HTTP schemas of the calendar API and their conversions (tasks T100; FR-034).

One Pydantic model per `components/schemas` entry of `contracts/openapi.json` that the
implemented endpoints use, with the same name, so `app.openapi()` reproduces the
contract (research R-17). The shared `Occurrence`, `UtcOffset` and
`AmbiguousTimeCandidate` models of `hbof.shared.errors` are reused, never redefined.

Requests (plan TD-1, R3-01, R3-10): types only. Every request model is `strict` and
`extra="forbid"`, except `CalendarRuleSettingsInput`, which accepts unknown keys so the
domain can answer `CAL_UNKNOWN_RULE_SETTING` (R-09). Optional fields are `T | None =
None` (`null` and omission are synonyms). `calendar`, `occurrence`, `timezone` and the
settings values are plain strings, and `longitude` admits NaN/±inf: values, ranges and
dates are domain checks (`CAL_*` 422, never a 400).

Responses: built only from domain results (`from_domain`), never from request data,
and serialized by the `serialize_*` functions (birth moment, solar terms, lunar
conversion, lunar year), which the router and the HTTP/service parity test (SC-010)
share. Response models reject NaN and
infinities, so a response can never carry them (R-10 point 5).
"""

from __future__ import annotations

import datetime as dt
from collections.abc import Mapping, Sequence
from enum import StrEnum
from typing import Annotated, Literal, Self

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    RootModel,
    WithJsonSchema,
)

from hbof.calendar.domain import models as domain
from hbof.calendar.domain.errors import CalendarError, DetailValue
from hbof.calendar.timezone.resolver import format_offset
from hbof.shared.errors import (
    AmbiguousTimeCandidate,
    ApiError,
    ErrorCode,
    ErrorDetails,
    Occurrence,
    UtcOffset,
)

# --- Requests (plan TD-1) ------------------------------------------------------------

_REQUEST = ConfigDict(strict=True, extra="forbid")


class GregorianDateParts(BaseModel):
    model_config = _REQUEST

    year: int
    month: int | None = None
    day: int | None = None


class LunarDateParts(BaseModel):
    model_config = _REQUEST

    year: int
    month: int | None = None
    is_leap_month: bool | None = None
    day: int | None = None


class MinuteTimeInput(BaseModel):
    model_config = _REQUEST

    precision: Literal["minute"]
    hour: int
    minute: int


class ShichenTimeInput(BaseModel):
    model_config = _REQUEST

    precision: Literal["shichen"]
    branch: int
    zi_part: str | None = None


class UnknownTimeInput(BaseModel):
    model_config = _REQUEST

    precision: Literal["unknown"]


class TimeInput(
    RootModel[
        Annotated[
            MinuteTimeInput | ShichenTimeInput | UnknownTimeInput,
            Field(discriminator="precision"),
        ]
    ]
):
    model_config = ConfigDict(strict=True)


class CalendarRuleSettingsInput(BaseModel):
    """Partial settings; unknown keys are kept for the domain to reject (R-09)."""

    model_config = ConfigDict(strict=True, extra="allow")

    year_boundary: str | None = None
    late_zi_day: str | None = None
    late_zi_hour_stem_basis: str | None = None
    true_solar_time: str | None = None
    lunar_table_basis: str | None = None


class BirthMomentRequest(BaseModel):
    model_config = _REQUEST

    calendar: str
    gregorian_date: GregorianDateParts | None = None
    lunar_date: LunarDateParts | None = None
    time: TimeInput
    timezone: str | None = None
    occurrence: str | None = None
    longitude: float | None = Field(default=None, allow_inf_nan=True)
    date_uncertain: bool = False
    settings: CalendarRuleSettingsInput | None = None

    def to_domain(self) -> domain.BirthMomentInput:
        """The service input; values are passed through unchanged (FR-034)."""
        return domain.BirthMomentInput(
            calendar=self.calendar,
            time=_time_to_domain(self.time.root),
            gregorian_date=(
                None
                if self.gregorian_date is None
                else domain.GregorianDateParts(
                    self.gregorian_date.year,
                    self.gregorian_date.month,
                    self.gregorian_date.day,
                )
            ),
            lunar_date=(
                None
                if self.lunar_date is None
                else domain.LunarDateParts(
                    self.lunar_date.year,
                    self.lunar_date.month,
                    self.lunar_date.is_leap_month,
                    self.lunar_date.day,
                )
            ),
            timezone=self.timezone,
            occurrence=self.occurrence,
            longitude=self.longitude,
            date_uncertain=self.date_uncertain,
            settings=settings_to_domain(self.settings),
        )


def _time_to_domain(
    time: MinuteTimeInput | ShichenTimeInput | UnknownTimeInput,
) -> domain.TimeInput:
    if isinstance(time, MinuteTimeInput):
        return domain.MinuteTime(hour=time.hour, minute=time.minute)
    if isinstance(time, ShichenTimeInput):
        return domain.ShichenTime(branch=time.branch, zi_part=time.zi_part)
    return domain.UnknownTime()


def settings_to_domain(
    settings: CalendarRuleSettingsInput | None,
) -> Mapping[str, object] | None:
    """Known fields (`None` = default) plus every unknown key, for the domain."""
    if settings is None:
        return None
    return settings.model_dump()


class LunarDateInput(BaseModel):
    """`/lunar/to-gregorian` input; also `CalendarResult.original_lunar_input` (FR-005).

    All four fields are required and strictly typed (`is_leap_month: 1` is a 400);
    month and day ranges are domain checks (`CAL_INVALID_LUNAR_DATE`, FR-012).
    """

    model_config = _REQUEST

    year: int
    month: int
    is_leap_month: bool
    day: int


class GregorianToLunarRequest(BaseModel):
    """`date` is a plain string: the domain checks `YYYY-MM-DD` (SPEC-008, R3-08)."""

    model_config = _REQUEST

    date: str
    timezone: str | None = None
    settings: CalendarRuleSettingsInput | None = None


class LunarToGregorianRequest(BaseModel):
    model_config = _REQUEST

    lunar_date: LunarDateInput
    timezone: str | None = None
    settings: CalendarRuleSettingsInput | None = None

    def to_domain(self) -> domain.LunarDateInput:
        """The service argument; values are passed through unchanged (FR-034)."""
        lunar = self.lunar_date
        return domain.LunarDateInput(
            lunar.year, lunar.month, lunar.is_leap_month, lunar.day
        )


# --- Response building blocks --------------------------------------------------------

_RESPONSE = ConfigDict(extra="forbid", allow_inf_nan=False)


class InstantUtc(RootModel[dt.datetime]):
    """An aware UTC instant, serialized as `YYYY-MM-DDTHH:MM:SSZ`."""

    @classmethod
    def of(cls, instant: dt.datetime) -> Self:
        return cls(instant.astimezone(dt.UTC))


class LocalDateTime(RootModel[str]):
    """A naive local date-time `YYYY-MM-DDTHH:MM:SS` (no offset)."""

    root: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}$")

    @classmethod
    def of(cls, local: dt.datetime) -> Self:
        return cls(local.replace(tzinfo=None).isoformat(timespec="seconds"))


def _instant(value: dt.datetime | None) -> InstantUtc | None:
    return None if value is None else InstantUtc.of(value)


def _local(value: dt.datetime | None) -> LocalDateTime | None:
    return None if value is None else LocalDateTime.of(value)


class SolarTermCode(StrEnum):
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


class GanZhi(BaseModel):
    model_config = _RESPONSE

    stem: int = Field(ge=0, le=9)
    branch: int = Field(ge=0, le=11)
    index: int = Field(ge=0, le=59)

    @classmethod
    def from_domain(cls, value: domain.GanZhi) -> Self:
        return cls(stem=value.stem, branch=value.branch, index=value.index)


def _ganzhi(value: domain.GanZhi | None) -> GanZhi | None:
    return None if value is None else GanZhi.from_domain(value)


#: Single-value enums the contract writes as `enum` (Pydantic would emit `const`).
_UtcPlus8 = Annotated[
    Literal["utc_plus_8"],
    WithJsonSchema({"type": "string", "enum": ["utc_plus_8"]}),
]


class CalendarRuleSettings(BaseModel):
    model_config = _RESPONSE

    year_boundary: Literal["lichun", "lunar_new_year"]
    late_zi_day: Literal["advance", "no_advance"]
    late_zi_hour_stem_basis: Literal["follow_day_pillar", "next_day", "original_day"]
    true_solar_time: Literal["off", "on"]
    lunar_table_basis: _UtcPlus8

    @classmethod
    def from_domain(cls, value: domain.CalendarRuleSettings) -> Self:
        return cls.model_validate(
            {
                "year_boundary": value.year_boundary.value,
                "late_zi_day": value.late_zi_day.value,
                "late_zi_hour_stem_basis": value.late_zi_hour_stem_basis.value,
                "true_solar_time": value.true_solar_time.value,
                "lunar_table_basis": value.lunar_table_basis.value,
            }
        )


class EphemerisManifest(BaseModel):
    model_config = _RESPONSE

    name: str
    sha256: str


class RuleManifest(BaseModel):
    model_config = _RESPONSE

    calendar_rule_version: str
    version_summary_code: str
    sensitivity_window_minutes: int
    tzdb_version: str
    ephemeris: EphemerisManifest
    astronomy_engine: str
    time_scale_policy: str
    lunar_override_table_version: str

    @classmethod
    def from_domain(cls, value: domain.RuleManifest) -> Self:
        return cls(
            calendar_rule_version=value.calendar_rule_version,
            version_summary_code=value.version_summary_code,
            sensitivity_window_minutes=value.sensitivity_window_minutes,
            tzdb_version=value.tzdb_version,
            ephemeris=EphemerisManifest(
                name=value.ephemeris.name, sha256=value.ephemeris.sha256
            ),
            astronomy_engine=value.astronomy_engine,
            time_scale_policy=value.time_scale_policy,
            lunar_override_table_version=value.lunar_override_table_version,
        )


class SolarTerm(BaseModel):
    model_config = _RESPONSE

    code: SolarTermCode
    kind: Literal["jie", "zhongqi"]
    longitude_deg: int = Field(ge=0, le=345, multiple_of=15)
    instant_utc: InstantUtc

    @classmethod
    def from_domain(cls, value: domain.SolarTerm) -> Self:
        return cls(
            code=SolarTermCode(value.code.value),
            kind="jie" if value.kind is domain.SolarTermKind.JIE else "zhongqi",
            longitude_deg=value.longitude_deg,
            instant_utc=InstantUtc.of(value.instant_utc),
        )


class SolarTermsResponse(BaseModel):
    model_config = _RESPONSE

    year: int
    terms: Annotated[list[SolarTerm], Field(min_length=24, max_length=24)]
    rule: RuleManifest


# --- CalendarResult -------------------------------------------------------------------


class NormalizedMoment(BaseModel):
    model_config = _RESPONSE

    kind: Literal["instant", "window"]
    clock_local: str | None
    instant_utc: InstantUtc | None
    window_start_utc: InstantUtc | None
    window_end_utc: InstantUtc | None
    local_standard: LocalDateTime | None
    utc_offset: UtcOffset
    standard_offset: UtcOffset
    is_dst: bool
    occurrence: Occurrence | None
    tzdb_version: str

    @classmethod
    def from_domain(cls, value: domain.NormalizedMoment) -> Self:
        clock = value.clock_local
        return cls(
            kind="instant" if value.kind is domain.MomentKind.INSTANT else "window",
            clock_local=None if clock is None else _clock_text(clock),
            instant_utc=_instant(value.instant_utc),
            window_start_utc=_instant(value.window_start_utc),
            window_end_utc=_instant(value.window_end_utc),
            local_standard=_local(value.local_standard),
            utc_offset=UtcOffset(value.utc_offset),
            standard_offset=UtcOffset(value.standard_offset),
            is_dst=value.is_dst,
            occurrence=(
                None if value.occurrence is None else Occurrence(value.occurrence.value)
            ),
            tzdb_version=value.tzdb_version,
        )


def _clock_text(clock: dt.datetime) -> str:
    """`YYYY-MM-DDTHH:MM:SS±HH:MM[:SS]`: the clock reading and its offset."""
    offset = clock.utcoffset()
    if offset is None:
        raise ValueError("the clock reading must carry its UTC offset")
    local = clock.replace(tzinfo=None).isoformat(timespec="seconds")
    return local + format_offset(offset)


_NotAppliedReason = Annotated[
    Literal["PRECISION_INSUFFICIENT"],
    WithJsonSchema({"type": "string", "enum": ["PRECISION_INSUFFICIENT"]}),
]


class TrueSolarTimeCorrection(BaseModel):
    model_config = _RESPONSE

    applied: bool
    not_applied_reason: _NotAppliedReason | None
    longitude: float | None
    longitude_correction_seconds: int | None
    equation_of_time_seconds: int | None
    total_correction_seconds: int | None
    longitude_correction_minutes: float | None
    equation_of_time_minutes: float | None
    total_correction_minutes: float | None
    corrected_local: LocalDateTime | None

    @classmethod
    def from_domain(cls, value: domain.TrueSolarTimeCorrection) -> Self:
        reason = value.not_applied_reason
        return cls(
            applied=value.applied,
            not_applied_reason=None if reason is None else "PRECISION_INSUFFICIENT",
            longitude=value.longitude,
            longitude_correction_seconds=value.longitude_correction_seconds,
            equation_of_time_seconds=value.equation_of_time_seconds,
            total_correction_seconds=value.total_correction_seconds,
            longitude_correction_minutes=value.longitude_correction_minutes,
            equation_of_time_minutes=value.equation_of_time_minutes,
            total_correction_minutes=value.total_correction_minutes,
            corrected_local=_local(value.corrected_local),
        )


class ShichenResult(BaseModel):
    model_config = _RESPONSE

    code: Literal[
        "late_zi",
        "early_zi",
        "chou",
        "yin",
        "mao",
        "chen",
        "si",
        "wu",
        "wei",
        "shen",
        "you",
        "xu",
        "hai",
    ]
    branch: int = Field(ge=0, le=11)
    zi_part: Literal["early", "late"] | None
    judgment_basis: Literal[
        "local_standard", "true_solar_time", "local_standard_window"
    ]
    judgment_local: LocalDateTime | None
    judgment_date: dt.date
    late_zi_advanced: bool
    effective_date: dt.date
    hour_stem_basis_day: dt.date

    @classmethod
    def from_domain(cls, value: domain.ShichenResult) -> Self:
        return cls.model_validate(
            {
                "code": value.code.value,
                "branch": value.branch,
                "zi_part": None if value.zi_part is None else value.zi_part.value,
                "judgment_basis": value.judgment_basis.value,
                "judgment_local": _local(value.judgment_local),
                "judgment_date": value.judgment_date,
                "late_zi_advanced": value.late_zi_advanced,
                "effective_date": value.effective_date,
                "hour_stem_basis_day": value.hour_stem_basis_day,
            }
        )


class JieInterval(BaseModel):
    model_config = _RESPONSE

    start_jie: SolarTerm
    end_jie: SolarTerm
    month_branch: int = Field(ge=0, le=11)
    zhongqi: SolarTerm

    @classmethod
    def from_domain(cls, value: domain.JieInterval) -> Self:
        return cls(
            start_jie=SolarTerm.from_domain(value.start_jie),
            end_jie=SolarTerm.from_domain(value.end_jie),
            month_branch=value.month_branch,
            zhongqi=SolarTerm.from_domain(value.zhongqi),
        )


class LunarDate(BaseModel):
    model_config = _RESPONSE

    lunar_year: int
    month: int = Field(ge=1, le=12)
    is_leap_month: bool
    day: int = Field(ge=1, le=30)
    table_basis: _UtcPlus8
    year_ganzhi: GanZhi

    @classmethod
    def from_domain(cls, value: domain.LunarDate) -> Self:
        return cls(
            lunar_year=value.lunar_year,
            month=value.month,
            is_leap_month=value.is_leap_month,
            day=value.day,
            table_basis="utc_plus_8",
            year_ganzhi=GanZhi.from_domain(value.year_ganzhi),
        )


def _lunar_date(value: domain.LunarDate | None) -> LunarDate | None:
    return None if value is None else LunarDate.from_domain(value)


class YearPillarByBoundary(BaseModel):
    model_config = _RESPONSE

    lichun: GanZhi | None
    lunar_new_year: GanZhi | None

    @classmethod
    def from_domain(cls, value: domain.YearPillarByBoundary) -> Self:
        return cls(
            lichun=_ganzhi(value.lichun), lunar_new_year=_ganzhi(value.lunar_new_year)
        )


class SolarTermTransition(BaseModel):
    model_config = _RESPONSE

    term_code: SolarTermCode
    instant_utc: InstantUtc


class CandidateSet(BaseModel):
    model_config = _RESPONSE

    condition: Literal["before_transition", "after_transition"]
    transition: SolarTermTransition
    year_pillar: GanZhi | None
    year_pillar_by_boundary: YearPillarByBoundary
    month_pillar: GanZhi

    @classmethod
    def from_domain(cls, value: domain.CandidateSet) -> Self:
        return cls.model_validate(
            {
                "condition": value.condition.value,
                "transition": SolarTermTransition(
                    term_code=SolarTermCode(value.transition.term_code.value),
                    instant_utc=InstantUtc.of(value.transition.instant_utc),
                ),
                "year_pillar": _ganzhi(value.year_pillar),
                "year_pillar_by_boundary": YearPillarByBoundary.from_domain(
                    value.year_pillar_by_boundary
                ),
                "month_pillar": GanZhi.from_domain(value.month_pillar),
            }
        )


class BoundaryFlag(BaseModel):
    model_config = _RESPONSE

    code: Literal[
        "NEAR_JIE_TRANSITION",
        "NEAR_SHICHEN_BOUNDARY",
        "LATE_ZI_HOUR",
        "YEAR_BOUNDARY_DIFFERS",
        "DST_IN_EFFECT",
        "TRUE_SOLAR_TIME_SENSITIVE",
        "LEAP_MONTH",
        "LOCAL_LUNAR_TABLE_MAY_DIFFER",
    ]
    affected_fields: Annotated[list[str], Field(min_length=1)]
    distance_minutes: int | None
    reference_instant_utc: InstantUtc | None
    related_setting: str | None
    note_code: str | None

    @classmethod
    def from_domain(cls, value: domain.BoundaryFlag) -> Self:
        return cls.model_validate(
            {
                "code": value.code.value,
                "affected_fields": list(value.affected_fields),
                "distance_minutes": value.distance_minutes,
                "reference_instant_utc": _instant(value.reference_instant_utc),
                "related_setting": value.related_setting,
                "note_code": value.note_code,
            }
        )


class Limitation(BaseModel):
    model_config = _RESPONSE

    code: Literal[
        "HOUR_UNKNOWN",
        "MINUTE_UNKNOWN",
        "LATE_ZI_ADVANCE_POSSIBLE",
        "TRANSITION_WITHIN_WINDOW",
        "TRUE_SOLAR_TIME_NOT_APPLIED",
        "HOUR_AMBIGUOUS_UNDER_DST",
        "DATE_AMBIGUOUS_UNDER_DST",
        "HISTORICAL_TZ_DATA_BASIS",
    ]
    affected_fields: list[str]

    @classmethod
    def from_domain(cls, value: domain.Limitation) -> Self:
        return cls.model_validate(
            {"code": value.code.value, "affected_fields": list(value.affected_fields)}
        )


class DayPillarAnchor(BaseModel):
    model_config = _RESPONSE

    date: Literal["1949-10-01"]
    index: Literal[0]


class Evidence(BaseModel):
    model_config = _RESPONSE

    lichun_instant_utc: InstantUtc | None
    lunar_new_year_date: dt.date | None
    late_zi_advanced: bool | None
    lunar_month_source: Literal["astronomical", "authority_override"] | None
    day_pillar_anchor: DayPillarAnchor

    @classmethod
    def from_domain(cls, value: domain.Evidence) -> Self:
        anchor = value.day_pillar_anchor
        source = value.lunar_month_source
        return cls.model_validate(
            {
                "lichun_instant_utc": _instant(value.lichun_instant_utc),
                "lunar_new_year_date": value.lunar_new_year_date,
                "late_zi_advanced": value.late_zi_advanced,
                "lunar_month_source": None if source is None else source.value,
                "day_pillar_anchor": DayPillarAnchor.model_validate(
                    {"date": anchor.date.isoformat(), "index": anchor.index}
                ),
            }
        )


class CalendarResult(BaseModel):
    model_config = _RESPONSE

    input_calendar: Literal["gregorian", "lunar"]
    original_lunar_input: LunarDateInput | None
    data_quality_grade: Literal["A", "B", "C", "D"]
    is_partial: bool
    undetermined_fields: list[str]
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
    candidates: Annotated[list[CandidateSet], Field(max_length=2)]
    boundary_flags: list[BoundaryFlag]
    limitations: list[Limitation]
    evidence: Evidence
    settings_applied: CalendarRuleSettings
    rule: RuleManifest

    @classmethod
    def from_domain(cls, value: domain.CalendarResult) -> Self:
        original = value.original_lunar_input
        return cls.model_validate(
            {
                "input_calendar": value.input_calendar.value,
                "original_lunar_input": (
                    None
                    if original is None
                    else LunarDateInput(
                        year=original.year,
                        month=original.month,
                        is_leap_month=original.is_leap_month,
                        day=original.day,
                    )
                ),
                "data_quality_grade": value.data_quality_grade.value,
                "is_partial": value.is_partial,
                "undetermined_fields": list(value.undetermined_fields),
                "moment": NormalizedMoment.from_domain(value.moment),
                "true_solar_time": TrueSolarTimeCorrection.from_domain(
                    value.true_solar_time
                ),
                "shichen": (
                    None
                    if value.shichen is None
                    else ShichenResult.from_domain(value.shichen)
                ),
                "jie_interval": (
                    None
                    if value.jie_interval is None
                    else JieInterval.from_domain(value.jie_interval)
                ),
                "is_after_lichun": value.is_after_lichun,
                "year_pillar": _ganzhi(value.year_pillar),
                "year_pillar_by_boundary": YearPillarByBoundary.from_domain(
                    value.year_pillar_by_boundary
                ),
                "month_pillar": _ganzhi(value.month_pillar),
                "day_pillar": _ganzhi(value.day_pillar),
                "hour_pillar": _ganzhi(value.hour_pillar),
                "judgment_date": value.judgment_date,
                "effective_date": value.effective_date,
                "lunar_date_original": _lunar_date(value.lunar_date_original),
                "lunar_date_effective": _lunar_date(value.lunar_date_effective),
                "candidates": [CandidateSet.from_domain(c) for c in value.candidates],
                "boundary_flags": [
                    BoundaryFlag.from_domain(flag) for flag in value.boundary_flags
                ],
                "limitations": [
                    Limitation.from_domain(item) for item in value.limitations
                ],
                "evidence": Evidence.from_domain(value.evidence),
                "settings_applied": CalendarRuleSettings.from_domain(
                    value.settings_applied
                ),
                "rule": RuleManifest.from_domain(value.rule),
            }
        )


# --- Lunar conversions (User Story 4) -------------------------------------------------


class LunarMonth(BaseModel):
    model_config = _RESPONSE

    month: int = Field(ge=1, le=12)
    is_leap_month: bool
    start_date: dt.date
    days: Annotated[
        Literal[29, 30], WithJsonSchema({"type": "integer", "enum": [29, 30]})
    ]
    source: Literal["astronomical", "authority_override"]

    @classmethod
    def from_domain(cls, value: domain.LunarMonth) -> Self:
        return cls.model_validate(
            {
                "month": value.month,
                "is_leap_month": value.is_leap_month,
                "start_date": value.start_date,
                "days": value.days,
                "source": value.source.value,
            }
        )


class LunarYearInfo(BaseModel):
    model_config = _RESPONSE

    lunar_year: int
    first_day_date: dt.date
    leap_month: Annotated[int, Field(ge=1, le=12)] | None
    months: Annotated[list[LunarMonth], Field(min_length=12, max_length=13)]
    table_basis: _UtcPlus8
    rule: RuleManifest

    @classmethod
    def from_domain(cls, value: domain.LunarYearInfo) -> Self:
        return cls(
            lunar_year=value.lunar_year,
            first_day_date=value.first_day_date,
            leap_month=value.leap_month,
            months=[LunarMonth.from_domain(month) for month in value.months],
            table_basis="utc_plus_8",
            rule=RuleManifest.from_domain(value.rule),
        )


class LunarConversionResult(BaseModel):
    model_config = _RESPONSE

    gregorian_date: dt.date
    lunar_date: LunarDate
    lunar_year_info: LunarYearInfo
    boundary_flags: list[BoundaryFlag]
    rule: RuleManifest

    @classmethod
    def from_domain(cls, value: domain.LunarConversion) -> Self:
        return cls(
            gregorian_date=value.gregorian_date,
            lunar_date=LunarDate.from_domain(value.lunar_date),
            lunar_year_info=LunarYearInfo.from_domain(value.lunar_year_info),
            boundary_flags=[
                BoundaryFlag.from_domain(flag) for flag in value.boundary_flags
            ],
            rule=RuleManifest.from_domain(value.rule),
        )


# --- Serialization shared by the router and the parity test (SC-010) ----------------


def serialize_calendar_result(result: domain.CalendarResult) -> bytes:
    """The `POST /birth-moment` 200 body of a service result."""
    return CalendarResult.from_domain(result).model_dump_json().encode("utf-8")


def serialize_solar_terms(
    year: int, terms: Sequence[domain.SolarTerm], rule: domain.RuleManifest
) -> bytes:
    """The `GET /solar-terms/{year}` 200 body of a service result."""
    response = SolarTermsResponse(
        year=year,
        terms=[SolarTerm.from_domain(term) for term in terms],
        rule=RuleManifest.from_domain(rule),
    )
    return response.model_dump_json().encode("utf-8")


def serialize_lunar_conversion(conversion: domain.LunarConversion) -> bytes:
    """The 200 body of `POST /lunar/from-gregorian` and `POST /lunar/to-gregorian`."""
    return (
        LunarConversionResult.from_domain(conversion).model_dump_json().encode("utf-8")
    )


def serialize_lunar_year_info(info: domain.LunarYearInfo) -> bytes:
    """The `GET /lunar/years/{lunar_year}` 200 body of a service result."""
    return LunarYearInfo.from_domain(info).model_dump_json().encode("utf-8")


# --- Errors --------------------------------------------------------------------------


def calendar_api_error(error: CalendarError) -> ApiError:
    """The contract error of a domain error; `details` are whitelisted already.

    Shared by the calendar and BaZi routers (002 FR-004: same code, same details).
    """
    details = error.details
    return ApiError(
        ErrorCode(error.code.value),
        details=ErrorDetails(
            candidates=_candidates(details.get("candidates")),
            offset_before=_offset_detail(details.get("offset_before")),
            offset_after=_offset_detail(details.get("offset_after")),
            gap_minutes=_int_detail(details.get("gap_minutes")),
            field=_str_detail(details.get("field")),
            allowed_values=_list_detail(details.get("allowed_values")),
        ),
    )


def _candidates(value: DetailValue | None) -> list[AmbiguousTimeCandidate] | None:
    if not isinstance(value, tuple):
        return None
    return [
        AmbiguousTimeCandidate(
            occurrence=Occurrence(str(item["occurrence"])),
            utc_offset=UtcOffset(str(item["utc_offset"])),
            is_dst=bool(item["is_dst"]),
        )
        for item in value
        if not isinstance(item, str)
    ]


def _offset_detail(value: DetailValue | None) -> UtcOffset | None:
    return UtcOffset(value) if isinstance(value, str) else None


def _int_detail(value: DetailValue | None) -> int | None:
    return value if isinstance(value, int) else None


def _str_detail(value: DetailValue | None) -> str | None:
    return value if isinstance(value, str) else None


def _list_detail(value: DetailValue | None) -> list[str] | None:
    if not isinstance(value, tuple):
        return None
    return [item for item in value if isinstance(item, str)]
