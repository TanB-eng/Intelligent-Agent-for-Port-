from pathlib import Path
import sys

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient


SERVER_ROOT = Path(__file__).resolve().parents[3] / "server"
if str(SERVER_ROOT) not in sys.path:
    sys.path.insert(0, str(SERVER_ROOT))

from app.modules.scenario_data import ScenarioService


SCENARIOS = SERVER_ROOT / "data" / "scenarios"


@pytest.fixture
def client_factory(tmp_path: Path):
    database_path = tmp_path / "app.db"

    def create() -> TestClient:
        from app.modules.run_api_frontend.persistence import Database
        from app.modules.run_api_frontend.router import create_router
        from app.modules.run_api_frontend.service import RunService
        from app.modules.run_api_frontend.writer import DatabaseWriter

        database = Database(database_path)
        service = RunService(
            ScenarioService(SCENARIOS), database, DatabaseWriter(database)
        )
        app = FastAPI()
        app.include_router(create_router(service), prefix="/api/v1")
        return TestClient(app)

    return database_path, create


def run_payload(*, available_crane_count: int = 4) -> dict:
    return {
        "scenario_id": "competition-main",
        "overrides": {
            "closure_minutes": 480,
            "closed_berth_ids": [],
            "available_crane_count": available_crane_count,
        },
        "strategy": "fcfs",
        "reference_preference_set_id": None,
    }
