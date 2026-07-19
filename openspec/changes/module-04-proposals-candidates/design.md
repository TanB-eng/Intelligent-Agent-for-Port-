## Context

Module 03 currently owns `runs`/`run_events`, freezes snapshots, persists run state through one `DatabaseWriter`, and executes only FCFS. Module 04 must add five owned tables and a reusable proposal-to-candidate subflow without bypassing the single-writer invariant, taking ownership of the run state machine, or exposing candidate data through an unapproved HTTP shape.

The authoritative boundaries are the refined Module 04 charter, contract sections 3–6, architecture sections 2/3/7/17/18, and D-001–D-039. Module 04 consumes snapshots and canonical hashing from Module 01, scheduling/simulation/replay from Module 02, and run existence/event/persistence ports from Module 03. Module 05 will later activate `multi_agent`, compose the full single-round graph, and mount `/negotiation`.

The worktree already contains unrelated deletions and untracked files; they remain outside this change. No new runtime dependency is required.

## Goals / Non-Goals

**Goals:**

- Produce complete, role-valid, snapshot-bound proposals and a canonical `ReferencePreferenceSet` under deterministic fake-model tests.
- Detect auditable conflicts and form deterministic, replay-verifiable formal candidates using the existing engine.
- Preserve role representatives and efficiency representatives through exact Pareto and six-slot rules.
- Persist Module 04 data in app.db through the existing single writer without gaining authority over Module 03 tables.
- Export public services and presentational components that Module 05 can compose without reading internals.
- Leave cheap automated regression proof: unit/integration/contract tests, candidate smoke, 30-scenario breadth artifact, golden balance retention, and ablations.

**Non-Goals:**

- No `multi_agent` activation, run worker replacement, LangGraph assembly, consensus, concessions, fallback, replay selection, or final report.
- No HTTP endpoint, `RunDetail` expansion, `/negotiation` route, SSE, checkpoint, resume, or live frontend fetch.
- No change to snapshot, scheduling, simulation, efficiency, hash, FCFS, `runs`, or `run_events` semantics.
- No real-model CI, statistical evaluation, or new dependency.

## Decisions

### 1. Deliver a service-level candidate subflow, not a partial run orchestrator

`ProposalService.collect_and_validate` and `CandidateService.generate` form the complete Module 04 public backend. Their inputs and outputs are published types; `ProposalCandidateWorkspace` pairs every formal option with its preference counts and retained slot codes so no caller needs repositories, row models, or inferred joins. Module 05 will call them between snapshot/baseline and response collection.

Alternative: enable `multi_agent` in Module 04. Rejected because that would require the consensus owner before its contracts and tests exist, expand Module 03's state machine, and blur Module 04/05 ownership.

Alternative: add a Module 04 HTTP endpoint. Rejected because the current product API intentionally exposes runs rather than a second proposal-run lifecycle, while live composition belongs to Module 05/08.

### 2. Publish Module 03 `AppPersistenceGateway` as a capability port

Module 03 exposes one runtime object with the existing engine, session provider, and writer `submit`; Module 04 accepts that object through construction. The gateway implementation delegates to existing `Database`/`DatabaseWriter` instances and does not wrap or export `RunRow`, `RunEventRow`, repositories, or transitions.

Module 04 defines its own declarative base/metadata and repository. Startup calls `metadata.create_all` for only its five tables through the shared engine. Writes submit a callable against the shared `AsyncSession`; reads use the shared session provider but stay behind Module 04 read services. Events call `RunEventWriter` separately.

Alternative A (selected): narrow Module 03 port. It preserves the single writer and needs at most the two explicitly approved adapter files.

Alternative B: move DB infrastructure to Module 00. Rejected by D-039 because it reopens two archived modules and has a larger blast radius without current value.

Alternative C: create a second engine/writer in Module 04. Rejected because it breaks the single-writer design and increases SQLite lock risk.

Boundary enforcement is both contractual and executable: scans reject imports of Module 03 persistence row models and literal SQL/table references to `runs` or `run_events`; integration tests prove events use `RunEventWriter` and Module 03 smoke remains unchanged.

### 3. Keep domain models strict and persistence JSON contract-shaped

Pydantic v2 models use `extra="forbid"`. `ProposalAction` is a discriminated union of seven concrete parameter models. Persistence rows store IDs/role/round/status columns needed for uniqueness and stable queries, plus JSON payloads produced from the published Pydantic models. Run existence is validated through the published `RunService`; Module 04 keeps `run_id` as an indexed scalar rather than importing or mirroring Module 03 metadata solely to declare a cross-metadata foreign key. Internal Module 04 relations may use foreign keys within its own metadata. There is no second public schema derived from ORM rows.

Planned unique constraints:

- proposal: `(run_id, agent_role)` for the active first-round collection;
- conflict: `(run_id, conflict_id)`;
- candidate set: `candidate_set_id`, plus one current set per `(run_id, round_index)`;
- candidate evaluation: `(candidate_set_id, candidate_id)`;
- reference set: `(scenario_id, repeat_index)` and unique `preference_set_hash` within that pair.

IDs are content-derived from canonical semantic payloads with bounded prefixes. Timestamps, model latency, rationale text, and database row order do not influence candidate identity or hashes.

Alternative: normalize every action/policy field into relational columns. Rejected because it duplicates the published contract, expands migrations, and is unnecessary for the fixed single-user MVP queries.

### 4. Collect concurrently but normalize before any deterministic stage

The three model requests run concurrently through a small `StructuredProposalModel` protocol implemented by the Module 00 client adapter and fake actors. Each response is independently parsed and repaired at most once. The collector commits a `ReferencePreferenceSet` only when all three roles are valid.

Normalization fixes role order, action order, unordered ID collections, and source refs before hashing. It does not reorder ordered business fields such as vessel, berth, or cargo priority lists.

Transport failures and invalid-after-repair results are returned as typed failures. Module 04 never writes run status; Module 05/08 will map them to paused or retry behavior.

### 5. Make conflict detection a pure deterministic transform

`ConflictDetector.detect(snapshot, proposals)` has no database, model, clock, random, or network dependency. It emits only the four published types and references existing actions/resources.

Detection covers:

- incompatible or competing berth preferences over overlapping requested windows;
- crane requests whose simultaneous soft demand exceeds the capacity calendar;
- mutually incompatible start-window/delay constraints;
- ordering/protection preferences that cannot all be preserved by the same registered policy dimension.

The detector identifies soft-preference conflicts; Module 02 remains the authority for schedule feasibility and hard constraints. Descriptions are bounded engine-authored summaries. Conflict IDs derive from type, sorted action/resource IDs, and interval.

### 6. Enumerate registered policy dimensions and delegate all solving

The enumerator independently builds the four bounded value lists documented in architecture:

- vessel order: ETA, port proposal, carrier urgency, cargo deadline (≤4);
- berth preference: original, port proposal, earliest compatible (≤3);
- crane policy: port request, balanced, urgent-first, minimum resource (≤4);
- cargo order: original, cargo proposal, deadline (≤3).

It validates each value, takes the Cartesian product, fails if it exceeds 144, converts combinations to `ResolvedPolicy`, and deduplicates by canonical policy semantics before any engine call. Source action/default rule IDs remain in policy provenance.

For each unique policy, the pipeline calls Module 02 public build/simulate/validate/replay operations. It stores infeasible and dominated evaluations for audit, but only a feasible, non-dominated, replay-matching result can become an option. The module never adjusts a policy after an engine result.

### 7. Separate Pareto filtering from protected truncation

Pareto compares only the five registered integer efficiency metrics, all minimized. Preference scoring is computed alongside candidate evaluation but does not change dominance.

If more than six non-dominated candidates remain, slot selection occurs in the documented order: port, carrier, cargo_owner, max-min balance, loss, rank sum. Exact ratio comparisons use integer cross multiplication. A candidate selected by multiple slots appears once. Remaining positions use efficiency-rank sum then policy hash. Formal options are assigned stable candidate-set-local IDs and sorted by `option_id`.

The main-scenario balanced option becomes a literal golden fixture. The 30-scenario harness writes only scenario ID and pre-truncation Pareto size to a stable JSON artifact; it does not change runtime behavior.

### 8. Frontend output is presentational and transport-free

`web/src/features/proposals_candidates/` contains Module 04 TypeScript contract types, fixture-driven `ProposalCards`, `ConflictMatrix`, and `CandidateComparison`, plus local formatting and styles. Components take explicit view-state props. They have no route descriptor, fetch, polling, SSE, store, or orchestration dependency.

Metrics and hashes are rendered from returned values. Ratios are formatted from integer counts; null is N/A. Attribution identifies proposals as model output and conflicts/plans/metrics as engine output. Module 05 can later compose the components without changing their data contract.

### 9. Error and transaction boundaries remain explicit

Proposal acceptance is all-or-nothing at the reference-set level. Candidate set publication is atomic: conflicts/evaluations may be staged within a single gateway command, and the current set becomes visible only after every retained option is complete. A persistence failure rolls back the command.

An empty feasible set is a valid Module 04 domain result. It contains no fabricated plan and triggers no response collection. Integrity failures such as exceeding 144 combinations or replay mismatch abort publication and are distinguishable from business infeasibility.

## Risks / Trade-offs

- **Gateway technically carries an `AsyncSession` capable of wider SQL** → contract prohibition plus static scans, repository-only construction, table-name/import checks, and integration tests enforce ownership; no Module 03 row types are exported.
- **JSON persistence can hide accidental schema drift** → strict Pydantic round-trip tests and public contract fixtures validate every stored/read payload.
- **Content-derived IDs can collide if payloads omit semantics** → each ID payload is documented, unit-tested, namespace-prefixed, and includes every identity-bearing field while excluding audit-only text.
- **144 candidates × 30 scenarios may make smoke slow** → unit tests use small fixtures; the 30-scenario artifact runs in the Module 04 regression suite, while cumulative smoke keeps one high-value main path.
- **Fake models may overfit fixtures** → three independent ablations and real Module 02 engine outputs prove the pipeline responds to proposal changes; real-model value remains a later controlled check.
- **Presentational components are not live in Module 04** → explicit staging keeps transport and consensus out of scope; component contract tests provide reusable proof until Module 05 mounts them.
- **Cross-owner adapter can accidentally alter Module 03** → only `service.py`/`router.py` are authorized, one file preferred, and the complete Module 03 contract/smoke suite must remain green.

## Migration Plan

1. Publish and contract-test `AppPersistenceGateway` through the smallest Module 03 adapter; run Module 03 tests before adding Module 04 persistence.
2. Add Module 04 models/metadata/repository. Development databases use existing `create_all` rebuild semantics; no Alembic or destructive migration is introduced.
3. Add proposal, conflict, candidate, selection, and frontend slices behind service-only APIs; no existing route or strategy changes.
4. Generate the 30-scenario breadth artifact and run Module 00–04 tests, cumulative smoke, frontend build, and complete existing Playwright.
5. Compare the implementation diff with charter §9 and confirm the three Module 02 golden hashes are unchanged.

Rollback before durable user data exists is removal of the Module 04 package/tables and the narrow gateway adapter. Existing `runs`/`run_events` schemas and records remain compatible because they are not changed. If non-discardable Module 04 records exist later, a dedicated migration decision is required before schema rollback.

## Open Questions

None blocking. D-039 selects the persistence approach; Module 05 ownership of `multi_agent` activation and `/negotiation` composition is explicit. Real-model cassette work remains a non-blocking follow-up outside this change.
