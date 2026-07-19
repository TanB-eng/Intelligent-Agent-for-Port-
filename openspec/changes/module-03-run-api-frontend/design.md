## Context

Module 00 provides discovery-based FastAPI/React registration and uniform errors, Module 01 provides the scenario catalog/freezing service, and Module 02 provides pure FCFS policy, scheduling, simulation, and fixed golden hashes. None currently owns HTTP orchestration, app.db run state, or a user-visible execution page. Module 03 is the intentional vertical slice joining those three public boundaries.

The project is single-process and permits one active run. `POST /runs` already promises `202 queued`, while Module 08 owns SSE/checkpoint/recovery later. Therefore Module 03 needs durable polling semantics and real asynchronous execution without introducing Redis, Celery, a model layer, or changes to the platform entry points.

SQLAlchemy/SQLite and ECharts are already approved in `tech-stack.md`, but Module 00 did not put them in the lock files. Their manifests remain Module 00-owned and are treated as four exact, approval-gated shared files rather than silently expanding Module 03 ownership.

## Goals / Non-Goals

**Goals:**

- Make the five Module 03 endpoints and contract 1.1 shapes executable and closed.
- Persist queued/running/terminal FCFS runs and append-only events before exposing them to readers.
- Guarantee at most one queued/running/paused run under concurrent requests.
- Reuse ScenarioService and Module 02 exports without copying snapshot, scheduling, metric, or hash logic.
- Provide refresh-safe `/scenarios` and `/overview` pages whose numbers come only from the API.
- Add cheap Module 03 smoke paths while preserving the complete Module 00–02 regression net.

**Non-Goals:**

- Single-agent/multi-agent execution, proposals, candidates, consensus, concessions, event parsing, evaluation, models, or coordination outcome fields.
- SSE, checkpoints, resume, historical replay, or 55/85-second budget behavior.
- Authentication, external workers, distributed locks, idempotency keys, scenario tables, Alembic, or non-rebuildable database migration.
- App-shell, router-registry, ScenarioService, or deterministic-engine internal changes.

## Decisions

### 1. One cohesive vertical-slice package per side

Backend files remain below `server/app/modules/run_api_frontend/`: closed Pydantic/API models; private SQLAlchemy tables and database setup; a serialized writer; read-model mapping; `RunService`; a narrow FCFS runner; router/dependencies; and deliberate public exports. Frontend files remain below `web/src/features/run_api_frontend/`: contract types/client, polling hook, scenario-console components, overview/Gantt/metric components, route descriptors, and colocated unit tests.

This uses existing discovery mechanisms and avoids central entry-point edits. A single backend file was rejected because persistence transactions, lifecycle transitions, API mapping, and engine adaptation have different invariants. A generic workflow framework was also rejected because there is only one Module 03 execution path.

### 2. Real queued semantics use router lifecycle workers

The discovered `APIRouter` contributes module-owned startup/shutdown handlers. Startup initializes the two-table development schema and starts a run worker plus the single database writer. POST freezes the snapshot, submits creation/event writes, waits for their commit acknowledgements, enqueues only the run ID, then returns its captured queued response. The run worker reloads the immutable snapshot from storage before calling the engine.

This preserves `202 queued` even if execution begins immediately after acceptance. Running FCFS inline was rejected because it would make latency and status semantics contradict the contract. FastAPI `BackgroundTasks` without an owned worker lifecycle was rejected because shutdown, testing, and queue draining would be less explicit.

### 3. SQLAlchemy async sessions with one mutation queue

Use SQLAlchemy 2.x async APIs with `sqlite+aiosqlite`. Every schema/run/event/result mutation is represented as a command sent to one `asyncio.Queue`; its future resolves only after commit or raises after rollback. Queries use separate short-lived async sessions against committed state. SQLite connections set WAL, busy timeout 5000, and foreign keys on.

The writer owns sequence allocation inside its transaction: read current max seq for the run, insert max+1, commit, return the resulting contract model. No consumer receives a session or arbitrary patch method. Direct synchronous sqlite3 was rejected because it would deviate from the approved stack and duplicate transaction mapping; multiple write sessions were rejected because they weaken the explicit single-writer invariant.

### 4. A nullable unique active slot closes request races

`runs.active_slot` is 1 for queued/running/paused and null for completed/failed, with a unique constraint. Creation and every status transition update the semantic status and slot together. A process-local lock may reduce expected conflicts but correctness comes from the database; the uniqueness exception is translated to `409 RUN_ALREADY_ACTIVE`.

A query-then-insert guard alone was rejected because two connections can race. A global singleton row was rejected as an extra owned table. A partial index on a constant was considered, but the explicit slot is simpler to inspect, test, and extend to paused runs while keeping only two tables.

### 5. Minimal two-table JSON persistence

`runs` stores contract summary columns plus immutable `snapshot_json`, nullable `result_json`, safe `failure_json`, and metadata. `run_events` stores the contract event fields with `(run_id,seq)` primary/unique identity and a foreign key. Pydantic models validate JSON at both write and read boundaries; ORM objects never cross the package boundary.

Final results stay on the run row because this slice has one final `SimulationResult`; a third results table would add joins and ownership with no present need. Scenario definitions remain versioned Module 01 files. Timestamps and run IDs are injected providers in tests; production uses UTC and UUID-derived EntityIds, and neither enters deterministic engine hashes.

### 6. The FCFS adapter is intentionally narrow

The worker performs only:

1. load and validate persisted `ScenarioSnapshot`;
2. transition to `running/calculate_baseline` and append an event;
3. call `build_fcfs_policy(snapshot)`;
4. call `build_schedule(snapshot, policy)`;
5. call `simulate(snapshot, schedule_or_infeasible)`;
6. atomically persist terminal result/status and append a final event.

Feasible and infeasible results both complete normally. Unexpected exceptions become a redacted `INTERNAL_ERROR`, a failed run, and a released active slot. The adapter does not catch/ reinterpret engine domain data or calculate metrics. `single_agent` and `multi_agent` remain known transport enum values but fail before persistence until later owners register explicit execution support.

### 7. Read models isolate current and future fields

Scenario detail is a Module 03 `ScenarioTemplateView`, not a new Module 01 model: it copies the default template fields without `snapshot_hash` and derives override bounds from the published catalog/template. Run API models map private rows into the exact contract. For FCFS, `selection_mode=fcfs`, `selected_option=null`, `degraded=false`, `pause_reason=null`, and `replay_mode=false`.

Future modules must use explicit RunService methods to populate their owned results. An arbitrary `update_run(**fields)` method is rejected because it would let consumers bypass ownership and state invariants.

### 8. Fixed URLs carry identity in query parameters

Module 00 fixes `/scenarios` and `/overview`, so selection is encoded as `?scenario_id=` and `?run_id=` rather than adding unregistered dynamic routes. The console uses API-provided ranges and a visibly fixed FCFS strategy. After acceptance it polls detail with sequential `setTimeout` scheduling and `AbortController`, avoiding overlapping requests. The overview can reconstruct entirely from `run_id` after refresh.

Global state libraries are unnecessary for two pages and would make refresh recovery less explicit. Automatic POST retry is forbidden. Temporary GET transport failures are distinguished from persisted run failure.

### 9. ECharts renders engine data without business constants

The Gantt uses an ECharts custom series derived from `result.plan.assignments` and snapshot berth IDs; cargo markers derive from `cargo_completions`. Domain time remains relative integer minutes. Metric presentation computes only ratios from returned integer counts, uses N/A for zero denominators, labels synthetic loss, and shows “约束校验通过” for feasible results.

CSS/SVG-only rendering was considered, but ECharts is the already-approved stack and later comparison views will reuse it. The chart configuration contains layout constants only, never scenario values, plan values, metrics, or claims.

### 10. TDD and cumulative verification define the delivery increments

Implementation proceeds in small test-first groups: contract/read models; persistence/active slot/events; FCFS lifecycle; HTTP; console; overview; integration/E2E. The key fixed oracle is the Module 02 competition-main plan, metrics, and three literal hashes. Integration tests use temporary SQLite and real public Module 01/02 APIs; failures use injected adapters only where a real deterministic input cannot produce the system-error path.

The cumulative backend smoke command runs every directory below `tests/smoke`; frontend verification runs all Vitest tests, production build, and the full Playwright suite, including the existing four stable mount URLs. No task may mark these complete from a subset run.

## Risks / Trade-offs

- **[In-process worker loses queued work on abrupt process death]** → Module 03 persists the queued run first; Module 08 owns restart/checkpoint recovery. Until then a restarted queued/running row remains visible and blocks a new run rather than being silently duplicated.
- **[Startup/shutdown handlers interact poorly with discovery]** → Test the real Module 00 `create_app` lifecycle and a router-only test app; never modify the platform registry.
- **[SQLite writer deadlocks or leaks tasks]** → Bound all command acknowledgement paths, rollback on every failure, drain/cancel workers on shutdown, and test repeated app creation.
- **[JSON storage drifts from contracts]** → Validate on write/read with extra-forbid Pydantic models and run API schema tests; do not expose ORM entities.
- **[Concurrent create maps the wrong integrity error to 409]** → Inspect the named active-slot constraint; unrelated integrity failures remain internal errors.
- **[Polling creates load or stale updates]** → One outstanding GET at a time, bounded interval, abort on unmount/run change, stop on every terminal state.
- **[Shared manifest edit expands scope]** → Diff exact dependency names and lock regeneration only; boundary audit treats all other manifest changes as violations.
- **[Existing dirty worktree is accidentally included]** → Record the start commit and exclusion list before apply, use path-scoped diffs, and never stage unrelated deletions/untracked files.

## Migration Plan

1. After explicit approval, record the implementation start commit and dirty-worktree exclusions; run Module 00–02 backend/frontend/smoke baselines.
2. Add only SQLAlchemy/aiosqlite/ECharts to the four governed manifests and regenerate locks with the existing package managers.
3. Implement the owned backend and frontend directories through `/opsx:apply module-03-run-api-frontend`, committing each approved task group.
4. Use a temporary/rebuildable app.db in development and tests; no production data migration exists.
5. Run module tests, affected integration tests, all cumulative backend smoke, all frontend tests/build/Playwright, strict OpenSpec validation, and boundary diff.
6. Reconcile the charter/progress/decisions, sync the three capabilities, and archive only after verification and user acceptance.

Rollback before downstream adoption removes Module 03-owned files, removes the three newly locked dependency families, and rebuilds development app.db. Once run records become non-discardable or later modules adopt the services, rollback/migration requires a new OpenSpec change.

## Open Questions

None blocking implementation planning. Module 08 intentionally owns restart recovery for persisted queued/running rows; Module 03 only guarantees they remain durable and visible after restart. Implementation must stop and open a separate change if it requires a third table, a new global route, or any Module 01/02 internal edit.
