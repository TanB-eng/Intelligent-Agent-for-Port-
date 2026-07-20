# run-lifecycle-persistence Specification

## Purpose
TBD - created by archiving change module-03-run-api-frontend. Update Purpose after archive.
## Requirements
### Requirement: Database-enforced single active run
The system SHALL represent queued, running, or paused runs with `active_slot=1`, terminal runs with `active_slot=null`, and SHALL enforce uniqueness of non-null active slots in SQLite within the same transaction as each status change.

#### Scenario: Concurrent creates yield one active run
- **WHEN** two valid FCFS creates race while no run is active
- **THEN** exactly one returns `202` and the other returns `409 RUN_ALREADY_ACTIVE`, with only one non-terminal run stored

#### Scenario: Existing paused run blocks creation
- **WHEN** a paused run owns the active slot
- **THEN** a new create returns `409 RUN_ALREADY_ACTIVE`

#### Scenario: Terminal transition releases the slot
- **WHEN** an active run commits completed or failed
- **THEN** its active slot becomes null atomically and a later valid run may be created

### Requirement: Asynchronous persisted FCFS lifecycle
After a run is accepted, the system SHALL execute it outside the POST response through a module-owned worker, using only Module 01 snapshot/service contracts and Module 02 `build_fcfs_policy`, `build_schedule`, and `simulate` public functions.

#### Scenario: Feasible run completes
- **WHEN** the worker processes a feasible frozen scenario
- **THEN** the run transitions queued/freeze_snapshot to running/calculate_baseline to completed/finalize_run with `selection_mode=fcfs`, `feasible=true`, and the exact persisted Module 02 result

#### Scenario: Legal FCFS policy is infeasible
- **WHEN** Module 02 returns an `Infeasible` outcome
- **THEN** the run becomes `completed` with `feasible=false`, a result whose plan/metrics/hash are null, and no fabricated Gantt plan

#### Scenario: Background execution fails
- **WHEN** the accepted worker encounters an unexpected engine or persistence exception
- **THEN** it commits `failed/finalize_run`, releases the active slot, and stores a redacted `INTERNAL_ERROR` with a trace ID

#### Scenario: Golden competition run is preserved
- **WHEN** the default `competition-main@1.0.0` snapshot is executed through the lifecycle
- **THEN** persisted policy/plan/metrics fields and hashes match the fixed Module 02 golden oracle

### Requirement: Single serialized database writer
All schema, run, event, status, and result mutations SHALL pass through one module-owned asynchronous write queue and acknowledge callers only after transaction commit; reads SHALL use independent sessions and observe only committed state.

#### Scenario: Accepted response follows durable queue commit
- **WHEN** POST returns `202`
- **THEN** a subsequent independent read can find the queued run and its frozen snapshot even if execution has not started

#### Scenario: Failed write is not acknowledged
- **WHEN** a queued write transaction fails
- **THEN** its caller receives an error and no partial run/event/status mutation is visible

#### Scenario: Read does not join writer state
- **WHEN** a read occurs while a write is uncommitted
- **THEN** the read returns the previous committed representation rather than a partial object

### Requirement: Owned minimal persistence schema
Module 03 SHALL uniquely own only `runs` and `run_events` for this slice; final results SHALL be stored in `runs.result_json`, snapshots SHALL be immutable JSON copies, and no scenarios or third result table SHALL be introduced.

#### Scenario: Database schema is initialized
- **WHEN** Module 03 starts against an empty development database
- **THEN** it creates the two owned tables, their keys/indexes/constraints, and no Module 01 scenario table

#### Scenario: Frozen snapshot remains unchanged
- **WHEN** source scenario files or later requests change after a run is queued
- **THEN** the run detail continues to return the originally persisted snapshot and hash

#### Scenario: Service is recreated
- **WHEN** the service and application are recreated against the same database after a run has completed
- **THEN** run summaries, detail, result, failure, and last event sequence remain queryable

### Requirement: Append-only committed run events
`RunEventWriter.append` SHALL be the only cross-module event write interface, SHALL assign seq from 1 strictly increasing per run, SHALL commit before returning, and SHALL reject unknown runs or summaries over 200 characters.

#### Scenario: Events receive per-run sequence numbers
- **WHEN** several events are appended to one run
- **THEN** committed seq values are exactly 1,2,3 in append order

#### Scenario: Different runs have independent sequences
- **WHEN** events are appended to two terminal runs
- **THEN** each run's first event has seq 1

#### Scenario: Invalid event is rejected atomically
- **WHEN** an event references an unknown run or has an overlong summary
- **THEN** append fails and no seq is consumed or row inserted

#### Scenario: Event is ready for future SSE
- **WHEN** append returns a `RunEvent`
- **THEN** that exact event is already readable from storage for Module 08 to publish later

### Requirement: Narrow public run services
Later modules SHALL update run state/results only through explicit `RunService` methods and write events only through `RunEventWriter`; ORM entities, sessions, queues, and arbitrary field patches SHALL remain private.

#### Scenario: Consumer imports the public boundary
- **WHEN** a later module integrates with Module 03
- **THEN** it can use deliberate package exports without importing persistence internals

#### Scenario: Invalid transition is attempted
- **WHEN** a consumer requests a state transition not allowed from the current status
- **THEN** `RunService` rejects it without changing the run or active slot

### Requirement: Module persistence gateway shares existing infrastructure narrowly
Module 03 SHALL publish an `AppPersistenceGateway` backed by the same `AsyncEngine`, session provider, and `DatabaseWriter.submit` queue used by the current run service, without changing any HTTP endpoint, FCFS execution, or run state transition.

#### Scenario: Module 04 receives the gateway
- **WHEN** Module 04 is composed with Module 03 runtime services
- **THEN** the gateway engine and session provider are identical to Module 03 database infrastructure and its writes execute through the existing single writer

#### Scenario: Existing FCFS path runs after gateway publication
- **WHEN** the pre-existing Module 03 FCFS contract and smoke tests run
- **THEN** their HTTP responses, status transitions, event ordering, and final result remain unchanged

### Requirement: Gateway does not transfer run-table authority
The gateway SHALL NOT expose `RunRow`, `RunEventRow`, Module 03 repositories, or state-transition methods, and consumers MUST NOT query or mutate `runs` or `run_events` through gateway sessions or commands.

#### Scenario: Module 04 persistence boundary is scanned
- **WHEN** Module 04 source and SQL statements are inspected
- **THEN** there is no import of Module 03 row models and no direct reference to `runs` or `run_events`

#### Scenario: Module 04 appends a run event
- **WHEN** the proposal or candidate stage emits an audit event
- **THEN** it calls the published `RunEventWriter` rather than inserting through the persistence gateway

### Requirement: Consumers initialize and write only owned metadata
Each gateway consumer SHALL register only its owned SQLAlchemy metadata, SHALL submit all owned-table writes through the gateway queue, and SHALL keep read queries behind its own public read service; Module 04 owns five candidate-domain tables and Module 05 owns three consensus-domain tables.

#### Scenario: Module 04 initializes persistence
- **WHEN** Module 04 starts against an empty development database
- **THEN** exactly its five owned tables are created in addition to pre-existing Module 03 tables, with no alteration to those pre-existing tables

#### Scenario: Module 05 initializes persistence
- **WHEN** Module 05 starts against a database containing Module 03 and Module 04 schemas
- **THEN** exactly `negotiation_responses`, `selected_options`, and `decision_traces` are added without altering existing tables

#### Scenario: Candidate set write fails
- **WHEN** an owned Module 04 table command raises before commit
- **THEN** the gateway transaction rolls back atomically and the single writer continues processing later commands

#### Scenario: Negotiation batch write fails
- **WHEN** a Module 05 response/selection/trace command raises before commit
- **THEN** its owned transaction rolls back atomically and no Module 03 or Module 04 row is changed

### Requirement: Asynchronous persisted single-round multi-agent lifecycle
After accepting a `multi_agent` run, the system SHALL execute Module 04 proposal/candidate generation and the Module 05 single-round workflow outside the POST response, SHALL mutate run state only through `RunService`, and SHALL release the active slot on completed or failed terminal state.

#### Scenario: Single-round run reaches consensus
- **WHEN** a queued multi-agent run produces a non-empty candidate set and valid shared acceptance
- **THEN** it completes with the selected option, replayed result, coordination outcome, trace, committed events, and released active slot

#### Scenario: Single-round run uses fallback
- **WHEN** its three valid response sets have an empty intersection
- **THEN** it completes with an explicitly forced deterministic-fallback result and released active slot

#### Scenario: Replay integrity fails
- **WHEN** any selected expected hash differs from Module 02 replay
- **THEN** the run becomes failed with `INTEGRITY_CHECK_FAILED`, exposes no completed decision report, and releases the active slot
