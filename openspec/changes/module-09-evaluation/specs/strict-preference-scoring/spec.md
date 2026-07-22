## ADDED Requirements

### Requirement: Strict scoring covers the seven closed proposal actions
The scorer SHALL evaluate preference actions (`set_vessel_priority`, `set_berth_preference`, `request_crane_count`, `set_cargo_order`) by exact preservation in the final policy and constraint actions (`request_start_window`, `accept_delay`, `protect_cargo_batch`) by satisfaction of the original unrelaxed constraint in the final plan.

#### Scenario: Preference action is retained
- **WHEN** the final policy contains the original action value under its action-type equality rule
- **THEN** that action contributes one retained numerator and one denominator count to its owner role

#### Scenario: Original constraint is met
- **WHEN** the final plan satisfies the unrelaxed window, delay, or protected deadline including documented boundary equality
- **THEN** that constraint action contributes one retained count

### Requirement: Concession and override never count as strict retention
An action that was relaxed, reduced, removed, reordered downward, or covered by deterministic fallback objection SHALL NOT count as retained merely because the modified value or selected plan is accepted; applied concessions SHALL be counted separately.

#### Scenario: Multi-agent concession enables selection
- **WHEN** a selected plan satisfies only the relaxed form of an original action
- **THEN** the original action scores not retained and the applied concession remains visible in its separate count

#### Scenario: Fallback covers an objection
- **WHEN** a role objected to the selected fallback option on an original action
- **THEN** that covered action is not converted into strict preference satisfaction

### Requirement: Ratio scoring uses exact integer semantics and N/A
The scorer SHALL store integer numerator/denominator pairs, SHALL compare ratios by cross multiplication, and SHALL return null for a role with zero valid actions so it is excluded from minima and aggregate ratios.

#### Scenario: Role has no valid action
- **WHEN** validation leaves a role with denominator zero
- **THEN** its satisfaction and any undefined minimum are N/A rather than fabricated zero or one hundred percent

### Requirement: Golden cases lock every action and disposition
Tests SHALL include all seven action types across retained, conceded/relaxed, and fallback-covered outcomes with manually specified expected counts.

#### Scenario: Golden scoring suite runs
- **WHEN** the fixed policy/plan/reference fixtures are scored
- **THEN** every expected role count and minimum matches the literal oracle without generating expectations from the scorer itself
