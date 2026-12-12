---

description: "Project task list template aligned with Half a Book of Fate Constitution v2.0.0 (TDD Mandatory)"
---

# Tasks: [FEATURE NAME]

**Input**: Design documents from `/specs/[###-feature-name]/`

**Prerequisites**: plan.md (required, Constitution Check passed & any Complexity Tracking approved), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests (MANDATORY per Constitution Principle V — NON-NEGOTIABLE)**: Core business logic, calendar foundation, divination algorithms, safety redline/crisis guards, and API contracts MUST follow Red → Green → Refactor. Test tasks MUST be placed before implementation tasks and verified to FAIL (Red) before implementing production code.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions and trace back to spec requirement IDs (FR-### / AC)

## Path Conventions

- **Web app (project default)**: `backend/src/`, `backend/tests/`, `frontend/src/`, `frontend/tests/`
- Adjust exact paths based on `plan.md` Project Structure

<!--
  ============================================================================
  IMPORTANT: The tasks below are SAMPLE TASKS for illustration purposes only.

  The /speckit-tasks command MUST replace these with actual tasks based on:
  - User stories & functional requirements from spec.md (with priorities P1, P2, P3...)
  - Feature requirements & Constitution Check from plan.md
  - Entities from data-model.md
  - Endpoints & error codes from contracts/
  - Reference cases & lookup tables required by Constitution Principle V

  Tasks MUST be organized by user story so each story can be:
  - Tested first (Red verified before implementation)
  - Implemented independently
  - Tested and verified independently
  - Delivered as an MVP increment

  DO NOT keep these sample tasks in the generated tasks.md file.
  ============================================================================
-->

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization and basic structure

- [ ] T001 Create project structure per implementation plan
- [ ] T002 Initialize backend/frontend project dependencies with lockfiles
- [ ] T003 [P] Configure linting, formatting, typechecking, and security scan tools

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core infrastructure that MUST be complete before ANY user story can be implemented

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

Examples of foundational tasks (adjust based on your feature):

- [ ] T004 Setup shared calendar/error/config foundation (with unit tests written first)
- [ ] T005 [P] Setup database migration framework or stateless service boundary per plan
- [ ] T006 [P] Setup API routing, unified error schema, and input validation middleware
- [ ] T007 Setup privacy-safe structured logging (no plaintext birth datetime, raw narratives, or PII)
- [ ] T008 Setup safety redline / input crisis guard or LLM adapter mock boundary (when applicable)

**Checkpoint**: Foundation ready - user story implementation can now begin in parallel

---

## Phase 3: User Story 1 - [Title] (Priority: P1) 🎯 MVP

**Goal**: [Brief description of what this story delivers]

**Independent Test**: [How to verify this story works on its own]

### Tests for User Story 1 (MANDATORY — Write First, Verify FAIL Before Implementation) ⚠️

> **RED GATE**: Write these tests FIRST using synthetic/reference fixtures (NEVER real user PII), run them, and confirm they FAIL because the feature is not yet implemented before starting any Implementation task below.

- [ ] T010 [P] [US1] Unit & reference-case tests (incl. lookup tables, boundary/error inputs, independent astronomical reference timestamps ±1 min when applicable) in backend/tests/unit/test_[name].py
- [ ] T011 [P] [US1] Deterministic rerun consistency test in backend/tests/unit/test_[name]_determinism.py
- [ ] T012 [P] [US1] Contract & integration test for [endpoint] in backend/tests/integration/test_[name].py

### Implementation for User Story 1

- [ ] T013 [P] [US1] Create domain models/schemas in backend/src/[module]/models.py
- [ ] T014 [US1] Implement pure core domain logic in backend/src/[module]/engine.py (depends on T010–T013)
- [ ] T015 [US1] Implement application service in backend/src/[module]/service.py (depends on T014)
- [ ] T016 [US1] Implement API endpoint & OpenAPI contract wiring in backend/src/[module]/router.py
- [ ] T017 [US1] Implement frontend UI & component tests (when UI is in scope) in frontend/src/[feature]/

**Checkpoint**: All User Story 1 tests pass (Green) and story works independently

---

## Phase 4: User Story 2 - [Title] (Priority: P2)

**Goal**: [Brief description of what this story delivers]

**Independent Test**: [How to verify this story works on its own]

### Tests for User Story 2 (MANDATORY — Write First, Verify FAIL Before Implementation) ⚠️

> **RED GATE**: Run tests and confirm FAIL before implementing production code.

- [ ] T018 [P] [US2] Unit & boundary tests in backend/tests/unit/test_[name].py
- [ ] T019 [P] [US2] Contract & integration tests in backend/tests/integration/test_[name].py

### Implementation for User Story 2

- [ ] T020 [P] [US2] Create domain models/schemas in backend/src/[module]/[entity].py
- [ ] T021 [US2] Implement core logic & service in backend/src/[module]/[service].py
- [ ] T022 [US2] Implement endpoint/UI integration in [location]/[file]

**Checkpoint**: User Stories 1 AND 2 both pass independently

---

## Phase 5: User Story 3 - [Title] (Priority: P3)

**Goal**: [Brief description of what this story delivers]

**Independent Test**: [How to verify this story works on its own]

### Tests for User Story 3 (MANDATORY — Write First, Verify FAIL Before Implementation) ⚠️

> **RED GATE**: Run tests and confirm FAIL before implementing production code.

- [ ] T023 [P] [US3] Unit & boundary tests in backend/tests/unit/test_[name].py
- [ ] T024 [P] [US3] Contract & integration tests in backend/tests/integration/test_[name].py

### Implementation for User Story 3

- [ ] T025 [P] [US3] Create domain models/schemas in backend/src/[module]/[entity].py
- [ ] T026 [US3] Implement core logic & service in backend/src/[module]/[service].py
- [ ] T027 [US3] Implement endpoint/UI integration in [location]/[file]

**Checkpoint**: All user stories pass independently

---

[Add more user story phases as needed, following the same pattern]

---

## Phase N: Polish, Verification & Independent Review

**Purpose**: Cross-cutting quality checks, verification, and merge readiness per Constitution

- [ ] TXXX [P] Run all applicable static analysis, formatting, typecheck, and security scans
- [ ] TXXX [P] Run full module test suite (reference cases, lookup tables, determinism, redline/crisis guards, and applicable E2E tests)
- [ ] TXXX Verify OpenAPI schema matches frontend TypeScript types (when frontend is in scope)
- [ ] TXXX Perform real interactive UI flow verification (when UI is in scope)
- [ ] TXXX Record architecture decisions / known limitations and run independent implementation review (e.g., `sdd-review`) before merge

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion - BLOCKS all user stories
- **User Stories (Phase 3+)**: All depend on Foundational phase completion
  - User stories can proceed in parallel or sequentially in priority order (P1 → P2 → P3)
- **Polish & Verification (Final Phase)**: Depends on all desired user stories being complete

### Within Each User Story

- Tests MUST be written and verified to FAIL (Red) before implementation
- Pure domain models & engines before application services
- Application services before API endpoints & UI
- Core implementation before integration
- Never alter expected test values, delete tests, or disable lint/type checks to force Green

### Parallel Opportunities

- Tasks marked [P] touch independent files and have no incomplete dependencies
- Test authoring tasks marked [P] within a story may run in parallel prior to implementation
- Independent user stories may proceed in parallel after Foundational phase completes

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL - blocks all stories)
3. Complete Phase 3: User Story 1 (Red → Green → Refactor)
4. **STOP and VALIDATE**: Verify all User Story 1 ACs independently
5. Run pre-merge independent review and applicable CI gates

### Incremental Delivery

1. Complete Setup + Foundational → Foundation ready
2. Deliver each User Story in priority order with TDD and independent verification
3. Complete Polish, Verification & Independent Review before merging to protected branch

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- Always verify tests FAIL (Red) before implementing production code
- Use only synthetic/reference test fixtures — NEVER real user PII
- Do not fabricate test, build, or scan results
