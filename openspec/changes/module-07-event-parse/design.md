## Context

Modules 00–06 are archived and provide a generic no-retry structured model transport, versioned scenario services/contracts, and a working `/scenarios` console that owns override form state, explicit confirmation, and `POST /runs`. The product's first journey beat is still absent: operators cannot ask the event-analysis agent to translate a typhoon description into a reviewable structure.

Module 07 must remain a pre-run, stateless advisory slice. It can depend only on Modules 00, 01, and 03; it cannot persist a second scenario truth, create runs, alter the main graph, or make Module 03 import a later module. The current frontend registry rejects duplicate mounts, and Module 03 owns the existing `/scenarios` descriptor, so UI composition requires an explicit ownership handoff rather than a second descriptor.

The approved docs fix the contract at consolidated version 2.6: Module 07 owns section 7 version 1.1, consumes scenario section 3 and run/console section 5 version 1.5, and echoes `scenario_id` in `ParsedEvent`. The implementation remains gated on user approval of this change's tasks.

## Goals / Non-Goals

**Goals:**

- Parse only `TYPHOON_CLOSURE` into scenario-valid, reviewable override suggestions.
- Bound model work to 8 seconds and at most two calls, with exactly one retry-or-repair opportunity.
- Preserve human authority: preview first, explicit application second, explicit Module 03 confirmation third, final Run API validation last.
- Prevent prompt injection, hallucinated entities, extra fields, stale responses, or extension errors from mutating current run inputs.
- Reuse the existing scenario console through a narrow one-way composition port and leave cumulative automated proof.

**Non-Goals:**

- New event types, server-side drafts/history, parse IDs, database tables, migrations, dependencies, model providers, or global routes.
- Run creation, strategy selection changes, scheduling, conflicts, candidates, consensus, concessions, SSE, checkpoint/recovery, or 55/85-second runtime budgeting.
- A generic plugin/slot framework, a copied scenario console, or refactoring previous modules beyond the approved two frontend edges and direct tests.
- Persisting complete prompts/responses or exposing model reasoning.

## Decisions

### 1. The parse service is a stateless application service over published Module 00/01 boundaries

`EventParseService` receives the existing structured model transport and public scenario service through constructor/runtime wiring. It validates the request and resolves the selected scenario before inference, builds a minimal schema/allowlist context, calls the model, validates a private raw-output model, and maps the result into the public `ParsedEvent`. The router owns only HTTP mapping and `ApiError` conversion.

This is preferred over calling Module 03 HTTP endpoints internally because server-to-self HTTP adds failure modes and duplicates transport concerns. Direct scenario JSON access was rejected because it bypasses Module 01 ownership. Putting parsing in Module 03 was rejected because event interpretation is Module 07's business capability and would enlarge an archived module.

No repository exists. Both successful and failed calls leave `app.db`, `runs`, and `run_events` untouched. The service returns actual model metadata and a fixed prompt version but logs neither the full prompt nor raw response.

### 2. One stage controller owns the two-attempt and 8-second invariant

Module 00's generic transport deliberately performs no automatic retry. Module 07 wraps it with one deadline and an attempt counter:

```text
prevalidate request/scenario
→ attempt 1
   ├─ valid output → return
   ├─ retryable transport error → attempt 2 as retry
   └─ invalid structured/domain output → attempt 2 as targeted repair
→ attempt 2
   ├─ valid output → return
   ├─ transport/budget failure → 503
   └─ invalid output → 422
```

A retry response cannot trigger repair, and a repaired call cannot trigger transport retry, because either would be a third call. One controller is preferred over separate retry and repair wrappers whose composition can accidentally permit three attempts. The deadline covers both calls and local validation; no background work continues after the response.

### 3. Raw model output and public response are separate closed models

The prompt requests JSON for only `event_type`, `suggested_overrides`, and `warnings`. A private Pydantic model uses `extra="forbid"`, warning bounds, and the Module 01 `ScenarioOverrides` shape. Service validation then checks berth membership and advertised numeric ranges. The public mapper adds request-owned `scenario_id`, transport-owned `model_version`, fixed `prompt_version`, and fixed `source` so the model cannot forge provenance or bind its output to another scenario.

When numeric facts are missing, the corresponding nullable override remains null. When closed berths are not established, the list remains empty. Both require warnings. Inventing defaults in the model layer was rejected because the selected scenario/form already owns defaults and the user must see ambiguity. Silently dropping unknown/extra fields was rejected because it hides prompt injection and schema drift.

### 4. The frontend uses preview state separate from Module 03 draft state

The Module 07 extension owns only `eventText`, `requestToken`, `requestStatus`, `preview`, and parse-error state. Starting a request captures a new token and scenario ID and aborts the previous request when possible. Completion updates preview only when both token and current scenario still match; scenario changes clear preview/error and invalidate the old token.

Parsing does not call the console callback. “应用建议” is the only action that invokes Module 03's atomic `applyDraftOverrides(next)`, which replaces all three fields and invalidates confirmation in the same state transition. This is preferred over two callbacks because a consumer could replace values without invalidating confirmation. Automatic form population was rejected because it blurs model advice with user-confirmed input.

The panel branches on `ApiError.error.code`. A 503 preserves the form and explicitly points to the manual path; it does not set run status or offer historical replay because no run exists. A 404 prompts scenario refresh/reselection, and 422 displays parse/input validation without parsing message text.

### 5. `/scenarios` uses a static descriptor handoff and render port

Module 03 adds an optional `ScenarioConsoleEventExtension` prop:

```typescript
type ScenarioConsoleEventExtensionProps = {
  scenarioId: EntityId | null;
  scenarioTemplate: ScenarioTemplateView | null;
  draftOverrides: ScenarioOverrides;
  applyDraftOverrides: (next: ScenarioOverrides) => void;
};
```

Module 03's `routes.tsx` retains only `/overview`; Module 07's `routes.tsx` becomes the unique `/scenarios` provider and renders `ScenarioConsole` with the event extension. Module 03 never imports Module 07, so dependency direction remains `07 → 03`. Focused Module 03 tests can omit the optional renderer and retain existing behavior.

Three approaches were considered:

1. **Selected: static handoff plus narrow render port.** Two controlled Module 03 edges, no cycle, no duplicate form, and rollback is explicit.
2. **Generic nested-extension registry.** It would avoid descriptor handoff but adds a framework, discovery rules, conflict semantics, and global surface for one consumer; rejected as unnecessary.
3. **Module 03 imports Module 07 or Module 07 copies the console.** The first creates a reverse dependency; the second duplicates form/run ownership and drifts. Both are rejected.

The handoff does not change the stable `/scenarios` path or Module 00 mounted flag, so the platform route smoke expectation remains mounted.

### 6. Tests prove boundaries as well as behavior

Backend tests use a scripted fake transport and public scenario fixtures. Unit cases cover prevalidation, warning gaps, scenario/entity ranges, injection, attempt selection, deadlines, and provenance. API integration uses the real application discovery and a temporary Module 03 database to prove exact 200/404/422/503 envelopes and unchanged run/event counts.

Frontend unit tests use controlled deferred promises to prove stale-response behavior and the atomic callback. Playwright adds two paths: parse/apply/edit/confirm/start and 503/manual/confirm/start. Verification also runs every previous backend smoke, all Vitest, production build, all existing plus new Playwright tests, Module 02 golden hashes, contract strict validation, CodeGraph impact/status, and the start-commit ownership diff.

## Data Flow

1. Module 03 loads the selected `ScenarioTemplateView` and current draft.
2. Module 07 captures `scenario_id` and event text, then POSTs the parse request.
3. The router invokes `EventParseService`; request/scenario validation occurs before any model call.
4. The stage controller performs one model attempt and, only if needed, one retry or targeted repair inside the shared deadline.
5. Closed raw-output and scenario validation succeed; the service adds trusted provenance and returns `ParsedEvent` without persistence.
6. The frontend accepts the response only if request token and scenario still match, then displays a preview.
7. On explicit application, Module 03 atomically replaces draft overrides and invalidates confirmation.
8. After manual edit and confirmation, Module 03 alone sends `POST /runs`, which revalidates and freezes the snapshot.

## Risks / Trade-offs

- **[A consumed Module 03 frontend surface must change]** → Limit the edge to `ScenarioConsole.tsx`, `routes.tsx`, and direct tests; publish the exact port in contract section 5; run the full Module 03/frontend suite and boundary diff.
- **[Two separate failure policies could exceed the call budget]** → Centralize retry/repair/deadline selection in one stage controller and assert call counts for every branch.
- **[Model ambiguity could be mistaken for scenario defaults]** → Preserve null/empty suggestions with visible warnings; never silently inject scenario defaults into model output.
- **[Out-of-order responses could apply to another scenario]** → Require both a current request token and echoed `scenario_id`; clear tokens/previews on scenario change/unmount.
- **[Descriptor handoff can temporarily leave a fallback during rollback]** → Treat Module 03 restore and Module 07 removal as one rollback unit; registry conflict tests prevent both providers from shipping together.
- **[No persisted parse audit]** → This is intentional for MVP privacy and ownership; prompt/model provenance is visible in the response, while final run truth is the frozen snapshot. A history requirement needs a separate change.

## Migration Plan

1. Land/validate contract 2.6 and the Module 03 render-port delta tests.
2. Implement and verify the Module 07 closed models, prompt, stage controller, service, router, and no-side-effect API tests.
3. Implement the frontend client/panel/race tests while the Module 03 descriptor remains unchanged.
4. In one task group, add the optional console port, transfer `/scenarios` descriptor ownership, and add composed route tests.
5. Add backend smoke and two Playwright paths, then run all cumulative verification and ownership checks.

Rollback before release removes Module 07's router/feature/tests, restores Module 03's `/scenarios` descriptor, and removes the optional port if unused. No database, run record, scenario file, hash, lock file, or migration is changed.

## Open Questions

None. D-044 and the module charter select the static handoff, atomic callback, two-attempt policy, and no-persistence boundary. Implementation remains blocked until the user explicitly approves `tasks.md` and the controlled Module 03 edges.
