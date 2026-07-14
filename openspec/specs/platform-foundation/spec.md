# platform-foundation Specification

## Purpose
TBD - created by archiving change module-00-project-setup. Update Purpose after archive.
## Requirements
### Requirement: Reproducible backend application foundation
The system SHALL provide a Python 3.11 FastAPI application that can be installed and started with uv from the Module 00 owned backend paths.

#### Scenario: Backend starts without business modules
- **WHEN** dependencies are installed from `server/pyproject.toml` and `server/uv.lock` under Python 3.11
- **THEN** the FastAPI application starts without requiring any Module 01-10 implementation

### Requirement: Exact health contract
The system SHALL expose `GET /api/v1/health` with status 200 and exactly the `HealthResponse` fields defined by the platform contract.

#### Scenario: Engine is not loaded
- **WHEN** a client calls `GET /api/v1/health` in Module 00
- **THEN** the response is `{"status":"ok","api_version":"v1","engine_version":null}` with no additional fields

### Requirement: Common error envelope and internal error mapping
The system SHALL provide the `ApiError` envelope and SHALL map an unhandled server exception to `500 INTERNAL_ERROR` with a non-empty trace identifier, without exposing a stack trace or secret.

#### Scenario: Unhandled exception is exercised through a test-only route
- **WHEN** an integration test injects a route that raises an unhandled exception
- **THEN** the response has status 500 and matches the `ApiError` envelope with code `INTERNAL_ERROR` and a non-empty `trace_id`

#### Scenario: Business error behavior remains deferred
- **WHEN** Module 00 tests the common error foundation
- **THEN** it does not add production behavior tests for 404, 409, or 422 business triggers reserved for Module 03

### Requirement: Safe configuration and logging
The system SHALL load typed configuration, emit structured operational logs, fail clearly for invalid startup configuration, and never log API keys, complete prompts, model reasoning, or unredacted model responses.

#### Scenario: Application starts without an LLM key
- **WHEN** `LLM_API_KEY` is absent and all startup-required settings are valid
- **THEN** the application and health endpoint start successfully

#### Scenario: Invalid startup configuration
- **WHEN** a startup-required setting such as the log level is invalid
- **THEN** startup fails with the setting name and without any secret value

### Requirement: Lazy generic model transport
The system SHALL provide a generic OpenAI-compatible structured transport that validates `LLM_API_KEY` only on the first real model call and performs no automatic retry.

#### Scenario: First real call has no key
- **WHEN** a caller invokes the transport without `LLM_API_KEY`
- **THEN** the call fails with a stable model configuration error and no network request is sent

#### Scenario: Successful structured response
- **WHEN** a mocked compatible endpoint returns valid JSON and usage metadata
- **THEN** the transport returns `json_payload`, configured and actual model versions, token counts, and elapsed milliseconds without applying role prompts or business schema validation

### Requirement: Convention-based backend router discovery
The system SHALL discover one `ROUTER_DESCRIPTOR` from each `server/app/modules/<module_key>/router.py`, load descriptors in normalized import-path order, and register valid routers without a central editable module list.

#### Scenario: Later module is discovered
- **WHEN** a conforming test module exports a valid descriptor
- **THEN** its routes are registered in deterministic import-path order without changing `server/app/main.py`

#### Scenario: Backend registration conflict
- **WHEN** descriptors repeat a `module_id` or expand to the same HTTP method and absolute path, or a module import fails
- **THEN** application startup fails and identifies the conflicting modules or failed import

### Requirement: Optional production static hosting
The system SHALL keep FastAPI and Vite separate in development and SHALL serve `web/dist` with SPA fallback only when the production static-hosting switch is enabled and the directory exists.

#### Scenario: Development startup has no frontend build
- **WHEN** static hosting is disabled and `web/dist` is absent
- **THEN** the backend starts normally and API routes remain available

#### Scenario: Production static hosting is enabled
- **WHEN** static hosting is enabled and `web/dist` contains an application build
- **THEN** FastAPI serves assets and non-API frontend paths through the SPA fallback without intercepting `/api` routes
