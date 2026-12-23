"""Determinable pillar set, partial basis and undetermined field pointers (T141).

FR-037, FR-038; data-model §0.2, §1.15, §1.16, §2.25; research R-06.

`determinable_pillars` reads one chart's four pillars from a 001 `CalendarResult` (or
one of its candidates) and the upstream `LimitationCode` of every undetermined pillar.
The natal builders take the same pillars, `None` meaning undetermined, and compute
from the determinable ones only (FR-037). `undetermined_fields` lists, as RFC 6901
pointers relative to the `BaziChart`, every value made null by an undetermined year,
day or hour pillar, every gate, condition and pairing grade left `undeterminable`, and
the lists a missing pillar may leave incomplete (data-model §0.2, §0.3). Timeline
reasons (direction, jie, jiaoyun, dayun end, lichun year) belong to the Dayun and
Liunian modules and are not listed here.
"""

from __future__ import annotations

from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass
from types import MappingProxyType
from typing import Final

from hbof.bazi.domain.codes import (
    GateState,
    PairingGrade,
    PartialBasis,
    PillarPosition,
    UndeterminedReason,
)
from hbof.bazi.domain.models import (
    CongEvaluation,
    DayunStep,
    GateResult,
    GejuResult,
    HiddenStem,
    HuaqiEvaluation,
    LiunianEntry,
    PillarDetail,
    Pillars,
    UndeterminedField,
)
from hbof.calendar import CalendarResult, CandidateSet, GanZhi, LimitationCode

_ORDER: Final = (
    PillarPosition.YEAR,
    PillarPosition.MONTH,
    PillarPosition.DAY,
    PillarPosition.HOUR,
)
# 001 `CalendarResult` field holding each pillar (`Limitation.affected_fields`).
_UPSTREAM_FIELD: Final[Mapping[PillarPosition, str]] = MappingProxyType(
    {
        PillarPosition.YEAR: "year_pillar",
        PillarPosition.MONTH: "month_pillar",
        PillarPosition.DAY: "day_pillar",
        PillarPosition.HOUR: "hour_pillar",
    }
)
_REASON: Final[Mapping[PillarPosition, UndeterminedReason]] = MappingProxyType(
    {
        PillarPosition.YEAR: UndeterminedReason.YEAR_PILLAR_UNDETERMINED,
        PillarPosition.DAY: UndeterminedReason.DAY_PILLAR_UNDETERMINED,
        PillarPosition.HOUR: UndeterminedReason.HOUR_PILLAR_UNDETERMINED,
    }
)
_PARTIAL_BASIS: Final[tuple[tuple[PillarPosition, PartialBasis], ...]] = (
    (PillarPosition.HOUR, PartialBasis.WITHOUT_HOUR_PILLAR),
    (PillarPosition.DAY, PartialBasis.WITHOUT_DAY_MASTER),
    (PillarPosition.YEAR, PartialBasis.WITHOUT_YEAR_PILLAR),
)
_CONG_GATES: Final = ("a", "b", "c", "d", "e", "f", "g")
# Huaqi gate attribute → contract key (data-model §2.20).
_HUAQI_GATES: Final = (
    ("g1", "1"),
    ("g2", "2"),
    ("g3", "3"),
    ("g4", "4"),
    ("g5a", "5a"),
    ("g5b", "5b"),
    ("g6", "6"),
    ("g7", "7"),
)


@dataclass(frozen=True, slots=True)
class DeterminablePillars:
    """The four pillars of one chart; `None` marks an undetermined pillar.

    `upstream_codes` holds the 001 `LimitationCode` (or `None`) of each undetermined
    pillar only. The month pillar is always determined within one chart: a window
    across a jie is split into candidates (FR-039).
    """

    year: GanZhi | None
    month: GanZhi
    day: GanZhi | None
    hour: GanZhi | None
    upstream_codes: Mapping[PillarPosition, LimitationCode | None]

    def __post_init__(self) -> None:
        if set(self.upstream_codes) - set(self.undetermined_positions):
            raise ValueError("upstream codes are only for undetermined pillars")

    def ganzhi(self, position: PillarPosition) -> GanZhi | None:
        match position:
            case PillarPosition.YEAR:
                return self.year
            case PillarPosition.MONTH:
                return self.month
            case PillarPosition.DAY:
                return self.day
            case PillarPosition.HOUR:
                return self.hour

    @property
    def positions(self) -> tuple[PillarPosition, ...]:
        """Determinable pillar positions, year to hour (the `basis_positions`)."""
        return tuple(p for p in _ORDER if self.ganzhi(p) is not None)

    @property
    def undetermined_positions(self) -> tuple[PillarPosition, ...]:
        return tuple(p for p in _ORDER if self.ganzhi(p) is None)


def _upstream_code(
    calendar_result: CalendarResult, position: PillarPosition, *, in_candidate: bool
) -> LimitationCode | None:
    """The first 001 limitation naming the pillar field, in 001's order (§2.25).

    The late-Zi limitation is only a reminder, never the cause. Within a candidate the
    window-transition limitation is already resolved by the candidate's own year and
    month pillars, so it is not an upstream cause there either.
    """
    field = _UPSTREAM_FIELD[position]
    skipped = {LimitationCode.LATE_ZI_ADVANCE_POSSIBLE}
    if in_candidate:
        skipped.add(LimitationCode.TRANSITION_WITHIN_WINDOW)
    return next(
        (
            limitation.code
            for limitation in calendar_result.limitations
            if field in limitation.affected_fields and limitation.code not in skipped
        ),
        None,
    )


def determinable_pillars(
    calendar_result: CalendarResult, candidate: CandidateSet | None = None
) -> DeterminablePillars:
    """One chart's pillars: the result itself, or `candidate`'s year and month.

    A result with candidates needs one of them (the top level picks none, SC-007); a
    month pillar that stays undetermined fails loud instead of being guessed.
    """
    if candidate is None:
        if calendar_result.candidates:
            raise ValueError("a result with candidates needs an explicit candidate")
        year, month = calendar_result.year_pillar, calendar_result.month_pillar
    else:
        if candidate not in calendar_result.candidates:
            raise ValueError("candidate does not belong to this calendar result")
        year, month = candidate.year_pillar, candidate.month_pillar
    if month is None:
        raise ValueError("a chart needs a determined month pillar")
    day, hour = calendar_result.day_pillar, calendar_result.hour_pillar
    others = (
        (PillarPosition.YEAR, year),
        (PillarPosition.DAY, day),
        (PillarPosition.HOUR, hour),
    )
    upstream = {
        position: _upstream_code(
            calendar_result, position, in_candidate=candidate is not None
        )
        for position, ganzhi in others
        if ganzhi is None
    }
    return DeterminablePillars(
        year=year,
        month=month,
        day=day,
        hour=hour,
        upstream_codes=MappingProxyType(upstream),
    )


def partial_basis(basis: DeterminablePillars) -> tuple[PartialBasis, ...]:
    """Chart-level `partial_basis` (data-model §1.16; FR-037, FR-038)."""
    return tuple(
        code for position, code in _PARTIAL_BASIS if basis.ganzhi(position) is None
    )


class _Collector:
    def __init__(self, basis: DeterminablePillars) -> None:
        self._basis = basis
        self.fields: list[UndeterminedField] = []

    def add(self, path: str, position: PillarPosition) -> None:
        self.fields.append(
            UndeterminedField(
                path, _REASON[position], self._basis.upstream_codes.get(position)
            )
        )

    def add_null(self, path: str, position: PillarPosition, value: object) -> None:
        """List a value that must be null; a value here would be fabricated."""
        if value is not None:
            raise ValueError(
                f"{path} depends on an undetermined pillar but has a value"
            )
        self.add(path, position)


def _check_pillars(basis: DeterminablePillars, pillars: Pillars) -> None:
    details = (pillars.year, pillars.month, pillars.day, pillars.hour)
    for position, detail in zip(_ORDER, details, strict=True):
        ganzhi = basis.ganzhi(position)
        if (detail is None) != (ganzhi is None) or (
            detail is not None and detail.ganzhi != ganzhi
        ):
            raise ValueError("pillars do not match the determinable pillar set")


def _hidden_ten_gods(
    out: _Collector, prefix: str, hidden: Sequence[HiddenStem], position: PillarPosition
) -> None:
    for index, stem in enumerate(hidden):
        out.add_null(f"{prefix}/{index}/ten_god", position, stem.ten_god)


def _pillar_fields(
    out: _Collector,
    basis: DeterminablePillars,
    position: PillarPosition,
    detail: PillarDetail | None,
) -> None:
    prefix = f"/pillars/{position.value}"
    if detail is None:
        out.add(prefix, position)
        return
    day = PillarPosition.DAY
    if basis.day is None:
        out.add_null(f"{prefix}/stem_ten_god", day, detail.stem_ten_god)
        _hidden_ten_gods(out, f"{prefix}/hidden_stems", detail.hidden_stems, day)
        out.add_null(f"{prefix}/growth_stage", day, detail.growth_stage)
        out.add_null(
            f"{prefix}/growth_stage_evidence", day, detail.growth_stage_evidence
        )
        out.add_null(f"{prefix}/in_void/day_xun", day, detail.in_void.day_xun)
    if basis.year is None:
        out.add_null(
            f"{prefix}/in_void/year_xun", PillarPosition.YEAR, detail.in_void.year_xun
        )


def _undeterminable_gates(
    prefix: str, gates: Iterator[tuple[str, GateResult]]
) -> Iterator[str]:
    for key, gate in gates:
        if gate.state is GateState.UNDETERMINABLE:
            yield f"{prefix}/gates/{key}"


def _cong_paths(index: int, row: CongEvaluation) -> Iterator[str]:
    prefix = f"/geju/cong_evaluations/{index}"
    validations = row.evidence_values.yinbi_validations
    for v_index, validation in enumerate(validations):
        v_prefix = f"{prefix}/evidence_values/yinbi_validations/{v_index}"
        for c_index, condition in enumerate(validation.conditions):
            if condition.state is GateState.UNDETERMINABLE:
                yield f"{v_prefix}/conditions/{c_index}"
        if validation.pairing_grade is PairingGrade.UNDETERMINABLE:
            yield f"{v_prefix}/pairing_grade"
    gates = row.gates
    yield from _undeterminable_gates(
        prefix, ((key, getattr(gates, key)) for key in _CONG_GATES)
    )
    if row.is_yin_stem_following_trend is None:
        yield f"{prefix}/is_yin_stem_following_trend"


def _huaqi_paths(index: int, row: HuaqiEvaluation) -> Iterator[str]:
    gates = row.gates
    yield from _undeterminable_gates(
        f"/geju/huaqi_evaluations/{index}",
        ((key, getattr(gates, attribute)) for attribute, key in _HUAQI_GATES),
    )


def _geju_paths(geju: GejuResult, *, partial: bool) -> Iterator[str]:
    for index, row in enumerate(geju.cong_evaluations):
        yield from _cong_paths(index, row)
    if partial:
        # The missing year or hour stem may combine with the day stem as well.
        yield "/geju/huaqi_evaluations"
    for index, row in enumerate(geju.huaqi_evaluations):
        yield from _huaqi_paths(index, row)


def _first_missing(basis: DeterminablePillars) -> PillarPosition | None:
    """The pillar a gate or list waits for: the hour, else the day, else the year."""
    order = (PillarPosition.HOUR, PillarPosition.DAY, PillarPosition.YEAR)
    return next((p for p in order if basis.ganzhi(p) is None), None)


def undetermined_fields(
    basis: DeterminablePillars,
    *,
    pillars: Pillars,
    geju: GejuResult | None,
    dayun_steps: Sequence[DayunStep] = (),
    liunian: Sequence[LiunianEntry] = (),
) -> tuple[UndeterminedField, ...]:
    """Pillar-caused `undetermined_fields` in `BaziChart` field order (§0.2, §2.25).

    `pillars`, `geju`, `dayun_steps` and `liunian` are the chart's own sections built
    from `basis` (pass `()` when `dayun` or `liunian` is null). Every listed null is
    checked: a value where the pillar set allows none raises `ValueError`. The void hit
    positions and the Huaqi rows are listed with their value, which may be incomplete.
    """
    _check_pillars(basis, pillars)
    out = _Collector(basis)
    day, year = PillarPosition.DAY, PillarPosition.YEAR
    missing = _first_missing(basis)
    details = (pillars.year, pillars.month, pillars.day, pillars.hour)
    for position, detail in zip(_ORDER, details, strict=True):
        _pillar_fields(out, basis, position, detail)
    if basis.day is None:
        out.add("/day_master", day)
        out.add("/day_master_roots", day)
        out.add("/ten_god_counts", day)
        out.add("/void/day_xun", day)
    elif missing is not None:
        out.add("/void/day_xun/hit_positions", missing)
    if basis.year is None:
        out.add("/void/year_xun", year)
    elif missing is not None:
        out.add("/void/year_xun/hit_positions", missing)
    if basis.day is None:
        out.add_null("/geju", day, geju)
    elif geju is not None:
        for path in _geju_paths(geju, partial=missing is not None):
            if missing is None:
                raise ValueError("an undeterminable gate needs an undetermined pillar")
            out.add(path, missing)
    if basis.day is None:
        for index, step in enumerate(dayun_steps):
            prefix = f"/dayun/steps/{index}"
            out.add_null(f"{prefix}/stem_ten_god", day, step.stem_ten_god)
            _hidden_ten_gods(out, f"{prefix}/hidden_stems", step.hidden_stems, day)
        for index, entry in enumerate(liunian):
            prefix = f"/liunian/{index}"
            out.add_null(f"{prefix}/stem_ten_god", day, entry.stem_ten_god)
            _hidden_ten_gods(
                out, f"{prefix}/hidden_stem_ten_gods", entry.hidden_stem_ten_gods, day
            )
    return tuple(out.fields)
