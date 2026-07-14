## Context

Module 00 has been verified and archived, leaving a typed platform/error foundation but no business data. Modules 02, 03, 04, 07, and 09 all depend on an immutable scenario contract, so Module 01 must establish one versioned JSON source of truth before any engine or API behavior is built. The authoritative inputs are `方案/docs/contracts/前后端对接文档.md` section 3 version 1.1, the Module 01 charter, D-025, D-026, and D-030.

The design must preserve a hard boundary: this module loads, validates, freezes, normalizes, and hashes data. It does not schedule work, calculate feasibility/delay/cost, detect solved conflicts, or assign infeasible/scarcity meaning.

## Goals / Non-Goals

**Goals:**

- Provide strict immutable models for all section 3 fields, including complete original plans and scenario-side soft-demand inputs.
- Load three presets and thirty regression scenarios in stable order from versioned synthetic JSON.
- Compile the three confirmed overrides into complete berth and crane calendars.
- Publish a narrow typed `ScenarioService` and one canonical JSON SHA-256 implementation.
- Lock the contract with unit, integration, golden-hash, and cumulative smoke tests.

**Non-Goals:**

- No HTTP route, database table, SQL repository, frontend component, or run creation.
- No FCFS, scheduling, simulation, feasibility, delay, cost, conflict-result, infeasible, or scarcity behavior.
- No placeholder import or callback into Module 02.
- No live AIS, weather, TOS, or external-network data source.

## Decisions

### 1. Source definitions are separate from public frozen snapshots

JSON files deserialize into a module-internal strict `ScenarioDefinition` containing summary metadata, the fixed UTC display anchor, planning horizon, base calendars, entities, costs, and defaults. `ScenarioService` exposes only contracted summaries and frozen `ScenarioSnapshot` values. Source models and all public models forbid extra fields.

Alternative considered: store ready-made snapshots in JSON. Rejected because confirmed overrides must be compiled consistently and raw/base calendars must remain distinguishable from effective frozen calendars.

### 2. ScenarioService is eager, deterministic, and transport-neutral

The service validates the entire catalog at construction so malformed repository data fails before a run can start. Its public surface is:

- `list_scenarios() -> tuple[ScenarioSummary, ...]`, sorted by `scenario_id`;
- `get_scenario(scenario_id: EntityId) -> ScenarioSnapshot`, frozen with default overrides;
- `freeze_snapshot(scenario_id: EntityId, overrides: ScenarioOverrides) -> ScenarioSnapshot`.

Unknown IDs raise a domain error with `code="NOT_FOUND"`; invalid files or overrides raise a domain error with `code="VALIDATION_ERROR"` and safe field-path details. These are Module 00-compatible service errors for Module 03 to map later; Module 01 registers no router.

Alternative considered: return `None` or HTTP exceptions. Rejected because consumers need an explicit typed failure boundary and transport ownership belongs to Module 03.

### 3. Immutable public arrays use tuples internally

Pydantic v2 models use strict validation, `extra="forbid"`, frozen instances, and tuples for nested collections. JSON serialization still produces contract arrays. Validators sort entity collections by ID, deduplicate/sort only `closed_berth_ids` and `compatible_vessel_ids`, and preserve cargo/business sequence semantics.

Alternative considered: frozen models containing mutable lists. Rejected because model-level freezing alone would not protect nested collections.

### 4. Override compilation is pointwise calendar composition

Base calendars first pass a shared exact-coverage validator. Freezing collects every base boundary plus minute 0, closure, and 4320; it evaluates each resulting half-open segment and applies:

```text
effective_berth(t) = 0 if t < closure or berth is explicitly closed
                      else base_berth(t)

effective_cranes(t) = 0 if t < closure
                      else min(base_cranes(t), confirmed_available_cranes)
```

Null values resolve to scenario defaults before composition. Adjacent equal-capacity segments are coalesced and the output is revalidated for exact coverage.

Alternative considered: mutate source calendars in place. Rejected because it would make repeated freezes order-dependent and violate immutable source truth.

### 5. Structural pressure is a raw-data predicate, not a solver

`desired_recovery_window` and `desired_crane_count` remain serialized snapshot fields but are never passed to a scheduling function in this module. The competition fixture test computes only half-open interval intersection, intersects it with reopened crane-calendar segments, and compares two integer desired counts with the segment's integer capacity. Passing the predicate proves only that competing soft demand is present.

The helper/test result, if represented, contains raw vessel IDs, overlap bounds, summed demand, and capacity only. It has no feasible/infeasible/scarcity field and imports nothing from Module 02.

Alternative considered: derive demand from workload, crane rate, or cargo deadlines. Rejected because that would embed scheduling/capacity reasoning owned by Module 02. Treating `max_crane_count` as requested demand was also rejected because it changes the contracted meaning of a hard upper bound.

### 6. Original plan is stored, not derived

Each vessel directly stores original berth, start, end, and crane count. Cross-field validation checks references and increasing/bounded integers but does not replay or prove the original schedule. This keeps the pre-event reference self-contained for later D-013 metrics without importing Module 02 formulas.

Alternative considered: derive `original_end_minute` from workload and crane rate. Rejected because storing the approved source value is simpler and avoids duplicating an engine duration formula in Module 01.

### 7. Canonicalization operates on validated JSON primitives

`canonical_json_sha256` accepts normalized JSON-compatible primitives. It distinguishes booleans from integers, rejects every float and unsupported object, NFC-normalizes strings and keys, rejects normalization-induced key collisions, sorts object keys by code point, preserves array order, emits compact UTF-8 JSON, and hashes those bytes. Set semantics are handled by explicit model validators before canonicalization, not guessed by the generic function.

Snapshot hashing serializes the normalized model and removes exactly `snapshot_hash` and `scenario_start_at`. The display anchor remains in the returned snapshot but changing it cannot alter identity. Module 02 imports this public function for downstream hashes.

Alternative considered: rely on `json.dumps(sort_keys=True)` alone. Rejected because it does not enforce NFC, float rejection, normalized-key collision handling, or field-specific set normalization.

### 8. Data set is explicit and reviewable

`server/data/scenarios/` contains one JSON file per scenario plus a README documenting that all values are synthetic and describing IDs/versions. The three presets are named stable fixtures; thirty regression files cover boundary combinations without asserting solver outcomes. Tests enumerate the directory and require the exact 33-file catalog.

Alternative considered: generate regression scenarios dynamically during tests. Rejected because later modules need versioned, hashable scenario inputs shared across runs and evaluations.

## Risks / Trade-offs

- [Thirty hand-authored regression files can drift or duplicate coverage] → Validate every file eagerly, require unique IDs/versions, and document each fixture's structural purpose without solver labels.
- [A field accidentally gains set semantics without canonical normalization] → Keep the closed list of unordered ID fields in the contract and add field-specific ordering tests.
- [Deep immutability differs between Python objects and JSON arrays] → Use tuples internally and assert serialized arrays plus failed nested mutation attempts.
- [Calendar composition creates redundant or missing segments] → Use one boundary-sweep helper, coalesce equal neighbors, and rerun the exact-coverage validator on every output.
- [Soft-demand data is mistaken for an engine constraint] → Name it `desired_*`, document the non-solving boundary in models/spec/tests, and prohibit Module 02 imports in Module 01 dependency tests.
- [Hash rules drift when later hashes are added] → Publish one function, lock canonical bytes and digest with a golden fixture, and require consumers to import it.

## Migration Plan

This is a new module with no persisted scenario table or production data migration. Implementation adds versioned files and pure service/model code, runs focused tests, then the full existing cumulative smoke suite. Rollback removes only Module 01-owned source/data/tests and reverts the section 3 contract/docs; no database conversion is required.

## Open Questions

None. The seven charter and contract gaps, original-end representation, override compilation, hash exclusions, unordered fields, service return/error semantics, and cargo deadline rules were explicitly approved before this design was generated.
