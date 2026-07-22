## ADDED Requirements

### Requirement: Reports page composes evaluation and existing reliability views
Module 09 SHALL be the unique `/reports` descriptor provider, SHALL import and render the existing exported Module 08 reliability report view, and SHALL add its evaluation overview without copying Module 08 or Module 06 implementation.

#### Scenario: Reports route is discovered
- **WHEN** the frontend registry builds production descriptors
- **THEN** exactly one `/reports` descriptor exists under Module 09 and the existing reliability/business report remains rendered

#### Scenario: Negotiation route is discovered
- **WHEN** descriptor ownership is checked after the handoff
- **THEN** `/negotiation` remains uniquely provided by Module 08 and is otherwise unchanged

### Requirement: Evaluation overview renders only API data with explicit provenance
The UI SHALL render arm summaries, q1/median/q3, paired deltas, feasibility, cost/model versions, source-hash status, allowed claim, and synthetic-cost attribution only from `EvaluationReport`; it MUST NOT hard-code business outcomes or calculate a different claim.

#### Scenario: Complete report loads
- **WHEN** the API returns a completed evaluation
- **THEN** FCFS/single/multi values, N/A ratios, display-only IQR labels, audit provenance, and the server-generated claim are shown without p-value language

#### Scenario: No report exists
- **WHEN** the API returns `NOT_FOUND`
- **THEN** the page presents a truthful no-completed-evaluation state and no placeholder result numbers

### Requirement: Report UI distinguishes failures and real-model evidence
The UI SHALL branch on `ApiError.error.code`, SHALL distinguish fake-model evidence from confirmed real-model evidence, and SHALL not present skipped/not-run real work as success.

#### Scenario: Real evaluation was skipped for missing credentials
- **WHEN** the latest available audit indicates no real-model run
- **THEN** the page labels real evaluation as not run and does not infer model quality, cost, or latency

### Requirement: Frontend tests preserve route and claim boundaries
Tests SHALL cover descriptor uniqueness, direct Module 08 view composition, exact metric formatting, N/A, no-report/error states, no p-value text, and no hard-coded business result numbers. Browser acceptance SHALL add only `web/tests/smoke/evaluation/evaluation.spec.ts` and SHALL NOT modify Playwright configuration or an existing browser test.

#### Scenario: Frontend cumulative suite runs
- **WHEN** Vitest, build, and complete Playwright execute
- **THEN** evaluation journeys and all existing Module 00–08 report/reliability journeys pass without duplicate routes
