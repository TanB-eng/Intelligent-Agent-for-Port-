from pathlib import Path
import time

import pytest
from fastapi.testclient import TestClient

from concessions_support import build_app, run_payload


def wait_for_terminal(client: TestClient, run_id: str) -> dict:
    for _ in range(300):
        detail = client.get(f"/api/v1/runs/{run_id}").json()
        if detail["status"] in {"completed", "failed"}:
            return detail
        time.sleep(0.01)
    raise AssertionError(f"run {run_id} did not reach terminal state")


@pytest.mark.parametrize(
    ("mode", "round_count", "selection_mode"),
    (
        ("first_consensus", 1, "consensus"),
        ("first_fallback", 1, "deterministic_fallback"),
        ("second_consensus", 2, "consensus"),
        ("second_fallback", 2, "deterministic_fallback"),
    ),
)
def test_fake_model_terminal_paths(
    tmp_path: Path,
    mode: str,
    round_count: int,
    selection_mode: str,
) -> None:
    with TestClient(build_app(tmp_path / f"{mode}.db")) as client:
        client.post(f"/test/concession-mode/{mode}")
        created = client.post("/api/v1/runs", json=run_payload())
        detail = wait_for_terminal(client, created.json()["run_id"])

    assert detail["status"] == "completed"
    assert detail["selection_mode"] == selection_mode
    if round_count == 1 and mode == "first_consensus":
        assert detail["two_round_coordination_result"] is None
    else:
        assert detail["two_round_coordination_result"]["round_count"] == round_count
    assert len(detail["negotiation_responses"]) == round_count * 3


@pytest.mark.parametrize(
    "scenario_id",
    ("regression-27", "regression-28", "regression-29", "regression-30"),
)
def test_registered_infeasible_scenarios_take_planless_branch(
    tmp_path: Path, scenario_id: str
) -> None:
    with TestClient(build_app(tmp_path / f"{scenario_id}.db")) as client:
        created = client.post(
            "/api/v1/runs",
            json=run_payload(scenario_id, force_empty=True),
        )
        detail = wait_for_terminal(client, created.json()["run_id"])

    assert detail["status"] == "completed"
    assert detail["feasible"] is False
    assert detail["selected_option"] is None
    assert detail["result"]["plan"] is None
    assert detail["result"]["infeasible_reasons"]
    assert detail["negotiation_responses"] == []
    assert detail["two_round_coordination_result"]["status"] == "infeasible"
