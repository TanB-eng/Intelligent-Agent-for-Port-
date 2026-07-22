## ADDED Requirements

### Requirement: Descriptive summaries use exact n=3 order statistics
For each model-backed arm and metric, the reporter SHALL sort the three repeat values as exact integers or rational numbers and SHALL report the first, second, and third values as q1, median, and q3 respectively. It SHALL label IQR as display-only dispersion and SHALL NOT calculate or expose significance tests or p values.

#### Scenario: Three values are summarized
- **WHEN** a scenario or aggregate arm has three valid values
- **THEN** q1/median/q3 match the exact sorted order and no p-value field, label, dependency, or calculation exists

#### Scenario: Ratio values are summarized
- **WHEN** denominators differ across valid observations
- **THEN** ordering uses exact cross multiplication and persisted numerator/denominator pairs preserve the selected order statistics

### Requirement: Paired deltas are computed within the same source group
The reporter SHALL calculate strategy differences only within matching `(scenario_id, repeat_index, snapshot_hash, preference_set_hash)` groups and SHALL summarize those paired deltas with exact numerator/denominator values.

#### Scenario: Multi-agent is compared with single-agent
- **WHEN** all source keys match for a repeat
- **THEN** the paired delta is computed before aggregation and remains traceable to both strategy run IDs

#### Scenario: Pairing keys differ
- **WHEN** a hash, version, scenario, or repeat key differs
- **THEN** the report fails source validation instead of computing an unpaired delta

### Requirement: Preregistered coordination and efficiency claims are automatic
The report builder SHALL determine whether multi-agent acceptance improves by at least 10 percentage points over single-agent and whether urgent missed TEU is no higher while total delay and simulated loss are each no more than 110% of single-agent medians. It SHALL generate only the allowed claim for the resulting truth combination.

#### Scenario: Coordination and non-inferiority both pass
- **WHEN** the exact stored summaries satisfy all preregistered thresholds
- **THEN** the report may state that acceptance improved without significant efficiency sacrifice

#### Scenario: Acceptance passes but efficiency fails
- **WHEN** acceptance improves enough but any efficiency bound fails
- **THEN** the report states an explicit coordination-efficiency trade-off and not non-inferiority

#### Scenario: Acceptance threshold fails
- **WHEN** multi-agent acceptance improvement is below 10 percentage points
- **THEN** the report does not claim multi-agent coordination superiority

### Requirement: Completed reports are immutable and fully traceable
A publishable report SHALL reference one completed evaluation batch, all included result observations and strategy run IDs, source/preference/result hashes, configuration/model/prompt/engine/metrics versions, costs, and the generated claim. Incomplete or failed batches SHALL NOT produce a completed report record.

#### Scenario: Report trace is followed
- **WHEN** an operator inspects any summary or claim input
- **THEN** it resolves to stored observations, owner run records, exact hashes, and the originating evaluation configuration
