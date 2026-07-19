from pathlib import Path
import sqlite3
import time

from fastapi.testclient import TestClient

from conftest import run_payload


POLICY_HASH = "d9ff3ffc58060f42b500e577e5a7af595e9c04240ef08c36850e7afbe510e584"
PLAN_HASH = "07d3d28449a754fc730984aeac049be7bb2a6c1b33365e65db6c870850f24f89"
METRICS_HASH = "a90350bb8cf6c708da02146075463d95fd790a87a05ce2d3a02a685b6bd44da8"
EXPECTED_METRICS = {
    "urgent_ontime_teu": 14,
    "urgent_total_teu": 14,
    "urgent_missed_teu": 0,
    "total_vessel_delay_minutes": 810,
    "max_vessel_delay_minutes": 330,
    "recovery_minutes": 60,
    "simulated_loss_cents": 97_200,
    "changed_berth_count": 0,
}


def wait_for_terminal(client: TestClient, run_id: str) -> dict:
    for _ in range(100):
        detail = client.get(f"/api/v1/runs/{run_id}")
        assert detail.status_code == 200
        if detail.json()["status"] in {"completed", "failed"}:
            return detail.json()
        time.sleep(0.01)
    raise AssertionError(f"run {run_id} did not reach a terminal state")


def test_competition_main_http_golden_journey_persists_and_restarts(
    client_factory,
) -> None:
    database_path, create_client = client_factory
    with create_client() as client:
        created = client.post("/api/v1/runs", json=run_payload())
        assert created.status_code == 202
        run_id = created.json()["run_id"]
        terminal = wait_for_terminal(client, run_id)

    assert terminal["status"] == "completed"
    assert terminal["feasible"] is True
    assert terminal["last_event_seq"] == 3
    assert terminal["result"]["plan"]["policy_hash"] == POLICY_HASH
    assert terminal["result"]["plan"]["plan_hash"] == PLAN_HASH
    assert terminal["result"]["metrics_hash"] == METRICS_HASH
    assert terminal["result"]["efficiency_metrics"] == EXPECTED_METRICS
    assert _event_sequences(database_path, run_id) == [1, 2, 3]

    with create_client() as restarted:
        refreshed = restarted.get(f"/api/v1/runs/{run_id}")
    assert refreshed.status_code == 200
    assert refreshed.json() == terminal


def test_infeasible_http_journey_never_fabricates_executable_results(
    client_factory,
) -> None:
    _database_path, create_client = client_factory
    with create_client() as client:
        created = client.post(
            "/api/v1/runs", json=run_payload(available_crane_count=1)
        )
        assert created.status_code == 202
        terminal = wait_for_terminal(client, created.json()["run_id"])

    assert terminal["status"] == "completed"
    assert terminal["feasible"] is False
    assert terminal["result"]["infeasible_reasons"]
    assert terminal["result"]["plan"] is None
    assert terminal["result"]["efficiency_metrics"] is None
    assert terminal["result"]["metrics_hash"] is None


def _event_sequences(database_path: Path, run_id: str) -> list[int]:
    with sqlite3.connect(database_path) as connection:
        return [
            row[0]
            for row in connection.execute(
                "SELECT seq FROM run_events WHERE run_id = ? ORDER BY seq", (run_id,)
            )
        ]
