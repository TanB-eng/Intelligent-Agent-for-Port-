## 1. Approval Gate, Branch, and Baseline

- [x] 1.1 Confirm the user explicitly approved this entire `tasks.md`, D-045, Module 03 `service.py`/`writer.py` direct-test edges, Module 06 `runtime.py`/`graph.py`/package-export direct-test edges, the `/negotiation`/`/reports` descriptor handoff, and Module 00-owned `server/pyproject.toml`/`server/uv.lock` for the single checkpointer dependency before `/opsx:apply` or any production/test/database/manifest edit.
- [x] 1.2 Create/switch to `codex/module-08-reliability`, record `78ad789` (or the then-current explicitly approved HEAD) as the ownership-diff start commit, and preserve the pre-existing two superpowers deletions plus `.codegraph/daemon.pid`, `HANDOFF.md`, `UI效果图/`, and root `node_modules/` unchanged.
- [x] 1.3 Verify Node 22.23.1/npm 10.9.8, Python 3.11.9/uv 0.10.9, OpenSpec 1.3.1, and an up-to-date CodeGraph index; resolve only Module 08-relevant pending files before structural impact analysis.
- [x] 1.4 Use CodeGraph context/impact on `RunService`, `RunEventWriter`, `register_strategy_executor`, `TwoRoundCoordinationGraph`, `ConcessionRuntime`, Module 05 `DeterministicFallback/finalize_selection`, and Module 00 structured transport; confirm no implementation needs an unapproved shared file.
- [x] 1.5 Run each existing Module 00–07 unit/integration suite separately and record exact baseline counts; do not combine pytest directories that have known collection-name conflicts.
- [x] 1.6 Run and record the complete existing backend smoke suite, Module 02 competition-main golden oracle, all frontend Vitest, production build, and complete 13-test Playwright suite before implementation.
- [x] 1.7 Add only `langgraph-checkpoint-sqlite>=3.1,<4` to Module 00-owned `server/pyproject.toml`, mechanically update `server/uv.lock`, verify Python 3.11 resolution/import of `AsyncSqliteSaver`, and reject any unrelated direct dependency, frontend manifest, build-setting, or lockfile drift.

## 2. Module 03 Reliability Ports

- [x] 2.1 Add failing focused Module 03 tests for `list_events_after(run_id, seq)` ordering/filtering, unknown run, current event upper bound, and value-model-only returns.
- [x] 2.2 Add failing `RunEventWriter` tests proving subscriber notifications occur only after commit, duplicate subscribers are isolated, unsubscribe is idempotent, a listener failure cannot roll back the event, and committed events remain independently readable.
- [x] 2.3 Add failing state-transition tests for atomically pausing queued/running runs with `active_slot=1`, preserving last stage/cursor, rejecting terminal/paused invalid sources, and leaving FCFS terminal behavior unchanged.
- [x] 2.4 Add failing resume-port tests for atomically queuing the same paused active run, rejecting non-paused/slot mismatch/duplicate queue requests, and creating no second run or event.
- [x] 2.5 Implement the minimum approved public event-read/upper-bound and post-commit notification ports in `run_api_frontend/writer.py`, returning only published `RunEvent` values and exposing no session/row/SQL handle.
- [x] 2.6 Implement the minimum approved interruption-pause and validated-resume queue methods in `run_api_frontend/service.py`, reusing the existing transition/worker/single-writer mechanisms without changing tables, FCFS, HTTP paths, or arbitrary patch access.
- [x] 2.7 Export only the deliberate public protocols/methods needed by Module 08 through existing package boundaries; do not expose `RunRow`, `RunEventRow`, `DatabaseWriter`, sessions, or persistence internals.
- [x] 2.8 Run Module 03 unit/integration plus Modules 05/06 integration and cumulative backend smoke; scan the diff for schema/FCFS/HTTP changes, use CodeGraph impact on new ports, and commit the approved Module 03 compatibility group with the change ID.

## 3. Module 06 Continuation and Client Injection

- [x] 3.1 Add failing Module 06 legacy-compatibility tests that call the existing `run(run_id, snapshot)`/priority6 runtime and pin current first-round, concession, second-round, fallback, infeasible, replay, event, and result behavior.
- [x] 3.2 Add failing continuation-hook tests proving one hook call after each public stage's existing persistence/event commit, stable stage names/public IDs/cursor only, and no hook call for a failed or uncommitted stage.
- [x] 3.3 Add failing resume-cursor tests for legal first/second-round continuations and no repeated evaluator/model calls, business writes, concession application, finalization, or events for completed stages.
- [x] 3.4 Add failing cursor-integrity tests for round three, a second concession batch, empty-set fallback, mismatched candidate lineage, missing public results, and event-cursor mismatch, requiring rejection before mutation.
- [x] 3.5 Add failing runtime-factory tests proving an injected Module 00-compatible client is used by proposal/evaluation/coordinator/concession choice while the default priority6 factory still constructs its prior client and behavior.
- [x] 3.6 Implement the smallest optional stage-hook/resume-cursor seam in `concessions_fallback/graph.py` without moving or duplicating business nodes and without changing the legacy signature's behavior.
- [x] 3.7 Implement the smallest injectable-client/continuation factory seam in `concessions_fallback/runtime.py` and package exports; keep repositories private and preserve priority6 registration/default construction.
- [x] 3.8 Run identical scripted fake-model executions through legacy priority6 and hook-enabled paths and assert identical Module 04–06 records/read models/events/results and unchanged Module 02 policy/plan/metrics hashes.
- [x] 3.9 Run all Module 04/05/06 unit+integration and cumulative smoke, scan for a Module 06→08 import or new public internals, use CodeGraph impact on the continuation factory, and commit the Module 06 compatibility group with the change ID.

## 4. Reliability Models and Checkpoint Adapter

- [x] 4.1 Create `tests/unit/reliability/` fixtures with temporary `checkpoints.db`, public run/result IDs, fake monotonic clock, scripted model client, and no imports from prior-module repositories/row/test internals.
- [x] 4.2 Add failing closed-model tests for `ReliabilityRunState`, checkpoint cursor/stage/result references, heartbeat payload, `ResumeRunResponse`, `ReplayBundle`, model-call audit, degradation enums, integer bounds, and undeclared-field rejection.
- [x] 4.3 Add failing checkpoint schema/version tests for `(run_id, namespace, graph_version)`, next-stage/completed-stage consistency, event upper bound, active elapsed time, retry ledger, and deterministic serialization.
- [x] 4.4 Add failing sensitive-data tests that reject or exclude complete prompts, `input_payload`, raw model responses, API keys, and reasoning from checkpoint state, logs, RunDetail values, and SSE payloads.
- [x] 4.5 Add failing single-connection/lifecycle tests for initialization, repeated start/stop, concurrent checkpoint access, development graph-version rebuild, and no app.db metadata/table registration.
- [x] 4.6 Implement focused closed Pydantic models and version constants under `server/app/modules/reliability/`, reusing public Module 00/03/05/06 types rather than copying them.
- [x] 4.7 Implement `CheckpointAdapter` over the existing LangGraph SQLite checkpointer with one managed connection, explicit namespace/version validation, bounded lock retry, and structured redacted state.
- [x] 4.8 Run checkpoint/model unit tests, inspect `checkpoints.db` schema and stored payloads, scan production SQL/imports for app.db or prior row access, and commit the checkpoint foundation group with the change ID.

## 5. Reliable Model Client and Budget Controller

- [x] 5.1 Add failing exact-call-count tests for one-call success, first transport failure then one retry, first invalid output then one owner-requested repair, retry output invalid without repair, repair transport failure without retry, and no third stage call.
- [x] 5.2 Add failing whole-run ledger tests proving at most two `transport_retry` attempts across different stages, checkpoint persistence/restoration of consumed retries, and immediate pause when the allowance is exhausted.
- [x] 5.3 Add failing closed transport-classification tests for retryable 429/timeout/5xx/network errors versus non-retryable configuration/schema/domain/integrity errors, with stable redacted mapping.
- [x] 5.4 Add failing audit tests for ordered purpose/prompt/configured-model/actual-version/tokens/elapsed/attempt-kind/outcome fields and absence of payload/prompt/raw response/secret/reasoning.
- [x] 5.5 Add failing virtual-clock tests proving active monotonic time persists across checkpoint/restart, paused waiting is excluded, and elapsed values never decrease.
- [x] 5.6 Add failing 55-second tests for non-empty current-set Module 05 `time_budget` fallback/finalization, no round-two call, explicit degraded/fallback fields, and empty-current-set pause with zero fallback calls.
- [x] 5.7 Add failing 85-second tests for cancellation/fencing of the current reliability-owned await, ignored late responses, paused status, hard flag, and replay availability only when a compatible source exists.
- [x] 5.8 Implement one run-scoped attempt controller and `ReliableStructuredModelClient` that preserves the Module 00 protocol and centralizes retry-or-repair, global retry ledger, deadline, audit, cancellation fencing, and checkpoint updates.
- [x] 5.9 Implement `BudgetController` with injectable monotonic clock and explicit soft/hard decisions that call only Module 05's published fallback/finalizer and never fallback on an empty set.
- [x] 5.10 Run all reliable-client/budget unit tests plus affected Module 00/05/06 tests, verify call counts with no real sleeps, scan logs/state for sensitive values, and commit the model/budget group with the change ID.

## 6. ReliabilityRunner, Provider, and Process Recovery

- [x] 6.1 Add failing composition tests for Module 05 priority5, Module 06 priority6, and Module 08 priority8 registration in every import order, tied-priority startup failure, and unchanged FCFS selection.
- [x] 6.2 Add failing `ReliabilityRunner` happy-path tests proving it calls the complete Module 06 graph rather than Module 05 alone, checkpoints committed boundaries, returns the same business result, and merges Module 06 plus reliability read models.
- [x] 6.3 Add failing startup-scan tests for queued/running→paused `process_restarted`, retained active slot/stage/cursor, terminal no-op, and zero model/business/event work during scan.
- [x] 6.4 Add failing resume-service tests for paused state, graph version, checkpoint integrity, event upper bound, active-slot identity, stable `checkpoint_missing|checkpoint_incompatible|event_cursor_mismatch` details, and failure without mutation.
- [x] 6.5 Add a subprocess fault test that kills execution after at least two committed graph stages, recreates app/runtime, asserts paused state, resumes, and proves completed-stage model-call counts, business records, and event seq values do not increase.
- [x] 6.6 Add failing transient checkpoint-lock tests for bounded retry and `storage_busy` pause, plus corruption/integrity tests that enter failed rather than being masked by resume/replay.
- [x] 6.7 Implement `ReliabilityRunner`, read-bundle composition, priority8 provider registration, startup interruption coordinator, and resume coordinator entirely under Module 08 owned backend paths using the approved public ports.
- [x] 6.8 Verify Module 08 does not construct Module 04–06 repositories or internal nodes, does not directly access app.db tables, and does not change Module 05 fallback/Module 06 graph outcomes in uninterrupted no-budget runs.
- [x] 6.9 Run Module 03/05/06/08 unit+integration and subprocess recovery tests, use CodeGraph callers/impact on the priority8 registration and complete-graph port, and commit the reliable-runner group with the change ID.

## 7. SSE, Resume, and Replay APIs

- [x] 7.1 Add failing SSE API tests for exact content type/frame shape, initial catch-up, `Last-Event-ID` filtering, malformed/negative 422, unknown-run 404, cursor above current max, and one-line RunEvent JSON.
- [x] 7.2 Add a deterministic catch-up/subscription race test that commits between the first read and subscription, plus duplicate-notification tests, proving every business seq arrives exactly once in order.
- [x] 7.3 Add failing virtual-clock heartbeat tests for 15-second idle cadence, correct run/last seq payload, no persistence/seq allocation, and client cancellation/slow-client isolation from run state.
- [x] 7.4 Add failing resume API tests for exact `202 ResumeRunResponse`, non-paused/duplicate/checkpoint-invalid 409 envelopes, unknown 404, and no-recompute evidence after worker continuation.
- [x] 7.5 Add failing replay-selection tests for same scenario/strategy/contract-major filtering, deterministic `updated_at desc, run_id asc`, corrupt-source rejection, ordered de-duplicated events, and unknown/no-source 404.
- [x] 7.6 Add failing replay no-side-effect tests that snapshot app/checkpoint rows, active slot, model calls, and events before repeated success/failure requests and require no change.
- [x] 7.7 Implement `SseBroker` using Module 03 committed reads plus notification wakeups and a second catch-up; never treat the notification payload as event truth.
- [x] 7.8 Implement Module 08 router endpoints for SSE, resume, and replay with exact public models and common `ApiError` mapping; rely on auto-discovery and do not modify application entry points or Module 03 routes.
- [x] 7.9 Implement deterministic `ReplayLoader` with explicit `historical_replay`, source run ID, read-only data, compatibility validation, and no live/resume behavior.
- [x] 7.10 Run Module 08 API integration plus affected Module 00/03/05/06 tests, inspect OpenAPI/SSE frames and no-write assertions, and commit the API group with the change ID.

## 8. Reliability Frontend and Descriptor Handoff

- [ ] 8.1 Add closed Module 08 TypeScript fixtures/decoders for reliability RunDetail fields, heartbeat/RunEvent frames, `ResumeRunResponse`, `ReplayBundle`, and common `ApiError`, rejecting undeclared business fields used for logic.
- [ ] 8.2 Add failing API/data-source tests for SSE URL/header/cursor behavior, reconnect, duplicate/out-of-order frame rejection, heartbeat liveness, cancellation, resume 202/error-code branches, and replay 200/404 decoding.
- [ ] 8.3 Add failing `ReliabilityStatusBar`/resume tests for connection state, stage/last seq, pause/failure reason, soft/hard labels, queued update only after success, and no consensus wording for deterministic fallback.
- [ ] 8.4 Add failing replay UI tests for prominent `historical_replay` and source ID on both pages, ordered stored events, disabled live/resume controls, and no fabricated playback when unavailable.
- [ ] 8.5 Add failing route tests proving Module 06 will expose zero `/negotiation`/`/reports` descriptors, Module 08 uniquely supplies both stable mounts, duplicate providers fail, mounted flags stay unchanged, and Module 06 has no import of Module 08.
- [ ] 8.6 Implement a focused Module 08 API/SSE client and hook that retains the highest accepted business seq, reconnects with it, de-duplicates, treats heartbeat only as liveness, and performs no business interpretation.
- [ ] 8.7 Implement Module 08 reliability shell/pages by composing exported Module 06 views with typed reliability state; do not copy the concession timeline, report, candidate workspace, or run-selection logic.
- [ ] 8.8 In one task group, remove only Module 06's two descriptors from `concessions_fallback/routes.tsx` and add Module 08's two descriptors so production discovery never ships a duplicate or missing stable mount.
- [ ] 8.9 Run all Module 05/06/08 frontend unit tests, route-registry tests, full Vitest, production build, and existing Module 05/06 Playwright journeys; inspect for duplicate business UI and commit the atomic frontend handoff group with the change ID.

## 9. Fault Injection, Acceptance Smoke, and Cumulative Regression

- [ ] 9.1 Add a cheap backend smoke under `tests/smoke/reliability/` for committed-event SSE reconnect and a compatible paused resume that skips completed work.
- [ ] 9.2 Add backend smoke for 55-second non-empty fallback, 55-second empty pause, 85-second pause, two-extra-retry exhaustion, and clearly labeled read-only replay.
- [ ] 9.3 Add `web/tests/smoke/reliability.spec.ts` paths for live SSE disconnect/reconnect without duplicate timeline items and paused resume continuing from the next stage.
- [ ] 9.4 Add Playwright paths for soft/hard budget attribution and historical replay with source labeling/no live controls, while retaining the existing Module 05/06 business journeys.
- [ ] 9.5 Add static boundary tests/scans rejecting Module 08 imports of prior repositories/rows/internal nodes, direct SQL for owned prior tables, app.db schema changes, Module 06→08 imports, business-view copies, Module 05 fallback edits, Module 02 hash edits, and every dependency/lockfile change beyond the approved checkpointer entries.
- [ ] 9.6 Run each Module 00–08 unit/integration suite separately and require all to pass; treat every preceding-module failure as a Module 08 regression until disproven.
- [ ] 9.7 Run `uv run --project server pytest tests/smoke -q` and require the complete Module 00–08 backend cumulative suite to pass.
- [ ] 9.8 Run the Module 02 golden oracle and require the policy, plan, and metrics hashes to remain exactly `d9ff3ffc58060f42b500e577e5a7af595e9c04240ef08c36850e7afbe510e584`, `07d3d28449a754fc730984aeac049be7bb2a6c1b33365e65db6c870850f24f89`, and `a90350bb8cf6c708da02146075463d95fd790a87a05ce2d3a02a685b6bd44da8`.
- [ ] 9.9 Run all frontend Vitest, `npm --prefix web run build`, and the complete Playwright suite with every prior and new acceptance path passing.
- [ ] 9.10 If credentials are available, run one controlled real-DeepSeek connectivity smoke and then at least three complete competition-main runs before reporting median latency; record stage latency/tokens/configured/actual model versions without committing secrets/cassettes. If credentials are absent, record “not run” and report no latency claim.

## 10. Verification, Reconciliation, and Handoff

- [ ] 10.1 Keep this checklist current during `/opsx:apply`; do not mark a task complete without its stated command/evidence and do not hide deferred work as done.
- [ ] 10.2 Run `openspec validate module-08-reliability --strict --json`, inspect every delta requirement against implementation/tests, and execute the locally available `/opsx:verify` adapter or the documented equivalent manual verify if that adapter remains unavailable.
- [ ] 10.3 Run `openspec validate --all --strict --json`, placeholder/TBD scan limited to this change/docs, `git diff --check`, and CodeGraph status/impact with no pending changed file used as authoritative evidence.
- [ ] 10.4 Compare `git diff --name-only <start-commit>..HEAD` and working tree against charter section 9; allow only Module 08 owned paths, governance/OpenSpec artifacts, and explicitly approved Module 03/06 edges, with zero unexplained paths and all pre-existing unrelated items preserved.
- [ ] 10.5 Reconcile `方案/docs/modules/08-reliability.md` with final behavior/test evidence/status, `方案/docs/progress.md` with exact results/next module, and `方案/docs/decisions.md` only if D-045 changed; update other global docs only if project-wide truth actually changed.
- [ ] 10.6 Confirm no app.db table/migration, dependency/lockfile change beyond the approved checkpointer entries, Module 02 hash, Module 05 fallback ordering, Module 06 business-graph semantic, stable URL, or mounted-state compatibility change exists; document rollback as priority8 removal, checkpoint deletion, checkpointer dependency removal/lock regeneration, and Module 06 descriptor restoration.
- [ ] 10.7 Await explicit user confirmation in a later message before syncing delta specs or archiving `module-08-reliability`; do not enter Module 09 merely because code exists.
- [ ] 10.8 Commit the verified reconciliation milestone with the module/change ID, record the full cumulative evidence and ownership result, and stop for sync/archive/handoff approval.
