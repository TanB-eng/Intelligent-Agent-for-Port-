# deterministic-scheduling Specification

## Purpose
TBD - created by archiving change module-02-deterministic-engine. Update Purpose after archive.
## Requirements
### Requirement: Scheduling is a deterministic constructive search
`build_schedule` SHALL process vessels in resolved priority order. For each vessel it SHALL search integer start minutes from `max(eta_minute, closure_minutes, start_window.earliest_minute)` upward, stop after the inclusive latest start or when the work would end after `closure_minutes+4320`, and evaluate berth choices at each minute using policy preference order followed by remaining compatible berth IDs. It SHALL enforce half-open berth intervals, compiled berth availability, and the event-scanned crane calendar. Production scheduling MUST perform no I/O and MUST NOT read `desired_recovery_window` or `desired_crane_count`.

#### Scenario: Earliest feasible minute wins
- **WHEN** more than one feasible start minute exists for a vessel
- **THEN** the assignment uses the earliest feasible minute

#### Scenario: Same-minute berth tie is stable
- **WHEN** two compatible berths are feasible at the same earliest minute and neither is preferred
- **THEN** the assignment uses the lexicographically smaller `berth_id`

#### Scenario: Half-open intervals may touch
- **WHEN** one assignment ends at the exact minute another begins on the same berth
- **THEN** the assignments do not overlap

#### Scenario: Desired recovery assertions are ignored by scheduling
- **WHEN** only `desired_recovery_window` or `desired_crane_count` changes while all scheduling inputs remain equivalent
- **THEN** the scheduling decision is unchanged even though the snapshot hash may differ

### Requirement: Durations and cargo completion use integer formulas
The assignment duration SHALL be `ceil(60*workload_teu/(crane_count*crane_rate_teu_per_hour))` rounded upward to a multiple of 15 minutes. Cargo SHALL be processed continuously in resolved cargo order, and each completion SHALL equal assignment start plus the same rounded formula applied to cumulative TEU. No floating-point arithmetic SHALL participate.

#### Scenario: Assignment duration rounds to the next quarter hour
- **WHEN** raw service time is not divisible by 15 minutes
- **THEN** the assignment end uses the next 15-minute duration

#### Scenario: Cargo completion uses cumulative TEU
- **WHEN** a vessel has multiple ordered cargo batches
- **THEN** each completion is calculated from cumulative TEU rather than by summing separately rounded batch durations

### Requirement: Recovery plans have stable field order and canonical identity
Every feasible result SHALL contain one assignment per vessel and one completion per cargo batch. Assignments SHALL be serialized by `vessel_id`; cargo completions SHALL include `vessel_id` and be serialized by `(vessel_id,sequence)`. The plan hash payload SHALL contain exactly assignments, cargo completions, snapshot hash, policy hash, and engine version, excluding the plan hash itself, and SHALL use Module 01's `canonical_json_sha256`.

#### Scenario: Scheduling order differs from serialization order
- **WHEN** policy priority order differs from vessel ID order
- **THEN** scheduling follows policy order while the final assignment array is serialized by vessel ID

#### Scenario: Plan hash matches the literal golden digest
- **WHEN** the reviewed competition-main FCFS plan is canonicalized
- **THEN** `plan_hash` equals the literal digest in the golden fixture

### Requirement: Plan validation is public and complete
`validate_plan(snapshot,policy,plan)` SHALL independently check entity coverage, berth compatibility and availability, ETA and reopening bounds, duration and cargo-completion formulas, berth overlap, crane capacity, horizon, binding start windows, accepted delay, and protected cargo deadlines. It SHALL return an empty sequence for a valid plan and a stable sequence of closed `InfeasibleReason` values for violations.

#### Scenario: Generated plans validate
- **WHEN** `build_schedule` returns a recovery plan
- **THEN** validating that plan against the same snapshot and policy returns no reasons

#### Scenario: Capacity violation is detected
- **WHEN** a supplied plan exceeds the compiled crane capacity at any event interval
- **THEN** validation includes `crane_capacity_exceeded` for the responsible entity

### Requirement: Business infeasibility is closed and stable
A legal policy with no feasible plan SHALL return `Infeasible` with at least one reason. Reason codes SHALL be limited to the contract enum, each reason SHALL reference a scenario, vessel, berth, or cargo batch from the snapshot, and reasons SHALL be deduplicated and ordered by `(code,entity_type,entity_id)`. Illegal policy input SHALL remain a validation error rather than an infeasible business result.

#### Scenario: Horizon exhaustion has no plan
- **WHEN** every possible assignment for a legal policy would end after `closure_minutes+4320`
- **THEN** the result contains `planning_horizon_exceeded` and no recovery plan

#### Scenario: Repeated execution orders reasons identically
- **WHEN** the same legal infeasible input is evaluated repeatedly
- **THEN** every reason field and array position is identical

### Requirement: Replay compares three expected hashes
`replay(snapshot,policy,expected_hashes)` SHALL rebuild the schedule and simulation result and return the recalculated plan/result plus individual policy, plan, and metrics hash matches and `all_match`. Expected plan and metrics hashes SHALL be nullable for infeasible outcomes. A caller SHALL map any mismatch to `INTEGRITY_CHECK_FAILED`; replay itself SHALL remain a pure function.

#### Scenario: Feasible replay matches all hashes
- **WHEN** expected hashes come from the same frozen snapshot and policy
- **THEN** all three match flags and `all_match` are true

#### Scenario: Tampered expected digest is detected
- **WHEN** one expected digest differs from the recomputed digest
- **THEN** its match flag and `all_match` are false without changing the recomputed result

### Requirement: Regression harness respects cross-module data ownership
Module 02 SHALL provide test-only harness logic that can consume Module 01's future `server/data/scenarios/regression-manifest.json` in deterministic scenario-ID order. Production engine code MUST NOT read the manifest. Before the manifest exists, Module 02 SHALL close all engine rule coverage with fixtures under its own test directories; the later `module-01-scenario-enrichment` change SHALL own the 30 scenarios, manifest contents, target intent distribution, and final data acceptance.

The sidecar SHALL use `manifest_version="1.0"`, an `intent_counts` object with exactly the four closed keys `conflict`, `no-conflict`, `scarcity`, and `infeasible`, and a `scenarios` array of unique `scenario_id`/`intent` entries. Scarcity entries SHALL also carry a positive `minimum_total_vessel_delay_minutes`. The harness SHALL interpret `conflict` as a feasible FCFS plan with at least one vessel starting after `max(eta_minute,closure_minutes)`, `no-conflict` as a feasible plan without such resource wait, `scarcity` as a valid feasible plan whose total vessel delay reaches the declared threshold, and `infeasible` as an `Infeasible` result with no plan.

Integration acceptance SHALL separate harness independence from official-data availability. The independence test MUST run a parsed local payload with test snapshots under `tmp_path`, MUST prove the harness creates no files in its isolated target directory, and MUST NOT assert that Module 01's official manifest path is absent. A conditional official-data test SHALL skip with a reason naming `pending module-01-scenario-enrichment` when the sidecar is absent; when it exists, the test SHALL load the complete manifest, resolve snapshots from the real scenario directory through `ScenarioService`, execute every entry through the unchanged harness, and verify coverage of all four closed intents.

#### Scenario: Engine tests run without the Module 01 manifest
- **WHEN** Module 02 is tested before scenario enrichment
- **THEN** a parsed local payload runs successfully, the isolated target directory remains empty, and no assertion depends on the official path being absent

#### Scenario: Pending official manifest is explicit
- **WHEN** the official sidecar does not yet exist
- **THEN** the official-data integration test is reported as skipped with reason `pending module-01-scenario-enrichment` rather than failed

#### Scenario: Official manifest validates the complete real corpus
- **WHEN** Module 01 supplies the official sidecar and real scenario files
- **THEN** the conditional test runs every manifest entry against `ScenarioService`, validates all four intent classes, and does not modify Module 01 files or include labels in snapshots or hashes
