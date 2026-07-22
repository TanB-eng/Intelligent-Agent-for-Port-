## ADDED Requirements

### Requirement: Latest evaluation API returns only the latest completed report
`GET /api/v1/evaluations/latest` SHALL return the report with greatest `completed_at` and then lowest `evaluation_id`, SHALL validate the closed Module 09 response contract, and SHALL perform no write, model call, or evaluation start.

#### Scenario: Completed reports exist
- **WHEN** the endpoint is requested after multiple completed batches
- **THEN** it returns `200` with exactly the deterministic latest report, stable metric ordering, audit summary, source checks, claim flags, and relative artifact path

#### Scenario: No completed report exists
- **WHEN** storage contains no completed report or contains only queued/running/failed batches
- **THEN** it returns `404 NOT_FOUND` using `ApiError`

### Requirement: Evaluation start remains local-only
Module 09 SHALL register no POST/PUT/PATCH/DELETE evaluation route and SHALL NOT expose CLI confirmation, cost execution, or retry controls through HTTP.

#### Scenario: OpenAPI routes are inspected
- **WHEN** Module 09 router discovery completes
- **THEN** the only evaluation path is read-only `GET /api/v1/evaluations/latest`
