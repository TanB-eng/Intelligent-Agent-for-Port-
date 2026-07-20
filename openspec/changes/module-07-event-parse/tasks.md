## 1. Approval Gate, Branch, and Baseline

- [x] 1.1 Confirm the user explicitly approved this `tasks.md`, the D-044 static `/scenarios` handoff, and the controlled Module 03 files before running `/opsx:apply` or editing implementation/test files.
- [x] 1.2 Create/switch to a `codex/module-07-event-parse` branch, record `ba523de` (or the then-current approved HEAD) as the ownership-diff start commit, and preserve the pre-existing two superpowers deletions plus `.codegraph/daemon.pid`, `HANDOFF.md`, `UI效果图/`, and root `node_modules/` unchanged.
- [x] 1.3 Verify Node 24.14.0/npm 11.9.0, Python 3.11.9/uv 0.10.9, OpenSpec 1.3.1, and an up-to-date CodeGraph index; resolve only Module 07-relevant pending files before structural impact analysis.
- [x] 1.4 Run each existing Module 00–06 unit/integration suite separately and record the baseline counts; do not combine pytest directories that have known collection-name conflicts.
- [x] 1.5 Run and record the existing cumulative backend smoke, Module 02 golden oracle, all frontend Vitest, production build, and complete 11-test Playwright suite before implementation.
- [x] 1.6 Use CodeGraph context/impact on the public model transport, `ScenarioService`, `ScenarioConsole`, and frontend route descriptors; confirm the implementation can remain within Module 07 owned paths plus the approved Module 03 edges.

## 2. Closed Models, Prompt Boundary, and Unit Tests

- [x] 2.1 Create `tests/unit/event_parse/` fixtures with a scripted fake transport and real public scenario fixtures; ensure fixtures do not import another module's private repository/row/test helpers.
- [x] 2.2 Add failing tests for `ParseEventRequest` trimming/1–1000 bounds, request extra-field rejection, the exact `ParsedEvent` fields, warning count/length bounds, literal event/source/prompt versions, and `scenario_id` echo.
- [x] 2.3 Add failing tests for scenario-domain validation: unknown/duplicate berth IDs, closure outside 0–1440, crane count outside the selected template range, nullable numeric gaps, empty berth gaps, and required warnings without invented entities.
- [x] 2.4 Add failing prompt-boundary tests proving raw event text is delimited as untrusted data and requests for other event types/entities/metrics/strategies cannot change the closed output schema or scenario allowlists.
- [x] 2.5 Implement focused closed Pydantic request/raw-output/public-response models under `server/app/modules/event_parse/`, reusing published Module 00/01 types and `extra="forbid"` rather than duplicating `ScenarioOverrides`.
- [x] 2.6 Implement `event-parse-v1` prompt/schema construction in a separate focused module; include only selected scenario IDs/ranges needed for parsing and exclude complete prompts/responses from logs.
- [x] 2.7 Run Module 07 model/prompt unit tests, scan production code for local scenario/run/engine type copies or sensitive logging, and commit the approved contract/model group with the change ID.

## 3. Stage Controller and Stateless EventParseService

- [x] 3.1 Add failing tests for one-call success, first-invalid-then-valid repair, invalid repair returning 422, first-transport-failure retry, retry response invalid without a third call, 429/transport exhaustion returning 503, and exact call counts.
- [x] 3.2 Add failing deterministic deadline tests proving the shared 8-second budget covers both attempts and local validation, cancels/ignores remaining work, and maps exhaustion to `MODEL_UNAVAILABLE` without real sleeps.
- [x] 3.3 Add failing tests that request/scenario validation occurs before inference and that both successful and failed parses perform no database, run, event, snapshot, or file write.
- [x] 3.4 Implement one stage controller that owns the deadline and two-attempt counter, choosing the second call as either transport retry or targeted repair and making a third call structurally impossible.
- [x] 3.5 Implement `EventParseService` constructor wiring over the published Module 00 structured transport and Module 01 scenario service; do not call internal HTTP endpoints or read scenario JSON directly.
- [x] 3.6 Implement trusted provenance mapping: request-owned `scenario_id`, transport-owned actual `model_version`, fixed `event-parse-v1`, fixed `model_suggestion`, and bounded warnings; the model cannot provide these trusted fields.
- [x] 3.7 Map closed validation/domain failures after the repair allowance to `422 VALIDATION_ERROR`, unknown scenarios to 404, and transport/429/deadline failures to 503 while preserving redaction.
- [x] 3.8 Run all Module 07 service tests, verify fake-clock/call-count assertions and no-sensitive-log scans, and commit the stateless service group with the change ID.

## 4. Parse Router and API Integration

- [x] 4.1 Add `tests/integration/event_parse/` with the real Module 00 app/router discovery, public Module 01 scenario service, a temporary Module 03 app.db, and injectable scripted transport; do not modify application entry points.
- [x] 4.2 Add failing API tests for exact 200 response/OpenAPI shape, 404-before-model, 422 request/domain/repair branches, 503 transport/budget branches, and `ApiError.error.code` behavior without message-text logic.
- [x] 4.3 Add failing integration assertions that run/event row counts and existing run detail remain unchanged after every 200/404/422/503 parse outcome and that no event-parse table/metadata is registered.
- [x] 4.4 Implement Module 07 public runtime construction/exports and `router.py` with the unique `POST /api/v1/events/parse` descriptor; rely on existing Module 00 discovery and add no central registration edit.
- [x] 4.5 Verify the router accepts no undeclared fields, does not expose raw exceptions/prompts/responses, does not require an LLM key at application startup, and does not add a run-stage event.
- [x] 4.6 Run Module 07 unit+integration plus affected Module 00/01/03 integration suites, use CodeGraph callers/impact for the new public exports, and commit the API group with the change ID.

## 5. Module 03 Console Port and Descriptor Handoff

- [x] 5.1 Add failing focused tests in the existing Module 03 `ScenarioConsole` test file for the optional exact `ScenarioConsoleEventExtension` props, no-extension backward compatibility, atomic `applyDraftOverrides`, confirmation invalidation, and scenario-change context refresh.
- [x] 5.2 Add failing existing route-descriptor tests proving Module 03 retains only `/overview`, Module 07 will uniquely own `/scenarios`, a duplicate provider fails deterministically, and no `web/src/app/` edit is required.
- [x] 5.3 Make the minimum approved edit to `web/src/features/run_api_frontend/ScenarioConsole.tsx`: publish the optional render port and atomic callback without exposing the internal API client/start action or changing current form validation/POST/polling semantics.
- [x] 5.4 Make the minimum approved edit to `web/src/features/run_api_frontend/routes.tsx`: remove only the `/scenarios` descriptor, retain `/overview`, and preserve all unrelated exports and behavior.
- [x] 5.5 Run all Module 03 frontend tests and its existing Playwright journeys before adding Module 07 composition; confirm the console still works without an extension and the temporary `/scenarios` fallback is limited to this uncommitted task group.
- [x] 5.6 Implement the Module 07 route descriptor in the same task group so production discovery again has exactly one mounted `/scenarios`; prove Module 03 has no import/reference to `event_parse` and Module 00 mounted flags remain unchanged.
- [x] 5.7 Run route-registry/build tests, inspect CodeGraph impact for `ScenarioConsole`/route descriptors, and commit the atomic port+descriptor handoff group with the change ID.

## 6. Event Parse Frontend and Component Tests

- [x] 6.1 Add closed Module 07 TypeScript contract fixtures for `ParseEventRequest`, `ParsedEvent`, `ScenarioOverrides`, and `ApiError`; reject fixtures with undeclared business fields.
- [x] 6.2 Add failing API-client tests for exact POST shape, 200 decoding, 404/422/503 code branches, abort signals, and rejection of malformed success payloads.
- [x] 6.3 Implement a minimal event-parse API client in `web/src/features/event_parse/` that accepts `AbortSignal`, branches on the common error envelope, and contains no run POST method.
- [x] 6.4 Add failing `EventParsePanel` tests for preview-without-mutation, explicit model attribution/provenance, warning display, apply-through-atomic-callback, manual edit authority, and no run creation by the panel.
- [x] 6.5 Add controlled deferred-promise tests for newer-request wins, old-scenario response rejection, scenario-change preview clearing, unmount cancellation, and an extension error leaving the prior draft/confirmation intact.
- [x] 6.6 Add failing error-state tests for 503 preserving the manual form, 404 refresh/reselect guidance, and 422 validation display using `error.code` rather than parsed message text.
- [x] 6.7 Implement the focused `EventParsePanel` and composed `/scenarios` page/descriptor with stable layout dimensions, existing Ant Design controls/icons, accessible loading/error/warning states, and no hard-coded scenario/business values.
- [x] 6.8 Run all Module 07/Module 03 frontend tests plus the full Vitest suite and production build; scan for duplicate console/form/run logic and commit the frontend feature group with the change ID.

## 7. Acceptance Smoke and Cumulative Regression

- [x] 7.1 Add a cheap backend cumulative smoke under `tests/smoke/event_parse/` proving a valid parse returns a scenario-bound suggestion and leaves run/event persistence unchanged.
- [x] 7.2 Add `web/tests/smoke/event_parse.spec.ts` coverage for `parse → preview → apply → edit → confirm → exactly one POST /runs`, asserting the posted overrides equal the final explicit form values.
- [x] 7.3 Add the second Playwright path for `503 MODEL_UNAVAILABLE → preserved/manual form → confirm → exactly one POST /runs`, asserting no fake parse success, run failure, or history replay label appears.
- [x] 7.4 Add backend/frontend boundary tests or static scans that reject imports of Module 01/03 private repositories/rows, direct `runs`/`run_events` SQL, new table declarations, a Module 03→07 import, duplicate `/scenarios`, and new dependency/lockfile changes.
- [x] 7.5 Run each Module 00–07 unit/integration suite separately and require all to pass; investigate any preceding-module failure as a Module 07 regression until disproven.
- [x] 7.6 Run `uv run --project server pytest tests/smoke -q` and require the complete Module 00–07 backend cumulative suite to pass.
- [x] 7.7 Run the Module 02 golden oracle and require the policy, plan, and metrics hashes to remain exactly unchanged.
- [x] 7.8 Run all frontend Vitest, `npm --prefix web run build`, and the complete Playwright suite (existing 11 plus the two Module 07 acceptance paths) and require every test/mount to pass.
- [x] 7.9 Perform one controlled real-DeepSeek local smoke only if credentials are available, record latency/model metadata without committing cassette/secrets, and otherwise record it as intentionally not run rather than blocking CI completion. *(No `LLM_API_KEY` was configured; intentionally not run.)*

## 8. Verification, Reconciliation, and Handoff

- [ ] 8.1 Update this checklist as implementation groups complete; do not mark a task complete without its stated command/evidence and do not hide deferred work as done.
- [ ] 8.2 Run `openspec validate module-07-event-parse --strict --json`, inspect artifact/spec implementation consistency, and execute the locally available `/opsx:verify` adapter or the documented equivalent manual verify if that adapter remains unavailable.
- [ ] 8.3 Run `openspec validate --all --strict --json`, placeholder/TBD scan limited to this change/docs, `git diff --check`, and CodeGraph status/impact with no pending changed file used as authoritative evidence.
- [ ] 8.4 Compare `git diff --name-only <start-commit>..HEAD` and the working tree against charter section 9; justify only Module 07 owned paths, governance/OpenSpec artifacts, and the explicitly approved Module 03 console/routes/direct-test edges, with zero unexplained path.
- [ ] 8.5 Reconcile `方案/docs/modules/07-event-parse.md` with final behavior/test evidence/status, `方案/docs/progress.md` with exact results/next module, and `方案/docs/decisions.md` only if D-044 changed; do not broaden product/tech/architecture truth without a real change.
- [ ] 8.6 Confirm no database migration/rollback, dependency/lockfile, scenario/hash, run-state, strategy, SSE/checkpoint, or engine compatibility change exists; document rollback as removal of Module 07 plus restoration of Module 03 `/scenarios` descriptor.
- [ ] 8.7 Sync delta specs to stable specs when verification passes, archive `module-07-event-parse` only after docs/test/boundary reconciliation, and record the archived change ID in the module charter/progress.
- [ ] 8.8 Commit each remaining verification/docs/sync/archive milestone with the module/change ID, confirm active OpenSpec changes are empty, and stop before Module 08 so its context starts only from durable docs and published contracts.
