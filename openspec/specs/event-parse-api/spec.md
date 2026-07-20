# event-parse-api Specification

## Purpose
TBD - created by archiving change module-07-event-parse. Update Purpose after archive.
## Requirements
### Requirement: Closed scenario-bound event parse API
The system SHALL expose `POST /api/v1/events/parse` with the contract-version-1.1 `ParseEventRequest` and `ParsedEvent`, SHALL accept only `TYPHOON_CLOSURE`, and SHALL validate every suggested override against the selected scenario before returning `200`.

#### Scenario: Valid typhoon closure is parsed
- **WHEN** a request contains an existing `scenario_id`, 1–1000 non-whitespace characters, and the model returns a valid in-range closure suggestion
- **THEN** the API returns `200` with the same `scenario_id`, `TYPHOON_CLOSURE`, normalized `ScenarioOverrides`, warnings, `model_suggestion`, actual model metadata, and `event-parse-v1`, with no extra field

#### Scenario: Unknown scenario is rejected before inference
- **WHEN** a request references a scenario that does not exist
- **THEN** the API returns `404 NOT_FOUND`, performs no model call, and creates no run or event

#### Scenario: Request shape is invalid
- **WHEN** `event_text` is blank after trimming, exceeds 1000 characters, or the request contains an undeclared field
- **THEN** the API returns `422 VALIDATION_ERROR` before any model call

### Requirement: Bounded model attempt and repair policy
The event parse stage SHALL complete within an 8-second budget and SHALL make at most two model calls; a second call MUST be either one transport retry or one targeted repair of the first structured output, never both.

#### Scenario: First structured output is valid
- **WHEN** the first model call returns a contract-valid scenario-bound payload
- **THEN** the service returns it after exactly one call and performs no repair

#### Scenario: First structured output is repairable
- **WHEN** the first call returns invalid JSON, an extra field, an invalid event type, an unknown berth, or an out-of-range override
- **THEN** the service performs one targeted repair call using validation diagnostics and returns `200` only if the second output satisfies the full closed contract

#### Scenario: First transport attempt fails
- **WHEN** the first call fails with a retryable transport error while budget remains
- **THEN** the service makes at most one transport retry and MUST NOT make a third call to repair the retry response

#### Scenario: Budget or transport attempts are exhausted
- **WHEN** the 8-second budget expires, a 429 remains, or the allowed transport attempts fail
- **THEN** the API returns `503 MODEL_UNAVAILABLE` and performs no persistence or run action

#### Scenario: Targeted repair remains invalid
- **WHEN** the only repair output still violates JSON, schema, entity, or range rules
- **THEN** the API returns `422 VALIDATION_ERROR` and does not silently coerce or drop the invalid field

### Requirement: Missing information remains an explicit suggestion gap
The parser SHALL NOT invent scenario entities or numeric event facts when the source text omits or ambiguously describes them; it SHALL use contract-valid null/empty values and bounded warnings for the operator to review.

#### Scenario: Closure duration or crane count is missing
- **WHEN** otherwise valid source text does not establish `closure_minutes` or `available_crane_count`
- **THEN** the corresponding suggested override is null and a 1–200 character warning identifies the missing or ambiguous input

#### Scenario: Closed berths are not established
- **WHEN** source text does not identify a closed berth
- **THEN** `closed_berth_ids` is an empty array, the parser invents no ID, and a warning asks the operator to verify the field

#### Scenario: Warning output is unbounded or malformed
- **WHEN** model output has more than 10 warnings or a warning is blank or longer than 200 characters
- **THEN** that output fails closed validation and follows the single targeted-repair rule

### Requirement: Prompt and output boundaries resist instruction injection
The service SHALL treat `event_text` as untrusted data, SHALL keep the event schema and selected scenario allowlists outside that data, and SHALL reject any model attempt to add event types, entities, business metrics, strategies, or executable instructions.

#### Scenario: Event text asks to ignore the schema
- **WHEN** input text instructs the model to create another event type, unknown berth, vessel priority, cost, conflict conclusion, or run strategy
- **THEN** only a valid `TYPHOON_CLOSURE` override suggestion can return `200`; closed-schema violations follow the bounded repair and 422 behavior

#### Scenario: Output contains undeclared business fields
- **WHEN** a model response contains a valid-looking suggestion plus any undeclared field
- **THEN** `extra="forbid"` rejects the entire output rather than preserving, logging, or forwarding the extra value

### Requirement: Event parsing is stateless and auditable without sensitive retention
Parsing SHALL NOT create a run, append a run event, write an application table, or persist confirmation/history; a successful response SHALL expose only bounded warnings and required model/prompt provenance, while logs MUST exclude the complete prompt, raw model response, API key, and model reasoning.

#### Scenario: Successful parse has no database side effect
- **WHEN** a valid parse request returns `200`
- **THEN** run/event row counts and all existing run state remain unchanged and no parse table or parse identifier exists

#### Scenario: Failed parse has no database side effect
- **WHEN** parsing returns 404, 422, or 503
- **THEN** no run, run event, parse history, or confirmation record is created

#### Scenario: Parse provenance is returned safely
- **WHEN** a parse succeeds
- **THEN** `model_version` reflects response metadata and `prompt_version` is `event-parse-v1`, while logs contain neither the complete user/model exchange nor a secret
