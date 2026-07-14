## 1. Strict scenario contracts and service boundary

- [x] 1.1 Add focused unit tests for strict scalar/model validation, unknown fields, IDs/references, TEU conservation, complete original plans, cargo criticality/deadline rules, contiguous cargo sequence, and exact `[0,4320)` base-calendar coverage.
- [x] 1.2 Implement the minimal frozen Pydantic models, module domain errors, internal `ScenarioDefinition`, and `ScenarioService` signatures under `server/app/modules/scenario_data/` until task 1.1 passes; do not add a router, database model, or Module 02 import.
- [x] 1.3 Add service tests proving `list_scenarios() -> tuple[ScenarioSummary, ...]` is sorted, `get_scenario() -> ScenarioSnapshot` uses defaults, and unknown/invalid inputs expose safe `NOT_FOUND`/`VALIDATION_ERROR` semantics.
- [x] 1.4 Run the focused contract/service tests and commit the contracts task group without staging pre-existing unrelated paths.

## 2. Canonical JSON and snapshot hashing

- [x] 2.1 Add unit tests for NFC string/key normalization, Unicode code-point key ordering, compact UTF-8 bytes, preserved array order, integer/boolean distinction, float and unsupported-value rejection, normalized-key collisions, and the two explicit unordered ID-set fields.
- [x] 2.2 Add a manually reproducible golden JSON fixture with expected canonical bytes and SHA-256, then implement the single public `canonical_json_sha256` function until all canonicalization tests pass.
- [x] 2.3 Add snapshot-hash tests proving exactly `snapshot_hash` and `scenario_start_at` are excluded while original-plan, desired-soft-demand, override, resource, cargo, rate, and cost fields participate; implement hash construction without a Module 02 dependency.
- [x] 2.4 Run the focused canonical/hash tests and commit the hashing task group without unrelated paths.

## 3. Override compilation and immutable freezing

- [x] 3.1 Add tests for default/null resolution and pointwise compilation of closure, closed berths, and available-crane ceilings into complete effective calendars, including boundary splitting, adjacent-segment coalescing, invalid overrides, and post-compilation coverage validation.
- [x] 3.2 Implement pure calendar validation/composition and `freeze_snapshot()` so source definitions remain unchanged across repeated freezes and nested snapshot mutation attempts fail.
- [x] 3.3 Add the competition-preset structural predicate test using only desired-window intersection and integer desired-demand/capacity comparison on reopened segments; assert that no feasible/infeasible/scarcity/delay/cost result or Module 02 call exists.
- [x] 3.4 Run the focused freezing/immutability/structural tests and commit the snapshot task group without unrelated paths.

## 4. Versioned synthetic scenario catalog

- [x] 4.1 Add `server/data/scenarios/README.md` documenting synthetic provenance, schema/version conventions, stable IDs, default display anchors, and the non-solving meaning of desired soft-demand fields.
- [x] 4.2 Add the basic, competition, and pressure preset JSON files; ensure the competition default snapshot meets the approved structural predicate and all three files contain complete original plans and resource calendars.
- [x] 4.3 Add thirty individually versioned regression JSON files covering schema/reference/calendar/override/hash boundary combinations without embedding feasible, infeasible, or scarcity labels.
- [x] 4.4 Add catalog enumeration tests requiring exactly 33 unique scenario IDs, the approved preset-kind counts, deterministic summary order, valid default snapshots, and stable hashes for every file.
- [x] 4.5 Run all catalog tests and commit the scenario-data task group without unrelated paths.

## 5. Integration and cumulative regression

- [x] 5.1 Add Module 01 integration tests that construct `ScenarioService` from the repository directory, list/get/freeze representative scenarios, preserve source data across different overrides, and expose only the typed service boundary for later modules.
- [x] 5.2 Add `tests/smoke/scenario_data/` coverage for loading all 33 scenarios and deterministically freezing/hashing the three presets; keep the smoke path free of HTTP, database, scheduler, and model dependencies.
- [x] 5.3 Run `uv run --project server pytest tests/unit/scenario_data tests/integration/scenario_data -q`, then run the complete backend cumulative suite with `uv run --project server pytest tests/smoke -q`.
- [x] 5.4 Run both unchanged frontend regression commands, `npm --prefix web test` and `npm --prefix web run test:e2e`, to prove Module 01 has not broken the Module 00 shell, then commit the integration/smoke task group without unrelated paths.

## 6. Verification, reconciliation, and handoff

- [x] 6.1 Confirm the implementation contains no HTTP endpoint, scenario table, scheduling/feasibility/delay/cost/conflict-result code, infeasible/scarcity label, or import from Module 02; record the empty Module 00 discovery descriptor as a zero-endpoint adapter.
- [x] 6.2 Compare the implementation diff from the Module 01 start commit with the owned paths in `方案/docs/modules/01-scenario-data.md`; exclude the pre-existing unrelated deletions, `.codegraph/daemon.pid`, and `UI效果图/`, and report OpenSpec task tracking plus approved global-doc reconciliation as governance metadata exceptions.
- [x] 6.3 Run all focused Module 01 tests, backend cumulative smoke, both frontend regression commands, and `openspec validate module-01-scenario-data --strict`; record exact commands and results.
- [x] 6.4 Reconcile the module charter and `方案/docs/progress.md` with final behavior/test evidence; no new durable decision beyond D-030 was required.
- [x] 6.5 Perform implementation-to-spec verification manually because the installed OpenSpec core profile has no `/opsx:verify` workflow, run strict validation, ensure every implementation task is honestly complete, and prepare spec sync/archive without implementing Module 02.
- [x] 6.6 Commit the verified Module 01 reconciliation and OpenSpec handoff artifacts without staging pre-existing unrelated changes.
