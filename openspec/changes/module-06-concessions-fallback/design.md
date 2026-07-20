## Context

Module 05 is archived and provides a working single-round `multi_agent` vertical slice: Module 04 produces a candidate workspace, Module 05 evaluates three responses, selects from a consensus set or immediately applies deterministic fallback, replay-verifies the selected option, and publishes the result through Module 03. Its public subgraph already has a `no_consensus` branch, but the persisted response contract and stable spec are round-one-only. Module 04 can generate a set but does not publish a concession-aware regeneration contract or a usable empty-set diagnostic. Module 03 registers one executor per strategy, and Module 05 currently owns both final frontend mounts.

Module 06 must add concessions without violating serial ownership: it may depend on Modules 00/03/04/05, but no earlier module may import Module 06. It owns one `concessions` table and its own implementation/test roots. It must not alter candidate algorithms, fallback ordering, replay hashes, HTTP paths, Module 03 state semantics, or Module 04/05 table ownership. Module 08 remains responsible for checkpoint, recovery, SSE, and 55/85-second behavior.

The contract/charter refinement identified three necessary compatibility seams before implementation:

1. Module 03 needs import-order-independent strategy provider composition.
2. Module 04 needs regeneration that distinguishes original preferences from effective conceded actions.
3. Module 05 needs candidate-set-scoped response persistence for two rounds.

## Goals / Non-Goals

**Goals:**

- Implement all first-round, concession, regeneration, second-round, fallback, replay, and infeasible branches with a hard two-round bound.
- Generate only the five deterministic concession types and apply a selected batch atomically.
- Preserve original preference/hash semantics while allowing effective actions to change candidate generation.
- Reuse Module 04/05 services and UI components through documented public boundaries.
- Leave automated proof in Module 06 tests plus the cumulative smoke suite.

**Non-Goals:**

- New scheduling, scoring, candidate truncation, consensus, coordinator, fallback, or replay algorithms.
- New HTTP endpoints, dependency packages, migration tooling, background infrastructure, or authentication.
- SSE, checkpoint/restart recovery, latency budgets, single-agent evaluation, or production data migrations.
- Refactoring previous modules beyond the exact public compatibility edges in the charter.

## Decisions

### 1. Later providers compose by priority; earlier modules never import Module 06

`RunService.register_strategy_executor` will retain all registered providers keyed by strategy and priority, select the unique highest priority, and reject a highest-priority tie. Module 05 registers the current single-round provider at priority5; Module 06 registers its two-round provider at priority6. The same rule is usable by Module 09's later single-agent owner.

This is preferred over changing Module 05 runtime/router to import Module 06 because that creates a backward dependency. It is also preferred over import-order replacement because module discovery order is an incidental filename detail and cannot safely encode ownership precedence.

The registry change is generic but deliberately small: no arbitrary chains, middleware stacks, configuration files, or runtime hot replacement. FCFS remains on its existing worker path. The same Module 03 edge accepts a Module 06 public result reader so `RunDetail` can add `concessions`, `concession_batch_result`, and `two_round_coordination_result` without querying the owned table.

### 2. Module 06 owns composition, not candidate or consensus algorithms

`TwoRoundCoordinationGraph` is an explicit state machine over published results:

```text
first SingleRoundSubgraph(fallback=false)
├─ selected → replayed terminal selection
├─ no_consensus + no applied batch → Module 05 fallback on set1
├─ no_consensus + applied batch → regenerate set2
└─ empty set1 → separate ConcessionChoice path

regenerate set2
├─ empty → business infeasible
└─ non-empty → second SingleRoundSubgraph(fallback=false)
   ├─ selected → replayed terminal selection
   └─ no_consensus → Module 05 fallback on set2
```

Guards make a third round, second batch, or fallback on an empty set impossible. The graph calls Module 05 public selection/replay/outcome behavior; no fallback comparator is copied into Module 06.

This is preferred over embedding concession branches inside `SingleRoundSubgraph`, which would move Module 06 behavior into Module 05 and blur ownership. It is also preferred over a generic graph framework abstraction; one explicit bounded composition is easier to audit and test.

### 3. Original reference preferences and effective actions are separate inputs

The original `ReferencePreferenceSet` remains immutable and continues to drive strict preference counts. `ConcessionService` applies validated patches to a transient, typed `effective_actions_by_role` mapping. Module 04's new `regenerate_after_concessions` method uses effective actions for conflict detection/enumeration but passes the original reference to `PreferenceScorer`.

This prevents the subtle error of treating a conceded value as an originally satisfied preference. Mutating or cloning `ReferencePreferenceSet` with a replacement hash was rejected because D-003/D-005 require the same archived preference truth across strategies and rounds.

### 4. Module 04 owns regeneration persistence and infeasible diagnostics

The D-041-created `CandidateService` publishes `generate_with_diagnostic(...)` over the same private generation path so Module 06 can retain the deterministic engine diagnostic when the initial set is empty; existing `generate(...)` callers and return shape remain unchanged. The public regeneration method validates that the superseded set is the current round-one set, writes a fresh round-two set, makes option IDs candidate-set-local/fresh even for repeated policy hashes, records sorted concession lineage, and returns:

- `(non_empty_set, null)` when formal options exist; or
- `(empty_set, deterministic_infeasible_result)` when none exist.

Module 06 never writes candidate tables or selects an arbitrary infeasible evaluation. Module 04 derives one stable diagnostic from its deterministic evaluated results using a documented stable reason ordering; it does not create a fake option or plan.

Returning a separate diagnostic was preferred over adding an invalid nullable plan to `ResolutionOption`. Reusing a random/first failed evaluation without a stable rule was rejected as non-deterministic and misleading.

### 5. A concession batch is validated on one pre-state and committed once

Concessions are generated/persisted as engine-owned choices. Selected choices are normalized by role and ID, then the pure validator checks the whole set against one pre-application effective-action snapshot. Only after every rule passes does `ConcessionService` submit one command that marks the entire selected batch applied. A same-action collision fails with `CONCESSION_BATCH_CONFLICT`; sorting must never silently choose a winner.

`concessions` is the sole new table. It stores generated contract fields plus run/candidate identity, selection/application flags, realized effect, and timestamps. `ConcessionChoice`, effective actions, and `TwoRoundCoordinationResult` are typed values, not additional tables.

Per-concession commits were rejected because they permit a half-applied preference state. Updating Module 04 proposal rows was rejected because those rows are the original archived preferences and are owned by Module 04.

### 6. Module 05 persistence identity expands to candidate-set scope

The existing unique key `(run_id,candidate_set_id,agent_role)` already expresses the correct identity. Repository commands will query/retry by candidate set instead of treating any response row for the run as the one batch. `list_responses(run_id)` returns up to six rows ordered by `(round_index, role)`.

`SingleRoundSubgraph.run` accepts the closed `Literal[1,2]`, calls `get_workspace` for that exact round, and forbids non-null `selected_concession_id` in round two. The fallback class and order remain byte-for-byte behaviorally unchanged.

A new Module 06 response table was rejected because response ownership belongs to Module 05. Overwriting round-one rows was rejected because it destroys auditability and decision-trace provenance.

`SingleRoundSubgraph` additionally publishes a backward-compatible optional `DecisionContext` and `finalize_selection(...)`. A no-consensus result exposes its response-event start seq; Module 06 can retrieve the already persisted workspace/responses, invoke the unchanged public fallback once, and call the shared finalizer without evaluating the same set again. The finalizer combines prior/current candidate, response and concession IDs, passes the applied count into Module 05 outcome calculation, and uses the existing replay/trace/persistence implementation. Module 05's current runtime omits the context and behaves unchanged.

Module 05 also publishes `create_consensus_service(gateway)` and `ConsensusService.read_bundle(run_id)` so Module 06 can construct and read the public service without importing `ConsensusRepository`. This mirrors D-041 and keeps repository/row ownership inside Module 05.

### 7. Module 06 takes over final mount composition without transferring component ownership

Module 06 publishes the unique descriptors for `/negotiation` and `/reports`. Its pages compose exported Module 05 views with Module 06 concession/effect/infeasible sections. The run-detail contract does not publish the full Module 04 workspace, so Module 06 preserves Module 04 candidate component ownership and renders only the published source/result candidate-set IDs rather than fabricating candidate cards. Module 05's descriptor export is disabled when the Module 06 production feature is present, while its reusable pages/components and tests remain owned by Module 05.

The implementation will use the smallest static handoff supported by the current build, not a new generic nested-slot framework. Module 00 mounted flags stay true, so D-038 platform smoke is untouched.

Making Module 05 pages import Module 06 components was rejected because it reverses the dependency. Registering duplicate descriptors was rejected because the platform correctly fails duplicate mounts.

### 8. Error and terminal semantics remain separated

Validation problems (`CONCESSION_BATCH_CONFLICT`, stale/unknown IDs, forbidden round-two concession, owner mismatch) are domain failures for the current branch and produce no partial write. A legitimate lack of formal options produces `completed + feasible=false`, null selected option/plan, and a deterministic infeasible result. Hash, replay, persistence, or state-machine invariant failures remain `failed` under existing typed errors.

This separation prevents hard-constraint infeasibility from being misreported as system failure and prevents integrity failures from being softened into a business outcome.

## Data Flow

1. Module 06 runtime uses D-041 to construct Module 04 services and constructs Module 05 public services over the shared gateway.
2. Proposal collection and first candidate generation remain unchanged.
3. The first public single-round subgraph runs with fallback disabled.
4. If needed, `ConcessionService` generates role-bound choices from the current workspace/conflicts and applies the selected batch atomically.
5. Module 06 passes original reference plus effective actions and lineage to Module 04 regeneration.
6. Empty regeneration returns typed infeasibility; otherwise the second public single-round subgraph runs.
7. Selection uses Module 05 consensus/coordinator/fallback and replay; Module 05 derives outcome/trace with applied concession references.
8. Module 03 persists terminal run state/result through its public methods and composes the Module 06 public read bundle into `RunDetail`; UI reads only committed projections.

## Risks / Trade-offs

- **[Cross-owner compatibility edits reopen archived surfaces]** → Restrict changes to the charter's explicit files, add affected-module contract tests, run every Module 03/04/05 suite, and perform a start-commit boundary audit.
- **[Effective-action generation could contaminate strict scoring]** → Require separate arguments, assert the original reference hash before/after, and add a test where the relaxed value succeeds but strict retention stays false.
- **[Repeated policy hashes could reuse option IDs]** → Include candidate-set identity in round-two option IDs and assert no overlap with the superseded set.
- **[Two providers or two mounts could make behavior import-order-dependent]** → Priority selection is order-independent; equal priority and duplicate descriptors fail deterministically in tests/build.
- **[An empty set may lose useful reasons]** → Module 04 returns a stable engine-derived infeasible result; Module 06 never invents prose or an executable alternative.
- **[Development schema changes lack migrations]** → This project explicitly permits rebuilding `app.db`; no production/non-discardable database is in scope. A later durable-data requirement must add migration tooling first.
- **[Module size grows through compatibility seams]** → Keep one owned table, one graph, three new capabilities, no new dependencies/routes, and six staged task groups. If any seam requires broader previous-module refactoring, stop and amend the charter/change rather than expanding silently.

## Migration Plan

1. Add/validate the public contract and compatibility tests for Module 03 priority registration, Module 04 regeneration, and Module 05 two-round persistence.
2. Add Module 06 types, table, service, validator, and unit tests; initialize only its metadata in rebuildable development databases.
3. Add the explicit two-round graph/runtime and integrate it as priority6 `multi_agent` provider.
4. Transfer the two final frontend descriptors to Module 06 composition pages and add UI tests/smoke.
5. Run affected Module 03/04/05 tests, Module 06 unit/integration, full cumulative backend smoke, full frontend tests/build/Playwright, and Module 02 golden oracle.

Rollback before release removes the priority6 provider and Module 06 descriptors/table/code, restores Module 05 descriptors, and leaves Module 03/04/05 stored data and behavior intact. Development `app.db` is rebuilt. There is no external API rollback or data migration.

## Open Questions

None. The charter and D-042 select the priority-provider/composition-handoff design; implementation remains gated on explicit approval of `tasks.md`.
