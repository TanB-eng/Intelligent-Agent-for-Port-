## ADDED Requirements

### Requirement: Each repeat uses one frozen source and one reference preference set
For each configured `(scenario_id, repeat_index)`, the evaluator SHALL freeze one `ScenarioSnapshot`, collect and persist exactly one three-role `ReferencePreferenceSet`, and use the same `snapshot_hash`, `reference_preference_set_id`, and `preference_set_hash` for FCFS, single-agent, and multi-agent scoring observations.

#### Scenario: Three arms form a valid pair group
- **WHEN** all three observations for one scenario and repeat are stored
- **THEN** their snapshot and preference hashes are equal and their engine/metrics versions match the evaluation batch

#### Scenario: Same-source invariant is violated
- **WHEN** any arm contains a different snapshot, preference, engine, or metrics version
- **THEN** the batch fails with a traceable hash/version reason and cannot become the latest completed report

### Requirement: The main evaluation archives exactly 70 distinct strategy runs
The main configuration SHALL execute 10 FCFS runs, 30 single-agent runs, and 30 multi-agent runs and SHALL archive all 70 through Module 03 owner services. One FCFS result per scenario SHALL be reused only for three repeat-specific scoring observations and SHALL NOT be counted as three executions.

#### Scenario: Complete fake-model batch finishes
- **WHEN** 10 scenarios complete FCFS once and both model-backed arms three times
- **THEN** 70 unique strategy run IDs and 90 scored observations are traceable from the completed batch

#### Scenario: Required run is missing or duplicated
- **WHEN** the archive contains fewer/more than the required strategy IDs or duplicate arm/repeat keys
- **THEN** the batch fails and publishes no completed report

### Requirement: Evaluation concurrency is bounded at two
The local runner SHALL start at most two strategy executions concurrently, SHALL not use the HTTP worker or active slot, and SHALL preserve deterministic pairing metadata independently of completion order.

#### Scenario: Many strategies are queued locally
- **WHEN** more than two fake-model executions are ready
- **THEN** instrumentation observes no more than two active executions and every stored result retains its configured scenario/arm/repeat key

### Requirement: Single-agent arm isolates collaboration structure
The single-agent arm SHALL see the same candidate set and reference preferences as the paired multi-agent arm, SHALL make one model selection of a valid `option_id`, SHALL perform one read-only post-evaluation for each business role, and SHALL provide no consensus or concession opportunity.

#### Scenario: Single agent selects a valid option
- **WHEN** its one structured selection names an option in the current candidate set
- **THEN** that option is replay-verified and each role's post-evaluation is stored without changing the option

#### Scenario: Selection is invalid after one repair
- **WHEN** the model still names an unknown option after the allowed targeted repair
- **THEN** the strategy observation fails under the preregistered partial-failure rule and no unverified option is substituted

### Requirement: Partial failures follow declared exclusion rules
The evaluator SHALL record every failure and exclusion with a closed reason, SHALL never silently drop a sample, and SHALL fail the publishable batch when required paired observations or the 70-run archive are incomplete.

#### Scenario: One model-backed arm fails locally
- **WHEN** a required arm cannot produce a valid terminal result
- **THEN** its run/audit remains traceable, its paired group is marked incomplete, and no latest completed report is emitted

### Requirement: Default local composition completes the owned evaluation lifecycle
Module 09 SHALL provide one explicit local composition that uses only public owner services to execute the 70 strategy runs, persist 90 observations, build exact statistics and the preregistered claim, publish the immutable latest report, write a redacted audit artifact, and close run/checkpoint resources. It SHALL NOT use the Module 08 router singleton or direct previous-table access.

#### Scenario: Confirmed real CLI completes
- **WHEN** a valid executable config and OpenAI-compatible environment settings are supplied after cost confirmation
- **THEN** one completed evaluation, 70 owner strategy runs, 90 observations, one immutable report, and one secret-free audit artifact are stored through their respective owners

#### Scenario: Default lifecycle fails
- **WHEN** any required model-backed arm, source validation, version check, statistics build, publication, or audit step fails
- **THEN** the batch is failed, resources are closed, evidence remains bounded, and no latest completed report is published
