## Why

The current Module 02 integration test proves manifest independence by asserting that Module 01's official sidecar path does not exist. That assertion becomes invalid as soon as the approved `module-01-scenario-enrichment` change publishes the manifest, even though the test-only harness behavior remains correct.

## What Changes

- Replace the repository-path absence assertion with a `tmp_path` isolation test that runs the harness from a parsed payload and proves it creates no files in the target directory.
- Add a conditional integration test that skips with `pending module-01-scenario-enrichment` while the official manifest is absent, and otherwise loads the official manifest and validates every real scenario across all four closed intents.
- Keep `regression_harness.py`, production code, scenario JSON, and the Module 01-owned manifest unchanged.
- Require the complete Module 02 test suite and cumulative backend smoke suite to pass, with the conditional test reported as skipped before enrichment rather than failed.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `deterministic-scheduling`: Clarify the test acceptance behavior for the Module 01-owned sidecar before and after scenario enrichment without changing harness semantics.

## Impact

- Implementation scope is limited to test files under `tests/integration/deterministic_engine/`.
- No public API, engine version, metrics version, hash, production dependency, scenario data, or migration changes.
- The fix removes a false failure that would otherwise block the already-approved Module 01 enrichment handoff.
