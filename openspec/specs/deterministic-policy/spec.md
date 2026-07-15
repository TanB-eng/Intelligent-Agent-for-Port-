# deterministic-policy Specification

## Purpose
TBD - created by archiving change module-02-deterministic-engine. Update Purpose after archive.
## Requirements
### Requirement: Resolved policies are closed and snapshot-bound
The engine SHALL expose an immutable `ResolvedPolicy` with `policy_schema_version="1.0"`, exhaustive per-vessel maps, complete vessel and cargo orders, sorted unordered ID sets, the input `snapshot_hash`, `engine_version="engine-1"`, and a canonical `policy_hash`. Unknown fields, unknown entities, missing or extra vessel keys, duplicates, incompatible berth IDs, invalid crane counts, protected batches without deadlines, or a mismatched snapshot hash MUST fail domain validation before scheduling.

#### Scenario: Exhaustive policy validates
- **WHEN** every vessel and cargo batch from a snapshot appears exactly as required and all values are in range
- **THEN** the policy is accepted as an immutable resolved policy

#### Scenario: Invalid policy is rejected before scheduling
- **WHEN** a policy omits a vessel key, references an unknown entity, duplicates an ordered entity, or carries a different snapshot hash
- **THEN** domain validation fails and no `Infeasible` scheduling result is produced

### Requirement: Soft policy constraints become binding after resolution
The scheduler SHALL treat each start window, each non-null accepted delay, and each protected cargo deadline as binding constraints. A vessel start MUST be within the inclusive start window, `max(0, planned_end-original_end_minute)` MUST not exceed a non-null accepted delay, and a protected batch MUST complete on or before its original non-null deadline. A legal policy that cannot satisfy any of these constraints SHALL be returned as business-infeasible without a plan.

#### Scenario: Inclusive start-window boundary is accepted
- **WHEN** a vessel starts exactly at its `earliest_minute` or `latest_minute`
- **THEN** the start-window constraint is satisfied

#### Scenario: Null accepted delay is unbounded
- **WHEN** `accepted_delay_minutes[vessel_id]` is null
- **THEN** the policy adds no delay-limit constraint for that vessel

#### Scenario: Protected batch misses its deadline
- **WHEN** every otherwise valid schedule completes a protected batch after its deadline
- **THEN** the policy is infeasible with `protected_cargo_deadline_missed` and no plan

### Requirement: FCFS defaults are uniquely resolved
`build_fcfs_policy` SHALL order vessels by `(eta_minute,vessel_id)`, assign empty berth preferences, request `min(2,max_crane_count)` cranes, set each start window to `[eta_minute, closure_minutes+4320]`, set every accepted delay to null, protect no cargo, order cargo by `original_sequence`, use no source action IDs, and publish `engine-1`. Empty berth preferences SHALL mean that all compatible berths are considered at the earliest feasible start, with `berth_id` as the tie-breaker. FCFS MUST NOT reduce its crane request to rescue a capacity-infeasible baseline.

#### Scenario: ETA ties use vessel ID
- **WHEN** two vessels have the same ETA
- **THEN** the lexicographically smaller `vessel_id` appears first in the FCFS vessel order

#### Scenario: Crane reduction is not hidden
- **WHEN** `min(2,max_crane_count)` cannot be supported anywhere in the frozen calendar
- **THEN** FCFS remains at that requested count and scheduling returns infeasible

### Requirement: Policy hashes use the Module 01 canonicalizer
The policy hash payload SHALL contain exactly `policy_schema_version`, `vessel_priority_order`, `berth_preferences`, `requested_crane_counts`, `start_windows`, `accepted_delay_minutes`, `protected_cargo_batch_ids`, `cargo_orders`, `source_action_ids`, `snapshot_hash`, and `engine_version`. The engine MUST import Module 01's `canonical_json_sha256` and MUST NOT implement another canonical JSON serializer or SHA-256 normalization path.

#### Scenario: Policy hash matches the literal golden digest
- **WHEN** the fixed competition-main FCFS policy is canonicalized
- **THEN** its `policy_hash` equals the reviewed literal digest in the golden fixture

#### Scenario: Semantic policy input changes
- **WHEN** any field in the explicit policy hash payload changes
- **THEN** the recomputed policy hash changes

### Requirement: Engine and metrics versions have explicit bump rules
Module 02 SHALL publish `ENGINE_VERSION="engine-1"`, `METRICS_VERSION="metrics-1"`, and `POLICY_SCHEMA_VERSION="1.0"` from one version module. Scheduling, FCFS, binding constraints, validation, tie-breaking, horizon semantics, policy/plan hash payloads, or `max_candidates` changes MUST bump the engine version. Metric definitions, formulas, boundaries, or metrics hash payload changes MUST bump the metrics version. A change affecting both MUST bump both; a refactor proven to preserve every golden field and digest MUST NOT bump either.

#### Scenario: Observable rule change requires a bump
- **WHEN** a proposed change alters any golden plan field or applicable hash
- **THEN** the corresponding version, contract, derivation, and literal golden digest are updated together
