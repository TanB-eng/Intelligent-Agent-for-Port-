## MODIFIED Requirements

### Requirement: Module 06 composes the existing negotiation and report mounts
Module 08 SHALL be the only final route-descriptor provider for `/negotiation` and `/reports`, SHALL wrap the exported Module 06 negotiation/report views with typed reliability state, SHALL preserve Module 04/05/06 component and business-type ownership without reconstructing an unpublished workspace, and SHALL preserve the existing stable paths, shell navigation, mounted-state truth, concession/report semantics, and Module 06 behavior when the reliability shell is rolled back.

#### Scenario: Frontend discovery runs with Module 08
- **WHEN** production route descriptors are discovered
- **THEN** each existing mount/path has exactly one Module 08 composition descriptor and no duplicate Module 06 provider

#### Scenario: Earlier views are rendered inside the composition
- **WHEN** a first-round-only or complete two-round run is opened
- **THEN** the same Module 05/06 response, concession, selection, outcome, replay, infeasible, and report content remains visible inside the reliability shell without fabricated Module 04 candidate data

#### Scenario: Reliability shell is rolled back
- **WHEN** Module 08 descriptors are removed and Module 06 descriptors are restored as one rollback unit
- **THEN** the stable paths render the pre-Module-08 Module 06 pages with no stored-data migration or business-view change
