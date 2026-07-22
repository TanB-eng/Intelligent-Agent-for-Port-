from collections.abc import Mapping
from typing import Any

from app.core.model_client import StructuredModelResponse


class FakeModelAdapter:
    def __init__(self, scripts: Mapping[str, Mapping[str, Any]] | None = None) -> None:
        self._scripts = dict(scripts or {})
        self.call_count = 0
        self.estimated_external_cost_cents = 0
        self.actual_external_cost_cents = 0

    async def complete(self, request) -> StructuredModelResponse:
        if request.purpose not in self._scripts:
            raise ValueError(f"no fake script for purpose: {request.purpose}")
        self.call_count += 1
        return StructuredModelResponse(
            json_payload=dict(self._scripts[request.purpose]),
            configured_model="evaluation-fake",
            actual_model_version="evaluation-fake-v1",
            input_tokens=0,
            output_tokens=0,
            elapsed_ms=0,
        )
