import asyncio
import importlib
from collections.abc import Awaitable, Callable
from pathlib import Path

import httpx
import pytest

from app.core.model_client import (
    ModelConfigurationError,
    StructuredModelResponse,
)
from app.modules.scenario_data import ScenarioService


def event_service():
    try:
        return importlib.import_module("app.modules.event_parse.service")
    except ModuleNotFoundError:
        pytest.fail("Module 07 EventParseService is not implemented")


def request_models():
    try:
        return importlib.import_module("app.modules.event_parse.models")
    except ModuleNotFoundError:
        pytest.fail("Module 07 event_parse models are not implemented")


def response(payload: dict, actual_model: str = "deepseek-chat-test") -> StructuredModelResponse:
    return StructuredModelResponse(
        json_payload=payload,
        configured_model="deepseek-chat",
        actual_model_version=actual_model,
        input_tokens=10,
        output_tokens=8,
        elapsed_ms=1,
    )


def http_status_error(status_code: int) -> httpx.HTTPStatusError:
    request = httpx.Request("POST", "https://model.test/chat/completions")
    response_value = httpx.Response(status_code, request=request)
    return httpx.HTTPStatusError(
        f"status {status_code}",
        request=request,
        response=response_value,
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


class ScriptedClient:
    def __init__(self, *steps: object) -> None:
        self.steps = list(steps)
        self.requests = []

    async def complete(self, request):
        self.requests.append(request)
        step = self.steps.pop(0)
        if isinstance(step, BaseException):
            raise step
        if callable(step):
            return await step(request)
        return step


def build_service(scenario_directory: Path, client: ScriptedClient, **kwargs):
    module = event_service()
    return module.EventParseService(
        ScenarioService(scenario_directory),
        client,
        **kwargs,
    )


def run(coro: Awaitable[object]) -> object:
    return asyncio.run(coro)


def test_valid_parse_returns_trusted_provenance_and_one_call(scenario_directory) -> None:
    models = request_models()
    client = ScriptedClient(response(valid_payload()))
    service = build_service(scenario_directory, client)

    parsed = run(
        service.parse(
            models.ParseEventRequest(
                scenario_id="competition-main",
                event_text="台风封港8小时",
            )
        )
    )

    assert parsed.model_dump(mode="json") == {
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
    assert len(client.requests) == 1


def test_invalid_first_output_uses_one_repair_call(scenario_directory) -> None:
    models = request_models()
    invalid = valid_payload()
    invalid["suggested_overrides"]["closed_berth_ids"] = ["berth-z9"]
    client = ScriptedClient(response(invalid), response(valid_payload()))
    service = build_service(scenario_directory, client)

    result = run(
        service.parse(
            models.ParseEventRequest(
                scenario_id="competition-main",
                event_text="台风封港",
            )
        )
    )

    assert result.suggested_overrides.closed_berth_ids == ("berth-c1",)
    assert len(client.requests) == 2
    assert client.requests[1].purpose == "event_parse_repair"


def test_invalid_repair_maps_to_validation_error_without_third_call(
    scenario_directory,
) -> None:
    models = request_models()
    invalid = valid_payload()
    invalid["suggested_overrides"]["closed_berth_ids"] = ["berth-z9"]
    client = ScriptedClient(response(invalid), response(invalid))
    service = build_service(scenario_directory, client)

    with pytest.raises(Exception) as captured:
        run(
            service.parse(
                models.ParseEventRequest(
                    scenario_id="competition-main",
                    event_text="台风封港",
                )
            )
        )

    assert captured.value.code == "VALIDATION_ERROR"
    assert len(client.requests) == 2


def test_transport_failure_can_retry_once_but_never_repairs_after_retry(
    scenario_directory,
) -> None:
    models = request_models()
    client = ScriptedClient(httpx.TransportError("temporary"), response(valid_payload()))
    service = build_service(scenario_directory, client)

    result = run(
        service.parse(
            models.ParseEventRequest(
                scenario_id="competition-main",
                event_text="台风封港",
            )
        )
    )

    assert result.event_type == "TYPHOON_CLOSURE"
    assert len(client.requests) == 2
    assert all(item.purpose == "event_parse" for item in client.requests)


def test_retry_response_invalid_maps_to_validation_without_third_call(
    scenario_directory,
) -> None:
    models = request_models()
    invalid = valid_payload()
    invalid["suggested_overrides"]["available_crane_count"] = 99
    client = ScriptedClient(httpx.TransportError("temporary"), response(invalid))
    service = build_service(scenario_directory, client)

    with pytest.raises(Exception) as captured:
        run(
            service.parse(
                models.ParseEventRequest(
                    scenario_id="competition-main",
                    event_text="台风封港",
                )
            )
        )

    assert captured.value.code == "VALIDATION_ERROR"
    assert len(client.requests) == 2


@pytest.mark.parametrize("failure", [ModelConfigurationError("missing"), asyncio.TimeoutError()])
def test_model_unavailable_maps_to_503_without_persistence(
    scenario_directory,
    failure: BaseException,
) -> None:
    models = request_models()
    client = ScriptedClient(failure)
    service = build_service(scenario_directory, client)

    with pytest.raises(Exception) as captured:
        run(
            service.parse(
                models.ParseEventRequest(
                    scenario_id="competition-main",
                    event_text="台风封港",
                )
            )
        )

    assert captured.value.code == "MODEL_UNAVAILABLE"
    assert len(client.requests) == 1


def test_rate_limit_retries_once_then_maps_to_model_unavailable(
    scenario_directory,
) -> None:
    models = request_models()
    client = ScriptedClient(http_status_error(429), http_status_error(429))
    service = build_service(scenario_directory, client)

    with pytest.raises(Exception) as captured:
        run(
            service.parse(
                models.ParseEventRequest(
                    scenario_id="competition-main",
                    event_text="台风封港",
                )
            )
        )

    assert captured.value.code == "MODEL_UNAVAILABLE"
    assert len(client.requests) == 2


def test_unknown_scenario_is_rejected_before_model_call(scenario_directory) -> None:
    models = request_models()
    client = ScriptedClient(response(valid_payload()))
    service = build_service(scenario_directory, client)

    with pytest.raises(Exception) as captured:
        run(
            service.parse(
                models.ParseEventRequest(
                    scenario_id="missing-scenario",
                    event_text="台风封港",
                )
            )
        )

    assert captured.value.code == "NOT_FOUND"
    assert len(client.requests) == 0


def test_shared_deadline_blocks_a_second_call_after_validation(
    scenario_directory,
) -> None:
    models = request_models()
    invalid = valid_payload()
    invalid["suggested_overrides"]["closed_berth_ids"] = ["berth-z9"]
    client = ScriptedClient(response(invalid))
    ticks = iter((0.0, 0.0, 9.0))
    service = build_service(
        scenario_directory,
        client,
        clock=lambda: next(ticks),
    )

    with pytest.raises(Exception) as captured:
        run(
            service.parse(
                models.ParseEventRequest(
                    scenario_id="competition-main",
                    event_text="台风封港",
                )
            )
        )

    assert captured.value.code == "MODEL_UNAVAILABLE"
    assert len(client.requests) == 1
