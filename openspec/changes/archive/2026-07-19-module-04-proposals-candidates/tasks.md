## 1. Implementation Baseline and Boundary Locks

- [x] 1.1 Record the implementation start commit, current branch, approved Module 04 owned paths, the D-039 cross-owner adapter allowance, and the pre-existing unrelated dirty paths.
- [x] 1.2 Run and record the Module 00–03 unit/integration suites, cumulative backend smoke, frontend Vitest/build, complete Playwright, and current OpenSpec strict validation before implementation.
- [x] 1.3 Add a boundary test that rejects Module 04 imports of Module 03 row models/repositories and literal direct access to `runs` or `run_events`.
- [x] 1.4 Add a contract test that captures the required `AppPersistenceGateway` engine/session/single-writer identity and proves existing RunService/RunEventWriter authority remains unchanged.

## 2. Narrow Module 03 Persistence Gateway

- [x] 2.1 Implement the smallest `AppPersistenceGateway` adapter over the existing Module 03 `Database` and `DatabaseWriter`; prefer changing only `service.py` or `router.py` and justify a second file if required.
- [x] 2.2 Expose the gateway for dependency injection without exporting `RunRow`, `RunEventRow`, repositories, state transitions, or raw run-table helpers.
- [x] 2.3 Make the new gateway contract tests pass, including same engine, same session provider, same writer queue, rollback, and continued processing after a failed command.
- [x] 2.4 Run the complete Module 03 unit/integration/smoke suite and prove HTTP schemas, FCFS status transitions, event seq, active slot, and final hashes are unchanged.

## 3. Module 04 Contracts and Persistence

- [x] 3.1 Add failing Pydantic contract tests for the seven discriminated `ProposalAction` variants, `AgentProposal`, `Conflict`, `CandidateEvaluation`, `ResolutionOption`, `CandidateSet`, `ReferencePreferenceSet`, `CandidateComparisonItem`, and `ProposalCandidateWorkspace` with `extra=forbid`.
- [x] 3.2 Implement Module 04 contract models and stable role/action/type enums exactly matching contract section 6.
- [x] 3.3 Add failing persistence tests for the five owned tables, internal primary/foreign/unique constraints, RunService-validated run references, JSON round trips, stable query ordering, and absence of Module 03 table metadata.
- [x] 3.4 Implement Module 04 declarative metadata and rows for `agent_proposals`, `conflicts`, `candidate_sets`, `candidate_evaluations`, and `reference_preference_sets` only.
- [x] 3.5 Implement repository initialization using gateway `engine` and owned metadata only; prove it leaves existing Module 03 tables structurally unchanged.
- [x] 3.6 Implement repository writes through gateway `submit` and read models through the shared session provider, with atomic candidate-set publication and rollback on failure.
- [x] 3.7 Add public package exports for Module 04 types/services while keeping row models and repositories private.

## 4. Structured Proposal Collection and Validation

- [x] 4.1 Add deterministic fake-model scripts for valid three-role proposals, transport timeout, invalid JSON, extra field, unknown entity, unauthorized action, invalid ordering, stale hash, repair success, and repair failure.
- [x] 4.2 Add failing validator tests for role ownership, target existence, ordered-list completeness/uniqueness, time/crane bounds, rationale length, source refs, extra fields, and snapshot-hash equality.
- [x] 4.3 Implement `ProposalValidator` as a pure snapshot-bound validator with stable normalized output and typed bounded errors.
- [x] 4.4 Add failing collector tests for concurrent three-role calls, stable role order, one directed repair maximum, incomplete-set rejection, and upper-layer transport failure propagation without run mutation.
- [x] 4.5 Implement the structured proposal model protocol, Module 00 client adapter, and `ProposalService.collect_and_validate` with concurrent calls and one directed repair.
- [x] 4.6 Add failing canonicalization tests that distinguish ordered priority fields from unordered ID/source sets and exclude rationale/model timing from `preference_set_hash`.
- [x] 4.7 Implement canonical proposal normalization and `ReferencePreferenceSet` hashing through Module 01 `canonical_json_sha256`.
- [x] 4.8 Persist accepted proposals/reference sets atomically and append proposal-stage events only through `RunEventWriter`, excluding secrets, full prompts, raw reasoning, and chain of thought.

## 5. Deterministic Conflict Detection and Policy Enumeration

- [x] 5.1 Add pure conflict fixtures and failing tests for berth, crane, time-window, and preference conflict types, participant/action/resource references, bounded intervals, descriptions, stable IDs, and stable sorting.
- [x] 5.2 Implement `ConflictDetector` without model, database, clock, random, network, or Module 02 hard-feasibility ownership.
- [x] 5.3 Add failing tests for each registered vessel/berth/crane/cargo dimension source, dimension-level deduplication, and the 4×3×4×3 raw combination ceiling.
- [x] 5.4 Implement bounded dimension builders and fail explicitly if raw combinations exceed 144 rather than silently truncating.
- [x] 5.5 Add failing tests for `ResolvedPolicy` construction, action/default provenance, canonical semantic deduplication, and simulate-once behavior for duplicate policies.
- [x] 5.6 Implement `CandidatePolicyEnumerator` and canonical policy deduplication using only Module 01/02 public contracts.

## 6. Engine Evaluation and Formal Candidate Sets

- [x] 6.1 Add failing integration tests that pass enumerated policies through the real Module 02 build/simulate/validate/replay APIs and assert no local scheduling, metric, feasibility, or hash reimplementation.
- [x] 6.2 Implement unique-policy evaluation and persist both feasible/infeasible audit results with stable candidate IDs and engine provenance.
- [x] 6.3 Add failing tests that prohibit infeasible, null-plan, dominated, or replay-mismatched evaluations from becoming `ResolutionOption`.
- [x] 6.4 Implement replay-verified `ResolutionOption` formation with non-null plan, `feasible=true`, three matching hashes, and candidate-set-local stable option IDs.
- [x] 6.5 Add failing transaction tests for conflicts/evaluations/set publication, current-set visibility, rollback, and idempotent retry behavior.
- [x] 6.6 Implement `CandidateService.generate`, `get_current_set`, and read-only proposal/candidate workspace services over the Module 04 repository.
- [x] 6.7 Add and implement explicit empty feasible-set behavior with `options=[]`, no fabricated plan, and no dependency on Module 05/06 response or concession types.
- [x] 6.8 Emit candidate-stage audit events through `RunEventWriter` using only published payload types.

## 7. Pareto, Preference Scoring, and Protected Truncation

- [x] 7.1 Add failing strict-preference tests for all seven action types using D-003/D-004, integer `RatioCount`, null/N/A roles, and exact cross-multiplication comparison.
- [x] 7.2 Implement `PreferenceScorer` without floating point and without counting relaxed or conceded values as original preference satisfaction.
- [x] 7.3 Add failing Pareto tests over exactly the five registered minimized efficiency metrics, including dominance, equality, and trade-off cases.
- [x] 7.4 Implement Pareto marking/filtering independently from role preference scoring.
- [x] 7.5 Add failing six-slot tests for port/carrier/cargo best, max-min balance, minimum loss, efficiency rank sum, multi-slot deduplication, fallback filling, policy-hash ties, and final option-id ordering.
- [x] 7.6 Implement the protected six-slot truncator with `max_candidates=6` from the registered engine version and no silent runtime override.
- [x] 7.7 Add the competition-main balanced-candidate golden fixture and assert it survives truncation while all formal option hashes replay.

## 8. Presentational Candidate Components

- [x] 8.1 Add TypeScript contract fixtures/types and failing Vitest coverage for complete, loading, empty-candidate, typed-error, and null/N/A states.
- [x] 8.2 Implement `ProposalCards` with stable role/action/source/rationale rendering and explicit model-output attribution.
- [x] 8.3 Implement `ConflictMatrix` with participant/resource/interval rendering and explicit deterministic-engine attribution.
- [x] 8.4 Implement `CandidateComparison` with returned efficiency values, integer preference formatting, retained-slot explanations, verified-constraint badges, hashes, and no business recomputation.
- [x] 8.5 Add styling and accessibility assertions consistent with the existing application shell without changing global styles or unrelated components.
- [x] 8.6 Add a frontend boundary test proving Module 04 exports no route descriptor, fetch/polling/SSE client, `/negotiation` mount, orchestration behavior, or Module 05/06-owned types.

## 9. Integration, Ablation, and Regression Net

- [x] 9.1 Add a service-level integration fixture using the real competition snapshot, real Module 02 engine, temporary shared app.db gateway, RunEventWriter, and deterministic three-role fake models.
- [x] 9.2 Assert the main path persists three role proposals/reference set/conflicts/evaluations/current set, produces at least one conflict and two distinct formal options, and keeps all three replay hashes valid.
- [x] 9.3 Add and document the three registered ablations: remove cargo_owner proposal actions, change port berth preference, and remove carrier start window; assert an explainable policy/plan/metric/preference difference for each.
- [x] 9.4 Run all 30 registered regression scenarios and generate `tests/artifacts/candidate-pareto-sizes.json` with stable sorted scenario IDs and pre-truncation Pareto sizes.
- [x] 9.5 Add a cheap cumulative backend smoke under `tests/smoke/proposals_candidates/` covering the complete proposal→conflict→candidate service path.
- [x] 9.6 Run all Module 00–04 backend smoke tests and treat any earlier-module failure as a Module 04 blocker until disproven.

## 10. Final Verification and Documentation Reconciliation

- [x] 10.1 Run Module 04 unit/integration/contract tests plus all affected Module 00–03 tests and record exact pass counts/timings.
- [x] 10.2 Run full frontend Vitest, production build, and complete existing Playwright; do not add an unmounted Module 04 Playwright route test.
- [x] 10.3 Re-run the Module 02 golden policy/plan/metrics tests and verify the three registered hashes remain unchanged.
- [x] 10.4 Run `openspec validate module-04-proposals-candidates --strict` and `openspec validate --all --strict`, then use `/opsx:verify module-04-proposals-candidates` without hiding unresolved tasks.
- [x] 10.5 Run `git diff --name-only` from the recorded start commit and reconcile every path against charter §9, including explicit justification for the minimal D-039 Module 03 adapter and zero unexplained violations.
- [x] 10.6 Update the Module 04 charter with final behavior/tests/status, `progress.md` with evidence/next module, and `decisions.md` only if durable truth changed beyond D-039.
- [x] 10.7 Sync the five delta specs, archive only after all gates pass, record the archived change ID, and create the final verifiable module milestone commit.
