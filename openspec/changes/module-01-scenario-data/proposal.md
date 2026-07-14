## Why

Every later business module needs one validated, immutable source of scenario truth before scheduling, APIs, agents, or evaluation can be implemented. Module 01 establishes that boundary with deterministic loading, override compilation, freezing, and hashing while keeping all solver semantics in Module 02.

## What Changes

- Add strict Pydantic contracts for scenario summaries, overrides, complete berth/crane calendars, vessels, cargo batches, costs, original plans, and immutable `ScenarioSnapshot` values.
- Add versioned synthetic JSON data for three presets and thirty regression scenarios, with deterministic catalog ordering and reference validation.
- Add per-vessel `desired_recovery_window` and `desired_crane_count` as scenario-side soft-demand inputs used only for structural overlap/capacity assertions.
- Compile closure duration, closed berths, and available-crane overrides into complete `[0,4320)` resource calendars during snapshot freezing.
- Add the single project implementation of `canonical_json_sha256` and use it to calculate `snapshot_hash` while excluding `scenario_start_at` and `snapshot_hash` itself.
- Publish a typed `ScenarioService` for later modules; do not add HTTP routes, persistence tables, scheduling, feasibility, delay, cost, conflict-result, infeasible, or scarcity behavior.

## Capabilities

### New Capabilities

- `scenario-catalog`: Versioned scenario source models, strict validation, deterministic list/detail loading, and the complete 3-preset/30-regression synthetic catalog.
- `scenario-snapshot`: Override compilation, complete resource calendars, immutable snapshot freezing, structural soft-demand assertions, and typed service errors.
- `canonical-json-hashing`: Project-wide canonical JSON SHA-256 rules and Module 01 ownership of `snapshot_hash`.

### Modified Capabilities

None. Module 00 platform specs remain unchanged.

## Impact

- Implementation is limited to `server/app/modules/scenario_data/`, `server/data/scenarios/`, and the Module 01 unit/integration/smoke test directories.
- The authoritative scenario contract is `方案/docs/contracts/前后端对接文档.md` section 3, Source Contract Version 1.1; the module charter, progress record, and D-030 record the approved boundary.
- Module 02 will import the canonical hash function and consume snapshots but remains the sole owner of scheduling, feasibility, delay, cost, and scarcity semantics.
- Module 03 will adapt `ScenarioService` to HTTP later; this change introduces no route and no database migration.
