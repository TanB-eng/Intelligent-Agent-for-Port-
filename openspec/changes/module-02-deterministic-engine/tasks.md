## 1. Approval and Dependency Gates

- [x] 1.1 Confirm the user has explicitly approved this task list and `/opsx:apply module-02-deterministic-engine`; do not create production or test code before approval.
- [x] 1.2 Confirm `module-01-horizon-fix` is verified, synced, and archived, the frozen snapshot calendars end at `closure_minutes+4320`, and the corrected Module 01 unit/integration/smoke suite passes.
- [x] 1.3 Record the implementation start commit and dirty-worktree exclusions, then run the existing Module 00/01 unit, integration, backend smoke, frontend unit, build, and Playwright baselines.

## 2. Closed Engine Contracts and Versions

- [x] 2.1 Add failing unit tests for frozen/extra-forbid engine models, exhaustive policy keys, closed infeasible reason codes, stable reason ordering, nullable accepted delays, expected hashes, replay results, and efficiency-only `SimulationResult`.
- [x] 2.2 Implement `server/app/modules/deterministic_engine/models.py`, `errors.py`, and `versions.py` with `POLICY_SCHEMA_VERSION="1.0"`, `ENGINE_VERSION="engine-1"`, and `METRICS_VERSION="metrics-1"`; make the contract tests pass.
- [x] 2.3 Add the discovery-compatible empty `router.py` and deliberate `__init__.py` exports without registering HTTP endpoints or importing runtime I/O dependencies.
- [x] 2.4 Implement deterministic policy/plan/metric provenance models and builders in `provenance.py`, keeping provenance outside the three canonical hash payloads.
- [x] 2.5 Commit the approved contract/version task group with the change ID in the commit message.

## 3. Policy Resolution, FCFS, and Policy Hash

- [x] 3.1 Add failing tests for unknown/missing/duplicate policy entities, incompatible berth preferences, invalid protected batches, mismatched snapshot hashes, binding start/delay/protection semantics, and sorted unordered ID sets.
- [x] 3.2 Implement resolved-policy validation in `policy.py`, distinguishing illegal policy input from legal business infeasibility.
- [x] 3.3 Add failing FCFS tests for ETA/vessel-ID ordering, empty berth preferences, fixed `min(2,max_crane_count)` requests, neutral start windows, null delays, empty protection/actions, and original cargo order.
- [x] 3.4 Implement `build_fcfs_policy` with the exact contract defaults and no fallback crane reduction.
- [x] 3.5 Add failing policy-hash tests for the explicit payload, semantic-field sensitivity, array/set ordering, and import-level reuse of Module 01 `canonical_json_sha256`.
- [x] 3.6 Implement the policy payload builder in `hash_chain.py` and make all policy/FCFS/hash tests pass without importing `hashlib`, `json`, or `unicodedata` in Module 02.
- [x] 3.7 Commit the approved policy/FCFS/hash task group with the change ID in the commit message.

## 4. Constructive Scheduling and Public Validation

- [ ] 4.1 Add failing duration and cargo-completion tests for integer ceiling division, quarter-hour rounding, cumulative TEU, inclusive deadlines, and continuous cargo order.
- [ ] 4.2 Implement shared integer duration/cumulative-completion helpers in `scheduler.py` and pass the formula tests without floating-point arithmetic.
- [ ] 4.3 Add failing scheduling tests for integer-minute earliest search, empty/non-empty berth preferences, compatible-berth fallback, same-minute berth-ID ties, touching half-open intervals, compiled berth closures, and event-scanned crane capacity.
- [ ] 4.4 Implement constructive vessel scheduling over the corrected `[0,closure_minutes+4320)` calendars, ignoring `desired_recovery_window` and `desired_crane_count`.
- [ ] 4.5 Add failing tests for binding start windows, accepted-delay limits, protected deadlines, planning-horizon exhaustion, fixed FCFS crane infeasibility, and deterministic closed reason ordering.
- [ ] 4.6 Implement legal-policy `Infeasible` construction with stable `(code,entity_type,entity_id)` sorting and no executable plan.
- [ ] 4.7 Add failing public `validate_plan` tests covering entity coverage, compatibility, ETA/reopening, duration, cargo completion, berth/calendar overlap, aggregate cranes, horizon, and all binding policy constraints.
- [ ] 4.8 Implement `validate_plan`, require every generated plan to validate empty, and sort feasible assignments/completions independently of construction order.
- [ ] 4.9 Add failing plan-hash tests for the explicit payload and literal ordering, then implement canonical plan hashing through Module 01's canonicalizer.
- [ ] 4.10 Commit the approved scheduler/validation/plan-hash task group with the change ID in the commit message.

## 5. Efficiency Simulation and Metrics Hash

- [ ] 5.1 Add failing tests for original-end vessel delay, total/max delay, deadline-bearing urgent TEU, inclusive on-time boundary, zero urgent denominator, recovery from reopening, original-berth changes, and integer synthetic loss.
- [ ] 5.2 Implement efficiency formulas in `simulation.py`, with no coordination fields or inputs.
- [ ] 5.3 Add failing tests for feasible and infeasible `SimulationResult` invariants, including null plan/metrics/hash on infeasible input and rejection of an invalid purported plan.
- [ ] 5.4 Implement `simulate(snapshot, RecoveryPlan|Infeasible)` and system-invariant handling for plans that fail public validation.
- [ ] 5.5 Add failing metrics-hash tests for the exact efficiency-only payload and coordination independence, then implement canonical metrics hashing through Module 01's canonicalizer.
- [ ] 5.6 Commit the approved simulation/metrics task group with the change ID in the commit message.

## 6. Replay and Golden Oracle

- [ ] 6.1 Add failing replay tests for feasible/infeasible expected hashes, individual mismatch flags, `all_match`, and tampered policy/plan/metrics digests.
- [ ] 6.2 Implement pure three-hash replay in `replay.py` without persistence, HTTP errors, clocks, or coordination state.
- [ ] 6.3 Freeze the corrected default `competition-main@1.0.0` input and write a reviewed human derivation fixture covering the FCFS policy, 480–510/510–540 assignments, cargo completions, 14/14/0 urgent TEU, 810/330 delay, 60 recovery minutes, zero berth changes, and 97,200-cent loss.
- [ ] 6.4 Build the three explicit canonical payloads independently of the engine output path, calculate their SHA-256 values only through Module 01 `canonical_json_sha256`, and lock the literal policy/plan/metrics digests in the golden fixture.
- [ ] 6.5 Add field-by-field golden tests that compare engine output with literals rather than dynamically generated expectations; add mutation tests proving each hash layer changes only for its contracted inputs.
- [ ] 6.6 Commit the approved replay/golden task group with the change ID in the commit message.

## 7. Rule Fixtures, Regression Harness, and Smoke Coverage

- [ ] 7.1 Add Module 02-owned fixtures for conflict-producing binding policies, no-conflict neutral policies, feasible scarcity, hard infeasibility, capacity/calendar boundaries, tie-breaks, and hash tampering.
- [ ] 7.2 Add property/parameterized tests asserting repeated inputs are field-identical and every returned plan passes all hard constraints.
- [ ] 7.3 Implement a test-only regression harness that accepts a manifest path or parsed manifest, validates the closed intent values/count metadata, and processes scenarios in `scenario_id` order without importing manifest I/O into production code.
- [ ] 7.4 Test the harness with temporary/local Module 02 fixtures; assert that Module 02 neither requires nor creates `server/data/scenarios/regression-manifest.json` before enrichment.
- [ ] 7.5 Add integration tests through the public Module 01 `ScenarioService` and Module 02 exports for FCFS, infeasible, replay, and snapshot/hash mismatch paths.
- [ ] 7.6 Add cheap cumulative smoke coverage for default competition-main FCFS, one infeasible local fixture, and successful hash replay.
- [ ] 7.7 Commit the approved regression/integration/smoke task group with the change ID in the commit message.

## 8. Verification, Reconciliation, and Handoff

- [ ] 8.1 Run all Module 02 unit and integration tests, then run the full Module 00/01 unit/integration suite and full backend smoke suite.
- [ ] 8.2 Run frontend unit tests, production build, and Playwright routes to prove the no-route engine package does not break the existing platform.
- [ ] 8.3 Scan Module 02 production files for filesystem/network/database/model/clock/random imports, `desired_recovery_window`/ `desired_crane_count` reads, and any second canonical JSON/SHA-256 implementation; require zero violations.
- [ ] 8.4 Run the boundary diff from the recorded start commit and require every changed implementation/test path to be within Module 02 ownership; treat approved contract/global docs and OpenSpec metadata as the only governance exceptions.
- [ ] 8.5 Validate `module-02-deterministic-engine` and all stable OpenSpec specs strictly, then manually reconcile every proposal/spec/design requirement with implementation and task status because the current core profile lacks standalone `/opsx:verify`.
- [ ] 8.6 Reconcile the Module 02 charter, architecture/contract truth, `progress.md`, and `decisions.md`; record exact test evidence, versions, golden digests, boundary results, and the pending `module-01-scenario-enrichment` gate before Module 03.
- [ ] 8.7 Sync the three capability specs and archive the change only after all checks pass and the user accepts the implemented module; do not begin Module 03.
