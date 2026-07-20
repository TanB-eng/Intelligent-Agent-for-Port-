# negotiation-response-consensus Specification

## Purpose
Define the closed three-role response batch, current-candidate validation, atomic persistence, and deterministic consensus intersection for a single negotiation round.
## Requirements
### Requirement: Evaluation runs only for a current non-empty candidate set
The system SHALL obtain data only through `CandidateService.get_workspace(run_id, round_index)` for `round_index` 1 or 2, SHALL reject a missing or stale set, and SHALL NOT call any evaluation model when that current set has no options.

#### Scenario: Current workspace has options
- **WHEN** the published workspace contains one or more formal options for the requested current round
- **THEN** exactly the port, carrier, and cargo-owner evaluators receive the same candidate set ID, round index, and option IDs

#### Scenario: Candidate set is empty
- **WHEN** the requested current workspace contains `options=[]`
- **THEN** the single-round result is `empty_candidate_set`, no evaluator is called, and no response or selection is persisted

#### Scenario: Candidate set is stale
- **WHEN** an evaluation references a candidate set other than the published set for the requested round
- **THEN** the operation fails with `409 STALE_CANDIDATE_SET` and persists no partial response batch

#### Scenario: Round index is outside the closed set
- **WHEN** evaluation is requested for a round other than1 or2
- **THEN** the service rejects it before workspace access or model invocation

### Requirement: Three responses form one complete closed batch
The system SHALL accept exactly one `NegotiationResponse` for each of `port`, `carrier`, and `cargo_owner`; every response SHALL match the requested round and current candidate set, and its accepted options plus rejected options SHALL form a disjoint complete cover of current option IDs.

#### Scenario: Complete valid batch is supplied
- **WHEN** three role-unique responses for round one or round two each classify every current option exactly once
- **THEN** the batch passes closed-contract validation and is persisted in stable role order for that candidate set

#### Scenario: Role, round, or option coverage is invalid
- **WHEN** a role is missing or duplicated, round/set identity differs, an option is omitted or appears in both accepted and rejected lists, or a response contains an unknown option
- **THEN** the whole batch fails with the typed domain error and no response row is committed

#### Scenario: Round two selects a concession
- **WHEN** any round-two response has non-null `selected_concession_id`
- **THEN** the whole batch fails with `SECOND_ROUND_CONCESSION_FORBIDDEN`

### Requirement: Consensus is the deterministic three-way intersection
The system SHALL compute the consensus option IDs as the sorted intersection of the three validated `acceptable_option_ids` sets and SHALL NOT infer acceptance from absence of a conflict.

#### Scenario: Responses share options
- **WHEN** all three roles accept two common options in different input orders
- **THEN** the consensus set contains exactly those two IDs in stable option-ID order

#### Scenario: Conflict list is empty but evaluations differ
- **WHEN** the workspace has no conflicts and the three response sets have no common option
- **THEN** the consensus set is empty rather than automatically accepting an option

### Requirement: Response persistence is atomic and retry-safe
The system SHALL write each valid three-response batch through `AppPersistenceGateway.submit` in one transaction, SHALL identify a batch by `(run_id,candidate_set_id)` with one row per role, SHALL allow one distinct batch for each of rounds1 and2, and SHALL return all run responses in `(round_index,agent_role)` order.

#### Scenario: Batch write fails
- **WHEN** any response insert fails before commit
- **THEN** none of that candidate set's three responses is visible and the shared writer remains usable

#### Scenario: Identical batch is retried
- **WHEN** an already committed candidate-set response batch is submitted again unchanged
- **THEN** the service returns the existing ordered batch and row counts do not increase

#### Scenario: Round two follows round one
- **WHEN** a valid second-set batch is stored after a valid first-set batch
- **THEN** both batches remain queryable as six rows ordered by round then role without treating round two as a conflicting retry

### Requirement: Intercepted results expose bounded finalization context
A non-empty single-round result SHALL expose the first committed response-event sequence, and `SingleRoundSubgraph.run` SHALL accept an optional `DecisionContext` containing stable prior candidate/response/concession references and applied count; empty sets SHALL expose a null event sequence.

#### Scenario: First-round no consensus is intercepted
- **WHEN** fallback is disabled and the current response intersection is empty
- **THEN** the result returns `no_consensus`, the three response IDs, and the committed response-event start seq for later Module 06 finalization

#### Scenario: Round two selects with prior context
- **WHEN** the subgraph receives prior first-round and concession references and selects a round-two option
- **THEN** it delegates to the shared finalizer with the combined context and performs no extra evaluation
