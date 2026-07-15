## 1. Reproduce the horizon defect with Module 01 tests

- [x] 1.1 Add focused unit tests for `compile_capacity_calendar` proving a validated base calendar ending at minute 4320 carries its terminal capacity to a larger requested endpoint and still coalesces to exact gap-free coverage.
- [x] 1.2 Add freeze tests for zero and positive closures proving `planning_horizon_minutes` remains 4320, every effective berth/crane calendar ends at `resolved closure_minutes + 4320`, closed berths remain zero through that endpoint, and source definitions remain unchanged.
- [x] 1.3 Add a failing assertion that corrected snapshots use `snapshot_schema_version="1.2"`, then run the focused tests and record the expected pre-fix failures before changing production code.

## 2. Correct snapshot compilation and contract semantics

- [x] 2.1 Update the Module 01 calendar compiler to accept an effective endpoint beyond the validated source endpoint by carrying the final base capacity forward, without weakening source `[0,4320)` validation.
- [x] 2.2 Update `ScenarioService.freeze_snapshot` to resolve overrides first, calculate `snapshot_end_minute = closure_minutes + planning_horizon_minutes`, compile every resource calendar to that endpoint, and emit snapshot schema version 1.2.
- [x] 2.3 Increment contract section 3 Source Contract Version to 1.2 (and the consolidated document version), document the reopening anchor and endpoint formula, and update only the Module 01 charter's calendar/planning-horizon wording and fix-change status.
- [x] 2.4 Run the focused compiler/freezing/model tests until green and commit the corrected compilation/contract task group without unrelated paths.

## 3. Refresh snapshot hashes and regression coverage

- [x] 3.1 Add or update a hard-coded golden `snapshot_hash` for a corrected positive-closure snapshot; prove `scenario_start_at` remains excluded while schema version, resolved closure, planning duration, and extended calendar payload remain included.
- [x] 3.2 Update Module 01 integration and smoke assertions so all three presets freeze deterministically and each effective endpoint equals its resolved reopening minute plus 4320; do not add scheduler or feasibility assertions.
- [x] 3.3 Run `uv run --project server pytest tests/unit/scenario_data tests/integration/scenario_data -q`, the complete backend `tests/smoke` suite, and both unchanged frontend regression commands.
- [x] 3.4 Commit the golden-hash and regression task group without modifying scenario JSON or any other module's files.

## 4. Verify the fix boundary and prepare handoff

- [x] 4.1 Scan Module 01 implementation/tests for Module 02 imports or scheduling/feasibility/scarcity semantics and confirm the fix changed no other module implementation, tests, or scenario JSON.
- [x] 4.2 Compare the fix diff with the approved scope: `server/app/modules/scenario_data/`, Module 01-owned tests, contract section 3, `方案/docs/modules/01-scenario-data.md`, and this OpenSpec change; report every path outside that set.
- [x] 4.3 Run `openspec validate module-01-horizon-fix --strict`, reconcile the Module 01 charter with final test/hash evidence, and perform the installed-profile equivalent of `/opsx:verify` if no dedicated verify workflow is available.
- [x] 4.4 Ensure every task is honestly complete, commit the verified fix handoff, and stop ready for explicit sync/archive without entering Module 02.
