# negotiation-response-consensus Specification

## Purpose
Define the closed three-role response batch, current-candidate validation, atomic persistence, and deterministic consensus intersection for a single negotiation round.

## Requirements
### Requirement: Evaluation runs only for a current non-empty candidate set
The system SHALL obtain round-one data only through `CandidateService.get_workspace`, SHALL reject a missing or stale set, and SHALL NOT call any evaluation model when the current set has no options.

#### Scenario: Current workspace has options
- **WHEN** the published workspace contains one or more formal options for round one
- **THEN** exactly the port, carrier, and cargo-owner evaluators receive the same candidate set ID and option IDs

#### Scenario: Candidate set is empty
- **WHEN** the published current workspace contains `options=[]`
- **THEN** the single-round result is `empty_candidate_set`, no evaluator is called, and no response or selection is persisted

#### Scenario: Candidate set is stale
- **WHEN** an evaluation references a candidate set other than the current published set
- **THEN** the operation fails with `409 STALE_CANDIDATE_SET` and persists no partial response batch

### Requirement: Three responses form one complete closed batch
The system SHALL accept exactly one `NegotiationResponse` for each of `port`, `carrier`, and `cargo_owner`; every response SHALL match round one and the current candidate set, and its accepted options plus rejected options SHALL form a disjoint complete cover of current option IDs.

#### Scenario: Complete valid batch is supplied
- **WHEN** three role-unique responses each classify every current option exactly once
- **THEN** the batch passes closed-contract validation and is persisted in stable role order

#### Scenario: Role or option coverage is invalid
- **WHEN** a role is missing or duplicated, an option is omitted or appears in both accepted and rejected lists, or a response contains an unknown option
- **THEN** the whole batch fails with `422 VALIDATION_ERROR` or `422 UNKNOWN_OPTION_ID` and no response row is committed

### Requirement: Consensus is the deterministic three-way intersection
The system SHALL compute the consensus option IDs as the sorted intersection of the three validated `acceptable_option_ids` sets and SHALL NOT infer acceptance from absence of a conflict.

#### Scenario: Responses share options
- **WHEN** all three roles accept two common options in different input orders
- **THEN** the consensus set contains exactly those two IDs in stable option-ID order

#### Scenario: Conflict list is empty but evaluations differ
- **WHEN** the workspace has no conflicts and the three response sets have no common option
- **THEN** the consensus set is empty rather than automatically accepting an option

### Requirement: Response persistence is atomic and retry-safe
The system SHALL write a valid three-response batch through `AppPersistenceGateway.submit` in one transaction and SHALL use stable business keys so retrying the same batch returns the same stored result without duplicate rows.

#### Scenario: Batch write fails
- **WHEN** any response insert fails before commit
- **THEN** none of the three responses is visible and the shared writer remains usable

#### Scenario: Identical batch is retried
- **WHEN** an already committed response batch is submitted again unchanged
- **THEN** the service returns the existing ordered batch and row counts do not increase
