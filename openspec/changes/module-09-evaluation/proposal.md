## Why

Modules 00–08 can produce deterministic FCFS and reliable multi-agent runs, but the product still lacks the controlled experiment needed to compare FCFS, single-agent, and multi-agent coordination under one frozen scenario and one reference preference set. Module 09 must add a cost-gated, traceable evaluation pipeline that reports only preregistered descriptive statistics and never turns unconfirmed or unavailable real-model work into claimed evidence.

## What Changes

- Add a strict seven-action preference scorer, a one-call single-agent selection arm with three read-only post-evaluations, and a three-arm runner that freezes one snapshot and one `ReferencePreferenceSet` per `(scenario, repeat)`.
- Execute and archive exactly `10 × (FCFS 1 + single-agent 3 + multi-agent 3) = 70` distinct strategy runs; reuse each scenario's deterministic FCFS execution for three repeat-specific scoring observations without inflating the run count.
- Add a local-only CLI with a two-task concurrency limit, a preflight model-call/cost upper bound, and an absolute rule that real models are never constructed or called without `--confirm-cost`.
- Make the local CLI directly executable without injected test factories: after cost confirmation it loads the repository-root ignored `.env`, constructs the existing OpenAI-compatible client and an explicit Module 09 production runner, then owns the complete batch/report/audit lifecycle.
- Add a zero-cost fake-model full flow, scoring golden cases, source-hash fault injection, and cumulative smoke coverage before any real-model task.
- Add Module 09-owned `evaluation_runs`, `evaluation_results`, and report records through the existing app.db gateway, while all run/candidate/negotiation/concession/checkpoint writes remain with their existing owners.
- Add `GET /api/v1/evaluations/latest` and an evaluation report view containing medians, n=3 display-only IQRs, within-scenario paired deltas, model/cost audit, and the automatically derived preregistered claim; add no remote evaluation-start API and no p-value field.
- Add the real-model short-window run and business-value ablation as non-CI tasks that require `LLM_API_KEY`; missing credentials produce an explicit skipped/not-run record and no claimed real result.
- Add D-046's approved narrow compatibility edges: Module 03 local `EvaluationRunPort`, optional Module 06 reference/repeat injection, additive Module 08 reliable evaluation entry, and static `/reports` descriptor handoff to Module 09 by composing the existing Module 08 report view.
- Add D-046's approved Module 04 addendum: a side-effect-free `CandidateService.get_reference_set(id)` read returning the persisted value or explicit `None`, used by Module 06 before any injected-reference downstream write.
- Preserve all existing HTTP active-slot behavior, five Module 03 APIs, Module 06 default bytes, Module 08 `__call__`/router signatures, engine rules, candidate rules, consensus rules, reliability rules, hashes, dependencies, and lockfiles.

## Capabilities

### New Capabilities

- `three-arm-evaluation-runner`: Same-source FCFS, single-agent, and multi-agent orchestration, 70-run archive, sample pairing, concurrency, and partial-failure rules.
- `strict-preference-scoring`: Seven-action strict retention semantics, N/A handling, concession/override exclusions, and exact integer ratio scoring.
- `evaluation-cost-audit`: CLI preflight, confirmation gate, fake/real model separation, model/cost/version audit, and credential-dependent real execution.
- `evaluation-statistics-report`: Median, display-only IQR, paired deltas, preregistered non-inferiority/coordination judgments, traceable report persistence, and no-p-value discipline.
- `evaluation-report-api`: Read-only latest-completed evaluation API with closed response and 404 behavior.
- `evaluation-report-frontend`: Evaluation overview at `/reports`, direct composition of the existing reliability report, and provenance-safe metric/claim presentation.
- `real-model-evaluation-ablation`: Short-window real-model evaluation and neutral/disabled-proposal business-value ablation, kept separate from CI fake-model sensitivity evidence.

### Modified Capabilities

- `run-lifecycle-persistence`: Publish the local-only `EvaluationRunPort` without weakening the HTTP single-active-run invariant or transferring run-table ownership.
- `structured-agent-proposals`: Publish one read-only persisted-reference lookup without exposing Module 04 repository, row, session, or mutation authority.
- `two-round-coordination`: Accept optional persisted reference/repeat inputs while leaving the no-input runtime path byte-for-byte compatible.
- `reliable-run-checkpointing`: Add a local reliable evaluation method that forwards same-source context while preserving the existing executor and router entry points.
- `reliability-frontend`: Transfer only the `/reports` descriptor to Module 09 while retaining and composing the Module 08 report view and keeping `/negotiation` unchanged.

## Impact

- New implementation remains inside Module 09's six owned directories: `server/app/modules/evaluation/`, `web/src/features/evaluation/`, and the four evaluation test/artifact directories.
- Approved Module 03 edges are limited to `service.py`, `writer.py`, their named unit tests, and `test_run_api.py`; no Module 03 schema/model/router/worker/API change.
- Approved Module 04 addendum is limited to `candidate_service.py` and `test_candidate_service.py`; the method is read-only, returns explicit `None` when missing, and preserves all existing service behavior.
- Approved Module 06 edges are limited to `runtime.py` and `test_runtime.py`; omitted optional parameters retain current behavior.
- Approved Module 08 backend edges are limited to `runner.py`, package exports, and `test_runner.py`; `reliability/router.py` and `test_router.py` are explicitly excluded.
- Approved Module 08 frontend edges are limited to `routes.tsx` and `routes.test.tsx` for atomic descriptor handoff; existing report components remain owned by Module 08.
- The approved Playwright add-only edge is exactly `web/tests/smoke/evaluation/evaluation.spec.ts`; no Playwright configuration or existing browser test may change.
- Contract versions become consolidated 2.8, Module 03 section 1.6, Module 04–06 section 1.5, Module 08 section 1.2, and Module 09 section 1.1 under D-046.
- No dependency, lockfile, database migration tool, remote worker, HTTP start endpoint, p-value library, engine/candidate/coordination/reliability rule change, or competition-material output is introduced.
- The repository-root `.env` remains ignored by Git and is never copied into configuration, audit, logs, reports, or OpenSpec artifacts; process environment values override `.env` values.
