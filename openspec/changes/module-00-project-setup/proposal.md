## Why

The repository has approved product, architecture, technology, and module contracts but no executable application skeleton. Module 00 must establish the reproducible platform boundary that every later module can extend without editing shared entry points or inventing incompatible error, routing, or test conventions.

## What Changes

- Create a reproducible Python 3.11/FastAPI and Node 24/React/TypeScript/Vite project foundation with uv and npm lock files.
- Add `GET /api/v1/health`, the common `ApiError` envelope, structured configuration/logging, and a generic OpenAI-compatible transport whose API key is validated only on first real model use.
- Add deterministic convention-based discovery for backend `RouterDescriptor` and frontend `RouteDescriptor` extensions, with startup/build failures for duplicate identifiers or paths.
- Add an application shell with stable `/scenarios`, `/overview`, `/negotiation`, and `/reports` mount points and fallback pages.
- Add optional production serving of `web/dist` while keeping FastAPI and Vite separate in development.
- Establish pytest, Vitest, Playwright, backend smoke, browser smoke, and CodeGraph baselines without implementing any business module.

## Capabilities

### New Capabilities

- `platform-foundation`: Reproducible backend foundation, health/error contracts, configuration, model transport, backend extension discovery, and optional static hosting.
- `frontend-shell`: Stable application shell, public mount paths, frontend descriptor discovery, fallback behavior, and navigation.
- `quality-baseline`: Locked runtimes/dependencies, focused unit/integration tests, two cumulative smoke commands, and CodeGraph initialization.

### Modified Capabilities

None. The project has no existing OpenSpec capability specs.

## Impact

- Creates only the Module 00 owned backend, frontend, root configuration, documentation, and test paths declared in `方案/docs/modules/00-project-setup.md`.
- Publishes the Module 00 platform behavior already recorded in `方案/docs/contracts/前后端对接文档.md` section 2 and the four frontend mount points recorded in `方案/docs/architecture.md`.
- Adds FastAPI/Pydantic/model-transport and React/Vite/testing dependencies, locked by uv 0.10.9 and npm 11.9.0 under the D-028 runtime baseline Python 3.11.9 and Node 24.14.0.
- Does not create scenario data, databases, scheduling logic, agents, run APIs, SSE, evaluation logic, or production business UI.
