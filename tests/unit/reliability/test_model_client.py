import asyncio

import httpx
import pytest

from fixtures import FakeMonotonicClock


def _request(*, repair: bool = False):
    from app.core.model_client import StructuredModelRequest

    return StructuredModelRequest(
        purpose="proposal_port",
        prompt_version="proposal-v1",
        input_payload={"repair_errors": ["invalid"]} if repair else {},
        output_schema_name="Proposal",
        max_output_tokens=100,
    )


def _response():
    from app.core.model_client import StructuredModelResponse

    return StructuredModelResponse(
        json_payload={"proposal": "ok"},
        configured_model="deepseek-chat",
        actual_model_version="deepseek-chat-2026-07",
        input_tokens=12,
        output_tokens=4,
        elapsed_ms=25,
    )


class Client:
    def __init__(self, script):
        self.script = list(script)
        self.calls = 0

    async def complete(self, request):
        self.calls += 1
        item = self.script.pop(0)
        if isinstance(item, Exception):
            raise item
        return item


def test_reliable_client_succeeds_once_and_audits_without_payload() -> None:
    from app.modules.reliability.model_client import (
        ReliableStructuredModelClient,
        RunAttemptController,
    )

    inner = Client([_response()])
    controller = RunAttemptController(clock=FakeMonotonicClock())
    result = asyncio.run(ReliableStructuredModelClient(inner, controller).complete(_request()))

    assert result == _response()
    assert inner.calls == 1
    assert controller.extra_transport_retry_count == 0
    assert controller.audits[0].attempt_kind == "initial"
    dumped = controller.audits[0].model_dump()
    assert not {"input_payload", "prompt", "raw_response", "api_key", "reasoning"} & dumped.keys()


def test_reliable_client_retries_one_retryable_transport_error() -> None:
    from app.modules.reliability.model_client import (
        ReliableStructuredModelClient,
        RunAttemptController,
    )

    inner = Client([httpx.ReadTimeout("late"), _response()])
    controller = RunAttemptController(clock=FakeMonotonicClock())
    result = asyncio.run(ReliableStructuredModelClient(inner, controller).complete(_request()))

    assert result == _response()
    assert inner.calls == 2
    assert controller.extra_transport_retry_count == 1
    assert [item.attempt_kind for item in controller.audits] == [
        "initial",
        "transport_retry",
    ]


def test_repair_transport_failure_is_not_retried() -> None:
    from app.modules.reliability.model_client import (
        ModelUnavailableError,
        ReliableStructuredModelClient,
        RunAttemptController,
    )

    inner = Client([httpx.ReadTimeout("late"), _response()])
    controller = RunAttemptController(clock=FakeMonotonicClock())
    with pytest.raises(ModelUnavailableError):
        asyncio.run(ReliableStructuredModelClient(inner, controller).complete(_request(repair=True)))
    assert inner.calls == 1
    assert controller.extra_transport_retry_count == 0


def test_whole_run_transport_retry_ledger_is_bounded_and_restorable() -> None:
    from app.modules.reliability.model_client import (
        ModelUnavailableError,
        ReliableStructuredModelClient,
        RunAttemptController,
    )

    inner = Client(
        [
            httpx.ReadTimeout("one"),
            _response(),
            httpx.ConnectError("two"),
            _response(),
            httpx.ReadTimeout("exhausted"),
        ]
    )
    controller = RunAttemptController(clock=FakeMonotonicClock())
    client = ReliableStructuredModelClient(inner, controller)
    asyncio.run(client.complete(_request()))
    asyncio.run(client.complete(_request().model_copy(update={"purpose": "evaluation-port"})))
    restored = RunAttemptController(
        clock=FakeMonotonicClock(),
        extra_transport_retry_count=controller.extra_transport_retry_count,
    )
    with pytest.raises(ModelUnavailableError):
        asyncio.run(
            ReliableStructuredModelClient(inner, restored).complete(
                _request().model_copy(update={"purpose": "coordinator"})
            )
        )
    assert inner.calls == 5
    assert restored.extra_transport_retry_count == 2


def test_configuration_and_schema_errors_are_not_retried() -> None:
    from pydantic import ValidationError

    from app.core.model_client import ModelConfigurationError, StructuredModelResponse
    from app.modules.reliability.model_client import (
        ReliableStructuredModelClient,
        RunAttemptController,
    )

    for error in (
        ModelConfigurationError("missing key"),
        ValidationError.from_exception_data("bad", []),
    ):
        inner = Client([error, _response()])
        with pytest.raises(type(error)):
            asyncio.run(
                ReliableStructuredModelClient(
                    inner, RunAttemptController(clock=FakeMonotonicClock())
                ).complete(_request())
            )
        assert inner.calls == 1


def test_repair_is_the_only_second_stage_call_and_no_third_call_occurs() -> None:
    from app.modules.reliability.model_client import (
        ModelUnavailableError,
        ReliableStructuredModelClient,
        RunAttemptController,
    )

    inner = Client([_response(), _response(), _response()])
    controller = RunAttemptController(clock=FakeMonotonicClock())
    client = ReliableStructuredModelClient(inner, controller)
    asyncio.run(client.complete(_request()))
    controller.mark_validation_error("proposal_port")
    asyncio.run(client.complete(_request(repair=True)))
    with pytest.raises(ModelUnavailableError):
        asyncio.run(client.complete(_request(repair=True)))
    assert inner.calls == 2
    assert [item.outcome for item in controller.audits] == [
        "validation_error",
        "success",
    ]


def test_transport_retry_prevents_later_repair_in_same_stage() -> None:
    from app.modules.reliability.model_client import (
        ModelUnavailableError,
        ReliableStructuredModelClient,
        RunAttemptController,
    )

    inner = Client([httpx.ReadTimeout("late"), _response(), _response()])
    client = ReliableStructuredModelClient(
        inner, RunAttemptController(clock=FakeMonotonicClock())
    )
    asyncio.run(client.complete(_request()))
    with pytest.raises(ModelUnavailableError):
        asyncio.run(client.complete(_request(repair=True)))
    assert inner.calls == 2


@pytest.mark.parametrize("status", (429, 500, 503))
def test_retryable_http_statuses_retry(status: int) -> None:
    from app.modules.reliability.model_client import (
        ReliableStructuredModelClient,
        RunAttemptController,
    )

    request = httpx.Request("POST", "https://model.invalid")
    error = httpx.HTTPStatusError(
        "failed", request=request, response=httpx.Response(status, request=request)
    )
    inner = Client([error, _response()])
    asyncio.run(
        ReliableStructuredModelClient(
            inner, RunAttemptController(clock=FakeMonotonicClock())
        ).complete(_request())
    )
    assert inner.calls == 2


def test_non_retryable_http_400_is_preserved() -> None:
    from app.modules.reliability.model_client import (
        ReliableStructuredModelClient,
        RunAttemptController,
    )

    request = httpx.Request("POST", "https://model.invalid")
    error = httpx.HTTPStatusError(
        "bad request", request=request, response=httpx.Response(400, request=request)
    )
    inner = Client([error, _response()])
    with pytest.raises(httpx.HTTPStatusError):
        asyncio.run(
            ReliableStructuredModelClient(
                inner, RunAttemptController(clock=FakeMonotonicClock())
            ).complete(_request())
        )
    assert inner.calls == 1
