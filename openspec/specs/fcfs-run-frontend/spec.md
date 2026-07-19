# fcfs-run-frontend Specification

## Purpose
TBD - created by archiving change module-03-run-api-frontend. Update Purpose after archive.
## Requirements
### Requirement: Descriptor-owned Module 03 routes
The frontend SHALL export Module 03 route descriptors for exactly `scenario-console` at `/scenarios` and `port-overview` at `/overview`, using globally unique IDs and no application-shell edits.

#### Scenario: Module routes are discovered
- **WHEN** the frontend registry loads feature descriptors
- **THEN** both Module 03 pages replace their Module 00 fallback mounts and all other mounts remain unchanged

#### Scenario: Descriptor conflict exists
- **WHEN** a duplicate route or mount is introduced
- **THEN** the existing Module 00 registry fails the build/startup rather than choosing by load order

### Requirement: Confirmed FCFS scenario console
The scenario console SHALL load the catalog and selected template from the API, constrain the three override controls to advertised values, visibly fix strategy to FCFS, and require an explicit user action before posting a run.

#### Scenario: Operator starts a valid run
- **WHEN** the operator selects a scenario, confirms valid overrides, and clicks start once
- **THEN** exactly one POST is issued and the UI retains the returned run ID for polling and overview navigation

#### Scenario: Local form value is outside advertised range
- **WHEN** an override violates the template range or allowed set
- **THEN** the start action is disabled or blocked without a POST and the field shows a precise validation state

#### Scenario: API rejects the request
- **WHEN** POST returns 404, 409, or 422
- **THEN** the console branches on `error.code`, displays the relevant recoverable action, and does not parse message text for logic

#### Scenario: Empty catalog is returned
- **WHEN** the catalog contains no items
- **THEN** the console displays a stable empty state and no hard-coded scenario data

### Requirement: Polling and refresh recovery
The frontend SHALL poll run detail while status is queued or running, stop on completed, failed, or paused, cancel outstanding work on unmount/run change, and restore a selected run from the `run_id` URL query parameter using GET only.

#### Scenario: Accepted run reaches terminal state
- **WHEN** a queued run progresses through the API
- **THEN** the UI issues bounded sequential GET polls and stops after observing the terminal response

#### Scenario: Overview is refreshed
- **WHEN** `/overview?run_id=<id>` is loaded with no prior in-memory state
- **THEN** the page reconstructs all visible state from `GET /api/v1/runs/{id}`

#### Scenario: Component unmounts during polling
- **WHEN** the user leaves the page while a request or timer is pending
- **THEN** the request/timer is cancelled and no duplicate POST or stale state update occurs

#### Scenario: Poll temporarily fails
- **WHEN** a GET experiences a transient transport failure
- **THEN** the page shows a retry state without claiming that the run failed or changing server state

### Requirement: API-driven port overview and Gantt
The overview SHALL render port resources, vessel assignments, cargo completions, and an ECharts FCFS Gantt exclusively from the persisted `RunDetail.snapshot` and `RunDetail.result`.

#### Scenario: Feasible result is displayed
- **WHEN** a completed feasible FCFS detail is loaded
- **THEN** the page shows engine-supplied berth/time/crane/cargo values, a “约束校验通过” badge, and no hard-coded business number

#### Scenario: Business result is infeasible
- **WHEN** a completed detail has `feasible=false`
- **THEN** the page shows stable infeasible reasons and renders no executable Gantt bars or fake metrics

#### Scenario: Run failed
- **WHEN** detail status is failed
- **THEN** the page shows the safe failure state and trace ID if present, without exposing stack or raw exception text

### Requirement: Correct metric presentation
The overview SHALL render integer efficiency metrics from the API, calculate presentation-only ratios, label simulated loss as a synthetic-scenario estimate, and represent a zero urgent denominator as N/A.

#### Scenario: Urgent denominator is positive
- **WHEN** urgent total TEU is greater than zero
- **THEN** any displayed on-time percentage is calculated from the returned integer numerator and denominator

#### Scenario: No urgent cargo exists
- **WHEN** urgent total TEU is zero
- **THEN** the ratio is displayed as N/A rather than 0% or 100%

#### Scenario: Synthetic loss is shown
- **WHEN** `simulated_loss_cents` is displayed
- **THEN** the UI labels it as an estimate based on synthetic scenario parameters

### Requirement: Frontend contract and smoke protection
Frontend unit and Playwright tests SHALL cover the API contract branches and the complete scenario-to-persisted-FCFS journey, and the full pre-existing frontend route smoke suite SHALL continue to pass.

#### Scenario: Competition-main end-to-end journey
- **WHEN** Playwright selects competition-main, starts FCFS, waits for completion, navigates to overview, and refreshes
- **THEN** the same persisted run, Gantt, and fixed golden metrics/hashes remain visible

#### Scenario: Cumulative route smoke is run
- **WHEN** Module 03 verification executes the full Playwright suite
- **THEN** all four Module 00 stable mount URLs plus the two Module 03-provided page behaviors pass
