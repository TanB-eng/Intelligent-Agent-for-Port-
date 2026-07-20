## ADDED Requirements

### Requirement: Initial empty generation exposes its deterministic diagnostic
`CandidateService.generate_with_diagnostic` SHALL use the same generation and persistence path as the existing initial `generate` method, SHALL return null diagnostic for a non-empty set, and SHALL return a deterministic `SimulationResult(feasible=false)` with null plan when the first set is empty; the existing `generate` return shape and consumers SHALL remain unchanged.

#### Scenario: Initial candidate set is empty
- **WHEN** no initial deterministic evaluation becomes a formal option
- **THEN** Module 06 receives the persisted empty first set and the stable engine-derived infeasible diagnostic without invoking evaluation or fallback

#### Scenario: Existing initial-generation consumer runs
- **WHEN** Module 04 or Module 05 calls the existing `generate` method
- **THEN** it continues to receive one `CandidateSet` with unchanged behavior

### Requirement: Concession regeneration separates effective generation from original scoring
`CandidateService.regenerate_after_concessions` SHALL use effective actions only for conflict detection, policy enumeration, scheduling, and simulation; SHALL use the unchanged original `ReferencePreferenceSet` for strict preference scoring; and SHALL NOT mutate the original reference ID, proposals, or hash.

#### Scenario: An original action is relaxed
- **WHEN** Module 06 supplies a valid effective action set and the unchanged reference set
- **THEN** generated policies reflect the relaxed action while role preference counts continue to score against the original action

#### Scenario: Reference hash changes during regeneration
- **WHEN** regeneration detects that the supplied original reference identity or hash does not match the archived run reference
- **THEN** regeneration fails before publishing a new candidate set

### Requirement: Round-two candidate lineage is complete and fresh
Concession regeneration SHALL publish exactly one `round_index=2` set with a fresh candidate-set ID, fresh option IDs, the exact superseded first-set ID, and stable sorted unique applied concession IDs, while retaining the old set for read-only audit.

#### Scenario: Regenerated policies include a previously seen policy hash
- **WHEN** a round-two policy is semantically equal to a first-round policy
- **THEN** its round-two option ID remains unique to the new candidate set and the old option is not reused as current

#### Scenario: Lineage input is invalid
- **WHEN** the superseded set is not the current round-one set or a concession ID is not applied to the run
- **THEN** the service rejects regeneration and publishes no partial second set

### Requirement: Empty regeneration returns a deterministic diagnostic
When no regenerated evaluation can become a formal option, the service SHALL persist the empty round-two set and SHALL return a deterministic `SimulationResult(feasible=false)` with null plan and stable engine infeasible reasons; when options exist, the diagnostic SHALL be null.

#### Scenario: Every effective policy is infeasible
- **WHEN** all regenerated policies violate hard constraints
- **THEN** the returned set has `options=[]` and the returned diagnostic is non-null, infeasible, planless, and derived only from deterministic engine results

#### Scenario: A formal option survives
- **WHEN** at least one regenerated evaluation is retained as a replay-verifiable option
- **THEN** the returned set is non-empty and the separate infeasible diagnostic is null
