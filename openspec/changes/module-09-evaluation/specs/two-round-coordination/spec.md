## ADDED Requirements

### Requirement: Complete runtime accepts an optional archived evaluation reference
Module 06 SHALL extend its public runtime with optional `reference` and `repeat_index=0` parameters. When no reference is supplied, the runtime MUST execute its pre-change `collect_and_validate(..., repeat_index=0)` path with byte-for-byte identical model calls, identifiers, events, persistence, results, and ordering. When supplied, it SHALL validate and reuse that persisted reference without another proposal call.

#### Scenario: Existing caller omits evaluation parameters
- **WHEN** Module 05/06/08 ordinary execution calls the runtime with its previous arguments
- **THEN** the resulting structured model requests, public records, events, terminal result, and serialized read bundle are byte-for-byte identical to the pre-change scripted fixture

#### Scenario: Module 09 injects a valid reference
- **WHEN** the reference scenario, snapshot hashes, proposal run IDs, persisted value, and repeat index all match the evaluation context
- **THEN** Module 06 uses it for candidate generation and strict scoring without collecting proposals again

#### Scenario: Injected context is inconsistent
- **WHEN** scenario, snapshot hash, proposal run ownership, persisted reference, or repeat index differs
- **THEN** Module 06 fails before any candidate, response, concession, selection, or event mutation

### Requirement: Evaluation reference injection cannot change coordination semantics
The optional input SHALL change only reference acquisition and SHALL NOT change candidate enumeration or truncation, response collection, two-round limits, concession validation, empty-set checks, fallback ordering, replay, finalization, or Module 02 hashes.

#### Scenario: Injected and collected references are equal
- **WHEN** two fake-model executions use the same persisted reference and all later scripted responses are identical
- **THEN** their candidate lineage, coordination records, terminal result, and policy/plan/metrics hashes are identical
