# consensus-reporting-frontend Specification

## Purpose
Define the committed negotiation and decision-report projections at the two existing frontend mounts, including typed empty/failure states and cumulative smoke coverage.
## Requirements
### Requirement: Negotiation view renders committed single-round responses
The reusable Module 05 negotiation view SHALL render committed role responses for either one or two rounds, accepted and rejected options, bounded rejection reasons, blocking action references, consensus sets, and selection mode from typed read models, with explicit model-versus-system attribution; Module 06 MAY compose this view with concession nodes without changing Module 05 component ownership.

#### Scenario: Two-round coordinated run is opened
- **WHEN** the read model contains three responses for each of rounds one and two plus a final selection
- **THEN** the reusable timeline shows all six responses grouped in round order, their exact classifications, each common set, and labels responses as model output and intersections as system computation

#### Scenario: Run has no Module 05 result yet
- **WHEN** responses are empty and coordination fields are null
- **THEN** the view shows a typed pending/empty state without invented acceptance values

### Requirement: Decision report renders the selected verified result
The reusable Module 05 decision report SHALL render selection mode, trigger, rationale, objections, `CoordinationOutcome`, final `RecoveryPlan` Gantt, efficiency metrics, and replay status solely from committed contracts, and SHALL permit Module 06 composition to add concession/infeasible sections without changing Module 05 selection or replay semantics.

#### Scenario: Deterministic fallback selected a round-two option
- **WHEN** the detail reports `selection_mode=deterministic_fallback` after concessions
- **THEN** the report visibly identifies forced selection, trigger reason, objecting roles, overridden objections, and the exact applied-concession count instead of presenting consensus

#### Scenario: Preference ratio is null
- **WHEN** a role or minimum preference satisfaction is null
- **THEN** the report displays N/A and does not calculate 0% or 100%

### Requirement: Module 05 mounts only the two existing shell paths
Before Module 06 is present, Module 05 SHALL provide the unique descriptors for `/negotiation` and `/reports`; when Module 06 is present, Module 05 SHALL yield descriptor ownership while continuing to export its reusable pages/components, and Module 06 SHALL become the unique composition provider without changing paths or the fixed route table.

#### Scenario: Module 05 runs without Module 06
- **WHEN** only the Module 05 feature is discovered
- **THEN** both stable paths render the existing Module 05 pages

#### Scenario: Module 06 composition is discovered
- **WHEN** the Module 06 feature is present in the production build
- **THEN** each stable path has exactly one Module 06 descriptor, reuses Module 05 content, and causes no duplicate mount/route ID

### Requirement: Frontend uses typed contract states and returned values
The feature SHALL branch on typed status/error fields, SHALL reuse Module 04 candidate presentation where applicable, SHALL not parse error text, and SHALL not hard-code business counts, metrics, schedules, or claimed improvements.

#### Scenario: Integrity failure is returned
- **WHEN** run detail contains the typed integrity failure and no completed decision fields
- **THEN** the UI renders a bounded failure state and no final report or fabricated Gantt

### Requirement: Cumulative smoke protects the delivered vertical slice
Module 05 SHALL add cheap automated smoke coverage for coordinated selection, no-consensus fallback, integrity failure, and both mounted pages, and completion SHALL require all earlier backend smoke, full frontend tests/build, complete Playwright, and the Module 02 golden oracle to pass.

#### Scenario: Module 05 completion gate runs
- **WHEN** the implementation is proposed for verification
- **THEN** all cumulative suites pass with unchanged Module 02 policy, plan, and metrics hashes and zero unexplained boundary files
