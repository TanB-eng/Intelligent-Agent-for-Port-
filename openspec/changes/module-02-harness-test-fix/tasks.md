## 1. Approval and Recovery Gates

- [x] 1.1 Confirm the user has explicitly approved `/opsx:apply module-02-harness-test-fix`; do not modify integration tests before that approval.
- [x] 1.2 Record the implementation start commit and preserve the active `module-01-scenario-enrichment` planning directory plus the pre-existing dirty-worktree exclusions; confirm the official manifest's current presence or absence without modifying it.

## 2. Test-Only Harness Acceptance Fix

- [x] 2.1 Update `test_module_02_does_not_require_or_create_repository_manifest` to use `tmp_path`, run the unchanged harness from a parsed payload, assert its isolated target directory remains empty, and remove every assertion about the official repository path being absent.
- [x] 2.2 Add a conditional official-corpus test that skips with `pending module-01-scenario-enrichment` when the sidecar is absent and, when present, loads the complete manifest, resolves real snapshots with `ScenarioService`, runs every entry through the unchanged harness, and asserts all four closed intents are covered.
- [x] 2.3 Run the focused regression-harness integration tests; in the current pre-enrichment state require the new official-corpus test to report skipped rather than failed.

## 3. Verification and Commit

- [x] 3.1 Run all Module 02 unit and integration tests and require zero failures.
- [x] 3.2 Run the complete cumulative backend smoke suite and require zero failures.
- [x] 3.3 Run a boundary diff and require implementation changes to remain under `tests/integration/deterministic_engine/`; explicitly require no diff in `regression_harness.py`, production code, scenario data, or the Module 01 enrichment change.
- [x] 3.4 Commit the verified test-only fix with `module-02-harness-test-fix` in the commit message.

## 4. Separate Archive Approval Gate

- [x] 4.1 Report implementation/test/boundary evidence and stop until the user explicitly approves spec sync and archive.
- [ ] 4.2 After archive approval, strictly validate the change, sync the modified `deterministic-scheduling` capability spec, archive `module-02-harness-test-fix`, and commit only the resulting OpenSpec metadata.
