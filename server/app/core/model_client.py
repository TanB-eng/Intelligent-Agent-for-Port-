import json
from time import monotonic
from typing import Any

import httpx
from pydantic import BaseModel, ConfigDict, Field

from app.core.config import Settings


class ModelConfigurationError(RuntimeError):
    """Raised when a real model call lacks required configuration."""


class StructuredModelRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    purpose: str
    prompt_version: str
    input_payload: dict[str, Any]
    output_schema_name: str
    max_output_tokens: int = Field(ge=1, le=4000)


class StructuredModelResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    json_payload: dict[str, Any]
    configured_model: str
    actual_model_version: str
    input_tokens: int
    output_tokens: int
    elapsed_ms: int


class OpenAICompatibleClient:
    def __init__(
        self,
        settings: Settings,
        *,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._settings = settings
        self._transport = transport

    async def complete(self, request: StructuredModelRequest) -> StructuredModelResponse:
        if self._settings.llm_api_key is None:
            raise ModelConfigurationError("LLM_API_KEY is required for model calls")

        started_at = monotonic()
        body = {
            "model": self._settings.llm_model,
            "messages": [
                {
                    "role": "user",
                    "content": json.dumps(
                        request.model_dump(),
                        ensure_ascii=False,
                        separators=(",", ":"),
                    ),
                }
            ],
            "response_format": {"type": "json_object"},
            "max_tokens": request.max_output_tokens,
        }
        headers = {
            "Authorization": (
                f"Bearer {self._settings.llm_api_key.get_secret_value()}"
            )
        }

        async with httpx.AsyncClient(
            base_url=self._settings.llm_base_url,
            headers=headers,
            transport=self._transport,
        ) as client:
            response = await client.post("/chat/completions", json=body)
            response.raise_for_status()

        payload = response.json()
        usage = payload["usage"]
        content = payload["choices"][0]["message"]["content"]
        return StructuredModelResponse(
            json_payload=json.loads(content),
            configured_model=self._settings.llm_model,
            actual_model_version=payload["model"],
            input_tokens=usage["prompt_tokens"],
            output_tokens=usage["completion_tokens"],
            elapsed_ms=int((monotonic() - started_at) * 1000),
        )
