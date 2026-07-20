# consensus-reporting-frontend Specification

## Purpose
Define the committed negotiation and decision-report projections at the two existing frontend mounts, including typed empty/failure states and cumulative smoke coverage.

## Requirements
### Requirement: Negotiation view renders committed single-round responses
The `/negotiation` feature SHALL render the three role responses, accepted and rejected options, bounded rejection reasons, blocking action references, consensus set, and selection mode from `RunDetail`, with explicit model-versus-system attribution.

#### Scenario: Completed coordinated run is opened
- **WHEN** `RunDetail` contains three responses and a coordinator selection
- **THEN** the timeline shows all three roles, their exact classifications, the common set, and labels responses as model output and intersection as system computation

#### Scenario: Run has no Module 05 result yet
- **WHEN** responses are empty and coordination fields are null
- **THEN** the view shows a typed pending/empty state without invented acceptance values

### Requirement: Decision report renders the selected verified result
The `/reports` feature SHALL render selection mode, trigger, rationale, objections, `CoordinationOutcome`, final `RecoveryPlan` Gantt, efficiency metrics, and replay status solely from the committed API contract.

#### Scenario: Deterministic fallback selected an option
- **WHEN** the detail reports `selection_mode=deterministic_fallback`
- **THEN** the report visibly identifies forced selection, trigger reason, objecting roles, and overridden objections instead of presenting consensus

#### Scenario: Preference ratio is null
- **WHEN** a role or minimum preference satisfaction is null
- **THEN** the report displays N/A and does not calculate 0% or 100%

### Requirement: Module 05 mounts only the two existing shell paths
The feature SHALL register unique descriptors for `/negotiation` and `/reports` through the Module 00 discovery contract and SHALL NOT modify the application entry or fixed route table.

#### Scenario: Module 05 descriptors are discovered
- **WHEN** the production frontend is built with the feature present
- **THEN** both stable paths render Module 05 pages and the platform mounted-state smoke marks only those two paths as mounted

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
