"""Zones whose region keeps its own lunar calendar table (FR-014; research R-11; T124).

Results always use the UTC+8 table (`lunar_table_basis = utc_plus_8`); for a birth
zone in one of these regions `LOCAL_LUNAR_TABLE_MAY_DIFFER` warns that the local table
may give another lunar date or new year. Korea (`Asia/Seoul` and its tzdb backward link
`ROK`, `Asia/Pyongyang`, UTC+9 tables) and Vietnam (`Asia/Ho_Chi_Minh` and its legacy
alias `Asia/Saigon`, UTC+7 table). Part of the rule version (pinned by the T165 golden
snapshot).
"""

from __future__ import annotations

from typing import Final

LOCAL_LUNAR_TABLE_REGIONS: Final[frozenset[str]] = frozenset(
    {"Asia/Seoul", "ROK", "Asia/Pyongyang", "Asia/Ho_Chi_Minh", "Asia/Saigon"}
)


def has_local_lunar_table(zone_name: str) -> bool:
    """Whether results for `zone_name` may differ from the local lunar table."""
    return zone_name in LOCAL_LUNAR_TABLE_REGIONS
