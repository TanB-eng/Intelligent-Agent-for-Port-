## 1. Establish Module 01-owned RED coverage

- [x] 1.1 Add a Module 01 unit/integration test requiring `server/data/scenarios/regression-manifest.json` to exist, parse as JSON, and declare `manifest_version="1.0"`.
- [x] 1.2 In the same Module 01-owned test group, assert `intent_counts` has exactly the four closed keys and exact values `conflict=10`, `no-conflict=8`, `scarcity=8`, and `infeasible=4`.
- [x] 1.3 Assert the manifest contains 30 unique `scenario_id` entries, each resolves to an existing regression scenario file/loadable catalog ID, and every scarcity threshold is a positive strict integer while non-scarcity entries omit it.
- [x] 1.4 Add a Module 01 integration test proving a directory containing the named sidecar still loads exactly 33 scenarios and never exposes the manifest as a `ScenarioSummary` or snapshot.
- [x] 1.5 Run the new tests before implementation and record their expected failures for the absent manifest/sidecar exclusion; run the official conditional harness node with `-v` and record its pre-enrichment `SKIPPED` state.
- [x] 1.6 Commit the RED manifest/catalog test group without scenario-data or Module 02 changes.

## 2. Make the loader sidecar-aware

- [x] 2.1 Update `ScenarioService` discovery to skip exactly `regression-manifest.json` while preserving sorted loading, duplicate detection, error semantics, and all other `*.json` validation.
- [x] 2.2 Add edge coverage proving an invalid ordinary scenario JSON still raises `VALIDATION_ERROR`; do not introduce a general ignore pattern or runtime manifest model.
- [x] 2.3 Run focused Module 01 service/catalog tests and commit the loader task group within Module 01 owned paths.

## 3. Author eight no-conflict scenarios

- [x] 3.1 Replace `regression-11.json` through `regression-14.json` with distinct schema-valid synthetic cases whose FCFS assignments all start at `max(ETA, reopen)` and remain feasible.
- [x] 3.2 Replace `regression-15.json` through `regression-18.json` with further no-conflict cases varying controlled data dimensions such as ETA spacing, compatible berths, workloads, cargo criticality, and closure duration without introducing resource wait.
- [x] 3.3 Validate the eight cases with `ScenarioService` plus the unchanged D-036 harness using a group-specific v1.0 manifest payload, then commit the no-conflict data group.

## 4. Author ten conflict scenarios

- [x] 4.1 Replace `regression-01.json` through `regression-05.json` with distinct feasible multi-vessel cases where FCFS creates at least one resource wait later than `max(ETA, reopen)`.
- [x] 4.2 Replace `regression-06.json` through `regression-10.json` with further conflict cases varying berth compatibility, resource capacity/calendar boundaries, workload, ETA, cargo mix, and closure duration while preserving a valid plan and observable wait.
- [x] 4.3 Validate all ten cases through the unchanged D-036 harness using a group-specific v1.0 manifest payload, confirm no intent is inferred from `desired_recovery_window`/`desired_crane_count`, and commit the conflict data group.

## 5. Author eight scarcity scenarios

- [ ] 5.1 Replace `regression-19.json` through `regression-22.json` with distinct feasible constrained-resource cases whose deterministic total vessel delay is positive and stable.
- [ ] 5.2 Replace `regression-23.json` through `regression-26.json` with further scarcity cases varying original-plan ends, resource timing, workload, ETA, berth compatibility, and cargo mix while remaining feasible.
- [ ] 5.3 Choose and record a positive literal `minimum_total_vessel_delay_minutes` for every scarcity case; thresholds may be below or equal to observed deterministic delay but MUST NOT be generated or rewritten dynamically by tests.
- [ ] 5.4 Validate all eight cases and thresholds through the unchanged D-036 harness using a group-specific v1.0 manifest payload, then commit the scarcity data group.

## 6. Author four infeasible scenarios

- [ ] 6.1 Replace `regression-27.json` through `regression-30.json` with distinct source-valid cases whose default frozen snapshots make the FCFS policy return `Infeasible` with no plan.
- [ ] 6.2 Use only existing hard resource/compatibility semantics to create infeasibility; do not add intent fields, malformed source data, impossible override metadata, or Module 02 behavior changes.
- [ ] 6.3 Validate all four cases through the unchanged D-036 harness using a group-specific v1.0 manifest payload, then commit the infeasible data group.

## 7. Publish the official v1.0 sidecar and close corpus validation

- [ ] 7.1 Create `server/data/scenarios/regression-manifest.json` with the fixed contiguous mapping (01–10 conflict, 11–18 no-conflict, 19–26 scarcity, 27–30 infeasible), exact 10/8/8/4 counts, unique IDs, and scarcity-only positive integer thresholds.
- [ ] 7.2 Update the scenario-data README to describe the enriched corpus, manifest ownership, exact intent distribution, test-only/runtime/hash exclusion, and D-036 harness authority without claiming Module 01 computed the outcomes.
- [ ] 7.3 Run the Module 01 manifest/schema/catalog tests until green and confirm all 33 scenarios load and freeze with defaults.
- [ ] 7.4 Run `uv run --project server pytest tests/integration/deterministic_engine/test_regression_harness.py::test_official_manifest_validates_all_real_scenario_intents -v`; retain the raw line showing the node was executed and `PASSED`, and fail acceptance if it is `SKIPPED`.
- [ ] 7.5 Run the complete `tests/integration/deterministic_engine -v` suite and confirm the official conditional test is executed+passed within the cumulative output and the archived harness-test fix remains green.
- [ ] 7.6 Commit the official manifest, README, and final corpus corrections without modifying any Module 02 file.

## 8. Run cumulative regression and boundary gates

- [ ] 8.1 Run `uv run --project server pytest tests/unit/scenario_data tests/integration/scenario_data -q` and the complete Module 02 unit/integration regression suites required by the affected harness consumer.
- [ ] 8.2 Run the complete backend `uv run --project server pytest tests/smoke -q`, frontend `npm --prefix web test`, production `npm --prefix web run build`, and `npm --prefix web run test:e2e` commands; retain raw outputs.
- [ ] 8.3 Scan every regression JSON and snapshot payload for manifest-only intent/threshold fields, and scan Module 01 production code for Module 02 imports or duplicated feasibility/wait/delay/scarcity logic.
- [ ] 8.4 Compare `git diff --name-only` from the enrichment baseline against Module 01 owned directories plus this OpenSpec change; report every outside path and confirm all Module 02 implementation, harness, and test paths are unchanged.
- [ ] 8.5 Run `openspec validate module-01-scenario-enrichment --strict`, reconcile task/spec evidence, commit the verified implementation handoff, and stop for explicit user confirmation before any sync/archive operation.
