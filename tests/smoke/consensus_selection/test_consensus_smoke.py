from pathlib import Path
import time

from fastapi.testclient import TestClient

from support import build_app, run_payload


def wait_for_terminal(client: TestClient, run_id: str) -> dict:
    for _ in range(200):
        detail = client.get(f"/api/v1/runs/{run_id}").json()
        if detail["status"] in {"completed", "failed"}:
            return detail
        time.sleep(0.01)
    raise AssertionError(f"run {run_id} did not reach a terminal state")


def test_multi_consensus_coordinator_success_replays_hashes(tmp_path: Path) -> None:
    with TestClient(build_app(tmp_path / "app.db")) as client:
        created = client.post("/api/v1/runs", json=run_payload())
        assert created.status_code == 202
        detail = wait_for_terminal(client, created.json()["run_id"])

    assert detail["status"] == "completed"
    assert detail["selection_mode"] == "coordinator"
    assert detail["selected_option"]["selection_mode"] == "coordinator"
    assert detail["selected_option"]["trigger_reason"] == "multiple_consensus"
    assert len(detail["selected_option"]["consensus_set_option_ids"]) > 1
    assert detail["decision_trace"]["policy_hash"] == detail["result"]["plan"]["policy_hash"]
    assert detail["decision_trace"]["plan_hash"] == detail["result"]["plan"]["plan_hash"]
    assert detail["decision_trace"]["metrics_hash"] == detail["result"]["metrics_hash"]


def test_empty_consensus_uses_visible_deterministic_fallback(tmp_path: Path) -> None:
    app = build_app(tmp_path / "app.db")
    with TestClient(app) as client:
        client.post("/test/consensus-mode/fallback")
        created = client.post("/api/v1/runs", json=run_payload())
        detail = wait_for_terminal(client, created.json()["run_id"])

    assert detail["status"] == "completed"
    selected = detail["selected_option"]
    assert selected["selection_mode"] == "deterministic_fallback"
    assert selected["trigger_reason"] == "no_consensus"
    assert selected["consensus_set_option_ids"] == []
    assert selected["objecting_agents"]
    assert selected["overridden_objections"]
    assert detail["coordination_outcome"]["forced_selection"] is True


def test_tampered_hash_fails_without_completed_report(tmp_path: Path) -> None:
    app = build_app(tmp_path / "app.db")
    with TestClient(app) as client:
        client.post("/test/consensus-mode/tamper")
        created = client.post("/api/v1/runs", json=run_payload())
        detail = wait_for_terminal(client, created.json()["run_id"])

    assert detail["status"] == "failed"
    assert detail["failure"]["code"] == "INTEGRITY_CHECK_FAILED"
    assert detail["selected_option"] is None
    assert detail["coordination_outcome"] is None
    assert detail["decision_trace"] is None
    assert detail["result"] is None
