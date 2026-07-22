## ADDED Requirements

### Requirement: CandidateService publishes a side-effect-free persisted reference lookup
Module 04 SHALL add `CandidateService.get_reference_set(reference_preference_set_id)` as a read-only delegation to its private repository, SHALL return the complete persisted `ReferencePreferenceSet` when present and explicit `None` when missing, and SHALL NOT construct a default value, write storage, mutate cache state, append an event, or alter any existing service method signature or behavior.

#### Scenario: Persisted reference exists
- **WHEN** a consumer requests an existing reference preference set ID
- **THEN** the service returns the exact persisted public value with zero mutation

#### Scenario: Persisted reference is missing
- **WHEN** a consumer requests an unknown reference preference set ID
- **THEN** the service returns `None` with zero mutation and without fabricating a reference

### Requirement: Reference lookup does not expose Module 04 internals
Consumers SHALL use the public `CandidateService` method and SHALL NOT receive or access Module 04 repository, row model, session, cache, or table authority.

#### Scenario: Module 06 validates an injected reference
- **WHEN** Module 06 checks an evaluation-provided reference before graph construction
- **THEN** it compares against the public lookup result and any missing or unequal value fails before candidate, response, concession, selection, or event mutation
