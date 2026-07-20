# concession-fallback-frontend Specification

## Purpose
TBD - created by archiving change module-06-concessions-fallback. Update Purpose after archive.
## Requirements
### Requirement: Module 06 composes the existing negotiation and report mounts
Module 06 SHALL be the only final route-descriptor provider for `/negotiation` and `/reports`, SHALL reuse the exported Module 05 negotiation/report components, SHALL preserve Module 04 candidate component ownership without reconstructing an unpublished workspace, and SHALL preserve the existing stable paths, shell navigation, and mounted-state truth.

#### Scenario: Frontend discovery runs with Module 06
- **WHEN** production route descriptors are discovered
- **THEN** each existing mount/path has exactly one Module 06 composition descriptor and no duplicate Module 05 provider

#### Scenario: Earlier views are rendered inside the composition
- **WHEN** a first-round-only completed run is opened
- **THEN** the same Module 05 response, selection, outcome, replay, and report content remains visible without concession-only placeholders or fabricated Module 04 candidate data being presented as real data

### Requirement: Negotiation view shows concession and supersession provenance
The negotiation composition SHALL render each offered/selected/applied concession with owner, target action, patch type, source conflict, candidate-set lineage, and separate engine-predicted versus recomputed realized effects, and SHALL render superseded options as non-current audit records.

#### Scenario: Round two follows a successful batch
- **WHEN** run detail contains an applied batch and a successor candidate set
- **THEN** the timeline shows first-round responses, selected concessions, atomic batch result, old-to-new set lineage, and second-round responses in chronological order

#### Scenario: Old candidate is displayed
- **WHEN** an option belongs to the superseded first-round set
- **THEN** it is visibly marked superseded and cannot be presented as the current selectable option

#### Scenario: Effect values differ
- **WHEN** predicted and realized effect values are unequal
- **THEN** the UI labels them "引擎预估" and "重算结果" and does not merge or reinterpret them

### Requirement: Report view distinguishes fallback, concession-assisted selection, and infeasibility
The report composition SHALL render the exact terminal mode, applied concession count/IDs, objections, verified result, and typed infeasible diagnostics from committed contracts, and SHALL never render consensus or an executable plan when those values do not exist.

#### Scenario: Second round uses deterministic fallback
- **WHEN** the terminal selection mode is `deterministic_fallback` after concessions
- **THEN** the report identifies forced selection, second-round trigger, objecting roles, overridden objections, and applied concessions rather than presenting unanimous agreement

#### Scenario: Run is business-infeasible
- **WHEN** run detail is `completed`, `feasible=false`, with null selected option and plan
- **THEN** the report shows bounded deterministic infeasible reasons and no Gantt, acceptance claim, or fabricated minimum-loss option

### Requirement: Frontend values remain typed and engine-sourced
The Module 06 feature SHALL branch only on published typed fields, SHALL not parse error prose, and SHALL not hard-code business counts, effect values, schedules, candidate IDs, or claimed improvements.

#### Scenario: Module 06 result is pending or absent
- **WHEN** an earlier-stage, FCFS, or first-round-only detail has no concession result
- **THEN** the feature renders a typed pending/not-applicable state and invents no concessions or diagnostics

### Requirement: Cumulative smoke covers concession and infeasible journeys
Module 06 SHALL add cheap backend smoke and Playwright journeys for a successful concession-assisted second round and a completed business-infeasible run, and completion SHALL require all Module 00–06 backend smoke, full frontend tests/build, complete Playwright, and unchanged Module 02 golden hashes.

#### Scenario: Module 06 completion gate runs
- **WHEN** implementation is proposed for verification
- **THEN** the concession and infeasible journeys plus all prior cumulative suites pass with zero unexplained boundary files
