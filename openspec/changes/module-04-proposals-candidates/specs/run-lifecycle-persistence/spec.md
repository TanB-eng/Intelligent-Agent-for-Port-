## ADDED Requirements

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
Each gateway consumer SHALL register only its owned SQLAlchemy metadata, SHALL submit all owned-table writes through the gateway queue, and SHALL keep read queries behind its own public read service.

#### Scenario: Module 04 initializes persistence
- **WHEN** Module 04 starts against an empty development database
- **THEN** exactly its five owned tables are created in addition to pre-existing Module 03 tables, with no alteration to those pre-existing tables

#### Scenario: Candidate set write fails
- **WHEN** an owned-table command raises before commit
- **THEN** the gateway transaction rolls back atomically and the single writer continues processing later commands

