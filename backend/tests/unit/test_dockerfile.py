"""Static checks on `backend/Dockerfile` (tasks T161, T164; SPEC-011).

The runtime stage runs as uid 10001, so every file it copies from the builder must be
readable by that user. The first CI `docker` job (PR #1, 2026-12-17) failed at startup
with `EphemerisIntegrityError: ephemeris file is unreadable`: the builder writes
`de440s.bsp` as root with mode 0600 and a plain `COPY --from=builder` keeps it.

The post-merge `image-scan` gate (backend-ci run 50285535477, 2026-12-18) adds the
checks on Debian security upgrades and on removing the base image's pip.
"""

from __future__ import annotations

import re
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


def test_runtime_ephemeris_directories_exist_traversable_before_the_copy() -> None:
    # Newer BuildKit applies `COPY --chmod` to the parent directories a COPY creates
    # (found 2026-12-18 on Docker 29.8.0 / buildx 0.37.0: /opt/hbof became dr--r--r--
    # and `import hbof.main` failed with PermissionError; CI's Docker 28.0.4 did not).
    instructions = parse_instructions(DOCKERFILE.read_text(encoding="utf-8"))
    (copy,) = runtime_ephemeris_copies()
    before_copy = [
        " ".join(i.args)
        for i in instructions[: instructions.index(copy)]
        if i.stage == "runtime" and i.keyword == "RUN"
    ]
    target_dir = str(Path(copy.args[-1]).parent.as_posix())
    match = next(
        (
            m
            for cmd in before_copy
            if target_dir in cmd
            and (m := re.search(r"install -d (?:-\S+ \S+ )*-m (\d{3,4})\b", cmd))
        ),
        None,
    )
    assert match, f"runtime stage must `install -d -m <mode>` {target_dir} before COPY"
    mode = int(match.group(1), 8)
    write_other = stat.S_IWGRP | stat.S_IWOTH
    assert mode & stat.S_IROTH and mode & stat.S_IXOTH, oct(mode)
    assert mode & write_other == 0, f"ephemeris directory is writable: {oct(mode)}"


# Post-merge image-scan gate (backend-ci run 50285535477 on main 4362e15, 2026-12-18):
# Trivy failed on (1) passwd / login.defs 1:4.17.4-2 from the python:3.14-slim base
# (CVE-2026-150246, fixed in Debian security 1:4.17.5-0+deb13u1) and (2) setuptools
# 70.3.0 (CVE-2025-47273), listed by the third-party SBOM
# /usr/local/lib/python3.14/site-packages/pip/_vendor/bom.cdx.json that the base
# image's pip ships for its vendored pkg_resources. The runtime never needs pip.


def runtime_root_runs() -> list[str]:
    """Runtime-stage RUN commands that run as root, before the first `USER`."""
    commands: list[str] = []
    for i in parse_instructions(DOCKERFILE.read_text(encoding="utf-8")):
        if i.stage != "runtime":
            continue
        if i.keyword == "USER":
            break
        if i.keyword == "RUN":
            commands.append(" ".join(i.args))
    return commands


def test_runtime_stage_applies_debian_security_upgrades_as_root() -> None:
    upgrades = [
        cmd
        for cmd in runtime_root_runs()
        if "apt-get update" in cmd and "apt-get upgrade" in cmd
    ]
    assert upgrades, "runtime stage must `apt-get update && apt-get upgrade` as root"
    (cmd,) = upgrades
    assert "rm -rf /var/lib/apt/lists/*" in cmd, f"apt lists left in the image: {cmd}"


def test_runtime_stage_upgrades_before_creating_the_runtime_user() -> None:
    runs = runtime_root_runs()
    upgrade = next(
        (n for n, cmd in enumerate(runs) if "apt-get upgrade" in cmd), len(runs)
    )
    useradd = next((n for n, cmd in enumerate(runs) if "useradd" in cmd), -1)
    assert useradd >= 0, "runtime stage no longer creates the hbof user"
    assert upgrade < useradd, "passwd must be upgraded before useradd runs"


PIP_SELF_UNINSTALL = re.compile(r"-m pip uninstall (?:--?\S+ )*pip(?:\s|;|&|$)")


def test_runtime_stage_uninstalls_the_base_image_pip_as_root() -> None:
    removals = [cmd for cmd in runtime_root_runs() if PIP_SELF_UNINSTALL.search(cmd)]
    assert removals, (
        "runtime stage must uninstall the base image's pip (vendored setuptools "
        "70.3.0 via pip/_vendor/bom.cdx.json)"
    )
    assert any(re.search(r"\s(?:--yes|-y)\s", cmd) for cmd in removals), removals
