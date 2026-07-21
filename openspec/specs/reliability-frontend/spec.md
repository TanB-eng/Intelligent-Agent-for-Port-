# reliability-frontend Specification

## Purpose
TBD - created by archiving change module-08-reliability. Update Purpose after archive.
## Requirements
### Requirement: Reliability shell composes existing business views at stable mounts
Module 08 SHALL be the unique descriptor provider for `/negotiation` and `/reports`, SHALL render the existing Module 06 negotiation/report views inside a reliability shell, and SHALL preserve stable paths, shell navigation, mounted-state truth, and Module 05/06 business view ownership.

#### Scenario: Frontend discovery runs with Module 08
- **WHEN** production descriptors are discovered
- **THEN** `/negotiation` and `/reports` each have exactly one Module 08 descriptor and no Module 06 duplicate

#### Scenario: Existing two-round result is displayed
- **WHEN** a completed concession-assisted or infeasible run is opened
- **THEN** all existing Module 06 business content remains visible unchanged alongside the reliability status rather than being copied or reinterpreted

### Requirement: Frontend resumes SSE using the last accepted business seq
The reliability client SHALL store the highest accepted `RunEvent.seq`, SHALL reconnect with that value as `Last-Event-ID`, SHALL ignore duplicate/out-of-order business frames, and SHALL treat heartbeat as connection liveness rather than a business event.

#### Scenario: Connection drops after seq 12
- **WHEN** the browser reconnects after accepting business seq 12
- **THEN** it requests events greater than 12 and renders each later business event once

#### Scenario: Duplicate frame arrives
- **WHEN** a reconnect or broker race delivers an already accepted seq
- **THEN** the UI does not add a duplicate timeline item or regress the cursor

### Requirement: Reliability state and controls remain typed
The shell SHALL display connection state, current stage, last completed seq, soft/hard budget state, pause/failure reason, and replay availability from published fields, SHALL enable resume only for paused live runs, and SHALL branch on `ApiError.error.code` rather than message prose.

#### Scenario: Live run is paused
- **WHEN** RunDetail reports paused with a compatible checkpoint
- **THEN** the UI offers resume, displays the machine-derived reason, and updates to queued only after a successful `202`

#### Scenario: Resume is rejected
- **WHEN** resume returns `RUN_NOT_RESUMABLE`
- **THEN** the UI preserves current run data, disables misleading success state, and displays a bounded error-code-based explanation

#### Scenario: Budgets trigger
- **WHEN** soft or hard budget fields become true
- **THEN** the UI labels deterministic fallback or pause explicitly and never presents it as consensus

### Requirement: Replay is visually unmistakable and read-only
The shell SHALL show a prominent historical-replay badge and source run ID for `ReplayBundle`, SHALL disable resume/live connection controls, and SHALL never animate replay events as newly arriving live collaboration.

#### Scenario: Operator opens historical replay
- **WHEN** a compatible replay bundle loads
- **THEN** both stable pages identify it as historical, show its source, render ordered stored events, and expose no live/resume affordance

#### Scenario: Replay is unavailable
- **WHEN** `replay_available=false` or the replay endpoint returns `NOT_FOUND`
- **THEN** the UI offers no fabricated playback and keeps the paused run truth visible

### Requirement: Cumulative smoke covers connection, recovery, and replay truth
Module 08 SHALL add cheap backend smoke and Playwright journeys for SSE reconnect, process-interruption resume, time-budget degradation, and explicitly labeled replay, and completion SHALL require all Module 00–08 backend smoke, frontend tests/build, complete Playwright, and unchanged Module 02 golden hashes.

#### Scenario: Module 08 completion gate runs
- **WHEN** implementation is proposed for verification
- **THEN** all new journeys and prior cumulative suites pass with zero unexplained ownership paths
