## 1. Approval, Baseline, and Boundary Lock

- [x] 1.1 Confirm the user explicitly approved this task list, the Module 03 adapter maximum file set (`__init__.py`, `models.py`, `read_models.py`, `router.py`, `runner.py`, `service.py`), and the two D-038 mounted-state flips before changing implementation files.
- [x] 1.2 Record the implementation start commit and `git status --short`, preserving the pre-existing superpowers deletions and untracked `.codegraph/daemon.pid`, `HANDOFF.md`, and `UI效果图/`.
- [x] 1.3 Run and record the separate Module 00–04 unit/integration suites, cumulative backend smoke, all frontend Vitest, production build, complete Playwright, Module 02 golden oracle, and `openspec validate --all --strict` as the pre-change baseline.
- [x] 1.4 Create an implementation boundary manifest containing the five Module 05 owned directories, approved docs/OpenSpec paths, the six-file maximum Module 03 adapter set, and `web/tests/smoke/project_setup/routes.spec.ts`; fail the boundary test for any other path.
- [x] 1.5 Add static forbidden-dependency tests that reject Module 05 imports/references to Module 03/04 row models, repositories, private persistence symbols, and table names `runs`, `run_events`, `agent_proposals`, `conflicts`, `candidate_sets`, `candidate_evaluations`, and `reference_preference_sets`.

## 2. Contract Models and Owned Persistence

- [x] 2.1 Write failing unit tests for the closed Module 05 models (`Rejection`, `NegotiationResponse`, `SelectedOption`, `CoordinationOutcome`, `DecisionTrace`, `SingleRoundResult`), stable ordering, bounds, and extra-field rejection.
- [x] 2.2 Implement the Module 05 Pydantic contract models and package exports to match contract section 6 version 1.3 exactly.
- [x] 2.3 Write failing persistence tests for the three-table schema, keys/indexes/unique constraints, JSON round trips, and absence of changes to existing Module 03/04 metadata.
- [x] 2.4 Implement Module 05 SQLAlchemy metadata and rows for only `negotiation_responses`, `selected_options`, and `decision_traces`.
- [x] 2.5 Write failing repository tests for atomic three-response writes, identical retry idempotence, conflicting retry rejection, selection/trace writes, rollback, and stable read order.
- [x] 2.6 Implement the Module 05 repository using only `AppPersistenceGateway.engine`, read sessions, and `submit` for owned-table writes.
- [x] 2.7 Add integration assertions that the gateway shares Module 03 engine/session/writer identity and that every Module 05 write command touches only the three owned tables.

## 3. Response Collection and Consensus

- [x] 3.1 Create fixed fake evaluator scripts for all-accept, partial, all-reject, incomplete coverage, unknown option, stale set, duplicate role, and structured-output repair cases.
- [x] 3.2 Write failing unit tests for exact three-role membership, matching round/set, accepted-subset validation, accepted/rejected disjoint completeness, blocking-action references, and atomic batch rejection.
- [x] 3.3 Implement response-batch validation and stable response ID/ordering rules without accessing CandidateService internals.
- [x] 3.4 Write failing unit tests for stable three-way intersection across input permutations and for the rule that no conflicts does not imply acceptance.
- [x] 3.5 Implement the pure consensus intersection function.
- [x] 3.6 Implement `ConsensusService` response persistence and read methods, including identical retry behavior and typed error mapping.
- [x] 3.7 Add integration tests proving `ConsensusService` reads only `CandidateService.get_workspace/get_current_set` public results and returns `empty_candidate_set` without evaluator calls.

## 4. Selection, Fallback, and Coordination Outcome

- [x] 4.1 Write failing tests proving exactly one consensus option is selected with zero coordinator calls and correct `single_consensus` metadata.
- [x] 4.2 Write failing tests for multiple-consensus coordinator selection, intersection-only validation, one directed repair, bounded rationale, and invalid repaired output.
- [x] 4.3 Implement `CoordinatorSelector` using the existing Module 00 structured-model client with a closed option-ID/rationale schema.
- [x] 4.4 Write a table-driven failing oracle for every fallback comparison level: objection count, urgent missed TEU, loss cents, total delay, recovery, and option ID.
- [x] 4.5 Implement pure `DeterministicFallback.select` with the exact six-level total order and stable objection/override materialization.
- [x] 4.6 Write failing tests for no-consensus and invalid-coordinator triggers, forced-selection labeling, objecting-agent order, and overridden rejection details.
- [x] 4.7 Write failing tests for `CoordinationOutcome` integer counts, unanimous/forced flags, zero concessions in this slice, nullable role ratios, and minimum-ratio comparison by integer cross multiplication.
- [x] 4.8 Implement selection persistence and deterministic `CoordinationOutcome` calculation without modifying `SimulationResult` or any metrics hash payload.

## 5. Single-Round Composition, Replay, and Trace

- [x] 5.1 Write failing tests for `SingleRoundSubgraph` statuses `selected`, `no_consensus`, and `empty_candidate_set`, including `fallback_on_no_consensus` true/false behavior.
- [x] 5.2 Implement the single-round composition over CandidateService, evaluator, ConsensusService, CoordinatorSelector, and DeterministicFallback public boundaries.
- [x] 5.3 Write failing replay tests for all three matches, each individual hash mismatch, null/foreign option input, and guarantee that no completed report is published on mismatch.
- [x] 5.4 Implement `ReplayVerifier` solely through Module 02 `ExpectedHashes` and `replay`, preserving engine/metrics versions and golden payloads.
- [x] 5.5 Write failing `DecisionTrace` tests for small-object references, final hashes, empty concession references, committed seq bounds, and exclusion of plans/prompts/hidden reasoning.
- [x] 5.6 Implement atomic owned decision/trace publication after successful replay and stable read bundle assembly by `run_id`.
- [x] 5.7 Add RunEventWriter integration assertions for response-collected, selection-made, replay-passed/replay-failed, and report-finalized events with bounded summaries and committed increasing seq.

## 6. Existing Run API and Lifecycle Adapter

- [x] 6.1 Use CodeGraph impact analysis at apply time to reduce the approved six-file Module 03 maximum to the exact minimum and record why each retained file is necessary before editing it.
- [x] 6.1a Publish and contract-test the explicitly authorized Module 04 `create_candidate_runtime` factory while keeping its repository private, then rerun the unchanged Module 04 suite.
- [ ] 6.2 Write failing API tests that valid `multi_agent` requests return durable `202`, `single_agent` returns 422 with `[fcfs,multi_agent]`, and FCFS request/response behavior is unchanged.
- [ ] 6.3 Implement strategy dispatch to the injected Module 05 single-round executor without changing HTTP paths, status enums, active-slot rules, persistence schema, or FCFS execution.
- [ ] 6.4 Write failing lifecycle tests for multi-agent queued/running/completed, deterministic-fallback completion, replay-failed terminal state, active-slot release, and redacted integrity failure.
- [ ] 6.5 Implement only the required public RunService/runner adapter calls for Module 05 completion/failure and event sequencing; do not expose arbitrary patches or private rows.
- [ ] 6.6 Write failing `RunDetail` tests for stable response ordering, nullable Module 05 fields on FCFS/pending/failed runs, mutually consistent completed fields, and side-effect-free repeated GET.
- [ ] 6.7 Implement the optional Module 05 read-service projection in `RunDetail` while keeping Module 03 the aggregate/API owner and Module 05 the data/type owner.
- [ ] 6.8 Run focused Module 03 regression tests after each adapter edit and remove any approved maximum-set file that proves unnecessary from the final diff.

## 7. Negotiation and Report Frontend

- [ ] 7.1 Write failing Vitest contract fixtures and states for pending, unique consensus, coordinator choice, deterministic fallback, N/A ratios, integrity failure, and empty candidate set.
- [ ] 7.2 Implement the feature-local typed run API adapter without parsing error messages or introducing SSE/checkpoint behavior.
- [ ] 7.3 Implement the `/negotiation` response timeline, accepted/rejected markers, blocking actions, consensus set, selection mode, and explicit model/system attribution, reusing Module 04 presentational data where applicable.
- [ ] 7.4 Implement the `/reports` selected-option summary, forced-selection disclosure, objections, `CoordinationOutcome`, engine-returned metrics, final plan Gantt, and replay status without recomputing business values.
- [ ] 7.5 Add unique Module 05 route descriptors for only `/negotiation` and `/reports` and verify descriptor conflict/mount mismatch failures remain closed.
- [ ] 7.6 Apply the approved D-038 exception by changing only the `/negotiation` and `/reports` `mounted` values in `web/tests/smoke/project_setup/routes.spec.ts`, leaving every other Module 00 assertion unchanged.
- [ ] 7.7 Add responsive component tests ensuring labels, longest reason text, charts, and timeline content do not overlap or resize fixed controls at supported desktop/mobile widths.

## 8. Module and Cumulative Verification

- [ ] 8.1 Add Module 05 backend smoke for a multi-consensus coordinator success with replayed hashes.
- [ ] 8.2 Add Module 05 backend smoke for empty-consensus deterministic fallback with visible trigger, objectors, and overridden objections.
- [ ] 8.3 Add Module 05 backend smoke for injected hash tampering producing failed `INTEGRITY_CHECK_FAILED` and no completed report.
- [ ] 8.4 Add Playwright smoke for real committed `/negotiation` and `/reports` data, including consensus and forced-selection presentation without hard-coded business numbers.
- [ ] 8.5 Run Module 05 unit/integration tests, affected Module 03/04 integration tests, and static database/import/boundary scans; record exact counts and failures.
- [ ] 8.6 Run Module 00–05 unit/integration suites separately, the complete cumulative backend smoke suite, all frontend Vitest, production build, and complete Playwright.
- [ ] 8.7 Re-run the Module 02 golden oracle and confirm policy `d9ff3ffc58060f42b500e577e5a7af595e9c04240ef08c36850e7afbe510e584`, plan `07d3d28449a754fc730984aeac049be7bb2a6c1b33365e65db6c870850f24f89`, and metrics `a90350bb8cf6c708da02146075463d95fd790a87a05ce2d3a02a685b6bd44da8` are unchanged.
- [ ] 8.8 Run `openspec validate module-05-consensus-selection --strict`, `openspec validate --all --strict`, placeholder scans, `git diff --check`, and the start-commit boundary diff; justify or remove every file outside the approved boundary.
- [ ] 8.9 Reconcile the final module behavior/tests/status in the Module 05 charter, update `progress.md` and D-040 from planning to implemented, and update other global docs only if project-wide truth changed.
- [ ] 8.10 Perform `/opsx:verify module-05-consensus-selection` or the documented local equivalent, sync delta specs only after implementation matches them, archive only after every gate passes, and commit each completed task group with the change ID.
