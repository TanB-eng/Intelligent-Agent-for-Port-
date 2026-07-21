## Context

Modules 00–07 are archived. Module 03 owns `runs`, `run_events`, the app.db writer/WAL, active-slot state machine, and explicit-priority strategy registry. Module 05 owns selection, deterministic fallback, replay finalization, and coordination read models. Module 06 currently registers the selected priority6 `multi_agent` runtime and owns the complete two-round workflow, concessions, and the `/negotiation` and `/reports` business views. Its public graph exposes `run(run_id, snapshot)`, while its default runtime constructs the generic Module 00 model client internally.

The current path is correct but not reliably resumable. `RunEvent` is committed before future SSE publication, yet no event-read/subscription API or SSE endpoint exists. A killed process leaves an active execution without a durable graph cursor. Recalling Module 06 as one opaque node would rerun completed model and persistence work, violating the resume contract. Model transport has no runtime-level retry/budget ledger. Historical results can be queried but there is no contract that selects and labels a replay source without presenting it as live.

The approved boundary is contract 2.7 / Module 08 section 1.1 and D-045. Module 08 directly consumes only Module 00/03/05/06 public edges, owns `checkpoints.db`, and cannot take app.db, business tables, graph semantics, or business UI ownership. The implementation remains blocked until the user approves this change's tasks and all listed shared edges.

## Goals / Non-Goals

**Goals:**

- Deliver gap-free, duplicate-free SSE over committed `RunEvent` values.
- Pause interrupted or model-unavailable runs and resume after the last completed public graph stage without repeating completed calls/writes/events.
- Enforce a persisted per-stage retry-or-repair rule, two-extra-transport-retry whole-run ledger, and monotonic 55/85-second active budgets.
- Keep `checkpoints.db` isolated from app.db ownership while publishing typed reliability state through the existing RunDetail composition pattern.
- Offer only compatible, read-only, explicitly historical replay.
- Preserve Module 05 fallback, Module 06 two-round behavior, all Module 02 hashes, stable frontend mounts, and every previous smoke path.

**Non-Goals:**

- Rebuilding Module 04–06 orchestration inside Module 08 or altering business-node meaning.
- New app.db tables, migrations, dependencies beyond the approved `langgraph-checkpoint-sqlite>=3.1,<4`, frontend dependencies, Redis, Celery, external brokers, multi-process/distributed coordination, or cross-host recovery.
- `single_agent`, evaluation statistics, production checkpoint migrations, event/checkpoint cleanup, or competition materials.
- Persisting prompts, raw provider responses, secrets, or model reasoning.
- A general plugin/event-bus framework or unrelated refactor of archived modules.

## Decisions

### 1. Add a narrow continuation seam to the complete Module 06 graph

The selected design keeps Module 06 as the sole owner of business control flow and extends its existing complete graph entry with three optional inputs: a structured-model client supplied by composition, a stage-completion hook, and a validated resume cursor. Existing `run(run_id, snapshot)` and the priority6 runtime continue to work without hooks. Module 06 invokes the hook only after a public stage's existing persistence and audit event are committed, before starting the next stage.

The resume cursor contains stable stage names plus public result IDs/lineage, never repository objects or arbitrary patches. Module 06 rehydrates those references through its existing public services, validates legal transitions, and starts at the next stage. Cursor validation rejects round three, repeated concession application, fallback on an empty set, lineage mismatch, and missing results before mutation.

Alternatives considered:

1. **Selected: compatibility-preserving Module 06 continuation seam.** It is the smallest design that can prove no recomputation while retaining one owner for graph semantics.
2. **Wrap Module 06 as one opaque checkpoint node.** Simpler initially, but a crash inside the call forces complete re-execution and can duplicate model calls/events or collide with persistence. It fails the explicit acceptance criterion.
3. **Copy/split Module 06 nodes into Module 08.** It gives control but transfers business ownership, creates two graph truths, and invites divergence in concessions/fallback/empty-set behavior. Rejected.

Only `concessions_fallback/runtime.py`, `graph.py`, package exports, and direct tests are eligible shared backend edges. If the continuation seam cannot fit there, implementation pauses for re-approval.

### 2. Checkpoint only committed stage boundaries in a separate database

`CheckpointAdapter` owns one async LangGraph SQLite checkpointer connection to `checkpoints.db`. The current backend manifest does not yet contain that standalone integration, so the approved implementation adds only `langgraph-checkpoint-sqlite>=3.1,<4` to `server/pyproject.toml` and mechanically updates `server/uv.lock`; aiosqlite is already present. A checkpoint key is `(run_id, checkpoint_namespace, graph_version)`. State stores the next stage, completed-stage set/order, last completed `RunEvent.seq`, active elapsed milliseconds, retry ledger, public result IDs/lineage, and redacted model audit. It excludes full request payloads/prompts/raw responses, secrets, and reasoning.

The ordering is deliberate:

```text
business operation commits through owner service
→ RunEvent commits through Module 03
→ Module 08 stage checkpoint commits with that event upper bound
→ next stage may start
```

This can leave a committed business event without an advanced checkpoint if the process dies between steps. Recovery detects the event-cursor mismatch and does not guess; it remains non-resumable until diagnosed rather than duplicating work. A later enhancement may add a cross-database reconciliation protocol, but two SQLite files cannot share one atomic transaction and silent inference is unsafe.

Development checkpoints may be rebuilt by graph version. No automatic cleanup or production migration is added.

### 3. Module 03 publishes state/event ports, not storage access

Module 03 adds narrow value/service methods for:

- `list_events_after(run_id, seq)` using independent committed reads;
- subscribe/unsubscribe notifications issued only after `RunEventWriter.append` commits;
- read current per-run event upper bound;
- atomically pause an interrupted queued/running run while retaining its active slot;
- atomically queue a checkpoint-validated paused run for resume.

These methods return public models and enforce existing state transitions. They do not expose rows, sessions, arbitrary patches, or direct SQL. `AppPersistenceGateway` is not used to query `runs`/`run_events`, because D-039 explicitly forbids that. The eligible implementation surface is limited to `run_api_frontend/service.py`, `writer.py`, and direct tests; no schema or route change is needed in Module 03.

In-process event notifications are wakeups, not data truth. SSE always rereads committed storage, so a lost notification cannot lose an event and a duplicate notification cannot duplicate a frame.

### 4. ReliabilityRunner is a higher-priority decorator, not a replacement graph

Module 08's router/runtime is auto-discovered and registers one priority8 executor/read model. `ReliabilityRunner` composes the Module 06 complete-runtime factory with the reliable model client, checkpoint hook, resume cursor, budget controller, and Module 03 ports. It delegates every proposal/candidate/selection/concession/finalization operation to Module 06 and its public dependencies.

Provider priority makes rollback simple: with Module 08 absent, priority6 becomes selected again. Priority8 ties remain startup errors. FCFS does not use this provider and must retain exact existing lifecycle and golden hashes.

Reliability read state follows the existing coordination-reader composition: Module 03 asks the selected provider for typed fields; it does not open `checkpoints.db`. The Module 08 reader merges Module 06's existing bundle with reliability fields without changing ownership of coordination types.

### 5. One model-call controller owns retries, deadlines, audit, and budgets

`ReliableStructuredModelClient` implements the unchanged Module 00 `complete` protocol. A run-scoped controller receives an injectable monotonic clock, checkpointed active elapsed time, and checkpointed transport-retry ledger.

For each stage, the second call is exclusively one of:

- a transport retry for 429, timeout, 5xx, or network failure; or
- the owning business module's targeted structured-output repair.

There is never a third call in the stage. Across the whole run, at most two calls may have `attempt_kind=transport_retry`; restart does not reset the count. Repair calls are audited but do not consume the transport-retry ledger. Exhausted retryable transport failure pauses with `MODEL_UNAVAILABLE`.

Audit records store purpose, prompt version, configured/actual model, input/output tokens, elapsed milliseconds, attempt kind, and bounded outcome. They do not store `input_payload`, full prompts, raw responses, or secrets.

The budget uses active monotonic execution time, checkpointed at every boundary; paused waiting is excluded. At 55 seconds the controller prevents entering round two. With a non-empty current candidate set, it calls the existing Module 05 `DeterministicFallback` using `time_budget` and the existing finalizer. With no current option it pauses, because fallback on an empty set is forbidden. At 85 seconds it cancels the current reliability-owned await, ignores any late response, checkpoints the trigger, and pauses. Replay availability is computed independently from compatible history.

### 6. SSE uses persisted catch-up, notification wakeup, and second catch-up

For a validated run/cursor, the endpoint performs:

```text
read committed seq > cursor and emit in order
→ subscribe to post-commit wakeups
→ reread committed seq > last_emitted and emit
→ wait for wakeup or 15-second heartbeat
→ on wakeup, reread committed seq > last_emitted
```

The broker never forwards an uncommitted event object as authoritative data. Business frames are de-duplicated by seq. Heartbeats contain run ID and last business seq, are not stored, and allocate no seq. A cursor above current storage simply waits. Client cancellation removes only that subscriber.

This design prefers a small in-process condition/pub-sub plus storage rereads over a queue that would become a second event truth. Polling alone was rejected because it adds avoidable latency/load; notification-only delivery was rejected because a restart or race can lose wakeups.

### 7. Resume is a two-step validation and queue operation

`POST /resume` first reads the run through Module 03 and the checkpoint through Module 08, validates paused state, graph version, checkpoint integrity, event upper bound, and active-slot identity, then asks Module 03 to atomically queue the same run. Failure returns `RUN_NOT_RESUMABLE` with one stable reason and no mutation.

The worker uses the checkpoint cursor only after successful queueing. A duplicate resume sees queued and returns 409. Process startup scans only queued/running states and atomically pauses them with `process_restarted`; terminal runs are untouched.

### 8. Replay is a deterministic read model, never a synthetic run

`GET /runs/{id}/replay` uses the requested run as a compatibility key, finds completed runs matching scenario, strategy, and reliability contract major version, sorts `updated_at desc, run_id asc`, validates the source detail/events, and returns the first valid `ReplayBundle`. The bundle always has `mode=historical_replay`, source run ID, `replay_mode=true`, and ordered stored events.

No run/checkpoint/event is written; no model is called; no active slot is acquired. If no compatible valid source exists, return `404 NOT_FOUND`. A prepackaged fake “demo run” or relabeling a failed live request as completed was rejected because it violates D-018.

### 9. Frontend route handoff statically wraps, rather than duplicates, Module 06 views

Module 06 removes only its two descriptors. Module 08 becomes the unique provider for the same stable mounts and imports the exported Module 06 views. The reliability page loads one typed detail/read model and provides it to the existing business views plus `ReliabilityStatusBar`; it does not reconstruct the concessions timeline or decision report.

The SSE hook retains the highest accepted business seq, reconnects with it, ignores lower/duplicate seq, and treats heartbeat as liveness. Resume is shown only for paused live runs. Replay disables resume/live controls and shows a prominent historical badge/source on both pages.

Alternatives considered were a generic nested-route extension registry and Module 06 importing Module 08. The registry is unnecessary framework work for one consumer; the reverse import violates module order. Static descriptor handoff matches D-044's proven pattern and has an explicit rollback unit.

### 10. Tests prove recovery, boundaries, and cumulative behavior

Unit tests use fake clocks, scripted transports, in-memory notifications, temporary checkpoint databases, and closed model fixtures. Integration uses a real temporary app.db/checkpoints.db and the public Module 06 runtime with fake models. A subprocess test kills execution after at least two committed stages, restarts, resumes, and compares model-call counts, business records, and event seq before/after. SSE integration forces a commit inside the catch-up/subscription race.

Frontend tests cover cursor/reconnect/de-dup, error-code branches, budget labels, route uniqueness, view preservation, and replay attribution. Playwright adds live reconnect, killed-process resume, time-budget, and replay journeys. Verification runs each Module 00–08 unit/integration suite separately, full backend smoke, Module 02 golden, all Vitest, production build, complete Playwright, strict OpenSpec validation, CodeGraph impact/status, and ownership diff.

Real DeepSeek work is outside CI: one connectivity smoke when credentials exist, then at least three complete competition-main runs before reporting median latency. Missing credentials are recorded as not run, not treated as measured success.

## Risks / Trade-offs

- **[Two SQLite files cannot commit business data and checkpoint atomically]** → Commit business event before checkpoint, validate cursor equality on resume, fail closed on mismatch, and test the crash window explicitly.
- **[Module 06 continuation seam could accidentally expose internals]** → Limit cursor/hook to stable stage names and public IDs, retain legacy entry tests, scan imports, and compare identical scripted runs byte-for-byte at business/read-model level.
- **[Retry wrapper and existing repair logic could permit three calls]** → Route both through one stage attempt controller and assert exact call counts for every branch.
- **[A late provider response could mutate after hard timeout]** → Cancel the reliability-owned task, fence results with checkpoint generation/run status, and ignore any response whose generation is no longer current.
- **[In-process notifications disappear on restart]** → Treat them only as wakeups; every delivery comes from committed storage and reconnect starts with catch-up.
- **[SSE slow consumers can accumulate memory]** → Keep only bounded wakeup state per subscriber, reread storage by seq, and disconnect clients that cannot drain within the configured stream write limit without affecting the run.
- **[Static route handoff can temporarily create zero/two providers]** → Implement removal/addition in one task group, preserve stable mounts and mounted flags, and run registry/build tests before commit.
- **[The module is broad]** → Keep one reliability goal and eight serial task groups; no evaluation, deployment, cleanup, migration, or infrastructure expansion enters the change.

## Migration Plan

1. After explicit approval, create/switch to `codex/module-08-reliability`, record the clean implementation start commit, run the complete Module 00–07 baseline, then add only `langgraph-checkpoint-sqlite>=3.1,<4` and mechanically update the backend lock.
2. Publish and test Module 03 narrow event/state ports without changing schema or existing lifecycle.
3. Publish and test Module 06 continuation/client-injection seam while the priority6 legacy runtime remains selected; prove business-equivalent scripted runs.
4. Implement checkpoint schema/adapter, reliable client, budgets, and provider read model under Module 08 owned paths.
5. Register priority8, add interruption scan/resume, and pass subprocess no-recompute tests.
6. Add SSE, resume, and replay routes plus API integration/fault tests.
7. Build the reliability frontend and atomically transfer the two Module 06 descriptors.
8. Add cumulative smoke/Playwright, real-model optional evidence, strict verification, ownership diff, and documentation reconciliation.

Rollback removes Module 08 router/runtime/frontend/tests and `checkpoints.db`, restores Module 06 descriptors, removes the single direct checkpointer dependency, and mechanically restores the backend lock. Priority6 automatically becomes selected. The narrow Module 03/06 compatibility ports may remain unused or be reverted with their direct tests. No app.db migration, business data rewrite, hash rollback, or external teardown is required.

## Open Questions

None. D-045 and the module charter choose the continuation seam, priority8 wrapper, separate checkpoint ownership, monotonic active budget, deterministic read-only replay, and static route handoff. Implementation is blocked until the user explicitly approves `tasks.md` and every controlled Module 03/06 edge.
