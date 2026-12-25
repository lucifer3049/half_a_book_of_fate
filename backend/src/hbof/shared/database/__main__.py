"""`python -m hbof.shared.database migrate | version | rollback --yes` (003 T016).

Connects with `HBOF_DATABASE_URL`, which here must be the account that owns the tables,
not the runtime account. `version` exits with 1 when the schema is not the one this
program needs. See `backend/migrations/README.md`.
"""

from __future__ import annotations

import argparse
import os
import sys
from collections.abc import Sequence
from pathlib import Path

from hbof.shared.database.connection import DatabaseError
from hbof.shared.database.migrations import (
    SCHEMA_VERSION,
    current_version,
    migrate,
    rollback,
)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m hbof.shared.database")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("version")
    for name in ("migrate", "rollback"):
        command = commands.add_parser(name)
        command.add_argument("--directory", type=Path, default=Path("migrations"))
        if name == "rollback":
            command.add_argument(
                "--yes", action="store_true", required=True, help="deletes data"
            )
    arguments = parser.parse_args(argv)

    url = os.environ.get("HBOF_DATABASE_URL")
    if not url:
        print("HBOF_DATABASE_URL is not set", file=sys.stderr)
        return 2
    try:
        if arguments.command == "migrate":
            print(f"applied: {migrate(url, arguments.directory) or 'nothing new'}")
        elif arguments.command == "rollback":
            print(f"rolled back to version {rollback(url, arguments.directory)}")
        else:
            version = current_version(url)
            print(f"schema version {version}, needed {SCHEMA_VERSION}")
            return 0 if version == SCHEMA_VERSION else 1
    except DatabaseError as error:
        print(f"failed, nothing was changed: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
