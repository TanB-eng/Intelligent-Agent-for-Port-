# consensus-selection-fallback Specification

## Purpose
Define unique-consensus selection, bounded coordinator choice, deterministic fallback ordering, and the composable no-consensus boundary for one negotiation round.

## Requirements
### Requirement: A unique consensus option is selected without a coordinator
When the consensus set contains exactly one option, the system SHALL select it with `selection_mode=consensus` and `trigger_reason=single_consensus` without invoking the coordinator model.

#### Scenario: Exactly one option is unanimously accepted
- **WHEN** the validated intersection contains one option ID
- **THEN** that option is selected, the coordinator call count is zero, and no objection is falsely reported for an accepting role

### Requirement: Multiple consensus options are coordinated within the intersection
When the consensus set contains multiple options, the system SHALL allow the coordinator to select only an ID in that set and SHALL store a bounded rationale without hidden reasoning.

#### Scenario: Coordinator chooses a member of the intersection
- **WHEN** the coordinator returns one of several consensus option IDs
- **THEN** it is selected with `selection_mode=coordinator` and `trigger_reason=multiple_consensus`

#### Scenario: Coordinator returns an unknown or out-of-set ID
- **WHEN** the initial structured output names an ID outside the consensus set
- **THEN** the system performs at most one directed repair and never publishes that invalid ID

### Requirement: Invalid repaired coordination falls back deterministically
If a coordinator output remains invalid after one repair, the system SHALL invoke the deterministic fallback with `trigger_reason=invalid_coordinator_output`, SHALL mark the selection as forced, and SHALL not pause solely because of the invalid choice.

#### Scenario: Repair remains invalid
- **WHEN** both coordinator attempts select outside the non-empty consensus set
- **THEN** a formal option is chosen by the fallback ordering and the decision records the invalid-output trigger

### Requirement: Minimal-regret fallback uses one stable total ordering
The fallback SHALL rank every current formal option by `objecting_agent_count`, `urgent_missed_teu`, `simulated_loss_cents`, `total_vessel_delay_minutes`, `recovery_minutes`, then `option_id`, all ascending, and SHALL record objecting roles and overridden rejections.

#### Scenario: Earlier criterion decides the winner
- **WHEN** two options differ on objecting-agent count but the lower-objection option is less efficient on later fields
- **THEN** the lower-objection option wins

#### Scenario: Numeric criteria tie
- **WHEN** all objection and efficiency criteria tie
- **THEN** the lexicographically smaller option ID wins reproducibly

### Requirement: Single-round composition exposes the no-consensus boundary
`SingleRoundSubgraph` SHALL return `no_consensus` without selecting when `fallback_on_no_consensus=false`, and SHALL use the same public fallback then return `selected` when that flag is true.

#### Scenario: Module 06 requests an interceptable branch
- **WHEN** the consensus set is empty and fallback-on-no-consensus is false
- **THEN** the result contains `status=no_consensus`, no selected option, and the persisted responses remain available for later composition

#### Scenario: Module 05 runs its current vertical slice
- **WHEN** the consensus set is empty and fallback-on-no-consensus is true
- **THEN** the result contains the deterministic-fallback selection with `trigger_reason=no_consensus`
