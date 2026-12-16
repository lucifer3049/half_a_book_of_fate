"""Reads the lunar authority override table (research R-06; plan OD-03, OD-04).

File I/O lives here, outside the pure domain: this module only returns the table text,
and `hbof.calendar.domain.lunar_calendar.parse_lunar_overrides` validates it (every row
needs its evidence and approval fields). The packaged, versioned table sits next to
this module; `build_calendar_service(lunar_overrides_path=...)` may point elsewhere
(contracts/python-interface.md §2).
"""

from __future__ import annotations

from pathlib import Path
from typing import Final

PACKAGED_OVERRIDES_PATH: Final = Path(__file__).with_name(
    "lunar_authority_overrides.csv"
)


def read_lunar_overrides_text(path: Path | None = None) -> str:
    """The override table text: the packaged table, or the file at `path`."""
    return (PACKAGED_OVERRIDES_PATH if path is None else path).read_text(
        encoding="utf-8"
    )
