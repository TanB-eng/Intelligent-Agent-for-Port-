## Context

Module 02's test-only regression harness already accepts a parsed mapping or manifest path and delegates snapshots through a caller-provided loader. Its integration test currently couples “the harness does not require the official manifest” to “the official manifest path does not exist.” D-031 assigns that path to Module 01, and D-036 requires Module 02 to validate it once enrichment publishes it, so the repository-path absence assertion is temporary state presented as a permanent invariant.

The current workspace also contains an independent, untracked `module-01-scenario-enrichment` planning change. This fix must neither modify nor absorb that change.

## Goals / Non-Goals

**Goals:**

- Prove harness independence with a parsed payload and an isolated temporary target directory.
- Exercise the full official manifest and real scenario corpus automatically once they exist.
- Make the pre-enrichment state visible as one intentional skip instead of a failure.
- Keep the fix limited to Module 02 integration test files and OpenSpec metadata.

**Non-Goals:**

- Changing `regression_harness.py`, production engine behavior, public contracts, versions, hashes, scenario JSON, or the Module 01-owned manifest.
- Creating fallback scenario data or weakening any D-031/D-036 intent rule.
- Implementing or archiving before the corresponding user approval gates.

## Decisions

### 1. Isolate the no-manifest proof with `tmp_path`

The existing independence test will receive `tmp_path`, create an empty target directory below it, run `run_manifest` with the existing parsed payload and `harness_snapshots` loader, then assert that the directory still contains no files. It will not inspect the repository manifest path. This tests the behavior Module 02 owns rather than Module 01's current delivery state.

Mocking filesystem calls was rejected because the harness is already test-only code and the requested guarantee is observable non-creation in a real isolated directory.

### 2. Make official-corpus validation conditional and exhaustive

A separate test will use the existing `repository_manifest_path` fixture. If the path is absent it will call `pytest.skip` with `pending module-01-scenario-enrichment`. If present, it will construct `ScenarioService(repository_manifest_path.parent)`, load the manifest through `load_manifest`, and pass `service.get_scenario` to `run_manifest`.

The assertions will compare outcome IDs/counts with the complete parsed manifest and require the observed intent set to equal all four closed values. The test will reuse harness validation rather than duplicate scheduling or intent rules.

### 3. Preserve the two approval gates

This proposal stops before test edits. After implementation approval, the fix will modify tests, run Module 02 and cumulative smoke verification, and commit at a clean boundary. It will then stop again before spec sync or archive until the user explicitly approves archival.

## Risks / Trade-offs

- **[The official-corpus path remains unexecuted before enrichment]** -> Existing local four-intent tests continue to exercise harness semantics; the new skip makes the deferred dependency explicit.
- **[Real manifest data later violates D-036]** -> The conditional test fails on the complete corpus, correctly blocking enrichment acceptance instead of hiding the mismatch.
- **[Concurrent Module 01 planning files are accidentally included]** -> Use explicit change selection and boundary checks; do not stage or modify `module-01-scenario-enrichment`.

## Migration Plan

No runtime migration exists. Apply the two test edits, verify the current absent-manifest run reports one skip, run cumulative smoke, and commit only the approved fix paths. Rollback is removal of that test-only commit.

## Open Questions

None.
