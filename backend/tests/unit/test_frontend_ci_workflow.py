"""Static checks on `.github/workflows/frontend-ci.yml` (T172; OD-02, OD-04; R-20)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from tests.unit.test_backend_ci_workflow import (
    GATE_FLAGS,
    block,
    steps,
    top_level_keys,
)
from tests.unit.test_backend_ci_workflow import WORKFLOW as BACKEND_WORKFLOW

WORKFLOW = BACKEND_WORKFLOW.with_name("frontend-ci.yml")
FRONTEND = Path(__file__).resolve().parents[3] / "frontend"
# U-06 and SPEC-007, owner-approved 2026-12-19.
PATHS = [
    "frontend/**",
    "backend/src/**",
    "backend/pyproject.toml",
    "backend/uv.lock",
    "specs/002-bazi-chart/contracts/**",
    ".github/workflows/frontend-ci.yml",
]
# (what the step is, text only that step contains), in the order of T172.
ORDERED_STEPS = [
    ("install frontend", "corepack pnpm install --frozen-lockfile"),
    ("install openapi tool", "corepack pnpm --dir tools/openapi install"),
    ("eslint", "corepack pnpm lint"),
    ("prettier --check", "corepack pnpm format:check"),
    ("vue-tsc --noEmit", "corepack pnpm typecheck"),
    ("regenerate API types", "corepack pnpm gen:api"),
    ("vitest", "corepack pnpm test"),
    ("vite build", "corepack pnpm build"),
    ("playwright and axe", "corepack pnpm test:e2e"),
    ("audit frontend", "corepack pnpm audit"),
    ("audit openapi tool", "corepack pnpm --dir tools/openapi audit"),
    ("trivy image gate", "--exit-code 1"),
]


def text() -> str:
    assert WORKFLOW.is_file(), "missing .github/workflows/frontend-ci.yml"
    return WORKFLOW.read_text(encoding="utf-8")


def job_steps() -> list[str]:
    jobs = block(text().splitlines(), "jobs", 0)
    assert top_level_keys(
        [line for line in jobs if not line.strip().startswith("#")]
    ) == {"frontend"}
    return steps(block(jobs, "frontend", 2))


def position(needle: str) -> int:
    found = [
        n
        for n, step in enumerate(job_steps())
        if re.search(re.escape(needle) + r"(?![\w:-])", step)
    ]
    assert len(found) == 1, f"{needle!r} found in steps {found}"
    return found[0]


def step(needle: str) -> str:
    return job_steps()[position(needle)]


@pytest.mark.parametrize("event", ["pull_request", "push"])
def test_trigger_paths(event: str) -> None:
    trigger = block(block(text().splitlines(), "on", 0), event, 2)
    paths = [
        line.strip().removeprefix("- ").strip('"')
        for line in block(trigger, "paths", 4)
        if line.strip()
    ]
    assert paths == PATHS


def test_triggers() -> None:
    on = block(text().splitlines(), "on", 0)
    assert top_level_keys(on) == {"pull_request", "push"}
    assert "    branches: [main]" in block(on, "push", 2)


def test_release_tags_run_the_release_gate() -> None:
    # Constitution release gate: E2E and image scan. GitHub ignores `paths` for
    # tag pushes, so every release tag runs this job (owner decision 2026-12-23).
    push = block(block(text().splitlines(), "on", 0), "push", 2)
    assert '    tags: ["v*"]' in push
    jobs = block(text().splitlines(), "jobs", 0)
    assert not [line for line in jobs if re.match(r"\s+(- )?if:", line)]


def test_node_and_pnpm_versions() -> None:
    assert 'node-version: "24.18.1"' in step("actions/setup-node")
    assert 'test "$(corepack pnpm --version)" = "12.30.1"' in text()
    manifest = (FRONTEND / "package.json").read_text(encoding="utf-8")
    assert '"packageManager": "pnpm@12.30.1"' in manifest
    assert '"node": "24.18.1"' in manifest


def test_actions_are_pinned_to_full_commit_shas() -> None:
    uses = re.findall(r"uses:\s*(\S+)(.*)", text())
    assert uses
    for action, comment in uses:
        assert re.fullmatch(r"[\w./-]+@[0-9a-f]{40}", action), action
        assert re.fullmatch(r"\s+# v\d+\.\d+\.\d+", comment), f"{action}: tag comment"


def test_least_privilege() -> None:
    lines = text().splitlines()
    permissions = [line.strip() for line in block(lines, "permissions", 0)]
    assert [line for line in permissions if line] == ["contents: read"]
    assert text().count("permissions:") == 1
    assert "secrets." not in text()
    assert "persist-credentials: false" in step("actions/checkout")


def test_step_order() -> None:
    order = [position(needle) for _, needle in ORDERED_STEPS]
    assert order == sorted(order), dict(
        zip([name for name, _ in ORDERED_STEPS], order, strict=True)
    )


def test_no_step_is_optional() -> None:
    assert "continue-on-error" not in text()
    assert "|| true" not in text()


def test_both_installs_are_frozen_with_strict_peers() -> None:
    for needle in (ORDERED_STEPS[0][1], ORDERED_STEPS[1][1]):
        assert "--frozen-lockfile --strict-peer-dependencies" in step(needle)


def test_generated_types_must_match_the_contract() -> None:
    assert "git diff --exit-code -- src/api/schema.gen.ts" in step(
        "corepack pnpm gen:api"
    )


def test_e2e_has_the_locked_backend_and_the_verified_ephemeris() -> None:
    e2e = position("corepack pnpm test:e2e")
    assert position("uv sync --locked") < e2e
    assert position("scripts/fetch_ephemeris.py") < e2e
    assert position("corepack pnpm exec playwright install") < e2e
    cache = step("actions/cache")
    assert "path: backend/.cache/ephemeris/de440s.bsp" in cache
    assert "key: ephemeris-de440s-${{ steps.ephemeris.outputs.sha256 }}" in cache


def test_audits() -> None:
    assert step("corepack pnpm audit").endswith("--prod --audit-level high")
    # The tool project has development dependencies only: every one, every severity.
    assert step("corepack pnpm --dir tools/openapi audit").endswith("audit")


def test_trivy_gate_scans_the_frontend_image_with_the_backend_ci_binary() -> None:
    gate = step("--exit-code 1")
    assert 'trivy" image' in gate and '"$IMAGE"' in gate
    for flag in GATE_FLAGS:
        assert flag in gate, f"gate lost {flag}: {gate}"
    assert "docker build -f frontend/Dockerfile" in text()
    assert "sha256sum --check --strict" in text()
    backend = BACKEND_WORKFLOW.read_text(encoding="utf-8")
    for name in ("TRIVY_VERSION", "TRIVY_SHA256"):
        pinned = re.search(rf'{name}: "[0-9a-f.]+"', backend)
        assert pinned is not None and pinned[0] in text(), name
