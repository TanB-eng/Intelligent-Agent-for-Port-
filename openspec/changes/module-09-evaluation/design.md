## Context

Modules 00–08 are archived and verified. Module 01 freezes scenarios and owns canonical hashes; Module 02 owns FCFS, scheduling, simulation, and result hashes; Module 03 owns run/event persistence and the interactive active slot; Module 04 owns proposals, references, candidates, and strict candidate scoring; Module 05/06 own evaluation, selection, concessions, and the complete two-round graph; Module 08 owns reliable execution/checkpoints and currently provides `/reports`. Module 09 must compare FCFS, single-agent, and multi-agent without changing any of those rules or writing their tables directly.

The central experimental unit is `(scenario_id, repeat_index)`. It has one frozen snapshot and one persisted three-role reference preference set. Multi-agent uses that set as its first proposals, single-agent sees the same candidates/preferences but has no collaboration, and FCFS is scored afterward against the same preferences. The main batch uses 10 scenarios, three model-backed repeats, and one deterministic FCFS execution per scenario: 70 strategy runs but 90 scored observations.

D-046 authorizes four narrow edges, an approved Module 04 addendum, and an approved Playwright add-only addendum. Module 03 adds a local-only lifecycle port whose runs never take the HTTP active slot. Module 04 publishes a side-effect-free persisted-reference lookup on `CandidateService`. Module 06 adds optional reference/repeat parameters with an exact legacy default. Module 08 adds an evaluation method without changing its existing callable or router. Module 09 takes only the `/reports` descriptor and composes the exported Module 08 view. Browser acceptance may add exactly `web/tests/smoke/evaluation/evaluation.spec.ts`; Playwright configuration and existing browser tests stay unchanged. No dependency or lockfile change is allowed.

## Goals / Non-Goals

**Goals:**

- Produce a same-source, traceable 70-run archive and 90 scoring observations for FCFS, single-agent, and multi-agent.
- Implement the D-003/D-004 seven-action strict scorer with integer ratios, N/A, and explicit concession/override exclusion.
- Gate real spending before any request-capable client or run exists; run the entire CI path with zero-cost fakes.
- Persist exact descriptive statistics, paired differences, costs/model versions, and the preregistered allowed claim.
- Publish one read-only latest report API and one composed `/reports` UI.
- Run real evaluation and real proposal ablation only with explicit confirmation and `LLM_API_KEY`, with honest skipped/not-run semantics otherwise.
- Preserve all Module 00–08 behavior, hashes, ownership, routes except the approved report descriptor, and cumulative tests.

**Non-Goals:**

- Changing the engine, FCFS defaults, candidate enumeration/truncation, consensus, concessions, fallback, retry/budget, checkpoint, replay, or hash rules.
- A remote evaluation-start endpoint, HTTP task lock, distributed scheduler, new infrastructure, migration framework, dependency, or lockfile change.
- More than two local concurrent executions, dynamic scenario discovery beyond the approved evaluation config, or silently increasing repeats.
- p values, significance language, causal claims, answer materials, PDF export, or hard-coded headline numbers.
- Treating fake sensitivity as real proposal value or treating missing credentials as measured success.

## Decisions

### 1. Separate 70 strategy executions from 90 scoring observations

`evaluation_runs` is one batch row. `evaluation_results` stores one scored observation keyed by `(evaluation_id, strategy, scenario_id, repeat_index)`. For single-agent and multi-agent each observation references its own strategy run. FCFS executes once per scenario and its one `strategy_run_id` is referenced by three observations, each scored against that repeat's reference set. A completed main batch must have 70 distinct owner run IDs and 90 unique observation keys.

This resolves the apparent conflict between FCFS repeat count one and the requirement that every repeat have a same-source three-arm comparison. Rerunning deterministic FCFS three times would create 90 executions without adding evidence; scoring one execution against three independently generated preference sets preserves both preregistration and traceability.

Alternatives rejected:

1. Run FCFS three times: violates the explicit 70-run acceptance count.
2. Score FCFS against only repeat zero: leaves repeats one/two without a three-arm source group.
3. Average references before scoring: destroys the per-repeat pairing and source hash invariant.

### 2. Prepare each source group before either model-backed decision arm

Module 09 freezes a scenario once through Module 01 and reuses that exact snapshot object for all arms. For each repeat it first creates the multi-agent owner run through `EvaluationRunPort`, marks it running, and calls Module 04 `ProposalService.collect_and_validate(run_id, snapshot, repeat_index)`. The returned persisted `ReferencePreferenceSet` is bound idempotently to that run. The paired single-agent run is then created with the same reference ID. The per-scenario FCFS run may remain reference-null because its three observation rows hold the three reference IDs/hashes.

The multi-agent call uses `ReliabilityRunner.run_evaluation(..., reference, repeat_index)`, so Module 06 does not recollect proposals. Before building the graph, Module 06 reads the archived value only through `CandidateService.get_reference_set(id)`; missing returns `None`, and a present value must equal the injected model exactly. This read neither writes nor changes cache/event state. The ordinary Module 06 call path omits both parameters and remains the byte fixture baseline. A missing or mismatched persisted reference, scenario, proposal run IDs, snapshot hash, or repeat fails before candidate, response, concession, selection, or event mutation.

### 3. Keep the Module 03 exception local, owner-controlled, and schema-neutral

`EvaluationRunPort` lives in `run_api_frontend/service.py` and uses narrow writer commands in `writer.py`. It persists the supplied frozen snapshot, transitions only legal states, binds at most one reference ID, and completes/fails using the existing result fields. These runs have `active_slot=null` at every state and never enter `RunWorker`; Module 09's semaphore enforces two concurrent executions.

No `runs` column is added. Evaluation membership and repeat/arm identity live in Module 09 tables. The CLI and HTTP server are not supported as concurrent workloads in one process. An interrupted CLI records remaining local runs failed/excluded during its shutdown/recovery path; it does not turn this edge into another resume system.

The key regression is not just that two evaluation runs work: ordinary concurrent HTTP creates must still yield one 202 and one 409, paused HTTP runs must still block new HTTP runs, and all five Module 03 APIs/OpenAPI shapes must remain unchanged.

### 4. SingleAgentArm reuses candidates but owns no prior-module records

The multi-agent source preparation produces the reference and current first-round candidate workspace through Module 04 owner services. `SingleAgentArm` receives that read-only workspace and reference, performs one structured selection constrained to its option IDs, permits the same single targeted repair policy, and replay-verifies the selected option through Module 02. It then asks each business-role evaluator once for a read-only post-evaluation; those responses cannot change the option and are stored as Module 09 observation evidence, not as Module 05 negotiation rows.

The isolation variable is collaboration structure: information, source preferences, candidate pool, truncation, engine, and metric formulas are the same. Single-agent has no consensus intersection, concession, coordinator, or fallback. Invalid selection after repair makes the required observation incomplete; it is not replaced by a deterministic option because that would change the arm definition.

### 5. Implement a Module 09 scorer as an explicit oracle over public values

`PreferenceScorer` consumes only public `ScenarioSnapshot`, `ReferencePreferenceSet`, `ResolvedPolicy`, `RecoveryPlan`, concessions/objections, and stable result IDs. It does not import Module 04's internal scorer. This is intentional: Module 04 scoring helps candidate truncation, whereas Module 09 owns the cross-arm final-result measure and its golden audit.

Four preference actions use type-specific exact policy preservation. Three constraint actions use the unrelaxed plan predicate, including equality at deadline/window/delay boundaries. Applied concessions and fallback-covered objections are negative strict-retention evidence, never success. Counts remain integers; ratios are compared by cross multiplication; denominator zero is null and excluded from minima/aggregates.

Golden fixtures enumerate all seven action types in retained, relaxed/conceded, and covered states. Expected counts are literals prepared independently from the scorer.

### 6. Persist only Module 09-owned batch, observation, and report records

Module 09 initializes its metadata through `AppPersistenceGateway` and writes through `submit`:

- `evaluation_runs`: batch status/config hash, 10 scenario IDs, fixed repeats, fake/real mode, configured and actual model versions, prompt/engine/metrics versions, preflight call/cost bounds, confirmation flag, timestamps, and bounded failure.
- `evaluation_results`: unique observation key, owner strategy run ID, source/reference IDs and hashes, result hashes/versions, feasibility, efficiency/coordination values, model audit references, exclusion state, and source IDs used for paired deltas.
- `evaluation_reports`: immutable completed report JSON plus completion timestamp, artifact-relative path, and the exact observation/run IDs used.

The repository never queries or mutates Module 03–08 tables. It accepts public values read from their services. A report transaction validates 10/30/30 distinct run IDs, 90 observation keys, source grouping, versions, and required fields before inserting a completed report and completing the batch. Failure leaves evidence but no latest-completed report.

Development tables follow the project's rebuildable-schema rule; no Alembic or dependency is introduced.

### 7. Use exact descriptive statistics and a closed claim decision table

All values are integers or rational numerator/denominator pairs. For n=3, exact sorted values `[x0,x1,x2]` map to q1/median/q3. This is explicitly display-only IQR, not a sampling inference. Paired deltas are computed inside matching `(scenario, repeat, snapshot_hash, preference_set_hash)` groups before aggregation. N/A samples are excluded and their counts remain visible.

The report decision table is fixed:

- coordination passes when multi-agent acceptance minus single-agent acceptance is at least 10 percentage points;
- efficiency passes when multi-agent urgent missed TEU is not higher and its total delay and simulated loss are each at most 110% of single-agent medians;
- both pass: allowed coordination-without-material-efficiency-sacrifice wording;
- only coordination passes: trade-off wording;
- coordination fails: no superiority claim.

No statistic model, API type, UI label, artifact, or dependency contains p-value behavior. Report ordering is deterministic by registered metric, arm, and stable ID.

### 8. Put the real-cost fence before client and persistence construction

CLI configuration parsing and a pure `CostEstimator` run first. In real mode without `--confirm-cost`, the command prints scenario count, 70-run composition, maximum call count, token ceiling assumptions, and cost upper bound, then exits 2. It has not constructed `OpenAICompatibleClient`, started `EvaluationRunPort`, or initialized evaluation rows. This ordering makes the zero-call guarantee testable with a constructor spy as well as a transport spy.

Fake mode selects closed scripted adapters before this fence, has calculated external cost zero, can run without confirmation, and cannot instantiate network transport. Confirmed real mode next checks non-empty `LLM_API_KEY`; absence exits with explicit skipped/not-run evidence before any run/model call. It does not silently switch to fake mode.

The model audit stores configured/actual versions, prompt versions, calls, tokens, elapsed time, bounded attempt/outcome, and costs. Different actual model versions in one real batch fail publication. Secrets, full prompts, payloads, raw responses, reasoning, and absolute paths are forbidden by model/schema tests.

### 9. Add reliability support without touching the backend router

`ReliabilityRunner.__call__` remains unchanged. A new `run_evaluation` uses the same private execution helper/controller as `__call__`, but forwards `reference` and `repeat_index` to the Module 06 runtime. `runner.py` owns the implementation and `reliability/__init__.py` exports the public class/method; `test_runner.py` proves evaluation forwarding, redaction, checkpointing, and the legacy signature fixture.

Module 09 constructs a local runner with explicit `CheckpointAdapter`, `build_runtime(run_service.persistence, run_service.events, client)`, structured model client, and monotonic clock. It never imports router `_runner`. `reliability/router.py` and `test_router.py` are excluded. If implementation reveals a genuine need to alter them, work stops for a new file-level approval.

### 10. Transfer `/reports` atomically and compose the existing view

Module 08 removes only its `/reports` descriptor from `routes.tsx` while retaining `/negotiation` and exporting the existing `ReliabilityReportPage`. Module 09's own route descriptor becomes the unique `/reports` provider and renders that component plus `EvaluationOverview`. The handoff task changes Module 08 route code/test and Module 09 route code/test together, then runs registry, full Vitest, build, and Playwright.

The evaluation view fetches only `GET /api/v1/evaluations/latest`. It displays server-calculated statistics/claim and provenance, labels IQR as descriptive, handles N/A, distinguishes fake from confirmed real evidence, and uses error codes. It contains no hard-coded business result or client-side alternate claim. `/negotiation` and the backend router are untouched.

The browser acceptance edge is add-only at `web/tests/smoke/evaluation/evaluation.spec.ts`. It mocks only the existing run/event/latest reads needed to exercise `/reports`; it must not alter Playwright configuration or an existing smoke file. The focused file and the complete serial Playwright suite are both required before task 4.9 completes.

### 11. Keep fake sensitivity and real business-value ablation separate

Fake-model tests first prove that controlled proposal changes propagate through candidates/scoring/reporting with zero cost. This is deterministic CI evidence about pipeline sensitivity only.

The real ablation runs later, outside CI, only after fake acceptance, explicit cost confirmation, and credentials. It pairs the full real-proposal condition with a preregistered neutral/disabled-proposal condition under identical snapshots, reference scoring, engine, truncation, and model-version window. It reports only exact descriptive paired differences. Missing credentials, incomplete pairs, or version/hash mismatch yield skipped/incomplete and no business-value conclusion.

### 12. Fail closed at every publication boundary

Failures are recorded with closed reasons: cost not confirmed (preflight exit, no batch), credentials missing (not-run), invalid model output, partial strategy failure, source/hash mismatch, version mismatch, unavailable metric, integrity failure, or persistence failure. Business infeasibility is a valid scored result with null plan metrics where specified; it is not a system failure. N/A is not zero.

Only a fully validated completed batch can insert `evaluation_reports` and be returned by latest API. The GET endpoint is side-effect-free and returns `404 NOT_FOUND` when no completed report exists. No retry or exclusion rule silently reduces the required main sample.

### 13. Provide one lazy, explicit production composition for the local CLI

The completed test-injected CLI exposed a production gap: `main()` passed neither a real-client factory nor a runner factory, and the archived real plan contained audit fields rejected by the closed CLI config. Module 09 therefore owns a small `composition.py` that explicitly constructs the public Module 03 run service/`EvaluationRunPort`, Module 04 proposal and candidate services, Module 08 `ReliabilityRunner` with its own checkpoint adapter and Module 06 runtime factory, Module 09 single-agent OpenAI-compatible selection/evaluation adapters, repository, runner, report/statistics builders, and audit writer. It must not import the Module 08 router singleton or access previous-module persistence internals.

`cli.py` remains the policy boundary. It parses and prints the conservative preflight before loading any environment file. Real mode without `--confirm-cost` exits 2 without reading `.env`, constructing settings/client/runner, starting storage, or creating a batch. After confirmation, default execution loads `D:/Github项目/港航智能体/.env` through the existing `Settings` model; process environment values take precedence. `LLM_API_KEY` is required, while `LLM_BASE_URL` and `LLM_MODEL` select the OpenAI-compatible endpoint and model. Injected factories and injected environment mappings remain supported for deterministic tests and never consult the developer's real `.env`.

The default runner owns one complete invocation: start owner services, initialize Module 09 storage, create and transition the evaluation batch, execute the 70 strategy runs/90 observations, build exact statistics and the preregistered report, publish atomically, write the redacted audit under the configured artifact root, and stop checkpoint/run resources in `finally`. Failure records a closed failed batch and publishes no latest report. A separate closed `real-evaluation-config.json` contains only non-secret CLI inputs; the broader `real-evaluation-plan.json` remains an audit plan and is not treated as executable configuration.

The root `.gitignore` already contains `.env`, so no ignore-rule change is required. No `.env` contents, placeholder key, dependency, lockfile, HTTP API, router, or previous-module rule changes are introduced.

## Risks / Trade-offs

- **[One FCFS run maps to three observations and could inflate run counts]** → Store strategy run IDs separately, enforce exactly 10 distinct FCFS IDs and 90 unique observation keys, and display execution versus observation counts explicitly.
- **[Local evaluation runs are non-terminal with `active_slot=null`]** → Restrict construction to the non-HTTP port, disallow concurrent server/CLI workload, enforce a CLI shutdown failure sweep, and retain the complete HTTP lock regression.
- **[Precollecting proposals could duplicate multi-agent calls]** → Inject the exact persisted reference into Module 06/08 and assert proposal call count does not increase after source preparation.
- **[Optional Module 06 parameters could change ordinary serialization]** → Keep defaults exactly `reference=None, repeat_index=0` and compare the full scripted call/event/read-bundle fixture byte-for-byte.
- **[A second local ReliabilityRunner could drift from the router singleton]** → Construct the same exported class with the same public dependencies and test both legacy and evaluation entry paths; do not duplicate retry/checkpoint logic.
- **[n=3 quartile conventions vary]** → Contract the exact order-statistic rule and label it display-only.
- **[Real model version changes mid-batch]** → Run in a short window, preserve every actual version, fail publication on mixing, and never merge batches.
- **[Static report handoff can produce duplicate or missing descriptors]** → Apply removal/addition atomically and gate on registry, build, and complete Playwright.
- **[Large 70-run real evaluation may be expensive or interrupted]** → Preflight a conservative upper bound, require explicit confirmation, cap concurrency at two, retain every owner run/audit, and publish nothing incomplete.

## Migration Plan

1. After explicit tasks approval, record the implementation start and run Module 00–08 baselines; do not create a new branch or apply before approval.
2. Implement strict scorer and single-agent closed models/tests inside Module 09.
3. Add and regression-test the exact Module 03, Module 06, and Module 08 approved backend edges; stop if any unapproved file is required.
4. Implement the CLI preflight and fake adapters, then Module 09 persistence and the 10-scenario zero-cost 70-run/90-observation flow with concurrency instrumentation.
5. Implement exact report statistics, preregistered claim builder, audit artifact, latest API, and contract tests.
6. Implement evaluation UI and atomically hand `/reports` from Module 08 to Module 09 while composing the existing view.
7. Run all Module 09 tests, each Module 00–08 affected/cumulative suite separately, backend smoke, golden oracle, full Vitest/build/Playwright, ownership scans, strict OpenSpec validation, and CodeGraph status.
8. Only when `LLM_API_KEY` exists and cost is confirmed, run the real short-window evaluation and real ablation; otherwise record skipped/not-run and make no real evidence claim.

Rollback removes Module 09 runtime/API/frontend/tests/tables from the development database, restores the Module 08 `/reports` descriptor, and leaves the optional Module 03/06/08 compatibility ports unused or reverts them with their direct tests. It requires no app.db data migration, dependency rollback, lockfile change, checkpoint conversion, or hash change.

## Open Questions

None. D-046 fixes the four controlled edges, router exclusion, descriptor handoff, compatibility guards, and real-credential semantics. Implementation remains blocked until the user approves `tasks.md`.
