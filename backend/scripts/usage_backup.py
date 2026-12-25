"""Back up, restore and drill the AI usage database (003 T016; constitution, gate 6).

    python scripts/usage_backup.py backup FILE    pg_dump into FILE (custom format)
    python scripts/usage_backup.py restore FILE   pg_restore into an empty database
    python scripts/usage_backup.py drill          back up, restore into a new temporary
                                                  database, compare, drop that database

Connects with `HBOF_DATABASE_URL` as the account that owns the tables; `drill` must also
be allowed to create a database, and compares correctly only while AI is switched off.
Needs `pg_dump` and `pg_restore` on PATH, at least as new as the server. The password
goes to them through the environment, never through the command line.
"""

from __future__ import annotations

import argparse
import os
import secrets
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Sequence
from pathlib import Path

import psycopg
from psycopg import sql
from psycopg.conninfo import conninfo_to_dict, make_conninfo


def _run(tool: str, url: str, *arguments: str) -> None:
    program = shutil.which(tool)
    if program is None:
        raise SystemExit(f"{tool} is not on PATH")
    parameters = conninfo_to_dict(url)
    password = parameters.pop("password", None)
    target = make_conninfo(**parameters)
    environ = os.environ | ({"PGPASSWORD": str(password)} if password else {})
    subprocess.run(  # noqa: S603
        [program, "--no-password", f"--dbname={target}", *arguments],
        check=True,
        env=environ,
    )


def backup(url: str, file: Path) -> None:
    _run("pg_dump", url, "--format=custom", "--no-owner", f"--file={file}")


def restore(url: str, file: Path) -> None:
    """All or nothing; fails when the tables already exist."""
    _run("pg_restore", url, "--no-owner", "--single-transaction", str(file))


def _records(url: str) -> list[tuple[object, ...]]:
    with psycopg.connect(url) as connection:
        versions = connection.execute(
            "SELECT version, applied_at FROM schema_migrations ORDER BY version"
        ).fetchall()
        usage = connection.execute("SELECT * FROM ai_usage ORDER BY id").fetchall()
    return [*versions, *usage]


def drill(url: str) -> bool:
    name = f"hbof_restore_{secrets.token_hex(6)}"
    database = sql.Identifier(name)
    copy = make_conninfo(url, dbname=name)
    with (
        tempfile.TemporaryDirectory() as folder,
        psycopg.connect(url, autocommit=True) as server,
    ):
        file = Path(folder) / "usage.dump"
        backup(url, file)
        server.execute(sql.SQL("CREATE DATABASE {}").format(database))
        try:
            restore(copy, file)
            original, restored = _records(url), _records(copy)
        finally:
            server.execute(sql.SQL("DROP DATABASE {} WITH (FORCE)").format(database))
        count = server.execute("SELECT count(*) FROM ai_usage").fetchone()
    same = original == restored
    print(f"{count[0] if count else 0} records: {'identical' if same else 'DIFFERENT'}")
    return same


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="AI usage database backup")
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("backup", "restore"):
        commands.add_parser(name).add_argument("file", type=Path)
    commands.add_parser("drill")
    arguments = parser.parse_args(argv)
    url = os.environ.get("HBOF_DATABASE_URL")
    if not url:
        print("HBOF_DATABASE_URL is not set", file=sys.stderr)
        return 2
    try:
        if arguments.command == "backup":
            backup(url, arguments.file)
        elif arguments.command == "restore":
            restore(url, arguments.file)
        else:
            return 0 if drill(url) else 1
    except subprocess.CalledProcessError as error:
        print(f"failed: exit code {error.returncode}", file=sys.stderr)
        return 1
    except psycopg.Error as error:
        # libpq may quote the URL: print the kind of error only.
        print(f"failed: {type(error).__name__}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
