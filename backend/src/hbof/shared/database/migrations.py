"""Numbered SQL migrations (003 T016; research R-11).

`NNN_name.sql` moves the schema to version NNN and `NNN_name.down.sql` back to NNN - 1.
They run from the command line at deployment (`python -m hbof.shared.database`); the
application only compares versions.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Final

import psycopg

from hbof.shared.database.connection import transaction

#: The version this program needs.
SCHEMA_VERSION: Final = 1


def current_version(url: str) -> int:
    """0 before the first migration."""
    with transaction(url) as connection:
        return _version(connection)


def migrate(url: str, directory: Path) -> list[int]:
    """Apply every newer migration in one transaction; returns their versions."""
    with transaction(url) as connection:
        _lock(connection)
        connection.execute(
            "CREATE TABLE IF NOT EXISTS schema_migrations ("
            "version integer PRIMARY KEY, "
            "applied_at timestamptz NOT NULL DEFAULT now())"
        )
        version = _version(connection)
        applied: list[int] = []
        for path in sorted(directory.glob("[0-9]*.sql")):
            number = int(path.name[:3])
            if number <= version or path.name.endswith(".down.sql"):
                continue
            connection.execute(path.read_bytes())
            connection.execute(
                "INSERT INTO schema_migrations (version) VALUES (%s)", [number]
            )
            applied.append(number)
        return applied


def rollback(url: str, directory: Path) -> int:
    """Undo the latest migration, data included; returns the version it leaves."""
    with transaction(url) as connection:
        _lock(connection)
        version = _version(connection)
        if version == 0:
            return 0
        (path,) = directory.glob(f"{version:03}_*.down.sql")
        connection.execute(path.read_bytes())
        connection.execute(
            "DELETE FROM schema_migrations WHERE version = %s", [version]
        )
        return _version(connection)


def _lock(connection: psycopg.Connection[tuple[Any, ...]]) -> None:
    connection.execute("SELECT pg_advisory_xact_lock(hashtext('schema_migrations'))")


def _version(connection: psycopg.Connection[tuple[Any, ...]]) -> int:
    row = connection.execute("SELECT to_regclass('schema_migrations')").fetchone()
    if row is None or row[0] is None:
        return 0
    row = connection.execute("SELECT max(version) FROM schema_migrations").fetchone()
    return 0 if row is None or row[0] is None else row[0]
