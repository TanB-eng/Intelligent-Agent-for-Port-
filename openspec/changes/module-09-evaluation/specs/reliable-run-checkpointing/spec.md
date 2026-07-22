## ADDED Requirements

### Requirement: ReliabilityRunner exposes an additive local evaluation entry
Module 08 SHALL add `run_evaluation(run_id, snapshot, reference, repeat_index)` to `ReliabilityRunner`, SHALL preserve the existing `__call__(run_id, snapshot)` signature and provider behavior, and SHALL forward validated evaluation context to the Module 06 optional runtime parameters while reusing the same checkpoint, retry, budget, and redacted audit mechanisms.

#### Scenario: Local multi-agent evaluation runs
- **WHEN** Module 09 calls `run_evaluation` with a valid persisted reference
- **THEN** the complete Module 06 graph uses that reference and its checkpoint/read bundle records the same bounded model audit, budget, and graph-version fields as an ordinary reliable run

#### Scenario: Existing priority8 execution runs
- **WHEN** RunService invokes the existing reliability provider through `__call__`
- **THEN** its signature, runtime inputs, router composition, checkpoint behavior, and output remain unchanged

#### Scenario: Router boundary is inspected
- **WHEN** Module 09 implementation paths are audited
- **THEN** it constructs the exported runner with explicit dependencies and neither reads the router private singleton nor modifies `reliability/router.py`

### Requirement: Local evaluation audit remains redacted and owner-controlled
The additive entry MUST NOT persist complete prompts, raw responses, keys, or model reasoning and MUST NOT grant Module 09 direct checkpoint database access beyond the published runner/read bundle.

#### Scenario: Evaluation checkpoint and report audit are inspected
- **WHEN** a fake or real evaluation completes a model-backed stage
- **THEN** only purpose, prompt/configured/actual model versions, tokens, elapsed time, attempt kind, bounded outcome, counters, and public result references are available to Module 09
