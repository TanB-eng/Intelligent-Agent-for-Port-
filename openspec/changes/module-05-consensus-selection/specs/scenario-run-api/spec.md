## MODIFIED Requirements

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
