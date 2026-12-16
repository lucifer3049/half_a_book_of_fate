"""Time-zone adapter: the locked `tzdata` package (research R-11).

The tz database version reported in every result (`tzdb_version`) is the IANA release
of the pinned `tzdata` package (`tzdata.IANA_VERSION`, e.g. `2026f`), never the
operating system's zoneinfo, whose release can differ from the locked one and is what
`PYTHONTZPATH` / `zoneinfo.TZPATH` point at. The clock-time resolution of User Story 1
(tasks T097) also lives here and reads zones from the same package.
"""

from __future__ import annotations

import tzdata


def tzdb_version() -> str:
    """The IANA release of the packaged tz database (`2026f` for tzdata 2026.6)."""
    return tzdata.IANA_VERSION
