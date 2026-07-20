## Context

Module 04 publishes a persisted `ProposalCandidateWorkspace` through `CandidateService.get_workspace` and guarantees that every retained `ResolutionOption` is feasible and already carries policy, plan, metrics, and three hashes. Module 03 owns the run lifecycle, `runs`/`run_events`, the single SQLite writer, and the only existing run HTTP routes. Module 02 owns pure replay. Module 05 must add the decision layer without importing any of those modules' repositories or row models.

The current public API accepts only FCFS execution and `RunDetail` cannot expose negotiation responses or coordination results. A frontend-only implementation would therefore be non-functional. D-040 resolves the ownership split: Module 05 owns the single-round primitive and fallback algorithm; Module 06 later owns concession/second-round orchestration. The implementation approval gate must explicitly authorize the small Module 03 read/dispatch adapter and D-038 mount-state test update.

Constraints:

- single process, one active run, one shared app.db writer;
- no new HTTP route, dependency, migration tool, engine version, or metrics version;
- Module 05 writes only three owned tables through D-039 gateway;
- fake structured models in CI; no real model calls in CI;
- no concessions, second round, SSE/checkpoint, timers, single-agent arm, or evaluation;
- existing FCFS behavior and Module 02 golden hashes are invariants.

## Goals / Non-Goals

**Goals:**

- deliver a runnable `multi_agent` single-round vertical slice;
- publish strict, reusable response/selection/subgraph contracts for Module 06/08/09;
- make every selection deterministic outside the bounded coordinator choice;
- enforce replay before terminal success and preserve a compact audit trail;
- expose committed results through the existing run detail endpoint and two existing shell mounts;
- leave cheap automated proof in the cumulative smoke suite.

**Non-Goals:**

- changing candidate generation, scheduling, simulation, hash definitions, or candidate truncation;
- implementing concessions, round two, timeout fallback execution, resumability, or assessment statistics;
- introducing a generic workflow/plugin framework or a second persistence/session abstraction;
- making Module 05 aware of Module 03/04 ORM rows.

## Decisions

### 1. Use a narrow orchestration result instead of exposing graph internals

`SingleRoundSubgraph.run` returns `SingleRoundResult(status, response_ids, consensus_set_option_ids, selected_option)`. `fallback_on_no_consensus=false` exposes the exact insertion point Module 06 needs; true gives Module 05 a complete present-day slice. Module 06 composes this public result and the public fallback rather than importing nodes.

Alternative considered: let Module 06 modify Module 05's graph. Rejected because it creates reverse ownership and makes the archived Module 05 implementation a hidden extension point.

### 2. Read candidates only through CandidateService

The subgraph asks `CandidateService.get_workspace(run_id, 1)` for the current candidate set and its comparison items. It never queries Module 04 tables or reconstructs preference-count association from policy hashes in Module 05. Missing, empty, and stale workspaces are separate typed branches.

Alternative considered: inject `CandidateSet` directly from a Module 04 repository. Rejected because the repository is not public and would bypass the owner service.

### 3. Validate the three responses as one atomic domain batch

Validation occurs before persistence: exactly three unique roles; matching round/set; accepted IDs are a subset; rejections cover the complement exactly once; blocking action IDs reference published source actions. The repository commits all three responses in one gateway command with unique keys such as `(run_id, candidate_set_id, agent_role)`. Identical retry returns the stored batch; conflicting retry is a domain error.

Alternative considered: persist responses as each model returns. Rejected because downstream intersection must never observe a partial three-role state.

### 4. Keep model choice bounded and make every fallback path deterministic

One common option bypasses the coordinator. Multiple common options invoke the existing Module 00 structured model contract once plus at most one directed repair. The coordinator schema contains only `option_id` and bounded rationale. Remaining invalid output uses the same fallback as no consensus. Fallback computes objection count from complete responses and reads only published efficiency metrics, then applies the six-field total order from architecture section eight.

Alternative considered: pause on invalid coordinator output. Rejected because architecture explicitly defines a deterministic degradation path for this bounded error.

### 5. Persist owned facts, not duplicate candidate or run objects

SQLAlchemy metadata in `consensus_selection` defines:

- `negotiation_responses`: response ID, run/set/round/role, closed JSON payload, stable uniqueness;
- `selected_options`: one selected payload per run/current set with option and mode indexes;
- `decision_traces`: one compact trace per run/selection, three hashes, referenced ID arrays, event-seq bounds, and coordination outcome payload.

The stored response/selected/outcome/trace payloads are validated back into Module 05 contract models on read. Foreign IDs remain logical cross-module references; Module 05 does not declare SQL foreign keys to private tables it does not own. Development databases may be rebuilt, so no Alembic migration or data backfill is introduced.

Alternative considered: add Module 05 columns to `runs`. Rejected because it transfers data ownership and couples Module 03 schema to later modules.

### 6. Replay gates terminal success

After selection, `ReplayVerifier` builds `ExpectedHashes` from the selected option and calls the public pure `replay`. Only `all_match=true` allows the final owned decision records and Module 03 completed state to become visible. A mismatch maps to the existing `INTEGRITY_CHECK_FAILED`, writes a bounded event, and asks `RunService` to fail/release the run. No report is assembled from an unverified selection.

The implementation will order commits so read models never claim a completed verified decision before replay succeeds. Exact repository/run-service transaction separation will be covered by integration tests; no distributed transaction is introduced in the single-process MVP.

### 7. Adapt Module 03 at its public edge only

The existing create route accepts `multi_agent` and dispatches a strategy executor supplied by Module 05 composition; it does not import Module 05 repositories. `single_agent` remains gated. `RunDetail` calls a Module 05 read-service protocol when configured and otherwise emits empty/null coordination fields, preserving FCFS. Run status/result/event changes use current public services.

The exact touched Module 03 files must be named in tasks after source inspection during apply and are approval-bound. No table, HTTP path, state enum, active-slot rule, or FCFS worker logic may change.

Alternative considered: add `/api/v1/consensus/*`. Rejected because the module charter and system API intentionally use the run aggregate as the read boundary.

Apply-time CodeGraph impact analysis reduced the Module 03 maximum set to five files: `__init__.py` for public exports, `models.py` for `RunDetail`, `read_models.py` for optional Module 05 projection, `service.py` for strategy dispatch/lifecycle methods, and `router.py` for registering the discovered Module 05 executor with the default service. `runner.py` remains unchanged. The same analysis exposed that Module 04 publishes service classes but no public runtime factory or service instance; Module 05 cannot compose proposal/candidate generation without importing the private `ProposalCandidateRepository`. Implementation is paused before this boundary until the owner publishes a narrow factory or the user authorizes an equivalent cross-owner adapter.

### 8. Frontend pages are typed run-detail projections

Two descriptors mount Module 05 at `/negotiation` and `/reports`. A feature-local API adapter reads the existing run endpoints. The negotiation page composes Module 04 presentational candidates with response/selection data. The report uses selected plan/result plus outcome/trace; ratios use integer counts and render null as N/A. No business metrics are recomputed and integrity failure suppresses final output.

Only the two explicit D-038 `mounted` booleans change outside the feature directory.

### 9. Verification is layered and cumulative

Unit tests close pure validation/intersection/fallback/outcome logic. Persistence tests prove owned metadata and gateway-only writes. Integration tests use fake models with real CandidateService read contracts, real replay, and public run services. Module 05 adds three backend smoke paths and two mounted-page Playwright paths. Completion reruns Module 00–05 tests separately, all backend smoke, all Vitest/build/Playwright, Module 02 golden oracle, OpenSpec strict validation, static forbidden-dependency scans, and a start-commit boundary diff.

## Risks / Trade-offs

- **[Risk] Module 03 adapter reopens an archived owner** → Limit it to explicit task-listed public-edge files, add FCFS regression assertions, and reject any schema/state/path change in boundary review.
- **[Risk] Separate Module 05 and run-state commits can expose transient running data** → Run detail exposes only committed rows and reports completion only after replay; integration tests poll terminal state and assert mutual consistency.
- **[Risk] Response JSON duplicates contract fields** → Validate on every write/read and keep stable closed models; do not add a second schema dialect.
- **[Risk] Current no-consensus direct fallback differs from future two-round behavior** → Preserve the explicit `no_consensus` result and flag-controlled composition; Module 06 owns only the subsequent orchestration.
- **[Risk] Coordinator nondeterminism** → Bound output to one ID/rationale, repair once, and make invalid results fall back deterministically; all CI tests use fixed fake outputs.
- **[Risk] UI scope grows into evaluation reporting** → Render only one run's committed decision; cross-run comparisons remain Module 09.
- **[Trade-off] No SQL foreign keys to foreign-owned tables** → Logical references avoid private-schema coupling; service validation and integration tests provide referential checks in the MVP.

## Migration Plan

1. Record the implementation start commit and preserve unrelated worktree changes.
2. Add/validate contract models and Module 05 owned metadata against a disposable development database.
3. Add pure response, intersection, selection, fallback, outcome, and replay services with fake-model unit tests.
4. Add the single-round composition and public Module 03 adapter; keep FCFS tests green after each adapter step.
5. Add run-detail projection and feature-local frontend pages, then perform the two approved mount-state flips.
6. Run module, integration, golden, cumulative smoke, build, Playwright, boundary, and strict OpenSpec verification.

Rollback before release is code rollback plus recreation of the development `app.db`; no user data migration exists. If the Module 03 adapter cannot preserve FCFS invariants, disable `multi_agent`, revert the three nullable read fields/adapter, and keep Module 05 service tests without exposing an incomplete product path.

## Open Questions

The approved tasks and Module 03/D-038 exceptions are resolved. One apply-time ownership question remains: authorize a minimal Module 04 public composition factory (recommended: `create_candidate_runtime(gateway, events, proposal_model)` in `server/app/modules/proposals_candidates/__init__.py`) so Module 05 can receive public `ProposalService`/`CandidateService` instances without importing Module 04 persistence internals. This file was not in the original Module 05 boundary and requires explicit cross-owner approval plus a section-6 contract note before implementation continues.
