## 1. Baseline and Narrow Compatibility Seams

- [x] 1.1 Record the implementation start commit, Git/OpenSpec/CodeGraph status, preserved unrelated worktree paths, and Module 00–05 test baseline in `progress.md` before changing production code.
- [x] 1.2 Add focused Module 03 tests proving strategy providers are selected by unique highest priority independent of registration order, tied highest priorities fail deterministically, and FCFS registration/execution is unchanged.
- [x] 1.3 Implement the minimal priority/owner-aware `RunService.register_strategy_executor` registry in `server/app/modules/run_api_frontend/service.py` without changing HTTP routes, run tables, state transitions, or FCFS behavior.
- [x] 1.4 Update the Module 05 router registration to priority5 and its focused tests; verify its single-round `multi_agent` slice remains selected when Module 06 is absent.
- [x] 1.5 Add failing Module 04 contract tests for `regenerate_after_concessions`: immutable original reference/hash, effective-action generation, fresh set/option IDs, exact lineage, and empty-set diagnostic.
- [x] 1.6 Implement the minimal concession-aware regeneration method in `CandidateService`, keeping conflict/enumeration/evaluation ownership and all writes inside Module 04.
- [x] 1.7 Add failing Module 05 service/persistence tests for candidate-set-scoped retry identity, independent round-one/round-two batches, `(round_index,agent_role)` read ordering, and round-two concession rejection.
- [x] 1.8 Implement the minimal Module 05 persistence/workflow changes for the closed rounds1/2 contract without modifying `DeterministicFallback` ordering or replay behavior.
- [x] 1.9 Add Module 03 read-model tests for sorted Module 06 fields, FCFS/first-round empty-null defaults, and composition solely through the `ConcessionService` public read bundle; implement the minimal `models.py`/`read_models.py`/`service.py` projection changes.
- [x] 1.10 Add/adjust static boundary tests proving the three compatibility seams import no private repository/row models and do not query or mutate another module's tables.
- [x] 1.11 Run focused Module 03/04/05 compatibility tests and commit the verified public-edge group with the change ID in the commit message.

## 2. Concession Domain and Atomic Persistence

- [x] 2.1 Create the Module 06 backend package and package-root public exports for its contract types and `ConcessionService`, with no HTTP router endpoint; export `TwoRoundCoordinationGraph` with runtime task 3.13.
- [x] 2.2 Write unit tests for all five deterministic patch types, stable IDs/order, conflict/action/owner binding, scenario bounds, and absence of emergency-protection relaxation.
- [x] 2.3 Implement strict Pydantic Module 06 contract models for `Concession`, `ConcessionChoice`, `ConcessionBatchResult`, and `TwoRoundCoordinationResult`, rejecting extra fields and invalid round/state combinations.
- [x] 2.4 Write validator tests for one choice per role, unknown/stale/foreign-role IDs, same-action conflicts, duplicate/already-applied actions, one-way relaxation, and `SECOND_ROUND_CONCESSION_FORBIDDEN`.
- [x] 2.5 Implement the pure `ConcessionBatchValidator` over a single pre-application action snapshot; ensure invalid batches return deterministic domain codes and never select a sorted winner.
- [x] 2.6 Write persistence tests proving Module 06 initializes only `concessions`, uses the shared gateway writer, enforces stable run/action application identity, and rolls failed transactions back completely.
- [x] 2.7 Implement the Module 06 table/repository behind `AppPersistenceGateway` with generated, selected, applied, predicted-effect, realized-effect, and audit fields; do not add another table.
- [x] 2.8 Implement deterministic concession generation and current-run/current-set read methods in `ConcessionService` using only Module 04 public workspace types.
- [x] 2.9 Write service tests showing a valid multi-choice batch produces transient effective actions while preserving the original `ReferencePreferenceSet` and hash.
- [x] 2.10 Implement one-command atomic batch application and post-regeneration realized-effect recording; ensure failed validation performs zero gateway writes.
- [x] 2.11 Run Module 06 domain/unit/persistence tests and commit the verified concession-domain group with the change ID.

## 3. Bounded Two-Round Graph and Runtime Integration

- [x] 3.1 Build deterministic fake proposal/evaluator/coordinator/concession fixtures covering first-round consensus, no consensus, empty sets, valid/declined/invalid choices, and replay failure.
- [x] 3.2 Write graph tests for direct first-round consensus and first-round no-consensus-without-applied-concession fallback, asserting no regeneration or second-round call.
- [x] 3.3 Implement those first-round terminal branches by composing public Module 04/05 services and the unchanged Module 05 fallback.
- [x] 3.4 Write graph tests for non-empty first-round no-consensus → atomic concessions → non-empty regenerated set → second-round consensus, including fresh IDs and full lineage.
- [x] 3.5 Implement the one-batch/one-regeneration/one-second-round path and explicit guards against third-round or second-batch transitions.
- [x] 3.6 Write graph tests for first-round empty → concession-choice path → non-empty second set, proving no empty-set evaluator/coordinator/fallback call.
- [x] 3.7 Implement the separate empty-first-set choice path using only affected roles and the same atomic batch service.
- [x] 3.8 Write graph tests for empty first set with no applied concession and empty regenerated set, asserting typed `completed + feasible=false`, null selection/plan, and deterministic reasons.
- [x] 3.9 Implement business-infeasible terminal mapping without converting integrity/persistence/state-machine faults into infeasibility.
- [x] 3.10 Write graph tests for second-round no consensus using the unchanged Module 05 fallback, preserving objections and forbidding further concessions.
- [x] 3.11 Implement selected-path replay/outcome/trace composition so both response rounds and applied concession IDs are represented and active concessions are excluded from strict retention.
- [x] 3.12 Write runtime tests proving priority6 Module 06 handles new `multi_agent` runs, Module 05 remains usable without Module 06, terminal state writes use `RunService`, and events use `RunEventWriter`.
- [x] 3.13 Implement the Module 06 runtime/descriptor registration using D-041 candidate runtime construction and Module 03/05 public services only.
- [x] 3.14 Run Module 06 graph/runtime tests plus affected Module 03/04/05 integration tests and commit the verified backend-composition group with the change ID.

## 4. Negotiation and Report Composition UI

- [x] 4.1 Add frontend tests that fail on duplicate `/negotiation` or `/reports` providers and prove Module 06 composes exported Module 05 views while preserving Module 04 workspace ownership at the unchanged mount paths.
- [x] 4.2 Perform the minimal Module 05 route-descriptor handoff while retaining its reusable components/pages and first-round-only rendering tests.
- [x] 4.3 Create typed Module 06 frontend models/adapters using only contract fields; add tests for absent, pending, first-round-only, second-round, fallback, and infeasible states.
- [x] 4.4 Write component tests for concession owner/target/patch/conflict display, selected/applied state, superseded candidate marking, and distinct “引擎预估”/“重算结果” labels.
- [x] 4.5 Implement the Module 06 concession timeline/effect/supersession components without hard-coded business numbers or parsed error text.
- [x] 4.6 Write report tests proving round-two deterministic fallback is self-labeled with objections/concessions and business infeasibility renders no consensus claim or Gantt.
- [x] 4.7 Implement Module 06 negotiation/report composition pages and unique route descriptors, reusing Module 05 components, rendering only published Module 04 lineage IDs, and leaving D-038 mounted flags unchanged.
- [x] 4.8 Run focused frontend tests and production build, then commit the verified UI-composition group with the change ID.

## 5. Integration, Acceptance, and Cumulative Smoke

- [x] 5.1 Add Module 06 integration coverage for successful atomic multi-role application and rollback, including proof that no Module 03/04/05 table is directly accessed.
- [x] 5.2 Add end-to-end fake-model integration for first-round consensus, first-round fallback, concession-assisted second-round consensus, and second-round fallback.
- [x] 5.3 Add all four registered infeasible regression scenarios with explicit all-berths-closed hard-infeasible overrides and assert each completes with `feasible=false`, null selected option/plan, stable reasons, and no empty-set evaluation/fallback.
- [x] 5.4 Add the competition-main acceptance scenario proving at least one action changes through a concession while the original reference hash and Module 02 hash semantics remain intact.
- [x] 5.5 Add the carrier-concession ablation proving at least one candidate or terminal result differs when the carrier concession is removed.
- [x] 5.6 Add a cheap cumulative backend smoke for the concession-assisted two-round path and another for business infeasibility.
- [x] 5.7 Add Playwright coverage for the concession timeline/superseded set/effect labels and the planless infeasible report at the existing stable paths.
- [x] 5.8 Run Module 06 unit/integration/smoke acceptance tests and commit the verified acceptance/smoke group with the change ID.

## 6. Full Verification, Boundary Audit, and Reconciliation

- [x] 6.1 Run Module 00–06 unit/integration suites separately and record exact pass counts/durations; do not combine pytest directories that have known collection-name conflicts.
- [x] 6.2 Run the complete cumulative backend smoke suite and confirm every Module 00–06 smoke passes.
- [x] 6.3 Run full frontend Vitest, production build, and complete Playwright, recording exact file/test/module counts.
- [x] 6.4 Run the Module 02 golden oracle and confirm policy, plan, and metrics hashes remain unchanged.
- [x] 6.5 Run CodeGraph sync/status and affected-test analysis for all changed production files; resolve any pending-index warning before boundary conclusions.
- [x] 6.6 Run static scans for reverse dependencies, private repository/row-model imports, direct foreign table names, new HTTP decorators/routes, fallback duplication, third-round transitions, and unapproved dependencies.
- [x] 6.7 Compare `git diff --name-only` from the recorded start commit against charter section9; justify only the listed compatibility/docs/OpenSpec files and leave zero unexplained paths.
- [x] 6.8 Run `git diff --check`, placeholder/ambiguity scans, `openspec validate module-06-concessions-fallback --strict`, and `openspec validate --all --strict`.
- [x] 6.9 Execute the available `/opsx:verify` adapter or document the equivalent manual requirement-to-code/test evidence if the local profile still lacks that adapter; leave no hidden unchecked implementation task.
- [x] 6.10 Reconcile `方案/docs/modules/06-concessions-fallback.md`, `progress.md`, and `decisions.md` with final behavior, test evidence, boundary exceptions, blockers, and next step; update architecture/contract only if implementation changed project-wide truth.
- [x] 6.11 Commit the final verified reconciliation milestone with the change ID; do not sync or archive until verification and the user's completion/archival approval gates are satisfied.
