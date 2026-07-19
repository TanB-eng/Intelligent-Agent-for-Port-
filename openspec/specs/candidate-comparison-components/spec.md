# candidate-comparison-components Specification

## Purpose
TBD - created by archiving change module-04-proposals-candidates. Update Purpose after archive.
## Requirements
### Requirement: Proposal cards render contract data without reinterpretation
The frontend SHALL render each role's structured actions, bounded rationale, source references, and model attribution from Module 04 contract fixtures and SHALL NOT display hidden reasoning or invent missing business values.

#### Scenario: Three valid proposals are supplied
- **WHEN** `ProposalCards` receives one accepted proposal for each role
- **THEN** it renders stable role labels, action summaries, sources, and a model-output attribution badge

### Requirement: Conflict matrix preserves engine attribution
The frontend SHALL render participant roles, action/resource references, interval, type, and description for each `Conflict`, and SHALL identify conflicts as deterministic engine output rather than model conclusions.

#### Scenario: Crane conflict is rendered
- **WHEN** the component receives a crane conflict from the contract fixture
- **THEN** the resource, participants, bounded interval, and engine-computed attribution are visible

### Requirement: Candidate comparison renders verified options and N/A correctly
The frontend SHALL consume `ProposalCandidateWorkspace`/`CandidateComparisonItem`, SHALL compare formal options using returned efficiency metrics and integer preference counts linked within each item, SHALL label hard constraints as verified, and SHALL render null preference ratios as N/A without constructing a false percentage.

#### Scenario: Options contain numeric trade-offs
- **WHEN** two or more formal options have different efficiency or preference counts
- **THEN** `CandidateComparison` renders those returned values and retained-slot reasons without recalculating engine metrics

#### Scenario: Role preference count is null
- **WHEN** an option has no applicable actions for a role
- **THEN** the role value is displayed as N/A and is not shown as 0% or 100%

### Requirement: Components expose bounded view states
The component set SHALL support loading, complete, empty-candidate, and bounded domain-error states using typed props and SHALL avoid parsing error message text for control flow.

#### Scenario: Candidate set is empty
- **WHEN** the view receives a completed proposal/conflict workspace with `options=[]`
- **THEN** it shows an explicit no-feasible-candidate state and no fabricated plan card

#### Scenario: Typed domain error is supplied
- **WHEN** the view receives an error code and details
- **THEN** it selects the display state by code rather than substring matching the message

### Requirement: Module 04 components remain unmounted and composable
Module 04 SHALL export presentational components and types without registering an HTTP client, platform route, `/negotiation` mount, SSE subscription, or run orchestration behavior.

#### Scenario: Module 04 frontend files are boundary-scanned
- **WHEN** the implementation is inspected before completion
- **THEN** it contains no route descriptor, production fetch call, SSE client, or Module 05/06 type ownership
