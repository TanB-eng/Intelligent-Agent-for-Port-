## 1. Approval, Branch, and Baseline Gates

- [x] 1.1 Confirm the user has explicitly approved this exact checklist and `/opsx:apply module-03-run-api-frontend`; before that confirmation do not modify manifests, locks, production code, tests, databases, or task checkboxes.
- [x] 1.2 Create or switch to a Module 03 implementation branch/worktree without disturbing the existing dirty items; record the start commit and exclude the two deleted `方案/docs/superpowers/*` files, `.codegraph/daemon.pid`, `HANDOFF.md`, and `UI效果图/` from every diff/stage.
- [x] 1.3 Reconfirm `openspec status --change module-03-run-api-frontend`, strict change validation, archived Module 00–02/enrichment changes, healthy CodeGraph, and the contract/charter versions before touching implementation files.
- [x] 1.4 Run and record the backend baseline with Module 00/01/02 unit+integration directories in separate pytest processes plus `uv run --project server pytest tests/smoke -q`; require all existing tests to pass. (The single combined collection command is not valid in this repository because repeated top-level test module names collide.)
- [x] 1.5 Run and record `npm --prefix web test`, `npm --prefix web run build`, and `npm --prefix web run test:e2e`; require all existing frontend tests and four stable route smokes to pass.

## 2. Controlled Dependencies and Closed Contracts

- [x] 2.1 Add only SQLAlchemy 2.x and aiosqlite to `server/pyproject.toml`, regenerate `server/uv.lock`, and verify the manifest diff contains no unrelated dependency/configuration change.
- [x] 2.2 Add only ECharts to `web/package.json`, regenerate `web/package-lock.json`, and verify the manifest diff contains no unrelated script/dependency change.
- [x] 2.3 Add failing tests in `tests/unit/run_api_frontend/test_models.py` for extra-forbid API models, `ScenarioTemplateView` ranges, `CreateRunRequest/Response`, closed statuses/strategies/selection modes, `RunSummary/Detail`, and `RunEvent` length/seq constraints; run the file and confirm failures are due to the missing Module 03 models.
- [x] 2.4 Implement the minimal closed models in `server/app/modules/run_api_frontend/models.py`, importing Module 00–02 public types rather than duplicating them; rerun `test_models.py` to green.
- [x] 2.5 Add failing tests in `tests/unit/run_api_frontend/test_read_models.py` for scenario-template derivation, committed row-to-contract mapping, FCFS defaults (`selection_mode=fcfs`, selected option null, degraded/replay false), and malformed stored JSON rejection.
- [x] 2.6 Implement `server/app/modules/run_api_frontend/read_models.py` with explicit mappings and no ORM leakage; rerun model/read-model tests to green.
- [x] 2.7 Add deliberate exports in `server/app/modules/run_api_frontend/__init__.py` and verify import tests expose only the public models, `RunService`, and `RunEventWriter`, not sessions/tables/queues.
- [x] 2.8 Commit the approved dependency/contract group with `module-03-run-api-frontend` in the commit message.

## 3. SQLite Schema, Active Slot, and Serialized Writer

- [x] 3.1 Add temporary-database fixtures in `tests/unit/run_api_frontend/conftest.py` and failing `test_persistence.py` cases for WAL, busy timeout, foreign keys, exactly two owned tables, run/event keys, immutable snapshot/result JSON columns, and the named unique active-slot constraint.
- [x] 3.2 Implement private SQLAlchemy tables, async engine/session factories, pragma setup, and rebuildable schema initialization in `server/app/modules/run_api_frontend/persistence.py`; rerun persistence tests to green.
- [x] 3.3 Add failing persistence tests proving one async command queue commits before acknowledgement, rolls back atomically on failure, exposes only committed state to independent reads, and shuts down/drains without leaked tasks.
- [x] 3.4 Implement the minimal command/future writer loop in `server/app/modules/run_api_frontend/writer.py`; keep all schema/run/event/result mutations on that loop and rerun writer tests.
- [x] 3.5 Add failing event tests for unknown runs, summary length, seq values 1/2/3 per run, independent seq per different run, rollback without seq consumption, and committed-event return values.
- [x] 3.6 Implement `RunEventWriter.append(run_id, stage, event_type, summary, payload)` through the writer transaction and make all event tests pass.
- [x] 3.7 Add failing concurrent-create persistence tests proving active statuses reserve the slot, terminal status releases it, one of two racing inserts wins, and only the named active-slot violation maps to the active-run conflict.
- [x] 3.8 Implement atomic active-slot acquisition/release helpers and stable transition guards; rerun persistence/writer concurrency tests repeatedly to prove the race is closed.
- [x] 3.9 Commit the approved persistence/writer group with the change ID in the commit message.

## 4. RunService and Asynchronous FCFS Runner

- [x] 4.1 Add failing `tests/unit/run_api_frontend/test_service.py` cases for staged strategy rejection, frozen-before-persist behavior, committed queued response, terminal read models, and restart persistence; HTTP error/list cases are covered in Group 5 integration tests.
- [x] 4.2 Implement `server/app/modules/run_api_frontend/service.py` with injected ScenarioService, writer, clock/ID providers at the boundary, and runner queue; expose only explicit create/query/transition methods and rerun service tests.
- [x] 4.3 Add failing runner lifecycle cases in the focused service test file asserting real Module 02 `build_fcfs_policy → build_schedule → simulate`, immutable snapshot reload, queued/running/completed stages, FCFS fields, and no copied metric/hash calculation.
- [x] 4.4 Implement the narrow worker and FCFS adapter in `server/app/modules/run_api_frontend/runner.py`; make the feasible lifecycle tests pass using real Module 02 public functions.
- [x] 4.5 Add failing runner cases for legal infeasible completion, redacted unexpected failure with trace ID, active-slot release in both terminal paths, persisted final event, and no selected-option/coordination fields for FCFS.
- [x] 4.6 Implement atomic terminal feasible/infeasible/failed transactions and safe exception mapping; rerun service/runner tests and verify accepted background failures do not become synchronous POST 500 responses.
- [x] 4.7 Add a fixed competition-main lifecycle test that compares persisted policy/plan/metrics fields and the three literal Module 02 golden hashes; do not compute expected digests from the code under test.
- [x] 4.8 Add startup/shutdown/recreation coverage proving writer/runner initialization, queue drain, durable reads, and no leaked task/connection symptoms across repeated service/application creation.
- [x] 4.9 Commit the approved service/runner group with the change ID in the commit message.

## 5. Scenario and Run HTTP API

- [x] 5.1 Add `tests/integration/run_api_frontend/conftest.py` with a real temporary app.db, real Module 01 ScenarioService, real Module 02 engine exports, and Module 00-compatible router registration; do not import preceding modules' test fixtures.
- [x] 5.2 Add failing scenario API cases in the consolidated integration file for sorted catalog/total, template fields and override ranges, no snapshot hash, unknown 404, repeated GET side-effect freedom, and closed response schemas.
- [x] 5.3 Implement Module 03 dependency construction and the scenario endpoints in `server/app/modules/run_api_frontend/router.py`, exporting the unique Module 00-compatible `ROUTER_DESCRIPTOR`; rerun scenario API tests.
- [x] 5.4 Add failing run API cases for valid 202, unknown 404, invalid override/extra field/future strategy 422, stable envelopes, and active-slot conflict at the persistence boundary.
- [x] 5.5 Implement POST `/runs` using RunService and exact error translation; verify concurrent creates at the writer boundary yield one creation and one `RUN_ALREADY_ACTIVE` conflict.
- [x] 5.6 Add list/detail API tests for limits/offsets/status validation, stable sorting, queued/terminal shapes, last committed seq, unknown run 404, and side-effect-free repeated GETs.
- [x] 5.7 Implement GET run list/detail endpoints and explicit read-model serialization; rerun all Module 03 API integration tests.
- [x] 5.8 Verify validation/not-found/conflict errors use Module 00 `ApiError`, unrelated exceptions remain handled by Module 00 `INTERNAL_ERROR`, and only the named active-slot integrity failure maps to `RUN_ALREADY_ACTIVE`.
- [x] 5.9 Run the real application registration/lifecycle through Module 00 discovery tests, prove no route collisions/core file edits, and commit the approved API group with the change ID in the commit message.

## 6. Scenario Console Frontend

- [x] 6.1 Add `web/src/features/run_api_frontend/types.ts` and failing type/fixture tests for the exact contract 1.1 API shapes; reject test fixtures that rely on undeclared business fields.
- [x] 6.2 Add failing `api.test.ts` cases for catalog/template/create/list/detail requests, `ApiError.code` parsing, abort signals, and the rule that POST is never automatically retried.
- [x] 6.3 Implement the minimal fetch client in `web/src/features/run_api_frontend/api.ts`; rerun client tests.
- [x] 6.4 Add failing `ScenarioConsole.test.tsx` cases for catalog loading/empty/error states, selected template loading, API-provided override constraints, explicit confirmation, fixed FCFS display, one-click-one-POST, and 404/409/422 code branches.
- [x] 6.5 Implement focused scenario list/detail/override form components and `ScenarioConsole.tsx` with no hard-coded scenario, capacity, closure, vessel, cargo, plan, or metric values; rerun console tests.
- [x] 6.6 Add failing route-descriptor tests for unique Module 03 IDs and the exact `/scenarios` `scenario-console` mount without changes to `web/src/app/`.
- [x] 6.7 Create `web/src/features/run_api_frontend/routes.tsx` with the scenario descriptor and a temporary module-owned overview component reference; run frontend unit tests and production build.
- [x] 6.8 Commit the approved scenario-console group with the change ID in the commit message.

## 7. Polling, Overview, Gantt, and Metrics

- [x] 7.1 Add failing `useRunPolling.test.tsx` cases for sequential non-overlapping polls, queued/running continuation, completed/failed/paused stop, AbortController cleanup, run-ID changes, and transient GET retry state without server-status mutation.
- [x] 7.2 Implement `web/src/features/run_api_frontend/useRunPolling.ts` with one timer/request at a time and URL-query restoration; rerun polling tests.
- [x] 7.3 Add failing pure-transform tests for berth lanes, assignment bars, cargo completion markers, relative integer minutes, deterministic ECharts data ordering, and empty plan handling.
- [x] 7.4 Implement `web/src/features/run_api_frontend/RunGantt.tsx` and its pure chart-data builder using ECharts layout constants only; rerun transform/component tests.
- [x] 7.5 Add failing `MetricCards.test.tsx` cases for returned integer metrics, positive-denominator percentages, zero-denominator N/A, synthetic-loss labeling, and absence of coordination claims.
- [x] 7.6 Implement `web/src/features/run_api_frontend/MetricCards.tsx` and rerun metric tests.
- [x] 7.7 Add failing `PortOverview.test.tsx` cases for `?run_id=` refresh recovery, queued/running state, feasible “约束校验通过”, infeasible reasons without Gantt/fake metrics, safe failed trace display, missing/unknown run, and transient transport errors.
- [x] 7.8 Implement `web/src/features/run_api_frontend/PortOverview.tsx`, snapshot/resource summaries, cargo state, and the `/overview` descriptor; rerun all feature tests.
- [x] 7.9 Run `npm --prefix web test` and `npm --prefix web run build`, inspect the bundle/type output for errors, and commit the approved overview group with the change ID in the commit message.

## 8. Integration, E2E, and Cumulative Regression Net

- [x] 8.1 Add `tests/smoke/run_api_frontend/conftest.py` and `test_run_smoke.py` covering real HTTP competition-main create→poll→completed→detail, exact golden hashes/metrics, persisted events, and service recreation against the same temporary database.
- [x] 8.2 Add a cheap backend smoke for an infeasible FCFS scenario proving `completed + feasible=false`, null plan/metrics/hash, stable reasons, and no executable result fabrication.
- [x] 8.3 Add `web/tests/smoke/run_api_frontend/fcfs-run.spec.ts` for select competition-main→confirm overrides→start once→poll terminal→open overview→refresh→same persisted Gantt/metrics.
- [x] 8.4 Extend the Module 03 Playwright file with active-run 409 and infeasible-no-Gantt journeys while reusing API-created test data; do not modify Module 00's existing route smoke file.
- [x] 8.5 Run all Module 03 backend unit/integration tests with `uv run --project server pytest tests/unit/run_api_frontend tests/integration/run_api_frontend -q` and require zero failure/skip for Module 03 acceptance scenarios.
- [x] 8.6 Run the prior backend modules in separate module-scoped pytest processes (the combined collection is invalid because repeated top-level test names collide), then run `uv run --project server pytest tests/smoke -q`; a previous-module failure blocks completion.
- [x] 8.7 Run `npm --prefix web test`, `npm --prefix web run build`, and the complete `npm --prefix web run test:e2e`; require existing four mount smokes and all Module 03 E2E paths to pass.
- [x] 8.8 Commit the approved integration/E2E/smoke group with the change ID in the commit message.

## 9. Boundary, Verification, Reconciliation, and Handoff

- [x] 9.1 Run CodeGraph affected/impact checks for Module 03 public exports and route descriptors, sync the index, and inspect any staleness banner before final structural conclusions.
- [x] 9.2 Scan production files to require no model/SSE/checkpoint/coordination/evaluation implementation, no duplicate scenario/engine formulas or hashing, no direct prior-module table/internal imports, and no business-number literals in UI rendering.
- [x] 9.3 Diff from the recorded start commit and require implementation/tests to stay within the six owned directories; allow only the four exact dependency manifests/locks and approved contract/global/OpenSpec metadata, with every other path reverted or justified in the charter before proceeding.
- [x] 9.4 Verify app.db has only Module 03's `runs`/`run_events` business tables, active-slot and event-seq constraints hold, and no migration or non-discardable production data was created.
- [x] 9.5 Run `openspec validate module-03-run-api-frontend --strict` and `openspec validate --all --strict`; then reconcile every proposal/spec/design requirement against code, tests, and task checkboxes without hiding unresolved work.
- [x] 9.6 Run the full final backend/frontend/build/Playwright/cumulative smoke commands again after documentation reconciliation and record exact counts, durations, golden values, and any skips in `方案/docs/progress.md`.
- [x] 9.7 Update the Module 03 charter with final files/behavior/tests/status, update progress and durable decisions, and update architecture/tech-stack/contract only if project-wide truth changed; do not begin Module 04.
- [x] 9.8 Present verification and boundary evidence to the user; only after user acceptance sync the three delta specs and archive `module-03-run-api-frontend`, record the archived ID, and create the final module milestone commit.
