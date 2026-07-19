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
