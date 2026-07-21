# two-round-coordination Specification

## Purpose
TBD - created by archiving change module-06-concessions-fallback. Update Purpose after archive.
## Requirements
### Requirement: The coordination graph has one bounded terminal decision
`TwoRoundCoordinationGraph` SHALL execute at most two evaluation rounds, SHALL apply at most one successful concession batch, SHALL regenerate candidates at most once, and SHALL terminate as either selected or business-infeasible without creating a third round or a second concession opportunity.

#### Scenario: First round reaches consensus
- **WHEN** the first non-empty candidate set has a valid common acceptance result
- **THEN** the graph returns the verified selected option with `round_count=1`, no concession batch, and no regeneration or second-round call

#### Scenario: First round has no consensus and no concession is selected
- **WHEN** the first-round responses have an empty intersection and every role declines or has no applicable concession
- **THEN** the graph invokes the unchanged Module 05 deterministic fallback on the first set and terminates with `round_count=1`

#### Scenario: A third-round transition is attempted
- **WHEN** any node attempts another concession, regeneration, or evaluation after round two
- **THEN** the graph rejects the transition as an invariant failure and does not mutate terminal state

### Requirement: Non-consensus concessions create exactly one second-round set
When a first-round non-empty set has no consensus and at least one valid concession is selected, the graph SHALL atomically apply the entire batch, call only the public Module 04 concession-regeneration service, and evaluate only the new round-two set.

#### Scenario: Regeneration produces options
- **WHEN** a valid concession batch is applied and regeneration produces a non-empty set
- **THEN** the new set has `round_index=2`, fresh set/option IDs, exact superseded-set/concession lineage, and receives exactly one three-role evaluation batch

#### Scenario: Second round reaches consensus
- **WHEN** all three round-two responses share one or more options
- **THEN** Module 05 selects and replay-verifies an option from that new consensus set and the graph terminates selected with `round_count=2`

#### Scenario: Second round has no consensus
- **WHEN** all three valid round-two responses have an empty intersection
- **THEN** the graph calls Module 05 `DeterministicFallback` on the round-two set, preserves objections, and does not generate more concessions

### Requirement: Empty candidate sets never enter option evaluation or fallback
The graph SHALL check candidate-set emptiness before every evaluation and fallback call, SHALL use the separate concession-choice path only for an empty first-round set with relaxable actions, and SHALL never synthesize an executable option for an empty set.

#### Scenario: First-round set is empty but relaxable
- **WHEN** the first set has no options and at least one current conflict action can be relaxed
- **THEN** no option evaluator is called, only affected roles receive `ConcessionChoice` inputs, and a successful batch may trigger one regeneration

#### Scenario: First-round set is empty and no concession is applied
- **WHEN** no relaxable action exists or every affected role declines
- **THEN** the run terminates business-infeasible without evaluation, coordinator, or fallback calls

#### Scenario: Regenerated set is empty
- **WHEN** the single round-two regeneration returns `options=[]`
- **THEN** the run terminates business-infeasible with the returned deterministic infeasible result and no round-two evaluator or fallback call

### Requirement: Business infeasibility is a completed typed result
When no formal option exists after the allowed concession path, the graph SHALL return `TwoRoundCoordinationResult(status="infeasible")` with `selected_option=null`, a deterministic `SimulationResult(feasible=false)` whose plan is null, all applied concession references, and SHALL cause Module 03 to commit `completed + feasible=false` rather than failed.

#### Scenario: Hard constraints remain unsatisfied
- **WHEN** all allowed soft relaxations have been exhausted and deterministic regeneration still has no feasible plan
- **THEN** run detail exposes a completed infeasible result and no selected option, executable plan, coordination claim, or fabricated Gantt data

#### Scenario: System integrity fails instead
- **WHEN** replay, hash, database, or graph invariants fail
- **THEN** the run becomes failed under the existing typed integrity/internal error semantics rather than being mislabeled business-infeasible

### Requirement: Final selected options retain Module 05 replay and outcome semantics
Every selected terminal path SHALL use Module 05 selection/replay services and shared selection finalizer, SHALL derive `CoordinationOutcome` from both rounds and applied concessions, SHALL not repeat evaluation after an intercepted no-consensus result, and SHALL leave the deterministic fallback ordering and Module 02 hash chain unchanged.

#### Scenario: A concession-assisted selection succeeds
- **WHEN** a round-two option is selected and all replay hashes match
- **THEN** the outcome counts the exact applied concessions, responses are ordered by round and role, the trace references both candidate sets and concession IDs, and the persisted final result matches the selected option

#### Scenario: Selected option hash is tampered
- **WHEN** any policy, plan, or metrics hash fails replay after either round
- **THEN** the run fails with `INTEGRITY_CHECK_FAILED` and no completed report is published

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
