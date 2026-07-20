import asyncio
import json
from collections.abc import Callable
from time import monotonic
from typing import Protocol

import httpx
from pydantic import ValidationError

from app.core.model_client import (
    ModelConfigurationError,
    StructuredModelRequest,
    StructuredModelResponse,
)
from app.modules.scenario_data import ScenarioService, ScenarioSnapshot

from .errors import EventParseValidationError, ModelUnavailableError
from .models import ParseEventRequest, ParsedEvent, RawParsedEvent
from .prompt import build_parse_request, build_repair_request


class StructuredCompletionClient(Protocol):
    async def complete(
        self,
        request: StructuredModelRequest,
    ) -> StructuredModelResponse: ...


class EventParseService:
    def __init__(
        self,
        scenarios: ScenarioService,
        model_client: StructuredCompletionClient,
        *,
        stage_timeout_seconds: float = 8.0,
        clock: Callable[[], float] = monotonic,
    ) -> None:
        self._scenarios = scenarios
        self._model_client = model_client
        self._stage_timeout_seconds = stage_timeout_seconds
        self._clock = clock

    async def parse(self, request: ParseEventRequest) -> ParsedEvent:
        snapshot = self._scenarios.get_scenario(request.scenario_id)
        initial_request = build_parse_request(snapshot, request.event_text)
        model_request = initial_request
        deadline = self._clock() + self._stage_timeout_seconds

        for attempt in range(2):
            remaining = deadline - self._clock()
            if remaining <= 0:
                raise ModelUnavailableError("事件解析超时")
            try:
                async with asyncio.timeout(remaining):
                    response = await self._model_client.complete(model_request)
            except ModelConfigurationError as error:
                raise ModelUnavailableError("模型服务不可用") from error
            except (TimeoutError, asyncio.TimeoutError) as error:
                raise ModelUnavailableError("事件解析超时") from error
            except (httpx.TransportError, httpx.HTTPStatusError) as error:
                if attempt == 0 and _is_retryable_transport(error):
                    model_request = initial_request
                    continue
                raise ModelUnavailableError("模型服务不可用") from error
            except json.JSONDecodeError as error:
                if attempt == 0:
                    model_request = build_repair_request(
                        initial_request,
                        errors=[_bounded_error(error)],
                        invalid_payload=None,
                    )
                    continue
                raise EventParseValidationError("模型输出校验失败") from error

            try:
                raw = RawParsedEvent.model_validate(response.json_payload)
                _validate_against_scenario(raw, snapshot)
            except (ValidationError, ValueError) as error:
                if attempt == 0:
                    model_request = build_repair_request(
                        initial_request,
                        errors=[_bounded_error(error)],
                        invalid_payload=response.json_payload,
                    )
                    continue
                raise EventParseValidationError(
                    "模型输出校验失败",
                    {"errors": [_bounded_error(error)]},
                ) from error

            return ParsedEvent(
                scenario_id=request.scenario_id,
                event_type=raw.event_type,
                suggested_overrides=raw.suggested_overrides,
                warnings=raw.warnings,
                model_version=response.actual_model_version,
            )

        raise ModelUnavailableError("模型服务不可用")


def _validate_against_scenario(
    parsed: RawParsedEvent,
    snapshot: ScenarioSnapshot,
) -> None:
    known_berths = {berth.berth_id for berth in snapshot.berths}
    unknown_berths = set(parsed.suggested_overrides.closed_berth_ids) - known_berths
    if unknown_berths:
        raise ValueError(f"unknown berth ids: {sorted(unknown_berths)}")

    available_cranes = parsed.suggested_overrides.available_crane_count
    max_cranes = max(
        interval.capacity for interval in snapshot.crane_capacity_calendar
    )
    if available_cranes is not None and available_cranes > max_cranes:
        raise ValueError(
            f"available_crane_count exceeds scenario maximum {max_cranes}"
        )

    has_gap = (
        parsed.suggested_overrides.closure_minutes is None
        or parsed.suggested_overrides.available_crane_count is None
        or not parsed.suggested_overrides.closed_berth_ids
    )
    if has_gap and not parsed.warnings:
        raise ValueError("missing or empty suggestions require a warning")


def _is_retryable_transport(error: Exception) -> bool:
    if isinstance(error, httpx.TransportError):
        return True
    if isinstance(error, httpx.HTTPStatusError):
        status_code = error.response.status_code
        return status_code == 429 or status_code >= 500
    return False


def _bounded_error(error: Exception) -> str:
    return str(error)[:200]
