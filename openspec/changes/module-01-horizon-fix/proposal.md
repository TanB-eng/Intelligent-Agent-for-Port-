## Why

Module 01 currently treats `planning_horizon_minutes=4320` as an absolute endpoint from scenario minute zero, which shortens the usable recovery horizon by the closure duration. The approved correction defines the 4320 minutes as a duration anchored at port reopening, so every frozen resource calendar must extend through `closure_minutes + 4320`.

## What Changes

- **BREAKING**: redefine the frozen snapshot calendar endpoint as `closure_minutes + planning_horizon_minutes` while keeping `planning_horizon_minutes=4320` as the post-reopening duration.
- Extend compiled berth and crane calendars from minute zero through that endpoint, preserving the closure segment and carrying the final declared base capacity through the added tail before override caps/closures are applied.
- Document the reopening anchor and endpoint formula in the Module 01 charter and contract section 3; increment the section source-contract version and `snapshot_schema_version` from 1.1 to 1.2.
- Update only Module 01 unit/integration/smoke assertions and golden snapshot hashes affected by the longer calendars and schema version.
- Do not modify Module 02 files or add scheduling, feasibility, scarcity, delay, or cost semantics.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `scenario-snapshot`: Correct override compilation and planning-horizon semantics so effective resource calendars cover the closure plus 4320 post-reopening minutes.

## Impact

- Implementation scope is limited to `server/app/modules/scenario_data/`, Module 01-owned tests, `方案/docs/modules/01-scenario-data.md`, contract section 3, and this OpenSpec change.
- Existing source scenario JSON remains unchanged: base calendars still validate over their declared 4320-minute duration, and compilation extends the terminal base interval to the resolved snapshot endpoint.
- Snapshot hashes for scenarios with the corrected schema/calendar payload will change deterministically; Module 01 golden values must be regenerated and locked.
- There is no active D-031 in `decisions.md`; this change uses the user-approved fallback rule: the planning-range anchor is the port reopening time.
