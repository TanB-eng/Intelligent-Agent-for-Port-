from contextlib import asynccontextmanager
from types import SimpleNamespace

from fastapi import FastAPI
from fastapi.testclient import TestClient


@asynccontextmanager
async def _lifespan(_app):
    yield


def test_reliability_router_validates_sse_cursor_and_returns_resume_202() -> None:
    from app.modules.reliability.models import ResumeRunResponse
    from app.modules.reliability.router import create_router

    class Runs:
        async def get_run(self, run_id):
            return object()

    class Broker:
        calls = []

        async def stream(self, run_id, cursor):
            self.calls.append((run_id, cursor))
            yield 'event: heartbeat\ndata: {"run_id":"run-1","last_event_seq":3}\n\n'

    class Resume:
        async def resume(self, run_id):
            return ResumeRunResponse(
                run_id=run_id,
                resume_from_stage="round_2_candidates",
                last_completed_event_seq=4,
            )

    class Replay:
        async def load(self, run_id):
            return {"mode": "historical_replay", "requested_run_id": run_id}

    app = FastAPI()
    app.include_router(
        create_router(Runs(), Broker(), Resume(), Replay(), lifespan=_lifespan),
        prefix="/api/v1",
    )
    with TestClient(app) as client:
        malformed = client.get(
            "/api/v1/runs/run-1/events", headers={"Last-Event-ID": "bad"}
        )
        negative = client.get(
            "/api/v1/runs/run-1/events", headers={"Last-Event-ID": "-1"}
        )
        stream = client.get(
            "/api/v1/runs/run-1/events", headers={"Last-Event-ID": "3"}
        )
        resumed = client.post("/api/v1/runs/run-1/resume")
        replay = client.get("/api/v1/runs/run-1/replay")
    assert malformed.status_code == negative.status_code == 422
    assert malformed.json()["error"]["code"] == "VALIDATION_ERROR"
    assert resumed.status_code == 202
    assert stream.status_code == 200
    assert stream.headers["content-type"].startswith("text/event-stream")
    assert Broker.calls == [("run-1", 3)]
    assert resumed.json() == {
        "run_id": "run-1",
        "status": "queued",
        "resume_from_stage": "round_2_candidates",
        "last_completed_event_seq": 4,
    }
    assert replay.json()["mode"] == "historical_replay"


def test_resume_conflict_uses_stable_reason_and_has_no_success_body() -> None:
    from app.modules.reliability.recovery import RunNotResumableError
    from app.modules.reliability.router import create_router

    class Resume:
        async def resume(self, run_id):
            raise RunNotResumableError("checkpoint_missing")

    app = FastAPI()
    app.include_router(
        create_router(object(), object(), Resume(), object(), lifespan=_lifespan),
        prefix="/api/v1",
    )
    with TestClient(app) as client:
        response = client.post("/api/v1/runs/run-1/resume")
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "RUN_NOT_RESUMABLE"
    assert response.json()["error"]["details"] == {"reason": "checkpoint_missing"}
