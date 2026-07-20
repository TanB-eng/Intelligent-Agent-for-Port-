# scenario-run-api Specification

## Purpose
TBD - created by archiving change module-03-run-api-frontend. Update Purpose after archive.
## Requirements
### Requirement: Ordered scenario catalog API
The system SHALL expose `GET /api/v1/scenarios` with a `ScenarioSummary` item for every Module 01 catalog entry, sorted by `scenario_id`, plus an exact `total`, without pagination or database writes.

#### Scenario: Catalog is returned in stable order
- **WHEN** a client requests the scenario catalog
- **THEN** the response is `200`, contains `{items,total}`, and item IDs are in ascending order

#### Scenario: Catalog read has no persistence side effect
- **WHEN** the catalog endpoint is called repeatedly
- **THEN** no run, event, or scenario database row is created

### Requirement: Concrete scenario template API
The system SHALL expose `GET /api/v1/scenarios/{scenario_id}` as the contract-version-1.1 `ScenarioTemplateView`: all `ScenarioSnapshot` fields except `snapshot_hash`, plus closed and internally consistent ranges/defaults for the three allowed overrides.

#### Scenario: Existing scenario provides an editable template
- **WHEN** a client requests an existing scenario ID
- **THEN** the response is `200`, contains no `snapshot_hash`, and every default is within its advertised range or allowed-value set

#### Scenario: Unknown scenario is rejected
- **WHEN** a client requests an unknown scenario ID
- **THEN** the response is `404` with `ApiError.error.code=NOT_FOUND`

### Requirement: Accepted FCFS run creation
The system SHALL accept valid, user-confirmed `CreateRunRequest` values for implemented strategies `fcfs` and `multi_agent`, freeze the Module 01 snapshot before acceptance, persist a queued run, and return the exact `CreateRunResponse` with status `202`; it SHALL continue to reject the unimplemented `single_agent` strategy without persisting a run.

#### Scenario: Valid FCFS request is queued
- **WHEN** a valid existing scenario and valid overrides are posted with `strategy=fcfs` and a null reference preference set
- **THEN** the response is `202` with a new `run_id`, `queued`, `freeze_snapshot`, the persisted snapshot hash, and an RFC3339 UTC creation time

#### Scenario: Valid multi-agent request is queued
- **WHEN** a valid existing scenario and valid overrides are posted with `strategy=multi_agent`
- **THEN** the response is `202` with the same durable acceptance semantics and the worker dispatches the Module 05 single-round workflow

#### Scenario: Unknown scenario is not accepted
- **WHEN** a run request references an unknown scenario
- **THEN** the response is `404 NOT_FOUND` and no run is persisted

#### Scenario: Invalid override is not accepted
- **WHEN** a run request contains an out-of-range or unknown override value
- **THEN** the response is `422 VALIDATION_ERROR` and no run is persisted

#### Scenario: Future strategy is gated
- **WHEN** the API receives `single_agent`
- **THEN** it returns `422 VALIDATION_ERROR` with `field=strategy` and `supported_values=[fcfs,multi_agent]` and creates no run

#### Scenario: Client repeats a POST
- **WHEN** the same valid POST is sent again after no active run remains
- **THEN** the server treats it as a new request and does not promise the same run ID

### Requirement: Run list API
The system SHALL expose `GET /api/v1/runs` with validated limit, offset, and optional closed `RunStatus` filtering, stable `created_at desc, run_id asc` ordering, and exact pagination metadata.

#### Scenario: Runs are listed with stable pagination
- **WHEN** a client requests valid limit and offset values
- **THEN** the response is `200` with `items,total,limit,offset` and stable ordering

#### Scenario: Runs are filtered by status
- **WHEN** a client supplies a valid status filter
- **THEN** every returned `RunSummary.status` equals that filter and total counts the filtered set

#### Scenario: Invalid query is rejected
- **WHEN** limit, offset, or status is outside the contract
- **THEN** the response is `422 VALIDATION_ERROR`

### Requirement: Durable run detail API
The system SHALL expose side-effect-free `GET /api/v1/runs/{run_id}` with the full contract `RunDetail`, including immutable snapshot, nullable result/failure fields, stable Module 05 response/coordination/trace read models, and the last committed event sequence.

#### Scenario: Existing FCFS run detail is returned
- **WHEN** a client requests an existing FCFS run
- **THEN** the response is `200`, has an empty negotiation response array and null Module 05 outcome/trace fields, and reflects only committed database state

#### Scenario: Existing multi-agent run detail is returned
- **WHEN** a client requests a committed multi-agent run
- **THEN** responses are ordered by round and role and the selected option, result, coordination outcome, and decision trace are mutually consistent

#### Scenario: Unknown run is rejected
- **WHEN** a client requests an unknown run ID
- **THEN** the response is `404 NOT_FOUND`

#### Scenario: Detail reads are side-effect free
- **WHEN** the same run detail is read repeatedly
- **THEN** no status, timestamp, event sequence, response, outcome, trace, or stored result changes because of the GET

### Requirement: Uniform closed HTTP contracts
All Module 03 HTTP input and output models SHALL reject unknown business fields and all errors SHALL use Module 00 `ApiError`; frontend logic MUST branch on `error.code`, never message text.

#### Scenario: Extra request field is rejected
- **WHEN** a client adds an undeclared field to a Module 03 request
- **THEN** the response is `422 VALIDATION_ERROR`

#### Scenario: Unexpected server error is redacted
- **WHEN** an endpoint encounters an unclassified system exception before accepting work
- **THEN** it returns `500 INTERNAL_ERROR` with a non-null trace ID and no stack, path, secret, or raw exception text
