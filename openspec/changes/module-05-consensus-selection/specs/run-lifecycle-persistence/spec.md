## ADDED Requirements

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

## MODIFIED Requirements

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
