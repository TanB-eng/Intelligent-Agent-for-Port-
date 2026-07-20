## ADDED Requirements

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

