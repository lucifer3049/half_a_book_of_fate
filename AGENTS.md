# Half a Book of Fate — Agent Guide

Single source of truth for all AI agents (Claude Code, Codex, Gemini / Antigravity). Specific tool entrypoints (`CLAUDE.md`, `GEMINI.md`) reference this file only.

## Authority & Context Pointers

Load each document when its branch applies — do not guess or rely on memory:

- **Every spec, plan, tasks, implementation, or review** → read `.specify/memory/constitution.md` first (v3.0.0, supreme authority).
  - Authority order: Constitution > approved `spec.md` > `plan.md` > `tasks.md` > code.
  - `NON-NEGOTIABLE` (no exemptions): Principles II, V, VI, and Principle VII core security baselines.
- **Domain rules & redlines** (`專案素材/` is authoritative for domain logic and ethical redlines; product proposals inside only enter scope when adopted in `spec.md`):
  - Calendar foundation (曆法：節氣、農曆、干支曆、時區、真太陽時；calendar facts take precedence here) → `專案素材/li-fa-he-xin.md`
  - BaZi (八字) → `專案素材/ba-zi-kai-fa-zi-liao-gui-ge-shu.md`
  - Zi Wei Dou Shu (紫微斗數) → `專案素材/zi-wei-dou-shu-kai-fa-gui-ge.md`
  - Yuan Chen Gong (元辰宮) → `專案素材/yuan-chen-gong-kai-fa-gui-ge-shu.md`
  - World systems reference (32 non-scope systems; reference only) → `專案素材/shi-jie-ming-li-xiang-xi-zi-liao.md`

## Core Stack (Locked)

- **Backend**: Python, FastAPI (Modular Monolith; single shared calendar foundation; all calendar & divination computation runs on backend).
- **Frontend**: Vue 3, TypeScript, Pinia (never compute charts client-side).
- **Data & Infra**: PostgreSQL, Git / GitHub, GitHub Actions, Docker.
- Default `SHOULD` toolchain and the pending decision (`TODO(AUTH_STORAGE_MODEL)`; `TODO(MVP_SCOPE)`, `TODO(CALENDAR_LIB)` and `TODO(LLM_PROVIDER)` are closed): consult `.specify/memory/constitution.md`.

## SDD Workflow (Spec Kit)

Standard feature lifecycle (one directory per feature under `specs/<NNN>-<short-name>/`):

```text
specify → clarify → plan → tasks → analyze → implement → verification
```

- **Command / skill definitions**: `.claude/skills/speckit-<step>/SKILL.md` (`speckit-specify`, `speckit-clarify`, `speckit-plan`, `speckit-tasks`, `speckit-analyze`, `speckit-implement`, `speckit-checklist`). Agents without `.claude/skills/` slash integration read the target `SKILL.md` directly and run the corresponding PowerShell script in `.specify/scripts/powershell/`.
- **Templates**: Project overrides live in `.specify/templates/overrides/` (`plan-template.md`, `tasks-template.md`) and take Priority 1 via `.specify/scripts/powershell/resolve-template.ps1`. Edit overrides there; leave upstream `.specify/templates/*.md` intact.
- **Lightweight changes** (bugfixes or pure refactoring with zero spec behavior change): trace to existing requirements, write a failing regression test first, and pass pre-merge review.

## Execution Gates & Invariants

- **Red-first TDD**: For core domain, calendar, divination algorithms, safety guards, and API contracts, place test tasks before implementation, run tests to observe Red failure, then implement to Green. Use synthetic/reference fixtures only — never real user PII.
- **Astronomical boundary tests**: Assert ±1 minute around independently verified astronomical reference timestamps; never use the system under test to compute its own expected boundary timestamps.
- **LLM isolation**: Access LLMs only through an adapter interface, mock deterministically in tests/CI, and keep deterministic chart results usable when LLM fails.
- **Dual-side safety & privacy**: Run input-side crisis interception before any external LLM call or persistence; enforce backend programmatic output redline checking (with re-check/fallback on rewrite). Keep secrets, plaintext birth datetimes, and raw user narratives out of Git, logs, and error payloads.
- **Two independent review gates** (e.g., `sdd-review`): (1) before freezing design (after `spec` + `plan` + `tasks`), and (2) before merging implementation.
- **Governance & integrity**: Record any non-`NON-NEGOTIABLE` deviation in `plan.md` Complexity Tracking and obtain explicit Project Owner approval (with date) before generating `tasks`. Never modify `.specify/memory/constitution.md` unapproved, lower test expectations, disable lint/typecheck/security scans, or fabricate verification output.

## Language & Platform Conventions

- SDD docs, review reports, and user-facing copy: Traditional Chinese (`zh-TW`), preserving RFC 2119 keywords (`MUST`, `MUST NOT`, `SHOULD`, `MAY`) and code identifiers in English.
- Core domain models & API error/domain codes: language-neutral identifiers; localize at the display layer only.
- Workspace shell: Windows PowerShell (`.specify/scripts/powershell/*.ps1`).
