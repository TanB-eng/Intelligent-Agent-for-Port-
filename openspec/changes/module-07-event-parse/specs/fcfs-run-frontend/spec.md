## MODIFIED Requirements

### Requirement: Descriptor-owned Module 03 routes
The frontend SHALL keep Module 03 as owner of `ScenarioConsole` and the `port-overview` descriptor at `/overview`, SHALL transfer the unique `scenario-console` descriptor at `/scenarios` to Module 07 for static composition, and SHALL use globally unique IDs with no application-shell edits or duplicate mount.

#### Scenario: Composed module routes are discovered
- **WHEN** the frontend registry loads production feature descriptors after Module 07 is installed
- **THEN** Module 07 uniquely replaces the `/scenarios` fallback with the composed Module 03 console plus event extension, Module 03 uniquely replaces `/overview`, and all other mounts remain unchanged

#### Scenario: Descriptor conflict exists
- **WHEN** Module 03 and Module 07 both register `/scenarios`, or any other duplicate route or mount is introduced
- **THEN** the existing Module 00 registry fails the build/startup rather than choosing by load order

#### Scenario: Module 07 is rolled back
- **WHEN** the Module 07 feature/descriptor is removed before release
- **THEN** restoring the Module 03 `/scenarios` descriptor returns the original console without changing its form, API, or `/overview` behavior

## ADDED Requirements

### Requirement: Scenario console event extension port
Module 03's `ScenarioConsole` SHALL accept an optional `ScenarioConsoleEventExtension` renderer with the exact contract-version-1.5 props: current scenario ID/template, current draft overrides, and an atomic `applyDraftOverrides(next)` callback; Module 03 MUST NOT import Module 07 or grant the extension direct run submission.

#### Scenario: Event extension is composed
- **WHEN** Module 07 renders the console with a conforming event extension
- **THEN** the extension receives only the published context and can request draft application without accessing Module 03 internal state, client, or run POST command

#### Scenario: Suggested overrides are applied
- **WHEN** the extension invokes `applyDraftOverrides(next)` with contract-valid values
- **THEN** Module 03 replaces the complete current draft and invalidates its prior confirmation atomically

#### Scenario: No extension is supplied
- **WHEN** `ScenarioConsole` renders without an event extension during focused Module 03 tests or rollback
- **THEN** the existing catalog, form, confirmation, FCFS run submission, polling, and overview navigation behavior remains unchanged

#### Scenario: Scenario changes
- **WHEN** the console selects another scenario
- **THEN** Module 03 refreshes the extension context, resets the draft to that scenario's API values, and invalidates the prior confirmation without importing or calling Module 07 internals

