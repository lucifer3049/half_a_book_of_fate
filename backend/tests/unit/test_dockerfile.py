"""Static checks on `backend/Dockerfile` (tasks T161, T164; SPEC-011).

The runtime stage runs as uid 10001, so every file it copies from the builder must be
readable by that user. The first CI `docker` job (PR #1, 2026-12-17) failed at startup
with `EphemerisIntegrityError: ephemeris file is unreadable`: the builder writes
`de440s.bsp` as root with mode 0600 and a plain `COPY --from=builder` keeps it.
"""

from __future__ import annotations

import shlex
import stat
from dataclasses import dataclass
from pathlib import Path

import pytest

DOCKERFILE = Path(__file__).resolve().parents[2] / "Dockerfile"
EPHEMERIS_NAME = "de440s.bsp"


@dataclass(frozen=True)
class Instruction:
    stage: str
    keyword: str
    args: list[str]


def parse_instructions(text: str) -> list[Instruction]:
    """Join `\\` continuations, drop comments, tag each instruction with its stage."""
    logical: list[str] = []
    pending = ""
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.endswith("\\"):
            pending += line[:-1] + " "
            continue
        logical.append(pending + line)
        pending = ""
    if pending:
        logical.append(pending)

    instructions: list[Instruction] = []
    stage = ""
    for line in logical:
        keyword, _, rest = line.partition(" ")
        keyword = keyword.upper()
        args = shlex.split(rest) if keyword in {"FROM", "COPY", "ADD"} else rest.split()
        if keyword == "FROM":
            lowered = [a.lower() for a in args]
            stage = args[lowered.index("as") + 1] if "as" in lowered else args[-1]
        instructions.append(Instruction(stage=stage, keyword=keyword, args=args))
    return instructions


def copy_flags(args: list[str]) -> dict[str, str]:
    return dict(
        arg[2:].split("=", 1) for arg in args if arg.startswith("--") and "=" in arg
    )


def test_parser_reads_stages_and_flags() -> None:
    text = (
        "# syntax=docker/dockerfile:1\n"
        "FROM base AS builder\n"
        "RUN echo a \\\n    && echo b\n"
        "FROM base AS runtime\n"
        "COPY --from=builder --chmod=0444 /a /b\n"
    )
    parsed = parse_instructions(text)
    assert [(i.stage, i.keyword) for i in parsed] == [
        ("builder", "FROM"),
        ("builder", "RUN"),
        ("runtime", "FROM"),
        ("runtime", "COPY"),
    ]
    assert copy_flags(parsed[-1].args) == {"from": "builder", "chmod": "0444"}


def runtime_ephemeris_copies() -> list[Instruction]:
    return [
        i
        for i in parse_instructions(DOCKERFILE.read_text(encoding="utf-8"))
        if i.stage == "runtime"
        and i.keyword in {"COPY", "ADD"}
        and any(EPHEMERIS_NAME in a for a in i.args if not a.startswith("--"))
    ]


def test_runtime_stage_copies_the_ephemeris_exactly_once() -> None:
    copies = runtime_ephemeris_copies()
    assert len(copies) == 1, copies
    assert copy_flags(copies[0].args).get("from") == "builder"


def test_runtime_ephemeris_copy_is_read_only_and_world_readable() -> None:
    (copy,) = runtime_ephemeris_copies()
    flags = copy_flags(copy.args)
    if "chmod" not in flags:
        pytest.fail(f"runtime COPY of {EPHEMERIS_NAME} has no --chmod: {copy.args}")
    mode = int(flags["chmod"], 8)
    write_any = stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH
    assert mode & stat.S_IROTH, f"uid 10001 cannot read the ephemeris: {oct(mode)}"
    assert mode & write_any == 0, f"ephemeris must not be writable: {oct(mode)}"
