## Why

The 30 regression scenarios owned by Module 01 are currently one-vessel structural skeletons, so they cannot exercise the four deterministic outcomes required before Module 03 begins. Module 02 has now delivered and archived the D-036 FCFS regression harness, making it possible to replace the skeletons with a stable, test-owned corpus whose declared intents are verified rather than inferred from labels.

## What Changes

- Replace `regression-01.json` through `regression-30.json` with schema-valid, internally varied synthetic scenarios assigned to an auditable 10 conflict / 8 no-conflict / 8 scarcity / 4 infeasible distribution.
- Add Module 01-owned `server/data/scenarios/regression-manifest.json` using `manifest_version="1.0"`, the four exact `intent_counts` keys, one unique entry per regression scenario, and positive integer delay thresholds only for scarcity entries.
- Make `ScenarioService` ignore exactly the named sidecar during `*.json` discovery so the runtime catalog remains the same 33 scenarios and ordinary invalid scenario files still fail validation.
- Verify every manifest entry through the already-delivered Module 02 FCFS regression harness: conflict is feasible with resource wait, no-conflict is feasible without resource wait, scarcity is feasible with total vessel delay meeting its threshold, and infeasible returns no plan.
- Keep the manifest test-only: it is not loaded by `ScenarioService`, frozen into `ScenarioSnapshot`, exposed at runtime, or included in any hash.
- Do not modify Module 02 code/tests or change scheduling, wait, feasibility, delay, threshold, or intent semantics. If an authored scenario cannot satisfy the existing harness contract, stop and surface the mismatch instead of changing the harness.

## Capabilities

### New Capabilities

- `regression-scenario-corpus`: Defines the complete 30-scenario synthetic corpus, D-036 sidecar manifest, fixed intent distribution, and harness-backed acceptance behavior.

### Modified Capabilities

None.

## Impact

- Owned implementation/data: the minimal sidecar exclusion in `server/app/modules/scenario_data/`, `server/data/scenarios/regression-01.json` through `regression-30.json`, `server/data/scenarios/regression-manifest.json`, and the synthetic-data README.
- Owned verification: Module 01 unit/integration/smoke tests may be extended to prove 33-file schema loading, manifest/runtime separation, fixed distribution, and cumulative smoke behavior.
- Read-only dependency: `tests/integration/deterministic_engine/regression_harness.py` is consumed unchanged as the authoritative D-036 validator.
- No public API, snapshot schema, hash algorithm, HTTP route, database, production engine, or Module 02 test change.
- Satisfied prerequisite: archived change `module-02-harness-test-fix` decoupled the harness ownership test from repository-manifest absence and added a conditional official-corpus test. Final acceptance MUST show that conditional test as executed and passed, not skipped.
