## Context

Module 01 publishes immutable `ScenarioSnapshot` values and the only permitted `canonical_json_sha256` implementation. The horizon correction change extends compiled calendars through `closure_minutes+4320` and was synced and archived in commit `4a76f4b`; Module 02 implementation can therefore consume the corrected stable snapshot contract once the user approves this change.

Module 02 has no current production package. Its consumers need a pure Python API that resolves FCFS, schedules a legal policy, independently validates plans, computes only engine-recomputable efficiency metrics, and replays three hashes. Coordination acceptance and preference outcomes depend on Module 05 state and therefore move out of `SimulationResult`.

The catalog's 30 regression files are currently schema skeletons. Module 02 owns rule fixtures and a test harness, while Module 01 will later own enriched catalog files and `server/data/scenarios/regression-manifest.json`.

## Goals / Non-Goals

**Goals:**

- Make every public engine field, default, tie-break, constraint, metric formula, output order, version, and hash payload unique.
- Keep the production engine free of filesystem/network/database I/O, clocks, randomness, and model dependencies.
- Reuse Module 01's frozen snapshot types and canonical hash function directly.
- Produce only hard-constraint-valid plans; represent legal but unschedulable policies with closed, stable reasons and no plan.
- Lock the main FCFS scenario with a human derivation and literal policy/plan/metrics hashes.
- Leave a reusable test harness for the later Module 01 regression enrichment.

**Non-Goals:**

- Candidate enumeration, conflict detection from agent proposals, Pareto filtering, consensus, concessions, fallback selection, HTTP, persistence, or frontend work.
- Dynamic crane reassignment, preemption, global optimization, floating-point scoring, or automatic FCFS rescue.
- Creating or modifying the Module 01 manifest or 30 catalog scenarios.
- Computing or hashing `CoordinationOutcome`.

## Decisions

### 1. Focused pure package

The implementation will remain inside `server/app/modules/deterministic_engine/`:

- `models.py`: frozen public contracts and closed enums.
- `versions.py`: `engine-1`, `metrics-1`, and policy schema constants.
- `policy.py`: resolved-policy validation and FCFS construction.
- `scheduler.py`: duration helpers, constructive search, cargo completion, and plan validation.
- `simulation.py`: efficiency formulas and `SimulationResult`.
- `hash_chain.py`: explicit policy/plan/metrics payload builders that import Module 01's canonicalizer.
- `replay.py`: three-hash recomputation and comparison.
- `provenance.py`: deterministic rule/formula provenance builders; provenance is explanatory and is not added to hash payloads unless the public contract is explicitly revised.
- `errors.py`: domain validation errors only.
- `router.py`: the Module 00 discovery-compatible empty router descriptor; no endpoint.
- `__init__.py`: deliberate public exports.

This split keeps each rule family independently testable and prevents a second hashing implementation. A single large engine file was rejected because validation, scheduling, metrics, and replay have different invariants and change/version triggers.

### 2. Minute scan is the deterministic scheduler

For each vessel in policy priority order, the scheduler scans integer start minutes from the effective lower bound. At each minute it checks compatible berths in explicit preference order followed by remaining berth IDs. A berth interval is feasible only when its compiled capacity is one for the entire half-open work interval, it does not overlap an existing assignment, and the event-scanned aggregate crane demand never exceeds the compiled crane calendar.

The maximum search is bounded by the post-reopening 4320-minute horizon and the MVP scenario size is tiny, so a transparent minute scan is preferable to an optimizer or interval-tree abstraction. The implementation will pre-index calendar breakpoints and existing assignments for clarity, but it will not introduce solver dependencies.

`Berth.compatible_vessel_ids=[]` retains the Module 01 meaning “compatible with all vessels.” The two desired-recovery fields are never read by policy resolution, scheduling, validation, simulation, or replay.

### 3. Binding constraints are checked during search and validation

Start windows bound candidate start minutes. Accepted delay bounds planned end relative to `original_end_minute`. Protected cargo bounds its cumulative completion at the original deadline. Candidate slots that violate these constraints are rejected during search; `validate_plan` independently recomputes the same checks for supplied or generated plans.

Illegal policy shape is a domain error. A legal policy with no slot returns `Infeasible`. Reasons are accumulated from the failed constraint families, deduplicated, and sorted by `(code,entity_type,entity_id)`; the scheduler never exposes search-order-dependent prose as a machine result.

### 4. Output serialization is independent of construction order

The scheduler mutates only local working state while processing policy order. Before creating frozen output models, assignments are sorted by vessel ID and cargo completions by vessel ID and sequence. This separates scheduling priority from canonical array identity.

Assignment duration and cumulative cargo completion use integer ceiling division followed by quarter-hour rounding. No float conversion is allowed.

### 5. Hash payloads are explicit data constructors

`hash_chain.py` will construct three dictionaries with exactly the contract-listed fields, then call `app.modules.scenario_data.canonical_json_sha256`. It will not import `hashlib`, `json`, or `unicodedata`. Tests will scan the production package for forbidden second-canonicalizer and nondeterministic dependencies.

The plan and metrics models receive their computed digest only after the corresponding payload without its self-hash has been built. Coordination outcomes, timestamps, presentation text, and provenance remain outside the three payloads.

### 6. Simulation accepts either a plan or infeasible value

`simulate(snapshot, RecoveryPlan)` independently validates the plan before calculating efficiency metrics. An invariant violation in a purported engine-generated plan is a system error, not business infeasibility. `simulate(snapshot, Infeasible)` creates the closed no-plan result without manufacturing metrics.

This union input closes the previous gap where `SimulationResult.feasible=false` had no pure construction path.

### 7. Replay is comparison, not persistence

Replay rebuilds policy identity, schedule, validation, and simulation from the supplied snapshot and policy, then compares the three recomputed hashes with `ExpectedHashes`. It returns values and flags only. Module 05/03 callers later translate any mismatch into `INTEGRITY_CHECK_FAILED` and persisted run state; Module 02 performs no I/O.

### 8. Golden oracle is hand-derived before digest locking

With the corrected default `competition-main@1.0.0` snapshot:

- FCFS assigns vessel-c1 to berth-c1 at 480–510 with 2 cranes.
- FCFS assigns vessel-c2 to berth-c2 at 480–510 with 2 cranes.
- FCFS assigns vessel-c3 to berth-c1 at 510–540 with 2 cranes.
- Cargo completions are c1 at 495/510, c2 at 495/510, and c3 at 525/540 in original sequence.
- Urgent total/on-time/missed TEU are 14/14/0.
- Vessel delays are 330, 300, and 180 minutes, for total 810 and maximum 330.
- Recovery is 60 minutes, changed berth count is 0, and synthetic loss is 97,200 cents.

The test fixture will include the corrected literal snapshot hash, full FCFS policy, plan, metrics, the three explicit canonical payloads, and three literal digests. The human table above and contract formulas are the oracle; expected fields will not be produced by the implementation under test.

### 9. Test corpus remains ownership-safe

Rule fixtures live only below Module 02 test directories and cover conflict-producing binding policies, neutral policies, scarcity, hard infeasibility, ties, calendars, rounding, hashing, and tampering. A test-only regression harness will accept a manifest path or parsed manifest and execute scenarios in scenario-ID order. Its own tests use temporary/local fixture data; they do not require the future Module 01 sidecar.

The later `module-01-scenario-enrichment` change supplies and owns the real 10/8/8/4 distribution. That change invokes the already-delivered harness; Module 02 does not edit the data.

## Risks / Trade-offs

- **[Implementation starts from stale pre-fix context]** → Reconfirm archived `module-01-horizon-fix`, stable snapshot spec 1.2, and corrected snapshot tests at apply preflight.
- **[Minute scanning becomes slower on larger future scenarios]** → Keep the simple bounded MVP algorithm; profile before considering a different data structure or solver.
- **[Validation and scheduling rules drift]** → Centralize duration, calendar, capacity, and binding-constraint predicates and assert every generated plan passes public validation.
- **[Golden hashes are generated by the code under test]** → Review and store canonical payload bytes/dictionaries and literal SHA-256 values; never calculate expected values inside assertions.
- **[Manifest ownership leaks into runtime]** → Keep all manifest reading under test directories and scan production imports for filesystem dependencies.
- **[Breaking contract surprises later consumers]** → Record contract version 1.1 and CoordinationOutcome ownership before Modules 03–06 begin; there is no current implementation data migration.

## Migration Plan

1. Reconfirm archived `module-01-horizon-fix`; re-read the corrected snapshot contract and literal main-scenario snapshot hash.
2. Implement Module 02 through this change only after explicit user approval.
3. Run unit, integration, Module 02 smoke, and the full cumulative smoke suite; verify boundary diff and strict OpenSpec validity.
4. Sync the three new stable capability specs and archive this change after reconciliation.
5. In a new context, run `module-01-scenario-enrichment` and use the Module 02 harness to accept the 30 catalog scenarios before Module 03.

Rollback before downstream adoption is removal of the Module 02 package/tests and unsynced specs. No database or persisted run migration exists.

## Open Questions

None inside Module 02. The horizon fix and later scenario enrichment are explicit serial dependencies, not unresolved engine design choices.
