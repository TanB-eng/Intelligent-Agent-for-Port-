## ADDED Requirements

### Requirement: Strategy executors compose by explicit priority
`RunService` SHALL allow later modules to register compatible `single_agent` or `multi_agent` executor/result-reader providers with an integer priority and owner ID, SHALL select the unique highest-priority provider independently of import order, and SHALL fail startup when the highest priority is tied.

#### Scenario: Module 05 and Module 06 both register multi-agent providers
- **WHEN** Module 05 registers priority5 and Module 06 registers priority6 in either import order
- **THEN** every new `multi_agent` run uses the Module 06 provider and diagnostics identify Module 06 as owner

#### Scenario: Highest priority is duplicated
- **WHEN** two providers register the same strategy with the same highest priority
- **THEN** service composition fails deterministically before accepting a run

#### Scenario: FCFS is executed
- **WHEN** an FCFS run is accepted after provider composition changes
- **THEN** the existing FCFS worker, responses, state transitions, result, and golden hashes remain unchanged

### Requirement: Run detail composes the Module 06 public read bundle
When Module 06 is present, `RunService.get_run` SHALL obtain concessions, the latest batch result, and the two-round result only through `ConcessionService`'s published read bundle, SHALL preserve stable concession ordering and typed empty/null states, and SHALL NOT query the `concessions` table directly.

#### Scenario: Concession-assisted run is queried
- **WHEN** a completed run has committed Module 06 records
- **THEN** `RunDetail` contains sorted concessions, the batch result, and the two-round result alongside the existing Module 05 fields

#### Scenario: FCFS or first-round-only run is queried
- **WHEN** no Module 06 record exists for the run
- **THEN** `RunDetail` contains `concessions=[]`, null Module 06 result fields, and unchanged existing fields

#### Scenario: Module 03 boundary is scanned
- **WHEN** Module 03 read composition is inspected
- **THEN** it references the Module 06 public result reader only and contains no `concessions` table query or Module 06 row-model import

## MODIFIED Requirements

### Requirement: Asynchronous persisted single-round multi-agent lifecycle
After accepting a `multi_agent` run, the system SHALL execute the highest-priority registered provider outside the POST response; with Module 06 present this provider SHALL execute Module 04 proposal/candidate generation and the bounded Module 06 two-round workflow, SHALL mutate run state only through `RunService`, and SHALL release the active slot on completed or failed terminal state.

#### Scenario: First-round run reaches consensus
- **WHEN** a queued multi-agent run produces a non-empty first candidate set and valid shared acceptance
- **THEN** it completes without concessions with the selected option, replayed result, coordination outcome, trace, committed events, and released active slot

#### Scenario: Two-round run reaches consensus
- **WHEN** first-round responses have no common option, a valid concession batch regenerates a non-empty set, and round two reaches consensus
- **THEN** it completes with the round-two selected/replayed result, applied concessions, both response rounds, committed events, and released active slot

#### Scenario: Two-round run uses fallback
- **WHEN** a valid round-two response batch has an empty intersection
- **THEN** it completes with the unchanged explicitly forced deterministic-fallback result and released active slot

#### Scenario: Multi-agent run is business-infeasible
- **WHEN** the allowed concession path still produces no formal option
- **THEN** it commits completed with `feasible=false`, null selected option/plan, a typed deterministic infeasible result, and released active slot

#### Scenario: Replay integrity fails
- **WHEN** any selected expected hash differs from Module 02 replay
- **THEN** the run becomes failed with `INTEGRITY_CHECK_FAILED`, exposes no completed decision report, and releases the active slot
