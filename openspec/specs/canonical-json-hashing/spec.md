# canonical-json-hashing Specification

## Purpose
TBD - created by archiving change module-01-scenario-data. Update Purpose after archive.
## Requirements
### Requirement: Canonical JSON hashing has one implementation
Module 01 SHALL provide the only project implementation of `canonical_json_sha256(value)`. Module 02 and later consumers MUST import this function rather than duplicate its normalization or SHA-256 logic.

#### Scenario: Consumer uses the Module 01 function
- **WHEN** a later module needs a policy, plan, or metrics hash
- **THEN** it can call the published Module 01 canonical function without importing Module 01 internals or implementing another serializer

### Requirement: Canonical JSON serialization is deterministic
The function SHALL recursively normalize strings to Unicode NFC, sort normalized object keys by Unicode code point, serialize UTF-8 JSON without whitespace, preserve already-normalized array order, accept JSON null/boolean/integer primitives, reject floats including NaN and Infinity, and emit a 64-character lowercase SHA-256 hexadecimal digest. Key collisions introduced by NFC normalization and unsupported values MUST fail with `VALIDATION_ERROR` rather than silently discard data.

#### Scenario: Equivalent object order hashes identically
- **WHEN** two JSON objects contain the same normalized members in different insertion orders
- **THEN** their canonical bytes and SHA-256 digests are identical

#### Scenario: Unicode equivalents hash identically
- **WHEN** two strings differ only by canonically equivalent Unicode composition
- **THEN** their canonical SHA-256 digests are identical

#### Scenario: Integer and boolean values remain distinct
- **WHEN** otherwise equal payloads use integer `1` and boolean `true`
- **THEN** their canonical encodings and hashes are distinct

#### Scenario: Float is rejected
- **WHEN** the input contains a finite float, NaN, or Infinity at any depth
- **THEN** canonicalization raises `VALIDATION_ERROR` without producing a digest

#### Scenario: Normalized key collision is rejected
- **WHEN** two distinct input keys normalize to the same NFC key
- **THEN** canonicalization raises `VALIDATION_ERROR`

### Requirement: Snapshot hashing excludes only declared non-identity fields
Module 01 SHALL calculate `snapshot_hash` by canonicalizing the normalized snapshot after removing exactly `snapshot_hash` and `scenario_start_at`. Natural-language presentation text or runtime timestamps MUST NOT be introduced into the hash payload. All remaining contracted snapshot fields, including desired soft-demand and original-plan fields, MUST participate.

#### Scenario: Golden snapshot digest is reproducible
- **WHEN** the fixed golden snapshot fixture is canonicalized on repeated runs
- **THEN** its canonical JSON bytes and expected SHA-256 digest match exactly

#### Scenario: Soft-demand field participates in identity
- **WHEN** only a vessel desired window or desired crane count changes
- **THEN** `snapshot_hash` changes even though the field is excluded from scheduling semantics

