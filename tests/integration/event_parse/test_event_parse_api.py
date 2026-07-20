import asyncio
from pathlib import Path

import httpx

from app.core.config import Settings
from app.core.model_client import StructuredModelResponse
from app.modules.event_parse import EventParseService
from app.modules.scenario_data import ScenarioService


SCENARIO_DIRECTORY = (
    Path(__file__).resolve().parents[3] / "server" / "data" / "scenarios"
)


def valid_payload() -> dict:
    return {
        "event_type": "TYPHOON_CLOSURE",
        "suggested_overrides": {
            "closure_minutes": 480,
            "closed_berth_ids": ["berth-c1"],
            "available_crane_count": 4,
        },
        "warnings": [],
    }


def response(payload: dict) -> StructuredModelResponse:
    return StructuredModelResponse(
        json_payload=payload,
        configured_model="deepseek-chat",
        actual_model_version="deepseek-chat-test",
        input_tokens=10,
        output_tokens=8,
        elapsed_ms=1,
    )


class ScriptedClient:
    def __init__(self, *steps: object) -> None:
        self.steps = list(steps)
        self.requests = []

    async def complete(self, request):
        self.requests.append(request)
        step = self.steps.pop(0)
        if isinstance(step, BaseException):
            raise step
        return step


def build_app(tmp_path: Path, client: ScriptedClient, monkeypatch):
    database_path = tmp_path / "app.db"
    monkeypatch.setenv("PORT_AGENT_APP_DB", str(database_path))

    from app.main import create_app
    from app.modules.event_parse.router import get_event_parse_service

    app = create_app(Settings(llm_api_key=None, _env_file=None))
    service = EventParseService(ScenarioService(SCENARIO_DIRECTORY), client)
    app.dependency_overrides[get_event_parse_service] = lambda: service
    return app, database_path


def post(app, payload: dict) -> httpx.Response:
    async def request() -> httpx.Response:
        transport = httpx.ASGITransport(app=app, raise_app_exceptions=False)
        async with httpx.AsyncClient(
            transport=transport,
            base_url="http://test",
        ) as client:
            return await client.post("/api/v1/events/parse", json=payload)

    return asyncio.run(request())


def test_parse_api_returns_exact_contract_without_database_write(
    tmp_path,
    monkeypatch,
) -> None:
    client = ScriptedClient(response(valid_payload()))
    app, database_path = build_app(tmp_path, client, monkeypatch)

    result = post(
        app,
        {
            "scenario_id": "competition-main",
            "event_text": "台风封港8小时",
        },
    )

    assert result.status_code == 200
    assert result.json() == {
        "scenario_id": "competition-main",
        "event_type": "TYPHOON_CLOSURE",
        "suggested_overrides": {
            "closure_minutes": 480,
            "closed_berth_ids": ["berth-c1"],
            "available_crane_count": 4,
        },
        "warnings": [],
        "source": "model_suggestion",
        "model_version": "deepseek-chat-test",
        "prompt_version": "event-parse-v1",
    }
    assert not database_path.exists()


def test_unknown_scenario_returns_404_before_model_call(
    tmp_path,
    monkeypatch,
) -> None:
    client = ScriptedClient(response(valid_payload()))
    app, database_path = build_app(tmp_path, client, monkeypatch)

    result = post(
        app,
        {"scenario_id": "missing-scenario", "event_text": "台风封港"},
    )

    assert result.status_code == 404
    assert result.json()["error"]["code"] == "NOT_FOUND"
    assert client.requests == []
    assert not database_path.exists()


def test_closed_request_and_invalid_repair_return_api_error_422(
    tmp_path,
    monkeypatch,
) -> None:
    invalid = valid_payload()
    invalid["suggested_overrides"]["available_crane_count"] = 99
    client = ScriptedClient(response(invalid), response(invalid))
    app, database_path = build_app(tmp_path, client, monkeypatch)

    extra = post(
        app,
        {
            "scenario_id": "competition-main",
            "event_text": "台风封港",
            "confirmed": True,
        },
    )
    invalid_model = post(
        app,
        {"scenario_id": "competition-main", "event_text": "台风封港"},
    )

    assert extra.status_code == 422
    assert extra.json()["error"]["code"] == "VALIDATION_ERROR"
    assert invalid_model.status_code == 422
    assert invalid_model.json()["error"]["code"] == "VALIDATION_ERROR"
    assert len(client.requests) == 2
    assert not database_path.exists()


def test_transport_exhaustion_returns_503_and_startup_needs_no_key(
    tmp_path,
    monkeypatch,
) -> None:
    client = ScriptedClient(
        httpx.TransportError("down"),
        httpx.TransportError("down"),
    )
    app, database_path = build_app(tmp_path, client, monkeypatch)

    result = post(
        app,
        {"scenario_id": "competition-main", "event_text": "台风封港"},
    )

    assert result.status_code == 503
    payload = result.json()
    assert payload["error"]["code"] == "MODEL_UNAVAILABLE"
    assert payload["error"]["trace_id"] is None
    assert "down" not in result.text
    assert len(client.requests) == 2
    assert not database_path.exists()


def test_event_parse_registers_one_route_and_no_persistence_module(
    tmp_path,
    monkeypatch,
) -> None:
    client = ScriptedClient(response(valid_payload()))
    app, _ = build_app(tmp_path, client, monkeypatch)
    paths = app.openapi()["paths"]
    module_directory = (
        Path(__file__).resolve().parents[3]
        / "server"
        / "app"
        / "modules"
        / "event_parse"
    )

    assert list(paths).count("/api/v1/events/parse") == 1
    assert set(paths["/api/v1/events/parse"]) == {"post"}
    assert not (module_directory / "persistence.py").exists()
    assert not (module_directory / "repository.py").exists()
    assert not (module_directory / "tables.py").exists()
