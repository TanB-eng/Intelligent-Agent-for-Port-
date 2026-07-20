## Why

The current scenario console requires operators to translate a typhoon description into structured overrides by hand, so the first product journey beat—natural-language event interpretation with human confirmation—is missing. Module 07 must add that preview without allowing untrusted model output to create a run, bypass scenario limits, persist a second source of truth, or weaken Module 03's final confirmation and validation boundary.

## What Changes

- Add `POST /api/v1/events/parse` for scenario-bound `TYPHOON_CLOSURE` parsing, exact closed response/error contracts, an 8-second stage budget, and at most one retry or one targeted repair.
- Add a stateless `EventParseService` that uses the existing structured model transport, validates every output against the selected scenario, returns warnings/provenance, and performs no database or run write.
- Add a Module 07 event-parse panel with explicit “model suggestion” attribution, preview-before-apply behavior, stale-response protection, and manual-form fallback on model failure.
- Add a narrow Module 03-owned `ScenarioConsoleEventExtension` render port whose atomic `applyDraftOverrides` callback both replaces the draft and invalidates confirmation.
- Transfer the unique `/scenarios` route descriptor from Module 03 to Module 07 for static composition while Module 03 retains the console, form, confirmation, run submission, and `/overview` descriptor.
- Add Module 07 unit, API integration, frontend, backend smoke, and two Playwright acceptance paths; retain all Module 00–06 cumulative smoke and Module 02 golden gates.
- No database table, migration, dependency, global route, strategy selector, run-state change, SSE/checkpoint behavior, scheduling/coordination behavior, or server-side parse history.

## Capabilities

### New Capabilities

- `event-parse-api`: Scenario-bound event parsing request/response models, validation, model-call budget, repair/retry behavior, errors, provenance, and no-side-effect guarantees.
- `event-parse-frontend`: Model-suggestion preview, explicit application into the structured draft, confirmation invalidation, stale-response protection, fallback behavior, and end-to-end acceptance journeys.

### Modified Capabilities

- `fcfs-run-frontend`: Publish the narrow event extension port, atomically apply suggested overrides, and hand the `/scenarios` descriptor to Module 07 without changing the existing console/run semantics or `/overview` ownership.

## Impact

- New owned paths: `server/app/modules/event_parse/`, `web/src/features/event_parse/`, and Module 07 unit/integration/smoke directories.
- Controlled Module 03 frontend edges: `ScenarioConsole.tsx`, `routes.tsx`, and their direct colocated tests only; no Module 03 backend or database changes.
- Public contract versions: consolidated contract 2.6, Module 03 section 5 version 1.5, and Module 07 section 7 version 1.1. `ParsedEvent` now echoes `scenario_id`; no existing implemented API response changes.
- Direct dependencies remain one-way from Module 07 to Modules 00, 01, and 03. Module 03 accepts a renderer/callback but never imports Module 07.
- Rollback removes the Module 07 router/feature and restores Module 03's `/scenarios` descriptor. No stored data, hashes, run records, or external migration require rollback.
