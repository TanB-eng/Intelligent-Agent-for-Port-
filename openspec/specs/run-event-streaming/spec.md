# run-event-streaming Specification

## Purpose
TBD - created by archiving change module-08-reliability. Update Purpose after archive.
## Requirements
### Requirement: SSE emits committed RunEvents in sequence
`GET /api/v1/runs/{run_id}/events` SHALL return `text/event-stream`, SHALL encode each business event with `id=<RunEvent.seq>`, `event=run_event`, and one-line contract-valid `RunEvent` JSON, and SHALL publish no business event before Module 03 has committed it.

#### Scenario: Client connects without a cursor
- **WHEN** an existing run has committed seq 1 through 3 and the client omits `Last-Event-ID`
- **THEN** the stream emits business IDs 1,2,3 in order before waiting for new events

#### Scenario: Unknown run connects
- **WHEN** the path references a run that does not exist
- **THEN** the API returns `404 NOT_FOUND` before opening an SSE stream

### Requirement: Catch-up and live handoff is gap-free and duplicate-free
The SSE service SHALL first read all committed events with `seq > Last-Event-ID`, SHALL subscribe to commit notifications, SHALL perform a second persisted read above the last emitted seq, and SHALL de-duplicate all later notifications by seq.

#### Scenario: Event commits during subscription handoff
- **WHEN** an event commits after the first catch-up query but before the live subscription is fully active
- **THEN** the client receives that event exactly once through the second read or the notification path

#### Scenario: Notification is duplicated
- **WHEN** the broker receives the same committed seq more than once
- **THEN** only one business SSE frame is emitted for that seq

#### Scenario: Cursor is beyond current storage
- **WHEN** `Last-Event-ID` is greater than the current maximum seq
- **THEN** the server emits no fabricated gap event and waits for a future seq greater than the cursor

### Requirement: Last-Event-ID validation is closed and deterministic
The endpoint SHALL accept a non-negative base-10 integer cursor only, SHALL emit events strictly greater than it, and SHALL reject malformed or negative values with `422 VALIDATION_ERROR`.

#### Scenario: Existing cursor reconnects
- **WHEN** a client reconnects with `Last-Event-ID: 12`
- **THEN** no event with seq at most 12 is emitted and the first eligible event is 13

#### Scenario: Cursor is malformed
- **WHEN** the header is blank, fractional, signed negative, or non-numeric
- **THEN** the endpoint returns `422 VALIDATION_ERROR` without changing run state

### Requirement: Heartbeats and disconnects do not affect execution
The stream SHALL send a `heartbeat` every 15 seconds of idle time with run ID and last business seq, SHALL NOT persist heartbeats or allocate seq values, and SHALL isolate client cancellation or backpressure from the background run.

#### Scenario: Stream is idle
- **WHEN** no business event is available for 15 seconds under a virtual clock
- **THEN** one heartbeat is emitted with the last business seq and the next business event retains the next contiguous persisted seq

#### Scenario: Client disconnects
- **WHEN** the SSE consumer closes, refreshes, or becomes slow
- **THEN** only its subscription is removed; the worker, run status, checkpoint, and event writer continue unchanged
