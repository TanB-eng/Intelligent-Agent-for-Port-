## 1. Reproducible project scaffold

- [x] 1.1 Verify the active toolchain reports Node 24.14.0/npm 11.9.0 and Python 3.11.9/uv 0.10.9, then create `server/pyproject.toml` with `requires-python = ">=3.11"` and generate `server/uv.lock` with the minimal FastAPI, Pydantic, HTTP transport, pytest, and server dependencies.
- [x] 1.2 Create `web/package.json`, `web/package-lock.json`, `web/index.html`, and Vite/TypeScript/Vitest/Playwright configuration using Node 24.14.0 only; defer the production entry to the tested frontend implementation task.
- [x] 1.3 Create the Module 00 root operational files `.env.example`, `.gitignore`, and `README.md` with separate development commands, optional production static hosting, and both cumulative smoke commands.
- [x] 1.4 Verify clean locked installs and configuration loading, then commit the reproducible scaffold task group without staging pre-existing unrelated changes.

## 2. Backend platform foundation

- [x] 2.1 Add focused tests under `tests/unit/project_setup/` and `tests/integration/project_setup/` for the exact health schema, `ApiError` envelope, synthetic unhandled-exception 500 mapping with trace ID, and secret-safe configuration; do not add Module 03 business tests for 404/409/422.
- [x] 2.2 Implement the application factory, typed settings, structured logging, `HealthResponse`, `ApiError`, health route, and exception mapping in `server/app/main.py` and `server/app/core/` until task 2.1 passes.
- [x] 2.3 Add tests for first-call `LLM_API_KEY` validation, zero implicit retries, injected HTTP transport, and structured response metadata, then implement the generic OpenAI-compatible client under `server/app/core/` without role prompts or business schemas.
- [x] 2.4 Add deterministic backend discovery/conflict tests, then implement `RouterDescriptor` discovery through `server/app/modules/__init__.py` and `server/app/core/` with import-path ordering and fail-closed duplicate module ID or method/path behavior.
- [x] 2.5 Add integration tests for disabled static hosting, enabled `web/dist` hosting, SPA fallback, missing-build failure, and `/api` precedence, then implement the production-only static-hosting switch in the Module 00 application factory.
- [x] 2.6 Add the backend health smoke test under `tests/smoke/project_setup/`, run the backend unit/integration/smoke suites, and commit the backend platform task group without unrelated paths.

## 3. Frontend application shell

- [ ] 3.1 Add Vitest cases for descriptor ordering, duplicate route IDs, duplicate mount/path providers, and mount/path mismatches, then implement the `import.meta.glob` route registry under `web/src/app/`.
- [ ] 3.2 Add Vitest rendering/navigation cases, then implement `web/src/main.tsx`, the application shell, error boundary, navigation, and neutral fallbacks for `/scenarios`, `/overview`, `/negotiation`, and `/reports` under `web/src/app/`.
- [ ] 3.3 Configure Playwright and add `web/tests/smoke/project_setup/` coverage proving that all four stable URLs are navigable without any later business module.
- [ ] 3.4 Run Vitest and Playwright for the frontend shell, then commit the frontend task group without unrelated paths.

## 4. Verification and module handoff

- [ ] 4.1 Run the complete Module 00 backend unit/integration suite and frontend Vitest suite with the D-028 Node 24.14.0 and Python 3.11.9 baseline; record exact commands and results.
- [ ] 4.2 Run both cumulative smoke commands exactly as contracted: `uv run --project server pytest tests/smoke -q` and `npm --prefix web run test:e2e`.
- [ ] 4.3 Run `codegraph init -i`, verify CodeGraph index health, and retain only the generated `.codegraph/` state owned by Module 00.
- [ ] 4.4 Compare the implementation diff with the ownership list in `方案/docs/modules/00-project-setup.md`; exclude pre-existing unrelated deletions and `UI效果图/`, and remove or justify any new path outside Module 00, approved global docs, or this OpenSpec change.
- [ ] 4.5 Reconcile `方案/docs/modules/00-project-setup.md` and `方案/docs/progress.md` with implemented behavior and test evidence; update `方案/docs/decisions.md` only if implementation creates a genuinely new durable decision.
- [ ] 4.6 Run OpenSpec verification for `module-00-project-setup`, review all remaining checkboxes, then prepare sync/archive and module handoff without entering Module 01.
- [ ] 4.7 Commit the verified Module 00 reconciliation and OpenSpec handoff artifacts without staging pre-existing unrelated changes.
