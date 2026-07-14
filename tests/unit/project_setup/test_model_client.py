import asyncio

import httpx
import pytest

from app.core.config import Settings
from app.core.model_client import (
    ModelConfigurationError,
    OpenAICompatibleClient,
    StructuredModelRequest,
)


def model_request() -> StructuredModelRequest:
    return StructuredModelRequest(
        purpose="event_parse",
        prompt_version="event-parse-v1",
        input_payload={"event_text": "台风封港8小时"},
        output_schema_name="ParsedEvent",
        max_output_tokens=800,
    )


def test_missing_key_fails_before_network_request() -> None:
    requests = 0

    def handler(_: httpx.Request) -> httpx.Response:
        nonlocal requests
        requests += 1
        return httpx.Response(200)

    client = OpenAICompatibleClient(
        Settings(llm_api_key=None, _env_file=None),
        transport=httpx.MockTransport(handler),
    )

    with pytest.raises(ModelConfigurationError, match="LLM_API_KEY"):
        asyncio.run(client.complete(model_request()))

    assert requests == 0


def test_structured_call_returns_contract_metadata() -> None:
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(
            200,
            json={
                "model": "deepseek-chat-2026-07",
                "choices": [
                    {"message": {"content": '{"closure_minutes":480}'}}
                ],
                "usage": {"prompt_tokens": 20, "completion_tokens": 8},
            },
        )

    client = OpenAICompatibleClient(
        Settings(llm_api_key="secret", _env_file=None),
        transport=httpx.MockTransport(handler),
    )

    response = asyncio.run(client.complete(model_request()))

    assert len(requests) == 1
    assert requests[0].url.path == "/chat/completions"
    assert requests[0].headers["authorization"] == "Bearer secret"
    assert response.model_dump() == {
        "json_payload": {"closure_minutes": 480},
        "configured_model": "deepseek-chat",
        "actual_model_version": "deepseek-chat-2026-07",
        "input_tokens": 20,
        "output_tokens": 8,
        "elapsed_ms": response.elapsed_ms,
    }
    assert response.elapsed_ms >= 0


def test_transport_failure_is_not_retried() -> None:
    requests = 0

    def handler(_: httpx.Request) -> httpx.Response:
        nonlocal requests
        requests += 1
        return httpx.Response(503)

    client = OpenAICompatibleClient(
        Settings(llm_api_key="secret", _env_file=None),
        transport=httpx.MockTransport(handler),
    )

    with pytest.raises(httpx.HTTPStatusError):
        asyncio.run(client.complete(model_request()))

    assert requests == 1
