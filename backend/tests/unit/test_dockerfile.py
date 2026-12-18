"""Static checks on `backend/Dockerfile` (tasks T161, T164; SPEC-011).

The runtime stage runs as uid 10001, so every file it copies from the builder must be
readable by that user. The first CI `docker` job (PR #1, 2026-12-17) failed at startup
with `EphemerisIntegrityError: ephemeris file is unreadable`: the builder writes
`de440s.bsp` as root with mode 0600 and a plain `COPY --from=builder` keeps it.

The post-merge `image-scan` gate (backend-ci run 50285535477, 2026-12-18) adds the
checks on Debian security upgrades and on removing the base image's pip.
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


def simple_commands(cmd: str) -> list[list[str]]:
    """Split a RUN command into simple commands at `;`, `&&`, `||` and `|`."""
    lexer = shlex.shlex(cmd, posix=True, punctuation_chars=True)
    lexer.whitespace_split = True
    commands: list[list[str]] = [[]]
    for token in lexer:
        if token and set(token) <= set(";&|"):
            commands.append([])
        else:
            commands[-1].append(token)
    return [words for words in commands if words]


def install_dir_mode(words: list[str], target_dir: str) -> int | None:
    """Mode of an `install -d ... -m <mode> ... <target_dir>` command, else None."""
    if words[:1] != ["install"] or "-d" not in words or target_dir not in words:
        return None
    if "-m" not in words or words.index("-m") + 1 >= len(words):
        return None
    value = words[words.index("-m") + 1]
    return int(value, 8) if value.isdigit() else None


def test_simple_command_helpers() -> None:
    cmd = "set -eu; install -d -o root -g root -m 0755 /a /a/b && echo 'x; y' | cat"
    assert simple_commands(cmd) == [
        ["set", "-eu"],
        ["install", "-d", "-o", "root", "-g", "root", "-m", "0755", "/a", "/a/b"],
        ["echo", "x; y"],
        ["cat"],
    ]
    install = simple_commands(cmd)[1]
    assert install_dir_mode(install, "/a/b") == 0o755
    assert install_dir_mode(install, "/c") is None
    assert install_dir_mode(["install", "-d", "/a/b"], "/a/b") is None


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
    modes = [
        mode
        for cmd in before_copy
        for words in simple_commands(cmd)
        if (mode := install_dir_mode(words, target_dir)) is not None
    ]
    assert modes, f"runtime stage must `install -d -m <mode>` {target_dir} before COPY"
    mode = modes[0]
    write_other = stat.S_IWGRP | stat.S_IWOTH
    assert mode & stat.S_IROTH and mode & stat.S_IXOTH, oct(mode)
    assert mode & write_other == 0, f"ephemeris directory is writable: {oct(mode)}"


# Post-merge image-scan gate (backend-ci run 50285535477 on main 4362e15, 2026-12-18):
# Trivy failed on (1) passwd / login.defs 1:4.17.4-2 from the python:3.14-slim base
# (CVE-2026-150246, fixed in Debian security 1:4.17.5-0+deb13u1) and (2) setuptools
# 70.3.0 (CVE-2025-47273), listed by the third-party SBOM
# /usr/local/lib/python3.14/site-packages/pip/_vendor/bom.cdx.json that the base
# image's pip ships for its vendored pkg_resources. The runtime never needs pip.


def runtime_root_runs(text: str | None = None) -> list[str]:
    """Runtime-stage RUN commands that run as root, before the first `USER`."""
    if text is None:
        text = DOCKERFILE.read_text(encoding="utf-8")
    commands: list[str] = []
    for i in parse_instructions(text):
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


PIP_UNINSTALL = ["-m", "pip", "uninstall"]


def pip_self_uninstall_flags(runs: list[str]) -> list[list[str]]:
    """Flags of every `... -m pip uninstall [flags] pip` simple command in `runs`."""
    found: list[list[str]] = []
    for cmd in runs:
        for words in simple_commands(cmd):
            for start in range(len(words)):
                if words[start : start + len(PIP_UNINSTALL)] != PIP_UNINSTALL:
                    continue
                rest = words[start + len(PIP_UNINSTALL) :]
                if "pip" in [w for w in rest if not w.startswith("-")]:
                    found.append([w for w in rest if w.startswith("-")])
    return found


def assert_runtime_uninstalls_pip(text: str | None = None) -> None:
    removals = pip_self_uninstall_flags(runtime_root_runs(text))
    assert removals, (
        "runtime stage must uninstall the base image's pip (vendored setuptools "
        "70.3.0 via pip/_vendor/bom.cdx.json)"
    )
    assert any("--yes" in flags or "-y" in flags for flags in removals), removals


def test_pip_uninstall_check_on_synthetic_dockerfiles() -> None:
    base = (
        "FROM python AS runtime\n"
        "RUN set -eu; apt-get update; apt-get upgrade -y\n"
        "{extra}"
        "USER 10001:10001\n"
        "RUN python -m pip uninstall --yes pip\n"
    )
    with pytest.raises(AssertionError, match="must uninstall the base image's pip"):
        assert_runtime_uninstalls_pip(base.format(extra=""))
    with pytest.raises(AssertionError):
        assert_runtime_uninstalls_pip(
            base.format(extra="RUN python -m pip uninstall pip\n")
        )
    with pytest.raises(AssertionError):
        assert_runtime_uninstalls_pip(
            base.format(extra="RUN python -m pip uninstall --yes pipx\n")
        )
    assert_runtime_uninstalls_pip(
        base.format(
            extra="RUN python -m pip uninstall --yes \\\n    --no-input pip && true\n"
        )
    )


def test_runtime_stage_uninstalls_the_base_image_pip_as_root() -> None:
    assert_runtime_uninstalls_pip()
