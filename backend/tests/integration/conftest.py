"""A throw-away PostgreSQL database for the usage tests (003 T014a; research R-11).

`HBOF_TEST_DATABASE_URL` names a server and an account that may create databases and
roles (see `backend/migrations/README.md`). Every run creates its own database and drops
it afterwards; the database named in the URL is only used to connect. Without the
variable the tests are skipped on a developer machine and fail in CI.
"""

from __future__ import annotations

import os
import secrets
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Final

import psycopg
import pytest
from psycopg import sql
from psycopg.conninfo import make_conninfo

from hbof.shared.database.migrations import migrate

MIGRATIONS: Final = Path(__file__).resolve().parents[2] / "migrations"
APP_ROLE: Final = "hbof_app"


@dataclass(frozen=True, slots=True)
class Database:
    owner_url: str
    #: A login that has nothing but the rights of `hbof_app`.
    app_url: str


@pytest.fixture(scope="session")
def server_url() -> str:
    url = os.environ.get("HBOF_TEST_DATABASE_URL")
    if url:
        return url
    reason = "HBOF_TEST_DATABASE_URL is not set: no test database"
    if os.environ.get("CI"):
        pytest.fail(f"{reason}; database tests are mandatory in CI", pytrace=False)
    pytest.skip(reason)


@contextmanager
def temporary_database(server_url: str) -> Iterator[Database]:
    name = f"hbof_test_{secrets.token_hex(6)}"
    password = secrets.token_hex(16)
    database, login = sql.Identifier(name), sql.Identifier(f"{name}_app")
    app_role = sql.Identifier(APP_ROLE)
    with psycopg.connect(server_url, autocommit=True) as server:
        role_exists = server.execute(
            "SELECT 1 FROM pg_roles WHERE rolname = %s", [APP_ROLE]
        ).fetchone()
        if role_exists is None:
            server.execute(sql.SQL("CREATE ROLE {} NOLOGIN").format(app_role))
        server.execute(
            sql.SQL("CREATE ROLE {} LOGIN PASSWORD {} IN ROLE {}").format(
                login, sql.Literal(password), app_role
            )
        )
        server.execute(sql.SQL("CREATE DATABASE {}").format(database))
        try:
            yield Database(
                owner_url=make_conninfo(server_url, dbname=name),
                app_url=make_conninfo(
                    server_url, dbname=name, user=f"{name}_app", password=password
                ),
            )
        finally:
            server.execute(sql.SQL("DROP DATABASE {} WITH (FORCE)").format(database))
            server.execute(sql.SQL("DROP ROLE {}").format(login))
            if role_exists is None:
                server.execute(sql.SQL("DROP ROLE {}").format(app_role))


@pytest.fixture
def empty_database(server_url: str) -> Iterator[Database]:
    """A database without any table."""
    with temporary_database(server_url) as database:
        yield database


@pytest.fixture(scope="session")
def _migrated_database(server_url: str) -> Iterator[Database]:
    with temporary_database(server_url) as database:
        migrate(database.owner_url, MIGRATIONS)
        yield database


@pytest.fixture
def database(_migrated_database: Database) -> Database:
    """The migrated database without any usage record."""
    with psycopg.connect(_migrated_database.owner_url) as connection:
        if connection.execute("SELECT to_regclass('ai_usage')").fetchone() != (None,):
            connection.execute("TRUNCATE ai_usage")
    return _migrated_database
