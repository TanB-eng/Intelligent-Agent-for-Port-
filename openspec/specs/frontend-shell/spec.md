# frontend-shell Specification

## Purpose
TBD - created by archiving change module-00-project-setup. Update Purpose after archive.
## Requirements
### Requirement: Stable public frontend mount paths
The application shell SHALL expose exactly four stable public mounts: `/scenarios`, `/overview`, `/negotiation`, and `/reports`, with the mount identifiers and navigation labels defined by the platform contract.

#### Scenario: No business feature is mounted
- **WHEN** the Module 00 frontend starts without later feature descriptors
- **THEN** all four URLs are navigable and render their corresponding empty fallback shells

### Requirement: Convention-based frontend descriptor discovery
The frontend SHALL discover `routeDescriptors` from `web/src/features/<module_key>/routes.tsx` with `import.meta.glob` and SHALL load them by `moduleId`, `routeId`, and normalized file path.

#### Scenario: A conforming feature supplies a mount
- **WHEN** a discovered descriptor has a unique identifier and a path matching its declared mount
- **THEN** its component replaces the fallback at that mount without modifying the application entry or fixed route table

### Requirement: Frontend descriptor conflicts fail closed
The frontend SHALL reject duplicate route identifiers, multiple business descriptors for the same mount/path, and mount/path mismatches instead of selecting a winner by load order.

#### Scenario: Duplicate mount provider
- **WHEN** two feature descriptors target the same mount and path
- **THEN** frontend startup or build fails with both descriptor identities

#### Scenario: Mount and path disagree
- **WHEN** a descriptor declares a path that does not match its closed-set `mountId`
- **THEN** frontend startup or build fails before rendering the application

### Requirement: Application shell remains business-neutral
The Module 00 shell SHALL provide navigation, error-boundary behavior, mount fallbacks, and registration infrastructure without hard-coded scenario values, metrics, schedules, agent output, or other business data.

#### Scenario: Fallback pages render
- **WHEN** Vitest renders every Module 00 fallback page
- **THEN** the pages contain only neutral placeholder/navigation content and no simulated business number
