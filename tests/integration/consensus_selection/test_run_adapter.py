from pathlib import Path
import time

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.modules.deterministic_engine import build_fcfs_policy, build_schedule, simulate
from app.modules.scenario_data import ScenarioService


SCENARIOS = Path(__file__).resolve().parents[3] / "server" / "data" / "scenarios"


def payload(strategy: str) -> dict:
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


class Reader:
    def __init__(self):
        self.values = {}

    async def read_bundle(self, run_id: str):
        return self.values.get(run_id)


class IntegrityFailure(RuntimeError):
    code = "INTEGRITY_CHECK_FAILED"


def test_multi_agent_api_lifecycle_and_read_projection(tmp_path: Path) -> None:
    from app.modules.run_api_frontend.models import StrategyExecutionResult
    from app.modules.run_api_frontend.persistence import Database
    from app.modules.run_api_frontend.router import create_router
    from app.modules.run_api_frontend.service import RunService
    from app.modules.run_api_frontend.writer import DatabaseWriter

    database = Database(tmp_path / "app.db")
    service = RunService(ScenarioService(SCENARIOS), database, DatabaseWriter(database))
    reader = Reader()

    async def execute(run_id, snapshot):
        policy = build_fcfs_policy(snapshot)
        result = simulate(snapshot, build_schedule(snapshot, policy))
        reader.values[run_id] = {
            "negotiation_responses": [
                {
                    "response_id": "response-port",
                    "agent_role": "port",
                    "round_index": 1,
                    "candidate_set_id": "set-1",
                    "acceptable_option_ids": ["option-1"],
                    "rejections": [],
                    "selected_concession_id": None,
                }
            ],
            "selected_option": {
                "option_id": "option-1",
                "candidate_set_id": "set-1",
                "selection_mode": "consensus",
                "trigger_reason": "single_consensus",
                "rationale": "三方共同接受",
                "objecting_agents": [],
                "overridden_objections": [],
                "consensus_set_option_ids": ["option-1"],
            },
            "coordination_outcome": {"stakeholder_acceptance_count": 3},
            "decision_trace": {"run_id": run_id},
        }
        return StrategyExecutionResult(
            result=result,
            selection_mode="consensus",
        )

    service.register_strategy_executor("multi_agent", execute, reader)
    app = FastAPI()
    app.include_router(create_router(service), prefix="/api/v1")
    with TestClient(app) as client:
        created = client.post("/api/v1/runs", json=payload("multi_agent"))
        assert created.status_code == 202
        run_id = created.json()["run_id"]
        terminal = None
        for _ in range(100):
            terminal = client.get(f"/api/v1/runs/{run_id}")
            if terminal.json()["status"] in {"completed", "failed"}:
                break
            time.sleep(0.01)
        repeated = client.get(f"/api/v1/runs/{run_id}")
        single = client.post("/api/v1/runs", json=payload("single_agent"))

    assert terminal is not None and terminal.json()["status"] == "completed"
    assert terminal.json()["selection_mode"] == "consensus"
    assert terminal.json()["negotiation_responses"][0]["agent_role"] == "port"
    assert terminal.json()["selected_option"]["option_id"] == "option-1"
    assert terminal.json()["coordination_outcome"]["stakeholder_acceptance_count"] == 3
    assert repeated.json() == terminal.json()
    assert single.status_code == 422
    assert single.json()["error"]["details"]["supported_values"] == [
        "fcfs",
        "multi_agent",
    ]


def test_integrity_failure_is_redacted_and_releases_active_slot(tmp_path: Path) -> None:
    from app.modules.run_api_frontend.persistence import Database
    from app.modules.run_api_frontend.router import create_router
    from app.modules.run_api_frontend.service import RunService
    from app.modules.run_api_frontend.writer import DatabaseWriter

    database = Database(tmp_path / "app.db")
    service = RunService(ScenarioService(SCENARIOS), database, DatabaseWriter(database))

    async def fail(run_id, snapshot):
        raise IntegrityFailure("raw secret detail")

    service.register_strategy_executor("multi_agent", fail, Reader())
    app = FastAPI()
    app.include_router(create_router(service), prefix="/api/v1")
    with TestClient(app) as client:
        created = client.post("/api/v1/runs", json=payload("multi_agent"))
        run_id = created.json()["run_id"]
        terminal = None
        for _ in range(100):
            terminal = client.get(f"/api/v1/runs/{run_id}")
            if terminal.json()["status"] == "failed":
                break
            time.sleep(0.01)
        second = client.post("/api/v1/runs", json=payload("multi_agent"))

    assert terminal is not None
    assert terminal.json()["failure"]["code"] == "INTEGRITY_CHECK_FAILED"
    assert "raw secret" not in str(terminal.json())
    assert terminal.json()["selected_option"] is None
    assert second.status_code == 202
