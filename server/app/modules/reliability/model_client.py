from collections import defaultdict
from typing import Callable

import httpx

from app.core.model_client import StructuredModelRequest, StructuredModelResponse

from .models import ModelCallAudit


class ModelUnavailableError(RuntimeError):
    code = "MODEL_UNAVAILABLE"


class RunAttemptController:
    def __init__(self, *, clock: Callable[[], float], extra_transport_retry_count: int = 0) -> None:
        self.clock = clock
        self.extra_transport_retry_count = extra_transport_retry_count
        self.audits: list[ModelCallAudit] = []
        self._stage_attempts: dict[str, int] = defaultdict(int)

    def record(self, request: StructuredModelRequest, response: StructuredModelResponse, attempt_kind: str) -> None:
        self.audits.append(
            ModelCallAudit(
                purpose=request.purpose,
                prompt_version=request.prompt_version,
                configured_model=response.configured_model,
                actual_model_version=response.actual_model_version,
                input_tokens=response.input_tokens,
                output_tokens=response.output_tokens,
                elapsed_ms=response.elapsed_ms,
                attempt_kind=attempt_kind,
                outcome="success",
            )
        )

    def record_error(self, request: StructuredModelRequest, attempt_kind: str) -> None:
        self.audits.append(
            ModelCallAudit(
                purpose=request.purpose,
                prompt_version=request.prompt_version,
                configured_model="unknown",
                actual_model_version=None,
                input_tokens=0,
                output_tokens=0,
                elapsed_ms=0,
                attempt_kind=attempt_kind,
                outcome="transport_error",
            )
        )

    def mark_validation_error(self, purpose: str) -> None:
        for audit in reversed(self.audits):
            if audit.purpose == purpose:
                self.audits[self.audits.index(audit)] = audit.model_copy(
                    update={"outcome": "validation_error"}
                )
                return


class ReliableStructuredModelClient:
    def __init__(self, client, controller: RunAttemptController) -> None:
        self._client = client
        self._controller = controller

    async def complete(self, request: StructuredModelRequest) -> StructuredModelResponse:
        repair = bool(request.input_payload.get("repair_errors"))
        stage_attempt = self._controller._stage_attempts[request.purpose]
        if stage_attempt >= 2:
            raise ModelUnavailableError("stage call limit exhausted")
        self._controller._stage_attempts[request.purpose] += 1
        try:
            response = await self._client.complete(request)
        except Exception as error:
            if not _retryable(error) or repair:
                if _retryable(error):
                    self._controller.record_error(
                        request, "repair" if repair else "initial"
                    )
                    raise ModelUnavailableError(str(error)) from error
                raise
            if self._controller.extra_transport_retry_count >= 2:
                self._controller.record_error(request, "initial")
                raise ModelUnavailableError(str(error)) from error
            self._controller.record_error(request, "initial")
            self._controller.extra_transport_retry_count += 1
            self._controller._stage_attempts[request.purpose] += 1
            try:
                response = await self._client.complete(request)
            except Exception as retry_error:
                self._controller.record_error(request, "transport_retry")
                raise ModelUnavailableError(str(retry_error)) from retry_error
            self._controller.record(request, response, "transport_retry")
            return response
        self._controller.record(request, response, "repair" if repair else "initial")
        return response


def _retryable(error: Exception) -> bool:
    if isinstance(error, (httpx.TimeoutException, httpx.NetworkError)):
        return True
    if isinstance(error, httpx.HTTPStatusError):
        return error.response.status_code == 429 or error.response.status_code >= 500
    return False
