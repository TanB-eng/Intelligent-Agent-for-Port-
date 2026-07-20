# consensus-persistence-replay Specification

## Purpose
Define Module 05 persistence ownership, bounded decision traces, coordination outcomes, and the replay integrity gate before terminal success.
## Requirements
### Requirement: Module 05 owns exactly three app database tables
Module 05 SHALL initialize and own only `negotiation_responses`, `selected_options`, and `decision_traces`; all owned-table writes SHALL use the shared gateway writer and all reads SHALL remain behind `ConsensusService`.

#### Scenario: Empty development database is initialized
- **WHEN** Module 05 is composed with the existing app database
- **THEN** exactly its three tables are added without altering Module 03 or Module 04 table definitions

#### Scenario: Persistence boundary is scanned
- **WHEN** Module 05 production source and SQL are inspected
- **THEN** there is no Module 03/04 row-model import and no direct reference to `runs`, `run_events`, or Module 04 table names

### Requirement: Coordination outcome uses owned coordination semantics
After selecting an option, the system SHALL derive `CoordinationOutcome` from all validated response rounds, selected mode, current strict preference counts, and the exact applied concessions; nullable role ratios SHALL remain N/A, active concessions SHALL not count as strict preference retention, and no coordination field SHALL enter `SimulationResult` or `metrics_hash`.

#### Scenario: A fallback overrides objections after concessions
- **WHEN** the round-two fallback option is rejected by two roles after one successful concession batch
- **THEN** acceptance, objecting, overridden-objection, forced-selection, and applied-concession fields contain the exact integer values implied by both response rounds and the batch

#### Scenario: A role has no applicable preference actions
- **WHEN** its published strict preference count is null
- **THEN** its satisfaction remains null and the minimum excludes that role

#### Scenario: A conceded action appears in the final policy
- **WHEN** the relaxed effective value is satisfied but the original value is not
- **THEN** the concession is counted as applied and the original preference is not counted as retained

### Requirement: Decision trace stores bounded references
The system SHALL persist a `DecisionTrace` containing the run ID, both candidate-set/response-round references when present, proposal/conflict references, stable applied concession IDs, selection references, final three hashes, and committed event sequence bounds without copying full proposals, plans, patches, model prompts, or hidden reasoning.

#### Scenario: Concession-assisted decision is traced
- **WHEN** a valid round-two selected option passes replay
- **THEN** the trace references both candidate sets, all six response IDs, the applied concession IDs, and the exact final option hashes while excluding large duplicated objects

#### Scenario: First-round decision is traced
- **WHEN** a valid first-round selected option passes replay without concessions
- **THEN** the trace contains only first-round references and an empty concession reference list

### Requirement: Final selection passes a three-hash replay gate
Before completing a multi-agent run, the system SHALL invoke Module 02 `replay` with the frozen snapshot, selected policy, and selected expected policy/plan/metrics hashes, and SHALL complete only when all three match.

#### Scenario: All hashes match
- **WHEN** replay returns all three match booleans true
- **THEN** selection, coordination outcome, trace, final result, and completed run state become queryable

#### Scenario: Any expected hash is tampered
- **WHEN** replay returns any match boolean false
- **THEN** no completed report is published, `RunService` commits `failed`, and the API exposes `500 INTEGRITY_CHECK_FAILED`

### Requirement: Run and event ownership remains with Module 03
Module 05 SHALL transition runs only through deliberate `RunService` methods and SHALL append audit events only through `RunEventWriter`; the shared persistence gateway SHALL NOT be used to query or mutate run/event tables.

#### Scenario: Multi-agent run completes
- **WHEN** the single-round workflow succeeds
- **THEN** queued/running/completed state, active-slot release, and event sequence are committed by Module 03 public services

#### Scenario: Module 05 emits an audit event
- **WHEN** responses, selection, or replay state is recorded
- **THEN** the exact event is committed through `RunEventWriter` before later transport can observe it

### Requirement: Selection finalization is reusable without repeated evaluation
Module 05 SHALL publish one selection finalizer that performs event emission, replay, coordination outcome, decision trace, and persistence for an already validated workspace/response batch, SHALL accept an optional bounded decision context, and SHALL NOT invoke an option evaluator.

#### Scenario: Module 06 finalizes an intercepted fallback
- **WHEN** Module 06 passes the stored current workspace/responses, a Module 05 fallback selection, and prior candidate/response/concession references
- **THEN** the finalizer persists one replay-verified decision containing the combined stable references and exact applied concession count without another model call

#### Scenario: Module 05 runs its original slice
- **WHEN** the single-round subgraph selects with no decision context
- **THEN** the finalizer produces the same one-set/three-response/zero-concession trace and outcome as before

### Requirement: Later modules construct only the public consensus service
Module 05 SHALL publish `create_consensus_service(gateway)` and `ConsensusService.read_bundle(run_id)` so later modules can initialize and read Module 05 results without constructing its repository or importing row models.

#### Scenario: Module 06 initializes consensus composition
- **WHEN** Module 06 receives the shared persistence gateway
- **THEN** it obtains an initialized `ConsensusService` through the package-root factory and contains no `ConsensusRepository` dependency
