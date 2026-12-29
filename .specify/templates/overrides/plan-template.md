# Implementation Plan: [FEATURE]

**Branch**: `[###-feature-name]` | **Date**: [DATE] | **Spec**: [link]

**Input**: Feature specification from `/specs/[###-feature-name]/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

[Extract from feature spec: primary requirement + technical approach from research]

## Technical Context

<!--
  ACTION REQUIRED: Replace the content in this section with the technical details
  for the project. The structure here is presented in advisory capacity to guide
  the iteration process.
-->

**Language/Version**: [e.g., Python 3.12, TypeScript 5.x or NEEDS CLARIFICATION]

**Primary Dependencies**: [e.g., FastAPI, Vue 3, Pinia or NEEDS CLARIFICATION]

**Storage**: [e.g., Stateless (no PII persisted) / PostgreSQL or N/A]

**Testing**: [e.g., Pytest, Vitest, Playwright or NEEDS CLARIFICATION]

**Target Platform**: [e.g., Linux container / Modern web browsers or NEEDS CLARIFICATION]

**Project Type**: [e.g., web-service / full-stack web application or NEEDS CLARIFICATION]

**Performance Goals**: [domain-specific, e.g., deterministic chart <50ms p95 or NEEDS CLARIFICATION]

**Constraints**: [domain-specific, e.g., timezone/DST accuracy, LLM graceful degradation, privacy constraints or NEEDS CLARIFICATION]

**Scale/Scope**: [domain-specific, e.g., MVP module scope or NEEDS CLARIFICATION]

## Constitution Check

*GATE: Must verify ALL mandatory (`MUST` / `MUST NOT`) clauses in `.specify/memory/constitution.md` before Phase 0 research. Re-check after Phase 1 design.*

*NON-NEGOTIABLE GUARD: Principles II, V, VI, and Principle VII core security baselines CANNOT be exempted in Complexity Tracking. Any conflict MUST be resolved in the design before proceeding.*

- [ ] **Principle I (Spec-Driven & Authority)**: Traced to approved `spec.md`; no unapproved scope expansion; domain rules aligned with `專案素材/`.
- [ ] **Principle II (Deterministic Core & Separation — NON-NEGOTIABLE)**: Backend pure deterministic core; calculation separated from AI interpretation; timezone/DST & calendar rules compliant.
- [ ] **Principle III (Parameterized Schools & Versions)**: School options named and saved in result metadata; no cross-system default mixing; heuristic rules versioned.
- [ ] **Principle IV (Evidence & Explicit Uncertainty)**: Structured evidence lists; candidates on low confidence; missing data explicitly marked; structured error codes.
- [ ] **Principle V (Test-First & Verification Integrity — NON-NEGOTIABLE)**: Red → Green → Refactor task ordering; reference cases, lookup tables, independent astronomical boundary fixtures, and applicable layer tests planned.
- [ ] **Principle VI (Safety & Ethics Redlines — NON-NEGOTIABLE)**: Non-fatalistic tone; input-side crisis guard (pre-LLM & pre-storage) and output-side programmatic redline check (with re-check/fallback) when applicable. If the feature opens career, money, relationship, family, common-health or major-decision topics: evidence attached, unfavourable findings stated with practical advice, fixed disclaimer (plus a see-a-doctor reminder for health), owner-approved fixed texts verified word for word by tests, and the still-closed items (diagnosis, lifespan, pregnancy, serious illness; named investments or trade timing; affair or crime accusations) blocked.
- [ ] **Principle VII (Privacy & Security — Core Baselines NON-NEGOTIABLE)**: Backend validation; no secrets in VCS; TLS & no plaintext PII in logs/errors; synthetic test fixtures only; AI consent/minimization/Prompt Injection/no-training; auth & retention boundary if persisting data; rate limiting/XSS/CORS/dependency governance.
- [ ] **Principle VIII (Modular Monolith & Simplicity)**: Independent domain modules; single shared calendar foundation; core domain decoupled from HTTP/UI/DB; KISS/YAGNI/DRY.
- [ ] **Tech Stack, Contracts, Data & Process**: Core stack respected; new third-party deps justified & owner-approved; LLM adapter/mock/degradation covered when applicable; OpenAPI contract & three-layer data model respected; applicable CI & independent review gates planned.

## Project Structure

### Documentation (this feature)

```text
specs/[###-feature]/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)
<!--
  ACTION REQUIRED: Replace the placeholder tree below with the concrete layout
  for this feature. Delete unused options and expand the chosen structure with
  real paths (e.g., backend/src/calendar, backend/src/bazi). The delivered plan
  must not include Option labels.
-->

```text
backend/
├── src/
│   ├── shared/          # Calendar foundation, safety guards, LLM adapter, common errors
│   └── [module]/        # Domain core (pure), services, API routers, schemas
└── tests/
    ├── unit/
    ├── contract/
    └── integration/

frontend/                # Include when UI is in scope for this feature
├── src/
│   ├── components/
│   ├── pages/
│   ├── stores/
│   └── services/
└── tests/
```

**Structure Decision**: [Document the selected structure and reference the real directories captured above]

## Complexity Tracking

> **Fill ONLY if Constitution Check has non-NON-NEGOTIABLE deviations that must be justified.**
> **APPROVAL GATE**: Every deviation listed below MUST obtain explicit **Project Owner approval (status + date)** BEFORE running `/speckit-tasks` or starting implementation. Deviations apply ONLY to this feature and do not automatically carry over.
> **PROHIBITED**: Do NOT use this table to exempt `NON-NEGOTIABLE` clauses (Principles II, V, VI, and Principle VII core security baselines).

| Deviated Clause | Why Needed | Impact & Risks | Simpler Alternative Rejected Because | Owner Approval (Approved/Pending + Date) |
|---|---|---|---|---|
| [e.g., Tech Stack SHOULD tool adjustment] | [specific technical need] | [risk & mitigation] | [why default option insufficient] | [Pending / Approved YYYY-MM-DD] |
