from pathlib import Path

import httpx
from fastapi import FastAPI

from app.core.model_client import StructuredModelResponse
from app.modules.event_parse import EventParseService
from app.modules.event_parse.router import create_router, get_event_parse_service
from app.modules.scenario_data import ScenarioService


SERVER_ROOT = Path(__file__).resolve().parents[3] / "server"


class FakeEventParseClient:
    def __init__(self) -> None:
        self.mode = "success"

    async def complete(self, _request):
        if self.mode == "unavailable":
            raise httpx.TransportError("smoke transport unavailable")
        return StructuredModelResponse(
            json_payload={
                "event_type": "TYPHOON_CLOSURE",
                "suggested_overrides": {
                    "closure_minutes": 360,
                    "closed_berth_ids": ["berth-c1"],
                    "available_crane_count": 3,
                },
                "warnings": [],
            },
            configured_model="deepseek-chat",
            actual_model_version="deepseek-smoke",
            input_tokens=12,
            output_tokens=9,
            elapsed_ms=1,
        )


def create_parse_service(client: FakeEventParseClient) -> EventParseService:
    return EventParseService(
        ScenarioService(SERVER_ROOT / "data" / "scenarios"),
        client,
    )


def build_parse_app() -> FastAPI:
    client = FakeEventParseClient()
    app = FastAPI()
    app.include_router(create_router(), prefix="/api/v1")
    app.dependency_overrides[get_event_parse_service] = lambda: create_parse_service(client)
    return app
