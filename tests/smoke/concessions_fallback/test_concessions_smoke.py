from pathlib import Path
import time

from fastapi.testclient import TestClient

from concessions_support import build_app, run_payload


def wait_for_terminal(client: TestClient, run_id: str) -> dict:
    for _ in range(300):
        detail = client.get(f"/api/v1/runs/{run_id}").json()
        if detail["status"] in {"completed", "failed"}:
            return detail
        time.sleep(0.01)
    raise AssertionError(f"run {run_id} did not reach terminal state")


def test_concession_assisted_second_round_completes(tmp_path: Path) -> None:
    with TestClient(build_app(tmp_path / "app.db")) as client:
        client.post("/test/concession-mode/second_consensus")
        created = client.post("/api/v1/runs", json=run_payload())
        detail = wait_for_terminal(client, created.json()["run_id"])

    assert detail["status"] == "completed"
    assert detail["two_round_coordination_result"]["round_count"] == 2
    assert detail["concession_batch_result"]["applied"] is True
    assert detail["concessions"]
    assert len(detail["negotiation_responses"]) == 6


def test_business_infeasible_completes_without_plan(tmp_path: Path) -> None:
    with TestClient(build_app(tmp_path / "app.db")) as client:
        created = client.post(
            "/api/v1/runs",
            json=run_payload("regression-27", force_empty=True),
        )
        detail = wait_for_terminal(client, created.json()["run_id"])

    assert detail["status"] == "completed"
    assert detail["feasible"] is False
    assert detail["selected_option"] is None
    assert detail["result"]["plan"] is None
    assert detail["two_round_coordination_result"]["status"] == "infeasible"
    assert detail["negotiation_responses"] == []
