"""One short transaction per call (003 T015; research R-11).

Sync on purpose: psycopg's async mode does not run on the default Windows event loop,
and no transaction is held open while waiting for an AI provider.
"""

from __future__ import annotations

from collections.abc import Generator
from contextlib import contextmanager
from typing import Any, Final

import psycopg

CONNECT_TIMEOUT_SECONDS: Final = 5
#: Also bounds the wait for a lock.
STATEMENT_TIMEOUT_MS: Final = 5_000


class DatabaseError(Exception):
    """The database failed. The message is safe to print: no URL and no row values."""


@contextmanager
def transaction(url: str) -> Generator[psycopg.Connection[tuple[Any, ...]]]:
    """Commits at the end, rolls back on any exception, always closes."""
    try:
        with psycopg.connect(
            url,
            connect_timeout=CONNECT_TIMEOUT_SECONDS,
            options=f"-c statement_timeout={STATEMENT_TIMEOUT_MS}",
        ) as connection:
            yield connection
    except psycopg.Error as exc:
        # libpq may quote the URL, and `exc.diag.message_detail` the row.
        reason = exc.diag.message_primary or "no connection"
        raise DatabaseError(f"{type(exc).__name__}: {reason}") from None
