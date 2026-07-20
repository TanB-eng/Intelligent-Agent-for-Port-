## Why

The current multi-agent path completes Module 06's two-round workflow but remains an opaque in-process execution: committed events have no SSE transport, model failures cannot pause and resume safely, a process restart cannot continue from a durable stage boundary, and the 55/85-second product budgets and historical-replay truth boundary are not enforced. Module 08 must add reliability without taking ownership of Module 03 data or changing Module 05/06 business semantics.

## What Changes

- Add a checkpoint-aware `ReliabilityRunner` as priority8 `multi_agent` provider over the complete Module 06 graph, with durable stage cursors in Module 08-owned `checkpoints.db` and no app.db table ownership.
- Add a reliable wrapper for Module 00's structured model client with per-stage retry-or-repair limits, a whole-run two-extra-transport-retry ledger, monotonic 55/85-second budgets, and redacted model latency/token/version audit.
- Add persisted-event-first SSE with `Last-Event-ID`, race-free catch-up/live handoff, heartbeat, and no run-state side effects.
- Add paused-only resume, startup interruption recovery, checkpoint/version/cursor validation, and proof that completed stages are not recomputed.
- Add a read-only `GET /api/v1/runs/{run_id}/replay` bundle that selects a compatible completed source and always labels it `historical_replay`.
- Extend Module 03 through narrow public event-read/subscription and pause/resume ports while retaining its unique ownership of `runs`, `run_events`, WAL, and the app.db single writer.
- Extend Module 06 through a compatibility-preserving continuation port that accepts an injected structured-model client, stage-completion hook, and resume cursor while preserving all two-round, concession, empty-set, fallback, and hash behavior.
- Transfer the existing `/negotiation` and `/reports` descriptors from Module 06 to Module 08 for static reliability-shell composition; Module 06 retains its business views and types.
- Add Module 08 unit, integration, subprocess fault-injection, backend smoke, frontend, and Playwright acceptance coverage, then run every Module 00–08 cumulative suite and Module 02 golden oracle.
- Add the approved SQLite checkpointer package `langgraph-checkpoint-sqlite>=3.1,<4` to Module 00-owned `server/pyproject.toml` and mechanically update `server/uv.lock`; add no other Python/npm dependency or build change.
- No new app.db table or migration, no new top-level route, no `single_agent`, no evaluation/report statistics, and no change to Module 02 hashes, Module 05 fallback ordering, or Module 06 business graph semantics.

## Capabilities

### New Capabilities

- `reliable-run-checkpointing`: Durable graph-stage checkpoints, process-interruption pause, checkpoint-compatible resume, priority8 provider composition, and no-recompute guarantees.
- `run-event-streaming`: Persisted `RunEvent` SSE catch-up/live delivery, `Last-Event-ID`, heartbeat, ordering, de-duplication, and disconnect isolation.
- `model-budget-degradation`: Structured-model retry/repair accounting, redacted audit metadata, monotonic 55/85-second budgets, time-budget fallback, and pause semantics.
- `historical-run-replay`: Compatible historical-source selection, typed replay bundles, explicit attribution, and read-only/no-side-effect behavior.
- `reliability-frontend`: Connection/recovery/budget/replay UI and static composition of the existing Module 06 negotiation/report views at stable mounts.

### Modified Capabilities

- `run-lifecycle-persistence`: Publish narrow event-read/subscription and interruption/resume state ports, compose Module 08 reliability read fields, and select the priority8 provider without transferring run-table authority.
- `two-round-coordination`: Preserve `run(run_id, snapshot)` while adding a narrow injected-client/stage-hook/resume-cursor continuation contract that does not alter business transitions.
- `concession-fallback-frontend`: Transfer final descriptor ownership to Module 08 while retaining Module 06 view/type ownership and all existing visible concession/report semantics.

## Impact

- New owned paths: `server/app/modules/reliability/`, `web/src/features/reliability/`, Module 08 unit/integration/smoke directories, and `web/tests/smoke/reliability.spec.ts`.
- Controlled Module 03 edges: `run_api_frontend/service.py`, `writer.py`, and direct tests only; no schema, FCFS, HTTP-path, queue-ownership, or app.db access change.
- Controlled Module 06 backend edges: `concessions_fallback/runtime.py`, `graph.py`, package exports, and direct tests only; no proposal/candidate/selection/concession/fallback/hash behavior change.
- Controlled Module 06 frontend edge: `concessions_fallback/routes.tsx` and direct route tests only; stable URLs and mounted flags remain unchanged.
- Public contract versions: consolidated contract 2.7 and Module 08 section 8 version 1.1. Module 08 directly depends on Modules 00, 03, 05, and 06; Module 04 remains transitive through the complete Module 06 graph.
- Controlled Module 00 manifest edge: `server/pyproject.toml` and `server/uv.lock` only, adding `langgraph-checkpoint-sqlite>=3.1,<4` and its mechanically resolved transitive lock entries; no other manifest/build change.
- Persistence: one Module 08-owned `checkpoints.db`; no app.db table, migration, frontend dependency, or external infrastructure change.
- Rollback removes the priority8 provider, reliability router/frontend/tests, and checkpoints database, restores Module 06 descriptors, and leaves Module 03/05/06 business data and behavior intact. Development checkpoints may be discarded; production-grade checkpoint migration is out of scope.
