# event-parse-frontend Specification

## Purpose
TBD - created by archiving change module-07-event-parse. Update Purpose after archive.
## Requirements
### Requirement: Model suggestion is previewed before form mutation
The `/scenarios` event extension SHALL display a natural-language input, parse command, loading/error state, warnings, structured suggestion, and explicit “model suggestion” attribution; parsing alone MUST NOT modify the Module 03 override draft or its confirmation state.

#### Scenario: Valid suggestion is previewed
- **WHEN** the operator parses an event and the API returns `200`
- **THEN** the extension renders the returned fields, warnings, model/prompt provenance, and “模型建议” attribution while the current structured form remains unchanged

#### Scenario: Operator does not apply the suggestion
- **WHEN** a successful preview is visible and the operator continues editing or starts from the existing form without selecting “应用建议”
- **THEN** no suggested value is silently copied into the form and no run request is issued by the extension

### Requirement: Applying a suggestion invalidates confirmation atomically
The extension SHALL apply a preview only through Module 03's `applyDraftOverrides` callback, which SHALL replace all three draft override fields and invalidate any previous confirmation in one state transition; subsequent manual edits and the Module 03 confirmation action remain authoritative.

#### Scenario: Suggestion is applied
- **WHEN** the operator selects “应用建议” for the current scenario preview
- **THEN** the three normalized suggested overrides become the visible draft and the start action remains blocked until the operator confirms the new current draft

#### Scenario: Operator modifies an applied suggestion
- **WHEN** the operator edits any applied override before confirming
- **THEN** the explicit form value replaces the model suggestion and the final `POST /runs` uses only the current confirmed form values

#### Scenario: Extension application throws
- **WHEN** an extension error occurs before the atomic callback commits
- **THEN** the previous draft and confirmation state remain intact and no run POST occurs

### Requirement: Only the latest current-scenario response may update preview state
The extension SHALL associate each request with a monotonically newer request token and captured `scenario_id`, cancel or ignore superseded work, and clear or invalidate the preview when the selected scenario changes.

#### Scenario: Parse requests complete out of order
- **WHEN** a second parse starts before the first completes and the first response arrives last
- **THEN** only the second request may update the preview or be applied

#### Scenario: Scenario changes during parsing
- **WHEN** the selected scenario changes before a response returns
- **THEN** the old response is ignored even if its payload is valid, and it cannot change the new scenario's draft

#### Scenario: Component unmounts during parsing
- **WHEN** the operator leaves the page with a request in flight
- **THEN** the request is cancelled when possible and no stale state update or form mutation occurs

### Requirement: Model failure preserves the manual run path
The extension SHALL branch on `ApiError.error.code`, preserve the current structured draft on every parse error, and present a manual-form recovery action for `MODEL_UNAVAILABLE` without claiming that a run failed.

#### Scenario: Model is unavailable
- **WHEN** parse returns `503 MODEL_UNAVAILABLE`
- **THEN** the extension shows a recoverable model-unavailable state, retains the current draft, and the operator can fill, confirm, and submit the existing Module 03 form

#### Scenario: Parse input or suggestion is invalid
- **WHEN** parse returns `422 VALIDATION_ERROR`
- **THEN** the extension displays the field/domain validation state by error code and does not parse message text for control logic

#### Scenario: Scenario no longer exists
- **WHEN** parse returns `404 NOT_FOUND`
- **THEN** the extension prompts the operator to refresh/reselect the scenario and does not apply stale values

### Requirement: Event parse acceptance paths join the cumulative regression net
Automated frontend and browser tests SHALL cover suggestion preview/application, explicit confirmation, stale-response safety, and model-unavailable fallback while the complete existing frontend and route smoke suite remains green.

#### Scenario: Parse edit confirm and start journey
- **WHEN** Playwright parses a typhoon event, applies the suggestion, edits one structured value, confirms the draft, and starts a run
- **THEN** exactly one `POST /runs` contains the edited confirmed values and the accepted run follows the existing Module 03 journey

#### Scenario: Model unavailable manual journey
- **WHEN** Playwright receives `503` from event parsing and completes the structured form manually
- **THEN** the operator can confirm and issue exactly one valid `POST /runs` without a parse result

#### Scenario: Full cumulative frontend verification runs
- **WHEN** Module 07 verification executes Vitest, production build, and the complete Playwright suite
- **THEN** all Module 00–06 frontend tests and stable mounts plus the two Module 07 journeys pass with no duplicate `/scenarios` descriptor
