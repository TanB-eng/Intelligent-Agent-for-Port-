# model-budget-degradation Specification

## Purpose
TBD - created by archiving change module-08-reliability. Update Purpose after archive.
## Requirements
### Requirement: Model transport uses one retry-or-repair opportunity per stage
`ReliableStructuredModelClient` SHALL preserve Module 00 request/response types, SHALL allow at most one second call for a stage as either a structured-output repair or a retry of 429/timeout/5xx/network failure, and SHALL make a third stage call structurally impossible.

#### Scenario: First call succeeds
- **WHEN** the initial structured-model call returns a valid response within its deadline
- **THEN** the stage completes after one call with no retry or repair

#### Scenario: Transport fails then succeeds
- **WHEN** the first call has a retryable transport failure and the stage/run budgets permit another call
- **THEN** exactly one `transport_retry` occurs and its output cannot trigger a third repair call

#### Scenario: Structured output is invalid
- **WHEN** the owning business module requests its one targeted repair
- **THEN** the second call is recorded as `repair`, no transport retry remains for that stage, and invalid repair follows the owning module's existing failure semantics

### Requirement: Whole-run transport retries are globally bounded
The system SHALL persist a whole-run extra transport retry count, SHALL allow at most two such retries across all stages, and SHALL restore that count from checkpoint after process restart.

#### Scenario: Two earlier stages consumed retries
- **WHEN** a later stage receives a retryable transport failure after the run already used two extra transport retries
- **THEN** no further model call occurs and the run pauses with `MODEL_UNAVAILABLE`

#### Scenario: Process restarts after one retry
- **WHEN** checkpoint state records one prior extra transport retry
- **THEN** the resumed run has exactly one remaining transport retry allowance rather than resetting the ledger

### Requirement: Model audit is useful and redacted
The reliability read model SHALL record each attempted call's purpose, prompt version, configured model, actual model version, input/output token counts, elapsed milliseconds, attempt kind, and bounded outcome, and MUST NOT expose input payloads, full prompts, raw responses, secrets, or reasoning.

#### Scenario: Successful and failed attempts are queried
- **WHEN** run detail is read after a retry followed by success
- **THEN** both attempts appear in order with their redacted metadata and no sensitive content

#### Scenario: Redaction boundary is scanned
- **WHEN** checkpoint, logs, RunDetail, and SSE payloads are inspected
- **THEN** no API key, complete prompt, raw provider response, or model chain-of-thought is present

### Requirement: Soft budget prevents a second round safely
The system SHALL accumulate active execution time using a monotonic clock, SHALL persist it at checkpoints, and at 55 seconds SHALL refuse to start round two.

#### Scenario: Current candidate set is non-empty at soft budget
- **WHEN** 55 seconds is reached before round two and a current feasible candidate set exists
- **THEN** Module 05's unchanged deterministic fallback selects with `trigger_reason=time_budget`, the result is marked degraded and `deterministic_fallback`, and no round-two model call occurs

#### Scenario: Current candidate set is empty at soft budget
- **WHEN** 55 seconds is reached without a current feasible option
- **THEN** the run pauses with `time_budget`, creates no option, and performs no fallback on an empty set

#### Scenario: Run resumes after waiting paused
- **WHEN** a run remains paused for wall-clock time before resume
- **THEN** paused waiting is excluded from active elapsed time and the persisted pre-pause elapsed value continues monotonically

### Requirement: Hard budget pauses instead of fabricating completion
At 85 seconds active execution, the reliability controller SHALL cancel its current awaited model operation, SHALL persist the hard-budget state, and SHALL transition the run to paused; replay availability SHALL be true only when a compatible historical source exists.

#### Scenario: Hard limit is reached in a model stage
- **WHEN** active elapsed time reaches 85 seconds while awaiting a model response
- **THEN** the wait is cancelled, the run is paused with `hard_budget_triggered=true`, and no late response mutates state

#### Scenario: No compatible replay exists
- **WHEN** hard-budget pause occurs without a compatible completed historical run
- **THEN** `replay_available=false` and the UI does not offer or fabricate replay
