# historical-run-replay Specification

## Purpose
TBD - created by archiving change module-08-reliability. Update Purpose after archive.
## Requirements
### Requirement: Replay API returns an explicitly attributed compatible source
`GET /api/v1/runs/{run_id}/replay` SHALL select a completed historical run with the same scenario ID, strategy, and compatible reliability contract major version, SHALL return a `ReplayBundle` labeled `historical_replay`, and SHALL expose the source run ID, read-only run detail, and ordered committed events.

#### Scenario: Compatible history exists
- **WHEN** a paused or failed requested run has multiple compatible completed sources
- **THEN** the API chooses the first by `updated_at desc, run_id asc`, returns `200`, sets `run.replay_mode=true`, and emits events sorted by seq without duplicates

#### Scenario: History is incompatible or absent
- **WHEN** no completed source matches scenario, strategy, and contract major version
- **THEN** the API returns `404 NOT_FOUND` and does not substitute another scenario or strategy

### Requirement: Historical replay is read-only and never represented as live
Replay SHALL NOT create a run, acquire an active slot, append an event, call a model, alter a checkpoint, or use live/SSE wording; resume and other write controls MUST be disabled for replay data.

#### Scenario: Replay bundle is loaded
- **WHEN** the frontend displays a valid replay bundle
- **THEN** it shows `historical_replay` and the source run ID prominently and exposes no resume action for the source

#### Scenario: Replay endpoint is called repeatedly
- **WHEN** the same replay request is made more than once
- **THEN** all app/checkpoint row counts and source/request run states remain unchanged

### Requirement: Replay failure does not alter the interrupted run
The replay loader SHALL treat the requested run only as a compatibility key and SHALL leave its paused/failed status, active slot, pause reason, checkpoint, and events unchanged on success or failure.

#### Scenario: Source read fails validation
- **WHEN** a candidate historical source has corrupt or contract-invalid detail/events
- **THEN** that source is not returned, the request fails safely when no other compatible source exists, and the requested run remains unchanged
