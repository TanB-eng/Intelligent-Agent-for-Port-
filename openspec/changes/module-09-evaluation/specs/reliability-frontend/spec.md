## MODIFIED Requirements

### Requirement: Reliability shell composes existing business views at stable mounts
Module 08 SHALL remain the unique descriptor provider for `/negotiation` and SHALL continue to own/export its reliability negotiation/report views. Module 09 SHALL become the unique descriptor provider for `/reports`, SHALL directly compose the exported Module 08 report view with the evaluation overview, and SHALL preserve stable paths, shell navigation, mounted-state truth, and Module 05/06/08 business/reliability view ownership.

#### Scenario: Frontend discovery runs with Module 09
- **WHEN** production descriptors are discovered
- **THEN** `/negotiation` has exactly one Module 08 descriptor, `/reports` has exactly one Module 09 descriptor, and no Module 06/08 report duplicate exists

#### Scenario: Existing two-round result is displayed
- **WHEN** a completed concession-assisted, infeasible, paused, failed, or replay run is opened at `/reports`
- **THEN** all existing Module 08-composed reliability and Module 06 business content remains visible unchanged alongside the evaluation overview rather than being copied or reinterpreted

#### Scenario: Module 09 is rolled back
- **WHEN** the descriptor handoff is reverted as one atomic unit
- **THEN** Module 08 can restore its prior `/reports` descriptor without changing the exported report view or stored run data
