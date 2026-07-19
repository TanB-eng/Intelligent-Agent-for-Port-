## Context

Module 01 currently owns three refined presets and 30 schema-valid one-vessel regression skeletons. D-031 assigns the real regression corpus and external sidecar manifest to Module 01; D-036 fixes the manifest v1.0 schema and the Module 02 FCFS harness semantics. Module 02 and the follow-up `module-02-harness-test-fix` are archived, so the official conditional harness test can now execute once the sidecar exists. The remaining work is data enrichment plus Module 01-owned validation; no solver rule is open for redesign.

The manifest must live beside the scenario JSON files, while the current `ScenarioService` scans every `*.json` as a scenario definition. The loader therefore needs one narrow exclusion for the exact sidecar filename so the manifest remains test-only and the runtime catalog remains 33 scenarios.

## Goals / Non-Goals

**Goals:**

- Deliver 30 real, internally varied synthetic regression scenarios with the fixed 10/8/8/4 intent mapping.
- Deliver a static D-036 v1.0 manifest whose metadata and references are independently validated by Module 01 tests.
- Make all 30 declared intents pass the unchanged Module 02 FCFS harness.
- Preserve the 33-scenario runtime catalog and exclude the sidecar from snapshots and hashes.
- Produce verbose test evidence that the official conditional harness node executed and passed.

**Non-Goals:**

- No changes to Module 02 production code, harness, tests, engine/metrics versions, scheduling, feasibility, wait, delay, or intent semantics.
- No use of `desired_recovery_window` or `desired_crane_count` to prove a harness intent.
- No new runtime manifest model, API, snapshot field, hash field, database, or HTTP route.
- No attempt to make the four harness predicates mutually exclusive beyond their closed manifest labels.

## Decisions

### 1. Use a contiguous, auditable scenario-to-intent mapping

The mapping is fixed as 01–10 conflict, 11–18 no-conflict, 19–26 scarcity, and 27–30 infeasible. This makes counts reviewable from filenames and keeps manifest diffs stable.

Alternative considered: interleave intent classes. Rejected because it adds no coverage and makes manual count/review harder.

### 2. Author data against observable harness predicates

- Conflict cases use two or more feasible vessels whose compatible berth/crane timing forces at least one FCFS assignment to start after `max(ETA, reopen)`.
- No-conflict cases keep every assignment at its earliest admissible minute through separated ETAs and/or independent compatible capacity.
- Scarcity cases remain feasible but combine constrained resource timing with original-plan end times so deterministic total vessel delay reaches a static positive manifest threshold.
- Infeasible cases keep source definitions valid while default overrides make FCFS's fixed crane request or another hard resource condition unsatisfiable across the planning horizon.

Within each class, closure duration, vessel/cargo counts, workloads, ETA spacing, berth compatibility, resource calendars, original plans, and cargo criticality may vary. Each file must remain understandable synthetic input rather than a byte-for-byte clone with renamed IDs.

Alternative considered: derive intent from Module 01 soft-demand fields. Rejected by D-030 because those fields are non-solving inputs and are not read by the harness.

### 3. Keep the manifest static and separately validated

The sidecar is hand-authored JSON, not generated at test time. Module 01 tests validate its existence, exact version and counts, unique/resolvable IDs, and scarcity-only positive integer thresholds before the harness runs. Scarcity thresholds are committed literals chosen below or equal to the deterministically observed delay; tests must not rewrite them from current engine output.

Alternative considered: infer counts and thresholds from scenario results. Rejected because that would make the expected oracle depend on the system under test.

### 4. Ignore exactly one sidecar in `ScenarioService`

The service skips only `regression-manifest.json` during scenario discovery. It does not introduce a general ignore convention or load manifest contents. A Module 01 integration test proves the catalog still contains 33 scenarios and that the manifest is not exposed.

Alternative considered: move the manifest to another directory. Rejected because D-031 fixes the path under `server/data/scenarios/` and the user explicitly requested that filename.

### 5. Validate through the delivered harness without duplication

A Module 01-owned integration test may call the existing `load_manifest`/`run_manifest` utilities read-only, while the already-delivered Module 02 conditional test provides cross-module acceptance. Final evidence must run that exact node with `pytest -v` and show `PASSED`; a skip is a failure of this change's acceptance gate.

Alternative considered: reimplement the four predicates in Module 01 tests. Rejected because it risks semantic drift and violates Module 02 ownership.

## Risks / Trade-offs

- [Data tuning can accidentally chase implementation details] → Use only the four published D-036 predicates and stop if satisfying a case would require a harness or engine change.
- [A manifest beside scenarios can be parsed as a scenario] → Add and test the exact sidecar exclusion before creating the manifest.
- [Scarcity thresholds can become tautological] → Commit positive literals and verify them; never calculate or update expected thresholds dynamically inside tests.
- [Thirty files invite copy/paste mistakes] → Work in intent-sized groups, validate schema and harness outcomes after each group, and commit each completed group separately.
- [Intent classes overlap conceptually] → Treat the manifest label and D-036 predicate as authoritative; do not add stronger undocumented exclusivity rules.

## Migration Plan

First add failing Module 01 manifest/catalog tests and capture the official harness node as skipped. Add the exact loader exclusion, create the manifest, and enrich scenarios class by class, running schema plus harness checks after each group. Then run Module 01 unit/integration, the official verbose harness node, the complete deterministic-engine integration suite as a regression check, and cumulative backend/frontend smoke. Rollback restores the 30 skeleton JSON files, removes the sidecar and loader exclusion, and restores prior hashes generated from those skeletons; there is no database migration.

## Open Questions

None. The harness-test prerequisite is archived, the mapping and manifest schema are fixed, and implementation must stop rather than reinterpret any failing predicate.
