# protected-candidate-selection Specification

## Purpose
TBD - created by archiving change module-04-proposals-candidates. Update Purpose after archive.
## Requirements
### Requirement: Preference satisfaction uses strict integer counts
The scorer SHALL evaluate original unrelaxed actions using D-003/D-004 semantics, SHALL store `RatioCount` numerator/denominator integers per role, SHALL use `null` for a role with no valid actions, and SHALL compare ratios by integer cross multiplication without floating point.

#### Scenario: Preference-type action changes
- **WHEN** a final policy does not contain the original berth, crane, cargo order, or vessel priority preference
- **THEN** that action is not counted as satisfied even if a relaxed value is operationally acceptable

#### Scenario: Constraint-type action is respected by the plan
- **WHEN** the plan satisfies the original start window, delay limit, or cargo protection constraint
- **THEN** the corresponding original action counts as satisfied

#### Scenario: Role has no valid actions
- **WHEN** a role's applicable denominator is zero
- **THEN** its preference count is `null` and is excluded from minimum-role comparison

### Requirement: Pareto filtering uses the five registered efficiency metrics
The system SHALL mark candidates dominated only over `urgent_missed_teu`, `total_vessel_delay_minutes`, `max_vessel_delay_minutes`, `recovery_minutes`, and `simulated_loss_cents`, all minimized, and SHALL retain every non-dominated feasible candidate before slot truncation.

#### Scenario: Candidate is weakly worse and strictly worse once
- **WHEN** one feasible candidate is no better on all five metrics and worse on at least one than another candidate
- **THEN** it is marked Pareto dominated and cannot occupy a retained slot

#### Scenario: Candidates trade off two metrics
- **WHEN** each of two feasible candidates is better on at least one registered metric
- **THEN** neither is marked dominated solely by the other

### Requirement: Six-slot truncation protects role and efficiency representatives
When more than six non-dominated candidates exist, the system SHALL consider slots in this order: port preference best, carrier preference best, cargo_owner preference best, highest minimum role preference, lowest simulated loss, and lowest sum of ranks across the five efficiency metrics.

#### Scenario: Main-scenario balanced candidate exists
- **WHEN** the registered main-scenario golden candidate has the highest minimum role preference
- **THEN** it survives truncation even when it is not the minimum-loss candidate

#### Scenario: One candidate wins multiple slots
- **WHEN** the same candidate is best for more than one slot
- **THEN** it occupies the output once and remaining capacity is filled by the registered deterministic fallback ordering

### Requirement: Slot ties and output order are deterministic
The system SHALL resolve ratio ties by exact integer comparison and stable policy hash, SHALL fill unused slots by efficiency-rank sum then policy hash, SHALL emit at most six options, and SHALL sort final options by `option_id`.

#### Scenario: Multiple candidates have equal scores
- **WHEN** candidates tie on a role ratio or efficiency rank sum
- **THEN** repeated truncation selects the same candidates and produces the same final order

### Requirement: Candidate breadth remains regression-auditable
The test harness SHALL run all 30 registered regression scenarios and SHALL write the pre-truncation Pareto set size for every scenario to `tests/artifacts/candidate-pareto-sizes.json` in stable scenario order.

#### Scenario: Regression artifact is regenerated
- **WHEN** the Module 04 regression harness runs on the registered corpus
- **THEN** the artifact contains one deterministic integer size per scenario and no missing or extra scenario IDs

### Requirement: Proposal mechanisms affect candidate outcomes
The deterministic fake-model test suite SHALL demonstrate that removing cargo_owner actions, changing the port berth preference, and removing the carrier start window each changes at least one candidate policy, plan, or efficiency/preference result in an explainable way.

#### Scenario: Three registered ablations are run
- **WHEN** each ablation is compared with the same baseline snapshot and remaining proposals
- **THEN** every ablation produces at least one asserted, documented candidate-level difference
