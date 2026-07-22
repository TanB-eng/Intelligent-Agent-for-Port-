## ADDED Requirements

### Requirement: Real-model preflight is non-executing without confirmation
The CLI SHALL compute and display scenario count, 70-run composition, maximum model-call count, and cost upper bound before execution. In real mode without `--confirm-cost`, it MUST exit with code 2 before constructing a request-capable real client, creating a strategy run, or making any model call.

#### Scenario: Confirmation flag is absent
- **WHEN** a real-model command passes valid configuration without `--confirm-cost`
- **THEN** preflight is printed, model-call instrumentation remains zero, no evaluation/run row is created, and exit code is 2

### Requirement: Fake mode runs the full pipeline at zero external cost
Fake mode SHALL use closed scripted models, SHALL make no network request, SHALL record estimated and actual external cost as zero, and SHALL be allowed to execute without `--confirm-cost`.

#### Scenario: CI executes fake evaluation
- **WHEN** the zero-cost fake configuration runs without credentials
- **THEN** scoring, all three arms, persistence, report building, API fixtures, and audit complete with zero external calls

### Requirement: Real mode requires credentials and short-window version consistency
Real mode SHALL require a non-empty `LLM_API_KEY` before creating runs, SHALL record configured and provider-returned model versions/tokens/timings, and SHALL fail report publication if actual model versions change within the batch.

#### Scenario: Credential is missing
- **WHEN** a confirmed real-model command starts without `LLM_API_KEY`
- **THEN** it exits before runs/calls with an explicit skipped/not-run record and does not substitute fake output as real evidence

#### Scenario: Provider model version changes
- **WHEN** successful responses in one batch report different actual model versions
- **THEN** the audit preserves both values, the batch fails version consistency, and no preregistered claim is published

### Requirement: Audit is traceable and secret-free
The evaluator SHALL store configuration hash, prompt/engine/metrics/model versions, call counts, token counts, elapsed values, bounded attempt/outcome records, result hashes, and relative artifact paths, and MUST NOT store API keys, complete prompts, input payloads, raw responses, absolute system paths, or model reasoning.

#### Scenario: Audit artifact is inspected
- **WHEN** a completed fake or real batch is serialized
- **THEN** every reported number traces to run/result/hash IDs and no forbidden sensitive field or absolute path is present

### Requirement: Default CLI loads ignored dotenv only after cost confirmation
The production CLI SHALL be executable without caller-injected factories. In confirmed real mode it SHALL load the repository-root `.env` through the existing settings contract, SHALL prefer process environment values, and SHALL use `LLM_API_KEY`, `LLM_BASE_URL`, and `LLM_MODEL` to construct the existing OpenAI-compatible client. It MUST NOT read dotenv, construct settings/client/runner, or start storage before the cost gate passes.

#### Scenario: Operator uses repository-root dotenv
- **WHEN** `.env` supplies a key, base URL, and model and the operator passes `--confirm-cost`
- **THEN** the default CLI uses those resolved settings without exposing the key in output, config, report, or audit

#### Scenario: Process environment overrides dotenv
- **WHEN** the same setting exists in both process environment and `.env`
- **THEN** the process value is used and the dotenv value remains unobserved by audit output

#### Scenario: Cost is not confirmed
- **WHEN** an executable real config is invoked without `--confirm-cost`
- **THEN** `.env` is not read and client, runner, storage, and batch factories remain untouched

### Requirement: Executable config and audit plan remain distinct
The CLI SHALL accept a closed non-secret execution config containing only preflight and evaluation inputs. The real audit plan MAY contain derived bounds and skipped/not-run evidence but SHALL NOT be accepted as an executable config or contain credentials.

#### Scenario: Real execution config is inspected
- **WHEN** the committed execution config is reviewed
- **THEN** it contains no API key, base URL secret, raw prompt, response, or absolute path and all provider connection values remain in environment settings
