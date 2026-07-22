## MODIFIED Requirements

### Requirement: Database-enforced single active run
The system SHALL represent interactive HTTP-created queued, running, or paused runs with `active_slot=1`, terminal runs with `active_slot=null`, and SHALL enforce uniqueness of non-null active slots in SQLite within the same transaction as each status change. Runs created only through the local Module 09 `EvaluationRunPort` SHALL retain `active_slot=null` in every state and SHALL NOT weaken, acquire, or release the interactive slot.

#### Scenario: Concurrent HTTP creates yield one active run
- **WHEN** two valid FCFS HTTP creates race while no interactive run is active
- **THEN** exactly one returns `202` and the other returns `409 RUN_ALREADY_ACTIVE`, with only one non-terminal interactive run owning `active_slot=1`

#### Scenario: Existing paused interactive run blocks creation
- **WHEN** a paused interactive run owns the active slot
- **THEN** a new HTTP create returns `409 RUN_ALREADY_ACTIVE`

#### Scenario: Terminal interactive transition releases the slot
- **WHEN** an active interactive run commits completed or failed
- **THEN** its active slot becomes null atomically and a later valid HTTP run may be created

#### Scenario: Local evaluation runs do not consume the HTTP slot
- **WHEN** up to two Module 09 CLI runs are non-terminal through `EvaluationRunPort`
- **THEN** both retain `active_slot=null`, no HTTP worker job is created for them, and all existing HTTP lock assertions remain unchanged

## ADDED Requirements

### Requirement: Module 03 owns a local-only evaluation run lifecycle port
Module 03 SHALL publish `EvaluationRunPort` methods to create, start, bind one persisted reference preference set, complete, or fail a Module 09 strategy run through existing owner services and the single writer, and SHALL NOT expose those methods through HTTP.

#### Scenario: Evaluation strategy run is archived
- **WHEN** Module 09 supplies the shared valid frozen snapshot and later completes the strategy execution
- **THEN** Module 03 persists the run, events, immutable snapshot, reference-set ID, result, selection mode, and terminal state through its existing owned storage with `active_slot=null`

#### Scenario: Reference binding is changed
- **WHEN** a caller attempts to replace a non-null evaluation run reference ID with a different ID
- **THEN** the port rejects the request before mutation while an identical rebind remains idempotent

#### Scenario: HTTP surface is inspected
- **WHEN** Module 03 routes and OpenAPI are compared before and after the port is added
- **THEN** the existing five APIs, requests, responses, errors, worker behavior, and absence of an evaluation-start endpoint are unchanged

### Requirement: Evaluation consumers do not gain run-table authority
Module 09 MUST use `EvaluationRunPort` and `RunEventWriter` for run/event mutations and MUST NOT import Module 03 persistence rows, sessions, writer internals, or issue direct SQL against `runs` or `run_events`.

#### Scenario: Module 09 boundary is scanned
- **WHEN** Module 09 production code and SQL literals are inspected
- **THEN** no Module 03 row-model import, table mutation, session escape, or direct run/event SQL is present
