from pathlib import Path
import time

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.modules.scenario_data import ScenarioService


SCENARIOS = Path(__file__).resolve().parents[3] / "server" / "data" / "scenarios"


def client_for(tmp_path: Path) -> TestClient:
    from app.modules.run_api_frontend.persistence import Database
    from app.modules.run_api_frontend.router import create_router
    from app.modules.run_api_frontend.service import RunService
    from app.modules.run_api_frontend.writer import DatabaseWriter

    database = Database(tmp_path / "app.db")
    service = RunService(ScenarioService(SCENARIOS), database, DatabaseWriter(database))
    app = FastAPI()
    app.include_router(create_router(service), prefix="/api/v1")
    return TestClient(app)


def valid_payload(strategy: str = "fcfs") -> dict:
    return {
        "scenario_id": "competition-main",
        "overrides": {
            "closure_minutes": 480,
            "closed_berth_ids": [],
            "available_crane_count": 4,
        },
        "strategy": strategy,
        "reference_preference_set_id": None,
    }


def test_scenario_catalog_and_template_contract(tmp_path: Path) -> None:
    with client_for(tmp_path) as client:
        catalog = client.get("/api/v1/scenarios")
        detail = client.get("/api/v1/scenarios/competition-main")
        missing = client.get("/api/v1/scenarios/missing")

    assert catalog.status_code == 200
    body = catalog.json()
    assert body["total"] == len(body["items"]) == 33
    assert [item["scenario_id"] for item in body["items"]] == sorted(
        item["scenario_id"] for item in body["items"]
    )
    assert detail.status_code == 200
    assert "snapshot_hash" not in detail.json()
    assert detail.json()["allowed_override_ranges"]["available_crane_count"] == {
        "minimum": 1,
        "maximum": 4,
        "default": 4,
    }
    assert missing.status_code == 404
    assert missing.json()["error"]["code"] == "NOT_FOUND"


def test_create_poll_list_and_refresh_detail(tmp_path: Path) -> None:
    with client_for(tmp_path) as client:
        created = client.post("/api/v1/runs", json=valid_payload())
        assert created.status_code == 202
        run_id = created.json()["run_id"]
        terminal = None
        for _ in range(100):
            terminal = client.get(f"/api/v1/runs/{run_id}")
            if terminal.json()["status"] in {"completed", "failed"}:
                break
            time.sleep(0.01)
        listing = client.get("/api/v1/runs", params={"limit": 20, "offset": 0})
        refreshed = client.get(f"/api/v1/runs/{run_id}")

    assert terminal is not None
    assert terminal.status_code == 200
    assert terminal.json()["status"] == "completed"
    assert terminal.json()["result"]["metrics_hash"] == (
        "a90350bb8cf6c708da02146075463d95fd790a87a05ce2d3a02a685b6bd44da8"
    )
    assert terminal.json()["last_event_seq"] == 3
    assert listing.json()["total"] == 1
    assert refreshed.json() == terminal.json()


def test_api_errors_use_stable_envelope(tmp_path: Path) -> None:
    with client_for(tmp_path) as client:
        future = client.post("/api/v1/runs", json=valid_payload("multi_agent"))
        extra = client.post(
            "/api/v1/runs", json={**valid_payload(), "unexpected": True}
        )
        bad_query = client.get("/api/v1/runs", params={"limit": 0})
        missing = client.get("/api/v1/runs/missing")

    assert future.status_code == 422
    assert future.json()["error"]["details"] == {
        "field": "strategy",
        "supported_values": ["fcfs"],
    }
    assert extra.status_code == 422
    assert extra.json()["error"]["code"] == "VALIDATION_ERROR"
    assert bad_query.status_code == 422
    assert missing.status_code == 404


def test_evaluation_port_adds_no_http_route_or_changes_active_run_conflict(tmp_path: Path) -> None:
    with client_for(tmp_path) as client:
        paths_before = sorted(client.app.openapi()["paths"])
        first = client.post("/api/v1/runs", json=valid_payload())
        second = client.post("/api/v1/runs", json=valid_payload())
    assert paths_before == [
        "/api/v1/runs",
        "/api/v1/runs/{run_id}",
        "/api/v1/scenarios",
        "/api/v1/scenarios/{scenario_id}",
    ]
    assert first.status_code == 202
    assert second.status_code == 409
    assert second.json()["error"]["code"] == "RUN_ALREADY_ACTIVE"
