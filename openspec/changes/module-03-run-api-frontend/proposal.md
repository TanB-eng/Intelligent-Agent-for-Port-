## Why

Module 00–02 已分别交付可启动平台、可冻结场景和纯确定性 FCFS 引擎，但用户仍无法通过真实 HTTP、SQLite 和页面完成一次推演。Module 03 现在需要把三个稳定公共契约串成首个纵向切片，并为后续提案、协商、可靠性和评测模块建立唯一运行记录与事件写入边界。

## What Changes

- Add five versioned scenario/run endpoints with concrete scenario-template read models, `ApiError` behavior, stable list ordering, and side-effect-free GETs.
- Add SQLite-owned `runs` and append-only `run_events`, a single async writer, persisted run results, strictly increasing per-run event seq, and database-enforced single-active-run semantics.
- Add an asynchronous FCFS lifecycle that freezes a Module 01 snapshot, returns `202 queued`, calls only Module 02 public functions, and persists completed feasible/infeasible or safe failed outcomes.
- Add `/scenarios` and `/overview` route-descriptor pages with explicit override confirmation, polling/refresh recovery, port state, FCFS Gantt rendering, integer metric cards, and stable error/empty states.
- Add contract, unit, integration, component, Playwright, and cumulative smoke coverage including the fixed Module 02 competition-main golden result.
- Add only the already-approved SQLAlchemy/aiosqlite/ECharts dependencies through four explicitly governed Module 00 manifest/lock files.
- Keep `single_agent` and `multi_agent` as forward-compatible request enum values but reject them with `422 VALIDATION_ERROR` until their owning later modules exist.
- **BREAKING**: clarify Module 03 run API contract version 1.1 with a concrete `ScenarioTemplateView`, staged strategy availability, and the persisted active-slot invariant. There is no implemented Module 03 consumer or persisted run data to migrate.

## Capabilities

### New Capabilities

- `scenario-run-api`: scenario catalog/template reads and run create/list/detail HTTP behavior, schemas, sorting, errors, and Module 03 strategy availability.
- `run-lifecycle-persistence`: asynchronous FCFS execution, state transitions, single-active-run enforcement, durable results, append-only events, and public service boundaries.
- `fcfs-run-frontend`: scenario console and port overview pages, polling/refresh recovery, Gantt/metric rendering, and API-driven error/empty states.

### Modified Capabilities

None. Module 00 `frontend-shell`/`platform-foundation`, Module 01 scenario specs, and Module 02 engine specs are consumed unchanged.

## Impact

- New owned implementation: `server/app/modules/run_api_frontend/` and `web/src/features/run_api_frontend/`.
- New owned tests: `tests/unit/run_api_frontend/`, `tests/integration/run_api_frontend/`, `tests/smoke/run_api_frontend/`, and `web/tests/smoke/run_api_frontend/`.
- Controlled shared dependency edits after approval only: SQLAlchemy/aiosqlite in `server/pyproject.toml` plus `server/uv.lock`; ECharts in `web/package.json` plus `web/package-lock.json`.
- Public docs: Module 03 charter, contract section 5 version 1.1, architecture file-governance clarification, progress, and decision D-037.
- Direct runtime dependencies remain one-way: Module 00 platform contracts, Module 01 `ScenarioService`/snapshot contracts, and Module 02 public FCFS/simulation functions. No model, SSE, checkpoint, migration, queue service, or prior-module internal change is introduced.
