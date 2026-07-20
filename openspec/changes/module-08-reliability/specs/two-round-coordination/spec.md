## ADDED Requirements

### Requirement: Complete graph exposes a compatibility-preserving continuation port
Module 06 SHALL preserve `TwoRoundCoordinationGraph.run(run_id, snapshot)` and its current behavior, and SHALL additionally allow a caller to inject the published structured-model client, a stage-completion hook, and a validated resume cursor so Module 08 can checkpoint and continue the complete graph without reconstructing repositories or business nodes.

#### Scenario: No reliability hooks are supplied
- **WHEN** the existing Module 06 priority6 runtime calls the graph through its current public entry
- **THEN** first-round, concession, second-round, fallback, infeasible, replay, event, and result behavior remains unchanged

#### Scenario: Stage hook is supplied
- **WHEN** a public graph stage and its existing audit event complete successfully
- **THEN** the graph invokes the hook once with the stable stage name, committed event upper bound, and public result IDs before starting the next stage

#### Scenario: Resume cursor skips completed stages
- **WHEN** Module 08 supplies a validated cursor naming completed stages and their public result references
- **THEN** the graph rehydrates through public services, begins at the next legal transition, and makes no model call or write for a completed stage

#### Scenario: Cursor violates graph invariants
- **WHEN** a cursor attempts round three, a second concession batch, fallback on an empty set, mismatched candidate lineage, or a missing public result
- **THEN** the graph rejects continuation as an integrity error before mutating business state

### Requirement: Continuation hooks cannot change business semantics
The continuation port MUST be observational/control-flow-only: it SHALL NOT allow Module 08 to change proposal/candidate data, evaluation responses, concession validation, two-round limits, empty-set checks, fallback ordering, selection finalization, or Module 02 hash inputs.

#### Scenario: Reliability and legacy executions use the same scripted inputs
- **WHEN** the priority6 runtime and priority8 wrapper run identical fake-model scripts without interruption or budget trigger
- **THEN** they produce identical Module 04–06 business records, selected/infeasible result, outcome, trace, events, and three Module 02 hashes

#### Scenario: Module 08 imports are scanned
- **WHEN** dependency boundaries are inspected
- **THEN** Module 06 has no import of Module 08 and Module 08 has no import of Module 04–06 repositories, row models, or internal graph nodes

