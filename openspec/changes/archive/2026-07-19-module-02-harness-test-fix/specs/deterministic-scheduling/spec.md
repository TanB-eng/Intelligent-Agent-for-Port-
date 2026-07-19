## MODIFIED Requirements

### Requirement: Regression harness respects cross-module data ownership
Module 02 SHALL provide test-only harness logic that can consume Module 01's future `server/data/scenarios/regression-manifest.json` in deterministic scenario-ID order. Production engine code MUST NOT read the manifest. Before the manifest exists, Module 02 SHALL close all engine rule coverage with fixtures under its own test directories; the later `module-01-scenario-enrichment` change SHALL own the 30 scenarios, manifest contents, target intent distribution, and final data acceptance.

The sidecar SHALL use `manifest_version="1.0"`, an `intent_counts` object with exactly the four closed keys `conflict`, `no-conflict`, `scarcity`, and `infeasible`, and a `scenarios` array of unique `scenario_id`/`intent` entries. Scarcity entries SHALL also carry a positive `minimum_total_vessel_delay_minutes`. The harness SHALL interpret `conflict` as a feasible FCFS plan with at least one vessel starting after `max(eta_minute,closure_minutes)`, `no-conflict` as a feasible plan without such resource wait, `scarcity` as a valid feasible plan whose total vessel delay reaches the declared threshold, and `infeasible` as an `Infeasible` result with no plan.

Integration acceptance SHALL separate harness independence from official-data availability. The independence test MUST run a parsed local payload with test snapshots under `tmp_path`, MUST prove the harness creates no files in its isolated target directory, and MUST NOT assert that Module 01's official manifest path is absent. A conditional official-data test SHALL skip with a reason naming `pending module-01-scenario-enrichment` when the sidecar is absent; when it exists, the test SHALL load the complete manifest, resolve snapshots from the real scenario directory through `ScenarioService`, execute every entry through the unchanged harness, and verify coverage of all four closed intents.

#### Scenario: Engine tests run without the Module 01 manifest
- **WHEN** Module 02 is tested before scenario enrichment
- **THEN** a parsed local payload runs successfully, the isolated target directory remains empty, and no assertion depends on the official path being absent

#### Scenario: Pending official manifest is explicit
- **WHEN** the official sidecar does not yet exist
- **THEN** the official-data integration test is reported as skipped with reason `pending module-01-scenario-enrichment` rather than failed

#### Scenario: Official manifest validates the complete real corpus
- **WHEN** Module 01 supplies the official sidecar and real scenario files
- **THEN** the conditional test runs every manifest entry against `ScenarioService`, validates all four intent classes, and does not modify Module 01 files or include labels in snapshots or hashes
