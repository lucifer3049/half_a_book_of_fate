"""Public interface of the shared calendar foundation (python-interface.md §1).

Other modules import from here only (Ruff `TID251` bans the internal subpackages).
`__all__` is exactly the §1 list (SPEC-008; OD-01 adds the sexagenary tools and
`MomentInstant`, 2026-12-19). This package does not depend on FastAPI:
the HTTP router lives in `hbof.calendar.api` and is mounted by `hbof.main` only.
"""

from hbof.calendar.application.service import CalendarService, build_calendar_service
from hbof.calendar.astronomy.ephemeris import EphemerisIntegrityError
from hbof.calendar.domain.errors import CalendarError, CalendarErrorCode
from hbof.calendar.domain.models import (
    BirthMomentInput,
    BoundaryFlag,
    BoundaryFlagCode,
    CalendarResult,
    CalendarRuleSettings,
    CalendarRuleSettingsInput,
    CandidateSet,
    DataQualityGrade,
    Evidence,
    GanZhi,
    GregorianDateParts,
    JieInterval,
    LateZiDay,
    LateZiHourStemBasis,
    Limitation,
    LimitationCode,
    LunarConversion,
    LunarDate,
    LunarDateInput,
    LunarDateParts,
    LunarMonth,
    LunarTableBasis,
    LunarYearInfo,
    MinuteTime,
    MomentInstant,
    NormalizedMoment,
    RuleManifest,
    ShichenCode,
    ShichenResult,
    ShichenTime,
    SolarTerm,
    SolarTermCode,
    TrueSolarTime,
    TrueSolarTimeCorrection,
    UnknownTime,
    YearBoundary,
)
from hbof.calendar.domain.rule_version import CALENDAR_RULE_VERSION
from hbof.calendar.domain.sexagenary import ganzhi_of, ganzhi_offset, year_ganzhi

__all__ = [
    # Entry point and assembly
    "CalendarService",
    "build_calendar_service",
    # Input models
    "BirthMomentInput",
    "GregorianDateParts",
    "LunarDateParts",
    "LunarDateInput",
    "MinuteTime",
    "ShichenTime",
    "UnknownTime",
    "CalendarRuleSettingsInput",
    # Output models and sub-models
    "CalendarResult",
    "NormalizedMoment",
    "TrueSolarTimeCorrection",
    "JieInterval",
    "ShichenResult",
    "SolarTerm",
    "LunarDate",
    "LunarMonth",
    "LunarYearInfo",
    "LunarConversion",
    "GanZhi",
    "CandidateSet",
    "BoundaryFlag",
    "Limitation",
    "Evidence",
    "RuleManifest",
    "CalendarRuleSettings",
    "MomentInstant",
    # Sexagenary tools (OD-01, 2026-12-19)
    "ganzhi_of",
    "year_ganzhi",
    "ganzhi_offset",
    # Enums and errors
    "DataQualityGrade",
    "SolarTermCode",
    "ShichenCode",
    "BoundaryFlagCode",
    "LimitationCode",
    "YearBoundary",
    "LateZiDay",
    "LateZiHourStemBasis",
    "TrueSolarTime",
    "LunarTableBasis",
    "CalendarError",
    "CalendarErrorCode",
    "EphemerisIntegrityError",
    "CALENDAR_RULE_VERSION",
]
