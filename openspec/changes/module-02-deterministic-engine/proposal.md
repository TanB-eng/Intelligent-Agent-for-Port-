## Why

The project needs a deterministic, replayable scheduling kernel before the first FCFS vertical slice can be built. Module 02 turns a frozen Module 01 snapshot and a resolved policy into a constraint-valid plan, integer efficiency metrics, and a canonical three-hash chain without I/O, clocks, randomness, model calls, or a second JSON canonicalizer.

## What Changes

- Add closed, immutable engine contracts for resolved policies, recovery plans, infeasible reasons, efficiency-only simulation results, provenance, replay expectations, and version constants.
- Add uniquely specified FCFS defaults, binding start-window/delay/protected-cargo constraints, deterministic berth/time search, stable output ordering, and a public plan validator.
- Add integer cargo completion, delay, urgency, recovery, berth-change, and synthetic-loss formulas.
- Add policy, plan, and metrics hash payload builders that call Module 01's published `canonical_json_sha256`, plus replay that compares all three expected hashes.
- Add hand-derived golden coverage for `competition-main@1.0.0`, rule-focused local fixtures, property tests, integration/smoke coverage, and a harness that can later consume Module 01's sidecar regression manifest.
- **BREAKING**: make `accepted_delay_minutes` nullable, remove coordination metrics from `SimulationResult`, and move coordination outcome ownership to Module 05's future `CoordinationOutcome`.
- Gate implementation on the archived `module-01-horizon-fix`; keep the later 30-scenario content/manifest acceptance in `module-01-scenario-enrichment` before Module 03.

## Capabilities

### New Capabilities

- `deterministic-policy`: resolved-policy validation, binding policy semantics, unique FCFS defaults, version constants, and canonical policy hashing.
- `deterministic-scheduling`: constructive scheduling, plan validation, stable infeasible diagnostics, recovery-plan hashing, and three-hash replay.
- `efficiency-simulation`: deterministic cargo completion and integer efficiency/cost metrics with canonical metrics hashing.

### Modified Capabilities

None. Module 01's stable snapshot and canonical hashing capabilities are consumed unchanged by this change; the horizon behavior is owned by the separate `module-01-horizon-fix`.

## Impact

- New implementation scope: `server/app/modules/deterministic_engine/`.
- New tests: `tests/unit/deterministic_engine/`, `tests/integration/deterministic_engine/`, and `tests/smoke/deterministic_engine/`.
- Public documentation changes: Module 02 contract and charter, Module 05 `CoordinationOutcome` placeholder, architecture/product ownership, progress, and decisions D-031 through D-035.
- Runtime dependencies remain Python/Pydantic plus Module 01's `ScenarioSnapshot` and `canonical_json_sha256`; no HTTP, database, filesystem, clock, randomness, or model dependency is introduced into production engine code.
- Module 01 retains ownership of `server/data/scenarios/regression-manifest.json` and the 30 catalog scenarios. This change only defines their future read-only regression harness.
