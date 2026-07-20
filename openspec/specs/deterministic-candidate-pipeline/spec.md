# deterministic-candidate-pipeline Specification

## Purpose
TBD - created by archiving change module-04-proposals-candidates. Update Purpose after archive.
## Requirements
### Requirement: Conflict detection is deterministic and bounded
The system SHALL derive `berth`, `crane`, `time_window`, and `preference` conflicts from validated actions plus the frozen snapshot, SHALL use only participating action/resource IDs, and SHALL return stable sorted conflicts and IDs for identical input.

#### Scenario: Competition scenario proposals compete for capacity
- **WHEN** validated main-scenario proposals request overlapping recovery resources beyond available capacity
- **THEN** at least one conflict identifies the participant roles, action IDs, resource IDs, bounded interval, and engine-authored description

#### Scenario: Identical input is evaluated twice
- **WHEN** the same snapshot and normalized proposals are passed to the detector twice
- **THEN** conflicts are byte-equivalent and ordered by stable conflict ID

### Requirement: Candidate enumeration uses the registered four dimensions
The enumerator SHALL derive no more than four vessel orders, three berth policies, four crane policies, and three cargo orders, SHALL produce at most 144 raw combinations, and SHALL treat exceeding that bound as an invariant failure rather than silently truncating.

#### Scenario: Every registered dimension is populated
- **WHEN** all proposal and default sources produce distinct dimension values
- **THEN** the raw Cartesian product contains no more than 144 combinations

#### Scenario: An implementation tries to add an unregistered dimension
- **WHEN** raw enumeration would exceed the registered 4×3×4×3 bound
- **THEN** candidate generation fails with an invariant error before simulation

### Requirement: Policies are normalized and deduplicated before simulation
The system SHALL construct contract-valid `ResolvedPolicy` values, preserve action provenance, canonicalize them with Module 01 hashing, and simulate each unique policy at most once.

#### Scenario: Two source paths resolve to the same policy
- **WHEN** a proposal-derived dimension and a default dimension construct identical policy semantics
- **THEN** only one candidate evaluation is sent through the Module 02 engine for that policy hash

### Requirement: Candidate evaluation reuses the deterministic engine
For every unique policy the system SHALL call only Module 02 public scheduling, simulation, validation, and replay behavior; it SHALL NOT reimplement scheduling, efficiency metrics, feasibility rules, or the hash chain.

#### Scenario: Feasible policy is evaluated
- **WHEN** Module 02 produces a valid plan and `SimulationResult(feasible=true)`
- **THEN** the candidate evaluation stores the policy, plan/result provenance, and Module 02 hashes without recomputation

#### Scenario: Policy is infeasible
- **WHEN** Module 02 returns an infeasible result or no valid plan
- **THEN** the evaluation remains auditable but cannot become a `ResolutionOption`

### Requirement: All evaluations are persisted before publishing a set
The system SHALL persist unique candidate evaluations, conflicts, and the final candidate set through Module 03 `AppPersistenceGateway.submit`, and SHALL publish the set atomically only after its retained options and source IDs are complete.

#### Scenario: Persistence fails while forming a candidate set
- **WHEN** writing an evaluation or final set raises an error
- **THEN** the transaction rolls back the incomplete set and no partial current candidate set is visible

### Requirement: Formal resolution options are replay-verifiable
Every `ResolutionOption` SHALL contain a non-null `RecoveryPlan`, `SimulationResult(feasible=true)`, and policy/plan/metrics hashes that match Module 02 replay against the frozen snapshot.

#### Scenario: Retained candidate is converted into an option
- **WHEN** a retained evaluation is feasible and replay returns three matching hashes
- **THEN** it becomes a formal option with a candidate-set-local stable `option_id`

#### Scenario: Replay hash does not match
- **WHEN** any retained candidate fails policy, plan, or metrics hash replay
- **THEN** candidate generation fails as a system integrity error and publishes no formal set

### Requirement: Empty feasible results remain explicit
The system SHALL return and persist an empty first-round `CandidateSet` when no formal option exists and SHALL NOT synthesize an executable plan or invoke any response, consensus, or concession behavior.

#### Scenario: All unique candidates are infeasible
- **WHEN** every evaluated policy fails hard constraints
- **THEN** the candidate set has `options=[]` and remains available for Module 06 termination or concession handling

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
