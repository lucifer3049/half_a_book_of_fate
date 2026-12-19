"""Static checks on `.github/workflows/backend-ci.yml` (T163, T164; research R-16).

Owner decision 2026-12-18 (plan M12): the `image-scan` job also runs on
`pull_request`, so fixable HIGH / CRITICAL container findings block before merge.
PR #1 skipped image-scan by design and main went red after the merge (backend-ci run
50285535477, fixed in PR #2). The gate flags stay as decided on 2026-12-17.

PyYAML is not a dependency, so this reads the few lines it needs from the file's
fixed two-space layout instead of parsing YAML.
"""

from __future__ import annotations

from pathlib import Path

import pytest

WORKFLOW = (
    Path(__file__).resolve().parents[3] / ".github" / "workflows" / "backend-ci.yml"
)
JOB = "image-scan"
GATE_FLAGS = ["--ignore-unfixed", "--exit-code 1", "--severity HIGH,CRITICAL"]


def indent_of(line: str) -> int:
    return len(line) - len(line.lstrip(" "))


def block(lines: list[str], header: str, indent: int) -> list[str]:
    """Lines nested under the `header:` key found at `indent` spaces."""
    key = " " * indent + header + ":"
    start = next(n for n, line in enumerate(lines) if line.rstrip() == key)
    body: list[str] = []
    for line in lines[start + 1 :]:
        if line.strip() and indent_of(line) <= indent:
            break
        body.append(line)
    return body


def top_level_keys(body: list[str]) -> set[str]:
    nested = min(indent_of(line) for line in body if line.strip())
    return {
        line.strip().split(":", 1)[0]
        for line in body
        if line.strip()
        and indent_of(line) == nested
        and not line.strip().startswith("-")
    }


def job_condition(job: list[str]) -> str:
    conditions = [
        line.strip().removeprefix("if:").strip()
        for line in job
        if indent_of(line) == 4 and line.strip().startswith("if:")
    ]
    assert len(conditions) == 1, conditions
    return conditions[0]


def runs_on(condition: str, event: str) -> bool:
    """Evaluate `github.event_name ==|!= '<event>'` terms joined by `||` only."""
    assert "&&" not in condition, f"unsupported condition: {condition}"
    results: list[bool] = []
    for term in condition.split("||"):
        subject, op, value = term.split()
        assert subject == "github.event_name", term
        assert op in {"==", "!="}, term
        name = value.strip("'")
        results.append((event == name) if op == "==" else (event != name))
    return any(results)


def steps(job: list[str]) -> list[str]:
    """Each step of the job as one whitespace-normalised string."""
    found: list[list[str]] = []
    for line in block(job, "steps", 4):
        if line.lstrip().startswith("- ") and indent_of(line) == 6:
            found.append([])
        if found:
            found[-1].append(line.strip())
    return [" ".join(" ".join(step).split()) for step in found]


def workflow_lines() -> list[str]:
    return WORKFLOW.read_text(encoding="utf-8").splitlines()


def image_scan_job() -> list[str]:
    return block(block(workflow_lines(), "jobs", 0), JOB, 2)


def test_condition_helper() -> None:
    explicit = "github.event_name == 'push' || github.event_name == 'workflow_dispatch'"
    assert runs_on(explicit, "push")
    assert not runs_on(explicit, "pull_request")
    assert runs_on("github.event_name != 'schedule'", "pull_request")
    assert not runs_on("github.event_name != 'schedule'", "schedule")
    with pytest.raises(AssertionError):
        runs_on("github.event_name == 'push' && github.ref == 'x'", "push")


def test_workflow_still_has_the_triggers_image_scan_relies_on() -> None:
    triggers = top_level_keys(block(workflow_lines(), "on", 0))
    assert {"pull_request", "push", "workflow_dispatch", "schedule"} <= triggers
    assert "pull_request_target" not in triggers


@pytest.mark.parametrize("event", ["pull_request", "push", "workflow_dispatch"])
def test_image_scan_runs_on(event: str) -> None:
    condition = job_condition(image_scan_job())
    assert runs_on(condition, event), f"{JOB} skipped on {event}: if: {condition}"


def test_image_scan_stays_off_the_weekly_schedule() -> None:
    assert not runs_on(job_condition(image_scan_job()), "schedule")


def test_image_scan_needs_no_secrets() -> None:
    # Fork PRs get no secrets; the scan must not depend on any.
    assert not any("secrets." in line for line in image_scan_job())


def test_image_scan_gate_flags_unchanged() -> None:
    gates = [
        step
        for step in steps(image_scan_job())
        if 'trivy" image' in step and "--exit-code" in step
    ]
    assert len(gates) == 1, gates
    for flag in GATE_FLAGS:
        assert flag in gates[0], f"gate lost {flag}: {gates[0]}"
