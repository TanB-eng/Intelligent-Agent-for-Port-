# reliable-run-checkpointing Specification

## Purpose
TBD - created by archiving change module-08-reliability. Update Purpose after archive.
## Requirements
### Requirement: Reliable execution checkpoints completed graph stages
The system SHALL execute `multi_agent` through a Module 08 priority8 `ReliabilityRunner`, SHALL persist each completed public graph-stage boundary in Module 08-owned `checkpoints.db`, and SHALL record the next stage, last completed event seq, active elapsed time, graph version, and only structured public result references needed to continue.

#### Scenario: A graph stage completes
- **WHEN** a public Module 06 stage returns successfully and its audit event has committed through Module 03
- **THEN** Module 08 persists a compatible checkpoint whose event cursor includes that stage before starting the next stage

#### Scenario: Sensitive model data reaches a checkpoint boundary
- **WHEN** a model-backed stage is checkpointed
- **THEN** the checkpoint contains bounded structured outputs and redacted audit metadata but no complete prompt, raw response, API key, or model reasoning

### Requirement: Process interruption pauses the active run
On startup, the system SHALL atomically transition any persisted `queued|running` run to `paused` through Module 03's public run-state port, SHALL preserve `active_slot=1`, and SHALL expose `process_restarted`, the last completed stage, and the persisted event upper bound.

#### Scenario: Process exits after multiple completed stages
- **WHEN** the process restarts with a running multi-agent run whose checkpoint and events record at least two completed stages
- **THEN** that run becomes paused without releasing the active slot, deleting business records, appending a fabricated completion event, or executing another model call

#### Scenario: No interrupted run exists
- **WHEN** the process starts with only terminal runs
- **THEN** no run state, checkpoint, event, or active slot is changed

### Requirement: Resume continues after the last completed stage
The system SHALL accept resume only for a paused run with a compatible checkpoint and matching event cursor, SHALL queue the same run, and SHALL continue from the next incomplete stage without recomputing any completed stage.

#### Scenario: Compatible paused run resumes
- **WHEN** a paused run has a current graph version and its checkpoint event cursor matches Module 03 storage
- **THEN** resume returns `202 queued` and later execution leaves all completed-stage model-call counts, business records, and event seq values unchanged

#### Scenario: Checkpoint is missing or incompatible
- **WHEN** a paused run has no checkpoint, a different graph major version, a damaged checkpoint, or an event-cursor mismatch
- **THEN** resume returns `409 RUN_NOT_RESUMABLE` with a stable reason and has no state, slot, event, or checkpoint side effect

#### Scenario: Run is not paused
- **WHEN** resume targets queued, running, completed, or failed state
- **THEN** it returns `409 RUN_NOT_RESUMABLE` and performs no work

### Requirement: Checkpoint persistence has one owner and no app database authority
Module 08 SHALL uniquely own `checkpoints.db` and its checkpointer lifecycle, SHALL use Module 03 public ports for every run/event operation, and MUST NOT create an app.db table, query `runs|run_events` directly, or acquire Module 03 writer/WAL ownership.

#### Scenario: Reliability persistence is initialized
- **WHEN** Module 08 starts against empty development storage
- **THEN** it initializes only the versioned checkpoint database while app.db schema remains byte-for-byte compatible with Modules 03–06

#### Scenario: Boundary scan runs
- **WHEN** Module 08 production code and SQL are inspected
- **THEN** there is no import of Module 03–06 repository/row/internal-node types and no direct SQL reference to their owned tables

### Requirement: Reliable provider composes by higher priority without replacing Module 06
Module 08 SHALL register `multi_agent` executor and read model at priority8, SHALL wrap the complete Module 06 priority6 graph, and SHALL leave the priority6 implementation independently runnable and behaviorally unchanged.

#### Scenario: Module 05, 06, and 08 providers register
- **WHEN** priorities 5, 6, and 8 are registered in any import order
- **THEN** new multi-agent runs use Module 08 and diagnostics identify Module 08, while FCFS remains unchanged

#### Scenario: Another priority8 provider registers
- **WHEN** two owners register priority8 for `multi_agent`
- **THEN** startup fails deterministically before a run is accepted
