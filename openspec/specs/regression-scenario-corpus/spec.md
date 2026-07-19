# regression-scenario-corpus Specification

## Purpose
TBD - created by archiving change module-01-scenario-enrichment. Update Purpose after archive.
## Requirements
### Requirement: Official regression manifest is complete and test-only
Module 01 SHALL provide `server/data/scenarios/regression-manifest.json` with `manifest_version="1.0"`, an `intent_counts` object containing exactly the four keys `conflict`, `no-conflict`, `scarcity`, and `infeasible`, and one unique entry for every official regression scenario. The counts MUST be exactly 10, 8, 8, and 4 respectively. Every entry's `scenario_id` MUST resolve to a loadable scenario JSON file. A scarcity entry MUST contain `minimum_total_vessel_delay_minutes` as a positive integer, and no other intent may contain that threshold. The manifest SHALL remain outside `ScenarioSnapshot`, runtime APIs, and all hash payloads.

#### Scenario: Manifest metadata and references are exact
- **WHEN** Module 01 validates the official sidecar
- **THEN** version 1.0, the exact 10/8/8/4 counts, 30 unique resolvable scenario IDs, and scarcity-only positive integer thresholds all pass

#### Scenario: Sidecar is not a scenario definition
- **WHEN** `ScenarioService` loads the scenario directory containing the manifest
- **THEN** it ignores the named sidecar and still returns exactly the three presets plus 30 regression scenarios

### Requirement: Thirty enriched scenarios remain valid Module 01 data
`regression-01` through `regression-30` SHALL be non-placeholder synthetic scenario definitions that pass the existing Module 01 schema, reference, cargo, calendar, freeze, and hash validations. The corpus SHALL use the fixed auditable mapping: `regression-01` through `regression-10` are conflict, `regression-11` through `regression-18` are no-conflict, `regression-19` through `regression-26` are scarcity, and `regression-27` through `regression-30` are infeasible. Scenario JSON SHALL contain only source data and MUST NOT contain intent labels or computed feasibility, wait, delay, or scarcity outputs.

#### Scenario: All official scenarios load and freeze
- **WHEN** `ScenarioService` loads the enriched repository catalog and freezes every scenario with default overrides
- **THEN** all 33 scenarios pass without changing the manifest into runtime data

#### Scenario: Intent remains in the sidecar
- **WHEN** a regression scenario JSON is inspected or hashed
- **THEN** no manifest intent or computed harness result is present in its source or snapshot payload

### Requirement: Existing FCFS harness verifies every declared intent
The unchanged Module 02 D-036 harness SHALL validate the official manifest in sorted scenario-ID order. A conflict entry MUST produce a valid feasible plan with at least one assignment starting later than `max(vessel ETA, reopen minute)`; a no-conflict entry MUST produce a valid feasible plan without such resource wait; a scarcity entry MUST produce a valid feasible plan whose total vessel delay is at least its declared positive threshold; and an infeasible entry MUST return an `Infeasible` schedule with no plan. Module 01 MUST change scenario data rather than alter these semantics when a case fails.

#### Scenario: All four intent classes pass
- **WHEN** the official manifest is run through `run_manifest` with `ScenarioService.get_scenario`
- **THEN** all 30 outcomes pass and the observed intent counts equal 10 conflict, 8 no-conflict, 8 scarcity, and 4 infeasible

#### Scenario: Official conditional test executes
- **WHEN** pytest runs `test_official_manifest_validates_all_real_scenario_intents` with verbose reporting after the manifest exists
- **THEN** the node is reported as executed and `PASSED`, not `SKIPPED`

### Requirement: Corpus verification preserves module boundaries
The enrichment SHALL modify only Module 01-owned scenario data, Module 01-owned tests, the minimum Module 01 loader behavior needed to ignore the sidecar, and this change's governance artifacts. It MUST NOT modify Module 02 production code, harness code, tests, scheduling semantics, feasibility semantics, delay formulas, or intent definitions. The complete cumulative smoke suite MUST pass before verification is complete.

#### Scenario: Harness mismatch stops implementation
- **WHEN** an enriched scenario cannot satisfy the unchanged harness definition
- **THEN** implementation stops and reports the mismatch without changing Module 02 or relabeling the case to hide the failure

#### Scenario: Cumulative smoke remains green
- **WHEN** all corpus and harness checks pass
- **THEN** the complete backend and frontend cumulative smoke commands also pass without new runtime routes or APIs
