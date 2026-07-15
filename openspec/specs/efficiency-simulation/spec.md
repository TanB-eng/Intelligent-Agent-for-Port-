# efficiency-simulation Specification

## Purpose
TBD - created by archiving change module-02-deterministic-engine. Update Purpose after archive.
## Requirements
### Requirement: Simulation results contain only engine-recomputable data
`simulate(snapshot,schedule)` SHALL return `feasible=true`, the recovery plan, integer efficiency metrics, `metrics_version="metrics-1"`, and a non-null metrics hash for a valid plan. For `Infeasible` input it SHALL return `feasible=false`, a null plan, stable non-empty infeasible reasons, null efficiency metrics, and a null metrics hash. `SimulationResult` MUST NOT contain stakeholder acceptance, objections, concessions, preference satisfaction, or any Module 05 `CoordinationOutcome` field.

#### Scenario: Feasible plan yields efficiency-only result
- **WHEN** simulation receives a valid recovery plan
- **THEN** it returns efficiency metrics and no coordination outcome

#### Scenario: Infeasible schedule yields no executable result
- **WHEN** simulation receives an `Infeasible` value
- **THEN** plan, efficiency metrics, and metrics hash are null and reasons remain stable

### Requirement: Vessel delay uses the original-plan end
For each vessel, delay SHALL equal `max(0,assignment.end_minute-original_end_minute)`. Total vessel delay SHALL be the integer sum and maximum vessel delay SHALL be the largest per-vessel delay.

#### Scenario: Early completion has zero delay
- **WHEN** an assignment ends before or at its original end minute
- **THEN** that vessel contributes zero delay

#### Scenario: Main-scenario delay uses the selected baseline
- **WHEN** the hand-derived competition-main FCFS plan is simulated
- **THEN** total and maximum delay match the original-end-based golden values rather than ETA- or start-based alternatives

### Requirement: Urgent TEU uses non-null deadlines with an inclusive boundary
Every cargo batch whose `connection_deadline_minute` is non-null SHALL contribute its TEU to `urgent_total_teu`. A batch SHALL contribute to `urgent_ontime_teu` when completion is less than or equal to its deadline, and `urgent_missed_teu` SHALL equal total minus on-time. A null urgent denominator SHALL be represented by the integer total zero and interpreted as N/A by consumers.

#### Scenario: Completion on the deadline is on time
- **WHEN** a deadline-bearing batch completes exactly at its deadline
- **THEN** all of its TEU is counted as urgent on-time TEU

#### Scenario: No deadline-bearing cargo
- **WHEN** every cargo batch has a null deadline
- **THEN** urgent total, on-time, and missed TEU are all zero

### Requirement: Recovery, berth-change, and synthetic loss formulas are fixed
`recovery_minutes` SHALL equal the last assignment end minus `closure_minutes`. `changed_berth_count` SHALL compare assigned berths with each vessel's `original_berth_id`. Synthetic loss SHALL equal total delay times delay cost plus urgent missed TEU times miss penalty plus changed berth count times berth-change cost, using integers only.

#### Scenario: Unchanged berth has no berth-change cost
- **WHEN** every vessel remains at its original berth
- **THEN** changed berth count is zero and no berth-change term is added

#### Scenario: Synthetic loss is manually recomputable
- **WHEN** delay, missed TEU, berth changes, and cost parameters are fixed
- **THEN** simulated loss equals the exact integer formula result

### Requirement: Metrics hashes cover efficiency metrics only
The metrics hash payload SHALL contain exactly `efficiency_metrics`, `plan_hash`, and `metrics_version`, and SHALL use Module 01's `canonical_json_sha256`. Coordination outcomes, timestamps, presentation text, and natural-language reasons MUST NOT enter the payload.

#### Scenario: Metrics hash matches the literal golden digest
- **WHEN** the reviewed competition-main FCFS efficiency result is canonicalized
- **THEN** `metrics_hash` equals the literal digest in the golden fixture

#### Scenario: Coordination outcome cannot change metrics identity
- **WHEN** a later Module 05 coordination outcome changes while plan and efficiency metrics remain fixed
- **THEN** the Module 02 metrics hash remains unchanged

### Requirement: Golden results are independently locked
Module 02 SHALL freeze the default `competition-main@1.0.0` snapshot after the horizon fix, document the human derivation of FCFS policy, assignments, cargo completions, efficiency metrics, and canonical payloads, and store literal policy, plan, and metrics digests. Tests MUST compare implementation output to these reviewed literals and MUST NOT generate expected plan fields, metrics, or digests through the implementation under test.

#### Scenario: Golden output is checked field by field
- **WHEN** the golden test runs
- **THEN** every resolved policy, plan, cargo completion, efficiency metric, version, and digest field equals its literal expectation

#### Scenario: Golden update requires version review
- **WHEN** a rule change alters a golden field or digest
- **THEN** the applicable version bump, contract update, derivation update, and literal replacement are reviewed as one change
