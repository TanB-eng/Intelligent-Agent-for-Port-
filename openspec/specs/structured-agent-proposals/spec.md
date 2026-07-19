# structured-agent-proposals Specification

## Purpose
TBD - created by archiving change module-04-proposals-candidates. Update Purpose after archive.
## Requirements
### Requirement: Proposal actions are a role-owned closed union
The system SHALL model `ProposalAction` as exactly the seven action types and parameter shapes published in contract section 6, and SHALL reject extra fields or actions emitted by a role that does not own them.

#### Scenario: Each role submits only owned actions
- **WHEN** port, carrier, and cargo_owner proposals contain only their published action types and valid parameters
- **THEN** all three proposals pass role and schema validation

#### Scenario: A role attempts an unauthorized action
- **WHEN** a carrier proposal contains `request_crane_count`
- **THEN** the entire carrier proposal is rejected as `VALIDATION_ERROR`

### Requirement: Proposals bind to the frozen snapshot
The validator SHALL require the proposal `snapshot_hash` to equal the run's frozen snapshot hash and SHALL validate every target entity, ordered ID list, time range, crane count, source reference, and rationale against that snapshot and the public contract.

#### Scenario: Proposal references an unknown entity
- **WHEN** any action targets a vessel, berth, or cargo batch absent from the frozen snapshot
- **THEN** the entire proposal is invalid and no action from it is persisted as accepted

#### Scenario: Proposal carries a stale snapshot hash
- **WHEN** a proposal's `snapshot_hash` differs from the run snapshot
- **THEN** validation fails before conflict or candidate generation begins

### Requirement: Structured output receives at most one directed repair
The proposal collector SHALL allow one directed repair for invalid JSON or invalid structured output and SHALL return a bounded model/validation error when the repaired response is still invalid.

#### Scenario: First response is repairable
- **WHEN** the first model response violates one named schema constraint and the repaired response is valid
- **THEN** the valid repaired proposal is accepted and both attempts remain auditable without storing free-form chain of thought

#### Scenario: Repair remains invalid
- **WHEN** the repaired response still violates the schema or role boundary
- **THEN** collection fails without creating a partial three-role preference set or any candidate set

### Requirement: Three business proposals are collected as one complete set
The collector SHALL request the port, carrier, and cargo_owner proposals concurrently, SHALL require at least one valid action from every role, and SHALL expose failures to the upper-layer orchestrator without directly mutating run status.

#### Scenario: All three deterministic fake agents succeed
- **WHEN** all three fake model calls return valid proposals
- **THEN** the resulting collection contains exactly one proposal for each role in stable role order

#### Scenario: One role exhausts transport retries
- **WHEN** one proposal call times out or remains unavailable after the configured retry policy
- **THEN** the collector returns a model error for the upper layer and does not construct `ReferencePreferenceSet`

### Requirement: Reference preferences are canonical and persistent
The system SHALL persist accepted proposals, SHALL build one complete `ReferencePreferenceSet` for a `(scenario_id, repeat_index)`, and SHALL calculate `preference_set_hash` from canonicalized role-keyed proposal actions using Module 01 hashing.

#### Scenario: Same proposal actions arrive in different transport order
- **WHEN** semantically identical role proposals and unordered ID sets arrive in different response order
- **THEN** the stored normalized actions and `preference_set_hash` are identical

#### Scenario: A required role is missing
- **WHEN** only two valid role proposals are available
- **THEN** no complete reference preference set is committed

### Requirement: Proposal audit data excludes hidden reasoning
The system SHALL retain proposal IDs, run ID, role, structured actions, source references, bounded rationale, prompt version, configured/actual model metadata, and validation attempts, and SHALL NOT store API keys, full prompts, raw free-form reasoning, or chain of thought.

#### Scenario: Proposal audit record is inspected
- **WHEN** an accepted proposal is read from persistence
- **THEN** it contains the published structured audit fields and no secret or chain-of-thought field
