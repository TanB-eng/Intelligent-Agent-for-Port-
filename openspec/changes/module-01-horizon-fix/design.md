## Context

The archived Module 01 implementation validates source berth/crane calendars over `[0,4320)` and passes `planning_horizon_minutes` directly to calendar compilation. For a positive closure, that makes the frozen calendar end at minute 4320 and leaves fewer than 4320 minutes after reopening, contradicting the product/architecture phrase “港口重开后72小时”. No D-031 is present in the current `decisions.md`, so this fix uses the user-approved fallback: the planning-range anchor is port reopening.

The fix reopens only Module 01 through `module-01-horizon-fix`. Module 02 may consume corrected snapshots later, but this change cannot edit Module 02 files or introduce solver semantics.

## Goals / Non-Goals

**Goals:**

- Make the frozen calendar endpoint equal resolved closure plus the 4320-minute planning duration.
- Preserve source scenario JSON and its base-calendar validation contract.
- Document the field semantics and increment the Module 01 source/snapshot schema version to 1.2.
- Update Module 01 tests and golden hashes so the correction is deterministic and regression-locked.

**Non-Goals:**

- No scheduler, feasibility, scarcity, delay, cost, policy, plan, or metrics changes.
- No edits to Module 02 or any other module implementation/tests.
- No change to closure override bounds, entity contracts, cargo rules, canonical JSON encoding, or hash exclusions.
- No HTTP or database change.

## Decisions

### 1. Separate planning duration from effective endpoint

`planning_horizon_minutes` remains the integer duration 4320. `freeze_snapshot` resolves the closure override first and computes one local endpoint:

```text
snapshot_end_minute = resolved_closure_minutes + planning_horizon_minutes
```

Both berth and crane compilation use this endpoint. Relative minutes remain measured from scenario minute zero; only the planning-duration anchor is clarified.

Alternative considered: change `planning_horizon_minutes` itself to 4800/4920 per scenario. Rejected because the public field is a stable duration and scenario-specific closure already exists in `overrides`.

### 2. Keep source JSON unchanged and extend the terminal base segment

Source definitions continue to require complete base calendars over `[0,4320)`. During freezing, `compile_capacity_calendar` treats the last base interval's capacity as continuing through `snapshot_end_minute`; it then applies closure zeroing, full-horizon closed berths, and crane ceilings, and finally coalesces/revalidates the compiled result.

Alternative considered: edit all 33 scenario JSON calendars to different closure-dependent endpoints. Rejected because it duplicates override-derived state in source data, expands the approved fix scope, and would require a different raw-calendar contract.

### 3. Version the snapshot identity break explicitly

Contract section 3 Source Contract Version and generated `snapshot_schema_version` advance from 1.1 to 1.2. The longer calendars and schema-version field remain in the snapshot hash payload, so existing golden hashes are intentionally replaced rather than preserved.

Alternative considered: keep schema version 1.1 and update hashes silently. Rejected because consumers could not distinguish the old shortened-horizon snapshot shape from the corrected one.

### 4. Test the formula, not fixed scenario accidents

Unit tests cover closure 0 and positive closures, exact endpoint coverage, terminal capacity carry-forward, closed berths, capacity caps, and source immutability. Integration/smoke tests assert each preset endpoint with `closure + planning_horizon`. Hash tests pin the corrected golden snapshot and prove display-anchor exclusion still holds.

Alternative considered: update only one expected end minute. Rejected because it would not protect the shared endpoint formula or the terminal-extension behavior.

## Risks / Trade-offs

- [All positive-closure snapshot hashes change] → Increment `snapshot_schema_version` to 1.2 and update only Module 01 golden fixtures in this change.
- [Carrying terminal capacity could conceal a malformed source tail] → Continue strict source coverage validation through minute 4320 and extend only the already-validated final interval.
- [Tests could accidentally assert Module 02 feasibility] → Limit assertions to calendar endpoints, capacities, immutability, schema version, and hashes.
- [Contract wording could confuse absolute and relative time] → State separately that RelativeMinute starts at scenario minute zero while the planning duration is anchored at reopening.

## Migration Plan

Apply with tests first, update contract section 3 to Source Contract Version 1.2, update Module 01 implementation/tests and golden hashes, run Module 01 unit/integration plus cumulative smoke, and perform a boundary diff. No persisted database migration exists; rollback restores schema version 1.1, the old endpoint calculation, and the prior golden hashes.

## Open Questions

None. D-031 is absent, and the user supplied the authoritative fallback semantics for this fix.
