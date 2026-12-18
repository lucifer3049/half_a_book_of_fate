"""Reference fixtures agree with each other (tasks T051; R-04, R-13; plan R1, TD-4).

Fixture vs fixture only; no product code.

Solar terms (|Δ| <= 60 s, time scales per R-04):

* 寿星 vs PyEphem on **every** row of `solar_terms.csv` (SC-001 sample years, all
  1900-2100 jie, range ends, CWA-window zhongqi); the two row sets MUST be identical.
  Compared on TT (each source with its own ΔT), so ΔT models do not enter;
* 寿星 vs USNO equinoxes / solstices, 1900-2026 sample years (both on the source UT);
* 寿星 vs CWA, all 24 terms of 2026-2028 (CWA UTC+8 minutes -> UTC; 寿星 civil
  instant per D-TIME).

Lunar calendar (exact equality of month starts and leap months):

* .NET vs 寿星 over Gregorian 1901-02-19 .. 2101-01-28;
* .NET vs CWA over the months starting in 2022-2050.

⛔ T052: any difference above 60 s or any month-start / leap-month mismatch -> stop and
report to the project owner; never widen the tolerance or edit fixture values.
"""

from __future__ import annotations

from datetime import date, datetime

from tests.reference._fixtures import (
    LunarMonthRow,
    SolarTermRow,
    lunar_months,
    official_terms,
    solar_terms,
    solar_terms_pyephem,
)

TOLERANCE_S = 60.0
DOTNET_FIRST = date(1901, 2, 19)
DOTNET_LAST = date(2101, 1, 28)
CWA_LUNAR_FIRST = date(2022, 1, 1)
CWA_LUNAR_LAST = date(2050, 12, 31)


def _by_key(rows: list[SolarTermRow]) -> dict[tuple[int, str], SolarTermRow]:
    keyed = {row.key: row for row in rows}
    assert len(keyed) == len(rows), "duplicate (year, term_code) rows"
    return keyed


def _worst(deltas: dict[tuple[int, str], float]) -> tuple[tuple[int, str], float]:
    key = max(deltas, key=lambda k: abs(deltas[k]))
    return key, deltas[key]


def _seconds(a: datetime, b: datetime) -> float:
    return (a - b).total_seconds()


def test_shouxing_and_pyephem_have_identical_row_sets() -> None:
    primary = _by_key(solar_terms())
    cross = _by_key(solar_terms_pyephem())
    assert set(primary) == set(cross), (
        f"only 寿星: {sorted(set(primary) - set(cross))[:10]}; "
        f"only PyEphem: {sorted(set(cross) - set(primary))[:10]}"
    )
    jie = [key for key, row in primary.items() if row.is_jie and 1900 <= key[0] <= 2100]
    assert len(jie) == 201 * 12, "SC-005 needs every jie of 1900-2100"
    for year in (*range(1900, 2101, 10), 2024, 2025):
        assert sum(1 for key in primary if key[0] == year) == 24, year
    assert {(1899, "daxue"), (1899, "dongzhi"), (2101, "xiaohan")} <= set(primary)


def test_shouxing_vs_pyephem_on_tt_within_60_seconds() -> None:
    primary = _by_key(solar_terms())
    cross = _by_key(solar_terms_pyephem())
    deltas = {
        key: _seconds(cross[key].instant_tt, row.instant_tt)
        for key, row in primary.items()
    }
    over = {key: delta for key, delta in deltas.items() if abs(delta) > TOLERANCE_S}
    worst_key, worst = _worst(deltas)
    assert over == {}, (
        f"⛔ T052: 寿星 vs PyEphem |Δ TT| > 60 s on {len(over)} rows: "
        f"{sorted(over.items())[:10]}"
    )
    assert abs(worst) <= TOLERANCE_S, (worst_key, worst)


def test_shouxing_vs_usno_within_60_seconds() -> None:
    primary = _by_key(solar_terms())
    usno = official_terms("solar_terms_usno.csv")
    assert {row.year for row in usno} == {*range(1900, 2021, 10), 2024, 2025}
    assert len(usno) == 15 * 4
    missing = [row.key for row in usno if row.key not in primary]
    assert missing == []
    deltas = {
        row.key: _seconds(row.instant_utc, primary[row.key].instant_utc) for row in usno
    }
    over = {key: delta for key, delta in deltas.items() if abs(delta) > TOLERANCE_S}
    assert over == {}, f"⛔ T052: 寿星 vs USNO |Δ| > 60 s: {sorted(over.items())}"


def test_shouxing_vs_cwa_2026_2028_within_60_seconds() -> None:
    primary = _by_key(solar_terms())
    cwa = official_terms("cwa_solar_terms_2026_2028.csv")
    assert len(cwa) == 3 * 24
    assert {row.year for row in cwa} == {2026, 2027, 2028}
    missing = [row.key for row in cwa if row.key not in primary]
    assert missing == [], f"CWA terms without a 寿星 row: {missing}"
    deltas = {
        row.key: _seconds(row.instant_utc, primary[row.key].instant_utc) for row in cwa
    }
    over = {key: delta for key, delta in deltas.items() if abs(delta) > TOLERANCE_S}
    assert over == {}, f"⛔ T052: 寿星 vs CWA |Δ| > 60 s: {sorted(over.items())}"


def _starts(rows: list[LunarMonthRow]) -> set[tuple[int, int, bool, date]]:
    return {(*row.key, row.start_date) for row in rows}


def test_dotnet_covers_its_documented_range() -> None:
    rows = lunar_months("lunar_month_starts_dotnet.csv")
    assert rows[0].start_date == DOTNET_FIRST
    last = rows[-1]
    assert last.days is not None
    assert date.fromordinal(last.start_date.toordinal() + last.days - 1) == DOTNET_LAST


def test_dotnet_vs_shouxing_month_starts_and_leap_months_identical() -> None:
    dotnet = lunar_months("lunar_month_starts_dotnet.csv")
    shouxing = [
        row
        for row in lunar_months("lunar_month_starts_shouxing.csv")
        if DOTNET_FIRST <= row.start_date <= DOTNET_LAST
    ]
    only_dotnet = sorted(_starts(dotnet) - _starts(shouxing))
    only_shouxing = sorted(_starts(shouxing) - _starts(dotnet))
    assert (only_dotnet, only_shouxing) == ([], []), (
        f"⛔ T052: .NET vs 寿星 month starts differ: .NET only {only_dotnet[:10]}, "
        f"寿星 only {only_shouxing[:10]}"
    )
    lengths = {row.key: row.days for row in shouxing}
    assert {row.key: row.days for row in dotnet} == lengths


def test_shouxing_extends_dotnet_on_both_sides() -> None:
    rows = lunar_months("lunar_month_starts_shouxing.csv")
    assert rows[0].start_date <= date(1898, 12, 22) < rows[1].start_date
    assert rows[-1].start_date > DOTNET_LAST


def test_dotnet_vs_cwa_month_starts_and_leap_months_identical() -> None:
    cwa = lunar_months("cwa_lunar_2022_2050.csv")
    assert {row.start_date.year for row in cwa} == set(range(2022, 2051))
    dotnet = [
        row
        for row in lunar_months("lunar_month_starts_dotnet.csv")
        if CWA_LUNAR_FIRST <= row.start_date <= CWA_LUNAR_LAST
    ]
    only_dotnet = sorted(_starts(dotnet) - _starts(cwa))
    only_cwa = sorted(_starts(cwa) - _starts(dotnet))
    assert (only_dotnet, only_cwa) == ([], []), (
        f"⛔ T052: .NET vs CWA month starts differ: .NET only {only_dotnet[:10]}, "
        f"CWA only {only_cwa[:10]}"
    )
    dotnet_days = {row.key: row.days for row in dotnet}
    for row in cwa:
        if row.days is not None:
            assert row.days == dotnet_days[row.key], row
