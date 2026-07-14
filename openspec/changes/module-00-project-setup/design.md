## Context

The repository currently contains approved documentation and an initialized OpenSpec workspace but no production source. Module 00 is a cross-cutting technical foundation consumed by every later module, so its entry points and extension contracts must be stable before business work begins. The authoritative constraints are `方案/docs/tech-stack.md`, `方案/docs/architecture.md`, `方案/docs/contracts/前后端对接文档.md` section 2, and `方案/docs/modules/00-project-setup.md`.

Per D-028, the implementation environment is the verified local baseline Node 24.14.0/npm 11.9.0, Python 3.11.9, and uv 0.10.9. These active local runtimes generate the project locks and run implementation verification; no Node/Python upgrade is required.

## Goals / Non-Goals

**Goals:**

- Create minimal installable backend and frontend skeletons with reproducible locks.
- Make health, errors, configuration, model transport, extension discovery, frontend mounts, and optional static hosting explicit and testable.
- Ensure later modules extend their own directories without editing Module 00 entry files.
- Leave a cheap two-command cumulative smoke baseline and a healthy CodeGraph index.

**Non-Goals:**

- No scenario data, persistence schema, deterministic engine, agent prompt, workflow, run API, SSE, evaluation, or business UI.
- No authentication, public-network deployment, migrations, Redis, Celery, or other infrastructure outside the approved MVP.
- No behavioral implementation or tests for Module 03's 404/409/422 business cases.

## Decisions

### 1. Runtime and package layout

The backend uses a `server/` uv project with `requires-python = ">=3.11"` and an application factory in `server/app/main.py`. The frontend uses a `web/` npm project whose `engines.node` constrains Node 24. Lock files are generated only after runtime preflight checks confirm the D-028 local versions.

Alternative considered: require Node 22/Python 3.12 upgrades. Rejected by D-028 because the approved stack uses no capability unique to those versions; declaring and locking the verified local Node 24/Python 3.11 environment is simpler and reproducible.

### 2. Backend application factory and error boundary

`create_app(settings)` constructs FastAPI in deterministic order: core middleware/error handlers, health route, discovered business routers, then optional static hosting. Pydantic models define `HealthResponse` and `ApiError`. A generic exception handler creates a trace ID, logs structured diagnostic context without secrets, and returns `INTERNAL_ERROR`. The 500 path is tested with a route injected only by the test application.

Alternative considered: add a production endpoint that deliberately raises. Rejected because test scaffolding must not expand the public API.

### 3. Configuration and model transport ownership

Typed settings load safe defaults for development, including static hosting disabled. `LLM_API_KEY` is optional during settings construction and health startup. The generic model transport checks it immediately before the first network call, uses an injected HTTP transport for tests, requests JSON output, returns only the platform metadata contract, and performs zero automatic retries. Module 08 remains the sole owner of retry, pause, and time-budget policy.

Alternative considered: use a client with implicit retries and validate the key at startup. Rejected because it would move Module 08 policy into Module 00 and prevent an offline skeleton from starting.

### 4. Convention-based backend discovery

The registry enumerates importable packages below `server.app.modules`, looks for `<module_key>.router`, sorts normalized import paths, imports each module, and requires one `ROUTER_DESCRIPTOR`. It validates descriptor fields before registering. Conflict detection expands every route to normalized `HTTP method + prefix + path` and includes core routes such as health in the occupied set. Duplicate module IDs, duplicate method/path keys, or import failures abort startup with both sides identified.

Alternative considered: maintain a list in `main.py`. Rejected because every later module would have to modify a Module 00 owned entry file. Python packaging entry points were also rejected as unnecessary for a single repository.

### 5. Stable frontend mounts and descriptor discovery

The app owns a closed mount table:

| Mount | Path | Label |
|---|---|---|
| `scenario-console` | `/scenarios` | 场景控制台 |
| `port-overview` | `/overview` | 港区态势 |
| `negotiation` | `/negotiation` | 智能体协商 |
| `report` | `/reports` | 决策报告 |

Each mount renders a neutral Module 00 fallback until a business descriptor supplies its component. `import.meta.glob` discovers `web/src/features/*/routes.tsx`; a pure validation function receives the discovered arrays, sorts by module ID, route ID, and normalized file path, then rejects duplicate route IDs, duplicate mount/path providers, and mount/path mismatches before the router renders.

Alternative considered: let later modules add arbitrary top-level routes. Rejected because the four paths are public cross-module mount contracts and navigation must remain stable.

### 6. Optional static hosting

Development runs Vite and FastAPI separately. When an explicit production flag is enabled, the backend verifies `web/dist`, mounts immutable assets, and installs a final non-API SPA fallback after all API routes. Enabling the flag without a usable build is a startup configuration error; disabling it makes `web/dist` irrelevant.

Alternative considered: always require a frontend build. Rejected because it couples backend development and tests to npm output.

### 7. Test and regression layout

Backend unit tests cover pure validation/configuration; integration tests cover the app factory, exact health response, synthetic 500 mapping, discovery, and static hosting. They do not assert Module 03 business errors. Vitest covers the app shell and descriptor validator. Playwright uses `web/playwright.config.ts` and `web/tests/smoke/project_setup/` for the four stable navigation paths.

The cumulative commands are exactly:

- `uv run --project server pytest tests/smoke -q`
- `npm --prefix web run test:e2e`

CodeGraph is initialized only after source files exist, then its health is verified. A final boundary diff compares every changed path with the charter's ownership list and approved docs/OpenSpec exceptions.

## Risks / Trade-offs

- [Dynamic imports can hide malformed modules until startup] → Fail closed on import errors and cover deterministic discovery with synthetic module packages.
- [FastAPI/Starlette static fallback can shadow API routes] → Register API routes first, exclude `/api`, and verify both API and SPA paths in integration tests.
- [Vite glob order differs by filesystem] → Normalize paths and sort descriptors explicitly before validation/registration.
- [Local runtime versions can drift after lock generation] → Record the D-028 runtime preflight and constrain Node/Python versions in project metadata before lock generation and verification.
- [The generic client could absorb later reliability policy] → Keep retries disabled and expose a narrow transport boundary that Module 08 wraps.

## Migration Plan

This is a greenfield foundation with no persisted application data. Apply the work in small task groups, run focused tests after each group, and commit locks only when generated with the approved runtimes. Rollback consists of reverting Module 00 source/config/test files and the associated documentation; no database migration or data conversion is required.

## Open Questions

None. The charter gaps, runtime versions, test scope, API-key timing, static-hosting boundary, and four frontend mount paths were explicitly approved before this design was generated.
