# concession-domain Specification

## Purpose
TBD - created by archiving change module-06-concessions-fallback. Update Purpose after archive.
## Requirements
### Requirement: Concessions are deterministic bounded engine choices
The system SHALL derive concessions only from current `Conflict` records and their referenced validated actions, SHALL emit only the five contract patch types, SHALL bind each concession to the action owner, current candidate set, and conflict, and SHALL return byte-equivalent stable ordering and IDs for identical input.

#### Scenario: Current conflict has relaxable actions
- **WHEN** a crane, time-window, berth-preference, vessel-priority, or non-emergency cargo-order action participates in a current conflict and can be relaxed within scenario bounds
- **THEN** the engine emits only the applicable closed concession types with stable IDs, integer predicted effects, and the matching owner role

#### Scenario: Action is unrelated to the conflict
- **WHEN** an action does not appear in the current conflict's `action_ids`
- **THEN** no concession targeting that action is offered for the conflict

#### Scenario: Emergency cargo protection is present
- **WHEN** an emergency medical batch is protected by an original action
- **THEN** no concession removes or weakens that protection

### Requirement: Choices are role-bound and first-round only
The system SHALL accept at most one selected concession per business role, SHALL accept selections only for the role's offered current-set concessions, and SHALL reject every concession selection or generation attempt for round two.

#### Scenario: Three roles choose valid concessions
- **WHEN** each role selects zero or one concession offered to that same role for the current first-round candidate set
- **THEN** the service produces one stable choice batch for whole-batch validation

#### Scenario: Role selects another role's concession
- **WHEN** a role submits a concession owned by another role
- **THEN** the batch is rejected and no concession is marked selected or applied

#### Scenario: Second round requests a concession
- **WHEN** concession generation or selection is requested with `round_index=2`
- **THEN** the service returns `SECOND_ROUND_CONCESSION_FORBIDDEN` and performs no write

### Requirement: A concession batch validates completely before mutation
The batch validator SHALL evaluate all selected concessions against the same pre-application original/effective action snapshot, SHALL require one-way relaxation within scenario bounds, SHALL reject unknown, stale, already-applied, duplicate, or mutually conflicting selections, and SHALL NOT retain a preferred item from an invalid batch.

#### Scenario: Two selections target one action
- **WHEN** two selected concessions have the same `target_action_id`
- **THEN** validation returns `CONCESSION_BATCH_CONFLICT`, reports the selected IDs, and applies neither concession

#### Scenario: A valid batch relaxes distinct actions
- **WHEN** all selected concessions are current, role-authorized, one-way, within bounds, and target distinct not-yet-applied actions
- **THEN** validation returns the complete effective actions and stable selected/updated ID lists

#### Scenario: A later batch tries to restore an original value
- **WHEN** a patch would reverse a previously applied relaxation or target an action already successfully conceded in the run
- **THEN** the entire batch is rejected without changing the effective action set

### Requirement: Successful batches persist atomically in the owned table
Module 06 SHALL own only the `concessions` app-database table, SHALL initialize only its metadata, and SHALL persist generation, selection, application, and realized-effect state through one `AppPersistenceGateway.submit` transaction for a successful batch; failed batches SHALL leave no partial applied state.

#### Scenario: Empty development database is initialized
- **WHEN** Module 06 is composed with the existing app database
- **THEN** exactly the `concessions` table is added without altering Module 03, 04, or 05 table definitions

#### Scenario: Successful batch commits
- **WHEN** a valid batch containing several distinct concessions is applied
- **THEN** every selected concession is marked applied in one committed writer transaction and the result exposes all stable concession/action IDs

#### Scenario: Writer command fails
- **WHEN** any owned-row mutation fails before transaction commit
- **THEN** no selected concession is visible as applied and the shared writer remains usable

#### Scenario: Persistence boundary is scanned
- **WHEN** Module 06 production source and SQL are inspected
- **THEN** there is no import of Module 03/04/05 row models and no direct reference to their owned table names

### Requirement: Original preferences and concession effects remain distinct
The system SHALL keep the archived `ReferencePreferenceSet` and `preference_set_hash` unchanged, SHALL derive effective actions as a separate transient value, SHALL record engine-local `predicted_effect` before regeneration, and SHALL record integer `realized_effect` only from the regenerated deterministic result.

#### Scenario: A concession is applied
- **WHEN** an original action is relaxed and candidates are regenerated
- **THEN** strict preference scoring still compares against the original action, the effective action drives generation, and the original reference ID/hash remain unchanged

#### Scenario: Prediction differs from recomputation
- **WHEN** the local predicted effect and full deterministic simulation produce different integers
- **THEN** both values remain separately available and neither is relabeled as the other
