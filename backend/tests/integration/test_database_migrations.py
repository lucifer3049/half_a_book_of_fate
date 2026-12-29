"""Migration command, runtime role and backup drill (003 T016; research R-11)."""

from __future__ import annotations

import os
import re
import shutil
from pathlib import Path

import psycopg
import pytest
from scripts import usage_backup

from hbof.shared.database.__main__ import main
from hbof.shared.database.connection import DatabaseError
from hbof.shared.database.migrations import (
    SCHEMA_VERSION,
    current_version,
    migrate,
    rollback,
)
from tests.integration.conftest import MIGRATIONS, Database

DIRECTORY = ["--directory", str(MIGRATIONS)]


def tables(database: Database) -> set[str]:
    query = "SELECT tablename FROM pg_tables WHERE schemaname = 'public'"
    with psycopg.connect(database.owner_url) as connection:
        return {name for (name,) in connection.execute(query)}


# --- files --------------------------------------------------------------------------


def test_every_migration_has_a_number_and_a_rollback() -> None:
    names = {path.name for path in MIGRATIONS.glob("[0-9]*.sql")}
    ups = sorted(name for name in names if not name.endswith(".down.sql"))
    assert [int(name[:3]) for name in ups] == list(range(1, SCHEMA_VERSION + 1))
    assert SCHEMA_VERSION >= 1
    downs = {name.replace(".sql", ".down.sql") for name in ups}
    assert names == {*ups, *downs}


# --- migrate, version, rollback -----------------------------------------------------


def test_migrate_check_and_roll_back(empty_database: Database) -> None:
    url = empty_database.owner_url
    assert current_version(url) == 0
    assert migrate(url, MIGRATIONS) == list(range(1, SCHEMA_VERSION + 1))
    assert current_version(url) == SCHEMA_VERSION
    assert current_version(empty_database.app_url) == SCHEMA_VERSION
    assert tables(empty_database) == {"ai_usage", "schema_migrations"}
    assert migrate(url, MIGRATIONS) == []

    assert rollback(url, MIGRATIONS) == SCHEMA_VERSION - 1
    assert current_version(url) == SCHEMA_VERSION - 1
    assert tables(empty_database) == {"schema_migrations"}
    assert migrate(url, MIGRATIONS) == [SCHEMA_VERSION]


def test_a_failing_migration_changes_nothing(
    empty_database: Database, tmp_path: Path
) -> None:
    (tmp_path / "001_first.sql").write_text("CREATE TABLE a (id int);")
    (tmp_path / "002_broken.sql").write_text("CREATE TABLE b (id int); SELECT 1/0;")
    with pytest.raises(DatabaseError):
        migrate(empty_database.owner_url, tmp_path)
    assert current_version(empty_database.owner_url) == 0
    assert tables(empty_database) == set()


def test_command_line(
    empty_database: Database,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setenv("HBOF_DATABASE_URL", empty_database.owner_url)
    assert main(["version"]) == 1  # not the version this program needs
    assert main(["migrate", *DIRECTORY]) == 0
    assert main(["version"]) == 0
    with pytest.raises(SystemExit):
        main(["rollback", *DIRECTORY])  # deletes data: needs --yes
    assert current_version(empty_database.owner_url) == SCHEMA_VERSION
    assert main(["rollback", "--yes", *DIRECTORY]) == 0
    assert current_version(empty_database.owner_url) == SCHEMA_VERSION - 1
    assert "password" not in "".join(capsys.readouterr())


@pytest.mark.parametrize(
    "url", [None, "postgresql://x:synthetic-secret-44@127.0.0.1:1/x", "secret-44"]
)
def test_command_line_reports_errors_without_the_url(
    url: str | None, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    if url is None:
        monkeypatch.delenv("HBOF_DATABASE_URL", raising=False)
    else:
        monkeypatch.setenv("HBOF_DATABASE_URL", url)
    assert main(["version"]) == 2
    output = capsys.readouterr()
    assert output.err
    assert "secret-44" not in output.out + output.err


# --- backup and restore -------------------------------------------------------------


@pytest.fixture
def pg_tools() -> None:
    if shutil.which("pg_dump") is None or shutil.which("pg_restore") is None:
        reason = "pg_dump / pg_restore are not on PATH"
        if os.environ.get("CI"):
            pytest.fail(reason)
        pytest.skip(reason)


def test_backup_keeps_the_password_off_the_command_line(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[tuple[list[str], dict[str, str]]] = []

    def record(command: list[str], *, check: bool, env: dict[str, str]) -> None:
        calls.append((command, env))

    monkeypatch.setattr(usage_backup.shutil, "which", lambda tool: tool)
    monkeypatch.setattr(usage_backup.subprocess, "run", record)
    usage_backup.backup("postgresql://u:synthetic-secret-77@h/d", Path("x.dump"))
    ((command, env),) = calls
    assert "synthetic-secret-77" not in " ".join(command)
    assert env["PGPASSWORD"] == "synthetic-secret-77"  # noqa: S105


@pytest.mark.usefixtures("pg_tools")
def test_backup_drill_restores_the_same_records(
    database: Database,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    insert = (
        "INSERT INTO ai_usage (created_at, month, provider, model, prompt_version, "
        "purpose, status, reserved_microusd) SELECT now(), '2026-12', 'mock', 'm', "
        "'1', 'question', 'reserved', n FROM generate_series(1, 25) AS n"
    )
    with psycopg.connect(database.owner_url) as connection:
        connection.execute(insert)
    monkeypatch.setenv("HBOF_DATABASE_URL", database.owner_url)
    assert usage_backup.main(["drill"]) == 0
    assert re.search(r"25 records.*identical", capsys.readouterr().out)
    # The restored copy is gone again.
    with psycopg.connect(database.owner_url) as connection:
        leftovers = connection.execute(
            "SELECT count(*) FROM pg_database WHERE datname LIKE 'hbof_restore_%'"
        ).fetchone()
    assert leftovers == (0,)


@pytest.mark.usefixtures("pg_tools")
def test_restore_refuses_a_database_that_already_has_records(
    database: Database, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("HBOF_DATABASE_URL", database.owner_url)
    file = tmp_path / "usage.dump"
    assert usage_backup.main(["backup", str(file)]) == 0
    assert usage_backup.main(["restore", str(file)]) != 0
    assert current_version(database.owner_url) == SCHEMA_VERSION
