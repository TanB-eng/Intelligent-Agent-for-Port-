## ADDED Requirements

### Requirement: Real-model evaluation is credential-gated and outside CI
The real evaluation SHALL run only after fake-model acceptance passes, `--confirm-cost` is present, and `LLM_API_KEY` is non-empty; it SHALL execute the configured scenarios in a short time window and SHALL remain excluded from CI.

#### Scenario: Prerequisites are satisfied
- **WHEN** an operator explicitly confirms cost with valid credentials after fake acceptance
- **THEN** the real batch records configured/actual model versions, tokens, elapsed times, costs, hashes, and run IDs without changing the fake test result

#### Scenario: Credentials are unavailable
- **WHEN** the real task is reached without `LLM_API_KEY`
- **THEN** it is recorded skipped/not-run, no real client call occurs, and implementation verification can pass only for the fake pipeline while making no real-model claim

### Requirement: Real proposal ablation tests business value without changing the engine
The real-model ablation SHALL compare the full real proposal condition with a preregistered neutral/disabled-proposal condition using the same snapshots, reference scoring rules, engine, candidate truncation, and metrics, and SHALL attribute only observed paired differences.

#### Scenario: Ablation pair completes
- **WHEN** both conditions produce valid observations under the same source and model-version window
- **THEN** the audit reports their exact paired descriptive differences and source hashes without a p value or causal overclaim

#### Scenario: Ablation condition is incomplete
- **WHEN** either condition fails or versions/source hashes differ
- **THEN** the ablation is marked incomplete and no business-value conclusion is published

### Requirement: Fake and real ablations remain separate evidence layers
The report SHALL distinguish CI fake-model pipeline sensitivity from non-CI real-model proposal business value and MUST NOT use one as proof of the other.

#### Scenario: Only fake sensitivity has run
- **WHEN** CI completes without a valid real ablation
- **THEN** the audit may state that the pipeline responds to proposal changes but not that real proposals add business value
