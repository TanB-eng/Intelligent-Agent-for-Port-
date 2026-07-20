## Why

Module 05 currently terminates a non-consensus multi-agent run with immediate deterministic fallback and cannot recover an empty candidate set. Module 06 is required to insert the product's bounded concession mechanism, one regenerated candidate set, one second evaluation round, and an explicit business-infeasible terminal path while preserving original preference scoring, hard constraints, replay integrity, and the existing fallback order.

## What Changes

- Add the Module 06 concession domain: five deterministic patch types, role/conflict binding, whole-batch validation, one-transaction persistence, one-way relaxation, once-per-action enforcement, and predicted-versus-realized effects.
- Add a complete two-round coordination graph covering direct first-round selection, non-consensus concessions, empty-first-set concessions, candidate regeneration, second-round selection, existing Module 05 fallback, and `completed + feasible=false` termination.
- Extend Module 04's public `CandidateService` boundary with concession-aware regeneration that keeps the original `ReferencePreferenceSet` for strict scoring, uses effective actions only for generation, records supersession/concession lineage, and returns deterministic infeasibility when no option survives.
- Extend Module 05's published single-round/persistence behavior to accept rounds 1 and 2, persist one response batch per candidate set, and reuse the unchanged deterministic fallback algorithm.
- Extend Module 03's strategy-executor registry with deterministic provider priority so Module 06 can replace the Module 05 single-round `multi_agent` slice without an import cycle, and compose the Module 06 read bundle into `RunDetail` without direct table access or an HTTP/state-machine change.
- Make Module 06 the final composition provider for the existing negotiation/report mounts, reusing Module 05 views, preserving Module 04 candidate ownership, and adding concession, published-ID supersession, effect, and infeasibility states.
- Add Module 06 unit, integration, contract, backend smoke, and Playwright coverage; retain all Module 00–05 cumulative smoke and Module 02 golden-hash gates.
- No new HTTP routes, dependencies, migrations framework, model provider, scheduling rules, candidate truncation rules, fallback ordering, SSE/checkpoint/recovery behavior, or time-budget behavior.

## Capabilities

### New Capabilities

- `concession-domain`: Module 06 types, five patch rules, generated choices, validation, owned persistence, atomic application, and effect accounting.
- `two-round-coordination`: Bounded orchestration of first round, concession application, regeneration, second round, fallback invocation, replay, and business-infeasible termination.
- `concession-fallback-frontend`: Composed negotiation/report presentation for concessions, superseded candidates, predicted/realized effects, and infeasible results.

### Modified Capabilities

- `run-lifecycle-persistence`: Replace import-order-dependent single executor registration with priority-based composition and make the persisted multi-agent lifecycle use the Module 06 provider when present.
- `deterministic-candidate-pipeline`: Add concession-aware round-two regeneration, original-versus-effective preference separation, lineage, and a deterministic empty-set diagnostic result.
- `negotiation-response-consensus`: Generalize the published single-round evaluator from round one only to either current round and make response batch identity round/candidate-set specific.
- `consensus-persistence-replay`: Persist and report both response rounds and applied concession references/counts without changing replay or table ownership.
- `consensus-reporting-frontend`: Transfer the final `/negotiation` and `/reports` composition provider to Module 06 while retaining and reusing Module 05 views/components.

## Impact

- New owned paths: `server/app/modules/concessions_fallback/`, `web/src/features/concessions_fallback/`, and Module 06 unit/integration/smoke directories.
- Narrow compatibility edges: Module 03 executor registration/`RunDetail` projection, Module 04 candidate regeneration, Module 05 round-aware response persistence/registration, and Module 05 route-descriptor handoff. These changes do not transfer table, algorithm, component, or HTTP ownership.
- Contract versions: consolidated document 2.5; Module 03 section 5 and Module 04–06 section 6 source contracts 1.4.
- Data: one new Module 06-owned `concessions` table in the rebuildable development `app.db`; no Alembic migration and no changes to existing tables.
- Compatibility risk is limited to executor-provider selection and frontend mount handoff; equal-priority providers and duplicate mounts fail deterministically. Rollback removes the Module 06 provider/table and restores the Module 05 descriptors, leaving earlier stored run/candidate/consensus records untouched.
