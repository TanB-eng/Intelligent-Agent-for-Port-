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
After selecting an option, the system SHALL derive `CoordinationOutcome` from validated responses, selected mode, current strict preference counts, and applied concessions; in this Module 05 slice applied concession count SHALL be zero, nullable role ratios SHALL remain N/A, and no coordination field SHALL enter `SimulationResult` or `metrics_hash`.

#### Scenario: A fallback overrides objections
- **WHEN** the selected fallback option is rejected by two roles
- **THEN** acceptance, objecting, overridden-objection, forced-selection, and unanimous-consensus fields contain the exact integer values implied by the responses

#### Scenario: A role has no applicable preference actions
- **WHEN** its published strict preference count is null
- **THEN** its satisfaction remains null and the minimum excludes that role

### Requirement: Decision trace stores bounded references
The system SHALL persist a `DecisionTrace` containing the run ID, proposal/conflict/candidate/response/selection references, empty Module 05 concession references, final three hashes, and committed event sequence bounds without copying full proposals, plans, model prompts, or hidden reasoning.

#### Scenario: Selected decision is traced
- **WHEN** a valid selected option passes replay
- **THEN** the trace references all contributing small-object IDs and the exact option hashes while excluding large duplicated objects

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
