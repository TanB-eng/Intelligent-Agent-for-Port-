# scenario-catalog Specification

## Purpose
TBD - created by archiving change module-01-scenario-data. Update Purpose after archive.
## Requirements
### Requirement: Strict versioned scenario catalog
The system SHALL load exactly three preset scenarios and thirty regression scenarios from versioned synthetic JSON files. Every file MUST reject unknown fields, non-integer business numbers, duplicate or unknown entity IDs, invalid references, and any `Vessel.workload_teu` value that differs from the sum of its cargo batches.

#### Scenario: Complete catalog loads
- **WHEN** the Module 01 catalog is loaded from the repository data directory
- **THEN** it contains 33 valid scenarios comprising one basic, one competition, one pressure, and thirty regression scenarios

#### Scenario: Invalid reference fails closed
- **WHEN** a scenario references an unknown vessel, berth, or cargo entity
- **THEN** loading fails with `VALIDATION_ERROR` and identifies the source file and failing field path

#### Scenario: TEU conservation is enforced
- **WHEN** a vessel workload differs from the integer TEU sum of its cargo batches
- **THEN** loading fails with `VALIDATION_ERROR`

### Requirement: Resource calendars completely cover the planning horizon
Every base berth availability calendar and base crane-capacity calendar SHALL consist of contiguous, non-overlapping half-open intervals that exactly cover `[0,4320)`. A gap, overlap, out-of-range endpoint, non-integer endpoint, or berth capacity outside `{0,1}` MUST be rejected as `VALIDATION_ERROR`.

#### Scenario: Contiguous calendar is accepted
- **WHEN** adjacent intervals begin at 0, meet exactly at their boundaries, and end at 4320
- **THEN** the scenario calendar passes structural validation

#### Scenario: Calendar gap is rejected
- **WHEN** one interval ends before the next interval starts
- **THEN** loading fails with `VALIDATION_ERROR` at the calendar field path

#### Scenario: Calendar overlap is rejected
- **WHEN** one interval ends after the next interval starts
- **THEN** loading fails with `VALIDATION_ERROR` at the calendar field path

### Requirement: Original plans and cargo rules are complete
Each vessel SHALL store `original_berth_id`, `original_start_minute`, `original_end_minute`, and `original_crane_count`. The original berth MUST exist and be compatible, the end MUST be greater than the start, and the original crane count MUST be between one and the vessel maximum. Cargo `criticality` MUST be one of `emergency`, `cold_chain`, or `normal`; emergency and cold-chain batches MUST have an integer connection deadline, while normal batches MAY use null; each vessel's `original_sequence` values MUST be contiguous from zero.

#### Scenario: Complete original plan is accepted
- **WHEN** a vessel has a compatible original berth, an increasing original interval, a bounded original crane count, and contiguous cargo sequence values
- **THEN** the scenario retains those fields as the immutable pre-event plan reference

#### Scenario: Urgent cargo without deadline is rejected
- **WHEN** an emergency or cold-chain cargo batch has a null connection deadline
- **THEN** loading fails with `VALIDATION_ERROR`

#### Scenario: Normal cargo may omit deadline
- **WHEN** a normal cargo batch has a null connection deadline
- **THEN** the cargo batch remains valid

#### Scenario: Unknown criticality is rejected
- **WHEN** a cargo batch uses a criticality outside the closed enumeration
- **THEN** loading fails with `VALIDATION_ERROR`

### Requirement: Scenario catalog service is deterministic
`ScenarioService.list_scenarios()` SHALL return `tuple[ScenarioSummary, ...]` sorted by `scenario_id`. `ScenarioService.get_scenario(scenario_id)` SHALL return an immutable `ScenarioSnapshot` produced with the scenario's default overrides. An unknown ID MUST raise the Module 00-compatible domain error `NOT_FOUND`; invalid stored data MUST raise `VALIDATION_ERROR`. Neither method SHALL expose an HTTP route or write a database.

#### Scenario: Catalog listing order is stable
- **WHEN** `list_scenarios()` is called repeatedly against the same files
- **THEN** every call returns the same summaries in ascending `scenario_id` order

#### Scenario: Known scenario detail uses defaults
- **WHEN** `get_scenario()` is called with a known ID
- **THEN** it returns the frozen default snapshot for that scenario

#### Scenario: Unknown scenario is reported
- **WHEN** `get_scenario()` is called with an absent ID
- **THEN** it raises `NOT_FOUND` with the requested `scenario_id` in safe error details

