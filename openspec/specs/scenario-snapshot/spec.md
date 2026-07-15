# scenario-snapshot Specification

## Purpose
TBD - created by archiving change module-01-scenario-data. Update Purpose after archive.
## Requirements
### Requirement: Confirmed overrides compile into resource calendars
`ScenarioService.freeze_snapshot(scenario_id, overrides)` SHALL return an immutable `ScenarioSnapshot`. `planning_horizon_minutes` SHALL remain the post-reopening duration of 4320 minutes, and the effective snapshot endpoint SHALL equal `resolved closure_minutes + planning_horizon_minutes`. The method SHALL set all berth and crane capacities to zero on `[0, closure_minutes)`, set every berth named in `closed_berth_ids` to zero across `[0, effective endpoint)`, preserve other base berth availability after reopening, and cap each reopened crane interval at the lesser of its base capacity and the confirmed available-crane count. Source base calendars SHALL continue to validate over `[0, planning_horizon_minutes)`; when the effective endpoint is later than the source endpoint, compilation SHALL carry the terminal base interval's capacity forward to the effective endpoint before applying closure, closed-berth, and capacity-cap overrides. Null override values SHALL use scenario defaults. The compiled calendars MUST split at all relevant boundaries, coalesce adjacent equal-capacity intervals, and exactly cover `[0, closure_minutes + planning_horizon_minutes)`.

#### Scenario: Closure is compiled into both resource types
- **WHEN** a snapshot is frozen with a positive closure duration
- **THEN** every berth and the crane calendar have zero capacity from minute 0 until the reopening minute

#### Scenario: Effective endpoint includes the post-reopening duration
- **WHEN** a snapshot is frozen with `closure_minutes=480` and `planning_horizon_minutes=4320`
- **THEN** every compiled berth and crane calendar ends at minute 4800 and covers that range without gaps or overlaps

#### Scenario: Terminal base capacity extends through the added tail
- **WHEN** a source calendar ends at minute 4320 and the resolved effective endpoint is later
- **THEN** its final declared base capacity is carried forward from minute 4320 to the effective endpoint before overrides are applied

#### Scenario: Closed berth remains unavailable
- **WHEN** a known berth ID is included in `closed_berth_ids`
- **THEN** its compiled availability is zero throughout `[0, closure_minutes + planning_horizon_minutes)`

#### Scenario: Reopened crane capacity is capped
- **WHEN** the confirmed available-crane count is lower than a base or extended terminal segment
- **THEN** the compiled segment uses the confirmed lower integer capacity after reopening

#### Scenario: Invalid override fails before freezing
- **WHEN** an override contains an unknown berth, a closure outside `0..1440`, or an available-crane count outside the scenario range
- **THEN** `freeze_snapshot()` raises `VALIDATION_ERROR` and returns no partial snapshot

### Requirement: Frozen snapshots are deeply immutable and normalized
Snapshot entity collections SHALL be sorted by entity ID; `closed_berth_ids` and `compatible_vessel_ids` SHALL be deduplicated and sorted as the only unordered ID-set fields in this contract; all other arrays SHALL retain their specified business order. The snapshot and its nested models/collections MUST reject mutation after construction.

#### Scenario: Equivalent unordered inputs normalize identically
- **WHEN** equivalent overrides or berth compatibility sets arrive in different orders or contain duplicates
- **THEN** the frozen snapshots contain the same sorted, deduplicated ID sets

#### Scenario: Business sequence remains ordered
- **WHEN** cargo batches have a validated original sequence
- **THEN** normalization does not reinterpret that business sequence as an unordered set

#### Scenario: Nested mutation is rejected
- **WHEN** a caller attempts to replace a snapshot field or mutate a nested entity collection
- **THEN** the operation fails and the serialized snapshot remains unchanged

### Requirement: Competition scenario exposes only a structural soft-demand precondition
Every vessel SHALL carry `desired_recovery_window` and `desired_crane_count` as scenario-side soft-demand data. For the competition preset, a Module 01 test SHALL find at least two vessels whose half-open desired windows overlap after reopening and at least one effective crane-calendar segment in that overlap where their desired-crane integer sum exceeds segment capacity. This assertion MUST NOT call Module 02, feed those fields into scheduling, or emit feasible, infeasible, scarcity, delay, cost, or conflict-result labels.

#### Scenario: Competition preset has overlapping soft demand
- **WHEN** the competition preset is frozen with default overrides
- **THEN** a pair of desired recovery windows overlaps on a non-empty reopened interval and their desired-crane sum exceeds effective capacity on at least one intersecting resource segment

#### Scenario: Structural predicate remains non-solving
- **WHEN** the structural predicate passes
- **THEN** its result contains only the raw vessel IDs, overlap interval, desired integer sum, and effective integer capacity, with no scheduling or feasibility conclusion

### Requirement: Snapshot display anchor is outside hash identity
`scenario_start_at` SHALL be a UTC display anchor only, and all business timestamps SHALL use integer `RelativeMinute` values from scenario minute zero. `planning_horizon_minutes` SHALL represent a duration anchored at the resolved port-reopening minute rather than an absolute endpoint; therefore the final in-scope minute boundary SHALL be `closure_minutes + planning_horizon_minutes`. `snapshot_hash` SHALL exclude both `scenario_start_at` and `snapshot_hash` itself, while `planning_horizon_minutes`, resolved overrides, the corrected compiled calendars, and `snapshot_schema_version` SHALL participate in identity.

#### Scenario: Display anchor does not affect hash
- **WHEN** two otherwise identical normalized snapshots differ only in `scenario_start_at`
- **THEN** they receive the same `snapshot_hash`

#### Scenario: Planning duration is anchored at reopening
- **WHEN** two snapshots use the same 4320-minute planning duration but different closure durations
- **THEN** each compiled endpoint equals its own reopening minute plus 4320 and the corrected calendar payloads produce distinct hashes

#### Scenario: Business field changes hash
- **WHEN** any included scenario, override, resource, vessel, cargo, rate, cost, planning-duration, schema-version, or compiled-calendar field changes
- **THEN** the recomputed `snapshot_hash` differs from the original golden value

