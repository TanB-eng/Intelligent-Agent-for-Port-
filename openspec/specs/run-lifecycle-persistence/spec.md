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
After accepting a `multi_agent` run, the system SHALL execute the highest-priority registered provider outside the POST response; with Module 06 present this provider SHALL execute Module 04 proposal/candidate generation and the bounded Module 06 two-round workflow, SHALL mutate run state only through `RunService`, and SHALL release the active slot on completed or failed terminal state.

#### Scenario: First-round run reaches consensus
- **WHEN** a queued multi-agent run produces a non-empty first candidate set and valid shared acceptance
- **THEN** it completes without concessions with the selected option, replayed result, coordination outcome, trace, committed events, and released active slot

#### Scenario: Two-round run reaches consensus
- **WHEN** first-round responses have no common option, a valid concession batch regenerates a non-empty set, and round two reaches consensus
- **THEN** it completes with the round-two selected/replayed result, applied concessions, both response rounds, committed events, and released active slot

#### Scenario: Two-round run uses fallback
- **WHEN** a valid round-two response batch has an empty intersection
- **THEN** it completes with the unchanged explicitly forced deterministic-fallback result and released active slot

#### Scenario: Multi-agent run is business-infeasible
- **WHEN** the allowed concession path still produces no formal option
- **THEN** it commits completed with `feasible=false`, null selected option/plan, a typed deterministic infeasible result, and released active slot

#### Scenario: Replay integrity fails
- **WHEN** any selected expected hash differs from Module 02 replay
- **THEN** the run becomes failed with `INTEGRITY_CHECK_FAILED`, exposes no completed decision report, and releases the active slot

### Requirement: Strategy executors compose by explicit priority
`RunService` SHALL allow later modules to register compatible `single_agent` or `multi_agent` executor/result-reader providers with an integer priority and owner ID, SHALL select the unique highest-priority provider independently of import order, and SHALL fail startup when the highest priority is tied.

#### Scenario: Module 05 and Module 06 both register multi-agent providers
- **WHEN** Module 05 registers priority5 and Module 06 registers priority6 in either import order
- **THEN** every new `multi_agent` run uses the Module 06 provider and diagnostics identify Module 06 as owner

#### Scenario: Highest priority is duplicated
- **WHEN** two providers register the same strategy with the same highest priority
- **THEN** service composition fails deterministically before accepting a run

#### Scenario: FCFS is executed
- **WHEN** an FCFS run is accepted after provider composition changes
- **THEN** the existing FCFS worker, responses, state transitions, result, and golden hashes remain unchanged

### Requirement: Run detail composes the Module 06 public read bundle
When Module 06 is present, `RunService.get_run` SHALL obtain concessions, the latest batch result, and the two-round result only through `ConcessionService`'s published read bundle, SHALL preserve stable concession ordering and typed empty/null states, and SHALL NOT query the `concessions` table directly.

#### Scenario: Concession-assisted run is queried
- **WHEN** a completed run has committed Module 06 records
- **THEN** `RunDetail` contains sorted concessions, the batch result, and the two-round result alongside the existing Module 05 fields

#### Scenario: FCFS or first-round-only run is queried
- **WHEN** no Module 06 record exists for the run
- **THEN** `RunDetail` contains `concessions=[]`, null Module 06 result fields, and unchanged existing fields

#### Scenario: Module 03 boundary is scanned
- **WHEN** Module 03 read composition is inspected
- **THEN** it references the Module 06 public result reader only and contains no `concessions` table query or Module 06 row-model import

### Requirement: Module 03 publishes narrow reliability state and event ports
Module 03 SHALL publish public methods for reading committed `RunEvent` values by run ID and seq, subscribing to post-commit event notifications, atomically pausing interrupted queued/running runs, validating and queuing a paused resume, and reading the current event upper bound, without exposing rows, sessions, queues, or arbitrary state patches.

#### Scenario: Module 08 catches up events
- **WHEN** Module 08 asks for events after a committed seq
- **THEN** Module 03 returns only that run's later events sorted by seq through a read-only public value interface

#### Scenario: Event commit notifies subscribers
- **WHEN** `RunEventWriter.append` commits an event
- **THEN** subscribers are notified only after commit and can independently read the same event from storage

#### Scenario: Interrupted run is paused
- **WHEN** startup recovery supplies an existing queued/running run ID, last completed stage, cursor, and process-restart reason
- **THEN** Module 03 atomically sets paused while retaining `active_slot=1` and rejects any invalid source transition

#### Scenario: Paused run is queued for resume
- **WHEN** Module 08 has already validated a checkpoint and requests resume of the same paused active run
- **THEN** Module 03 atomically queues it without creating a second run or releasing/reacquiring the active slot

### Requirement: Module 08 reliability fields compose without table authority transfer
When the priority8 provider is present, `RunService.get_run` SHALL obtain reliability state only through its published result reader, SHALL return typed null/default reliability fields for FCFS or pre-reliability runs, and SHALL NOT query `checkpoints.db` or import Module 08 persistence internals.

#### Scenario: Reliable multi-agent run is queried
- **WHEN** a Module 08 run has checkpoint and audit state
- **THEN** RunDetail contains the published stage, cursors, elapsed values, model audit, budget flags, degradation reason, replay availability, and graph version

#### Scenario: FCFS run is queried
- **WHEN** an FCFS run has no reliability read model
- **THEN** base RunDetail behavior and golden result remain unchanged and reliability fields use their contract defaults

#### Scenario: Module 03 boundary is scanned
- **WHEN** RunDetail composition code is inspected
- **THEN** it calls only the provider read interface and contains no Module 08 checkpointer or database import

### Requirement: Priority8 reliability provider supersedes but does not remove Module 06
The existing explicit-priority registry SHALL select Module 08 priority8 over Module 06 priority6 and Module 05 priority5, SHALL preserve tied-highest startup failure, and SHALL leave FCFS execution unchanged.

#### Scenario: All multi-agent providers register
- **WHEN** priorities 5, 6, and 8 register in any order
- **THEN** the unique selected provider is Module 08 and its result reader composes both prior coordination data and reliability data

#### Scenario: Module 08 is absent during rollback
- **WHEN** only priorities 5 and 6 remain
- **THEN** Module 06 again becomes the selected multi-agent provider with its prior behavior and stored data intact
