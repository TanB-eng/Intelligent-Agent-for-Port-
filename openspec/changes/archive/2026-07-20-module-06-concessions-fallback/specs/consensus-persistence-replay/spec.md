## MODIFIED Requirements

### Requirement: Coordination outcome uses owned coordination semantics
After selecting an option, the system SHALL derive `CoordinationOutcome` from all validated response rounds, selected mode, current strict preference counts, and the exact applied concessions; nullable role ratios SHALL remain N/A, active concessions SHALL not count as strict preference retention, and no coordination field SHALL enter `SimulationResult` or `metrics_hash`.

#### Scenario: A fallback overrides objections after concessions
- **WHEN** the round-two fallback option is rejected by two roles after one successful concession batch
- **THEN** acceptance, objecting, overridden-objection, forced-selection, and applied-concession fields contain the exact integer values implied by both response rounds and the batch

#### Scenario: A role has no applicable preference actions
- **WHEN** its published strict preference count is null
- **THEN** its satisfaction remains null and the minimum excludes that role

#### Scenario: A conceded action appears in the final policy
- **WHEN** the relaxed effective value is satisfied but the original value is not
- **THEN** the concession is counted as applied and the original preference is not counted as retained

### Requirement: Decision trace stores bounded references
The system SHALL persist a `DecisionTrace` containing the run ID, both candidate-set/response-round references when present, proposal/conflict references, stable applied concession IDs, selection references, final three hashes, and committed event sequence bounds without copying full proposals, plans, patches, model prompts, or hidden reasoning.

#### Scenario: Concession-assisted decision is traced
- **WHEN** a valid round-two selected option passes replay
- **THEN** the trace references both candidate sets, all six response IDs, the applied concession IDs, and the exact final option hashes while excluding large duplicated objects

#### Scenario: First-round decision is traced
- **WHEN** a valid first-round selected option passes replay without concessions
- **THEN** the trace contains only first-round references and an empty concession reference list

## ADDED Requirements

### Requirement: Selection finalization is reusable without repeated evaluation
Module 05 SHALL publish one selection finalizer that performs event emission, replay, coordination outcome, decision trace, and persistence for an already validated workspace/response batch, SHALL accept an optional bounded decision context, and SHALL NOT invoke an option evaluator.

#### Scenario: Module 06 finalizes an intercepted fallback
- **WHEN** Module 06 passes the stored current workspace/responses, a Module 05 fallback selection, and prior candidate/response/concession references
- **THEN** the finalizer persists one replay-verified decision containing the combined stable references and exact applied concession count without another model call

#### Scenario: Module 05 runs its original slice
- **WHEN** the single-round subgraph selects with no decision context
- **THEN** the finalizer produces the same one-set/three-response/zero-concession trace and outcome as before

### Requirement: Later modules construct only the public consensus service
Module 05 SHALL publish `create_consensus_service(gateway)` and `ConsensusService.read_bundle(run_id)` so later modules can initialize and read Module 05 results without constructing its repository or importing row models.

#### Scenario: Module 06 initializes consensus composition
- **WHEN** Module 06 receives the shared persistence gateway
- **THEN** it obtains an initialized `ConsensusService` through the package-root factory and contains no `ConsensusRepository` dependency
