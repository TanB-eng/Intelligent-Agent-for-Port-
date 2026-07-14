# quality-baseline Specification

## Purpose
TBD - created by archiving change module-00-project-setup. Update Purpose after archive.
## Requirements
### Requirement: Locked implementation runtimes and dependencies
The project SHALL use the D-028 baseline Node 24.14.0/npm 11.9.0 and Python 3.11.9/uv 0.10.9 to generate and consume `web/package-lock.json` and `server/uv.lock`.

#### Scenario: Runtime preflight
- **WHEN** implementation begins or lock files are regenerated
- **THEN** the active runtimes report Node 24.14.0, npm 11.9.0, Python 3.11.9, and uv 0.10.9

#### Scenario: Clean dependency installation
- **WHEN** dependencies are installed from the committed lock files in a clean environment
- **THEN** npm and uv resolve the same locked dependency graph without manual package additions

### Requirement: Focused Module 00 test baseline
The project SHALL provide pytest, Vitest, and Playwright configurations and tests limited to Module 00 contracts, registries, application shell, static-hosting boundary, and navigation.

#### Scenario: Focused test suites run
- **WHEN** the backend unit/integration tests and frontend Vitest suite execute
- **THEN** they verify health, the ApiError envelope and 500 mapping, deterministic registration/conflicts, shell fallbacks, and static-hosting behavior without testing Module 01-10 business logic

### Requirement: Two cumulative smoke commands
The project SHALL establish `uv run --project server pytest tests/smoke -q` and `npm --prefix web run test:e2e` as the backend and browser cumulative smoke commands.

#### Scenario: Module 00 smoke baseline
- **WHEN** both cumulative smoke commands run after the skeleton is started or through their configured web servers
- **THEN** the backend health path and all four frontend navigation paths pass

### Requirement: CodeGraph baseline
The project SHALL initialize CodeGraph after the source skeleton exists and SHALL keep the generated `.codegraph/` state within Module 00 ownership.

#### Scenario: Index health after skeleton creation
- **WHEN** `codegraph init -i` completes against the new backend and frontend sources
- **THEN** CodeGraph reports an initialized healthy index for the repository

### Requirement: Module boundary remains clean
Module 00 SHALL modify only its declared files, its platform contract and architecture/progress/module documents, and its OpenSpec change artifacts.

#### Scenario: Boundary diff before implementation completion
- **WHEN** changed paths are compared with the Module 00 ownership list
- **THEN** no scenario data, business database, scheduler, agent, run API, SSE, evaluation, or business UI implementation appears
