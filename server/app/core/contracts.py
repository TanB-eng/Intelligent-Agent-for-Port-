from typing import Any, Literal

from pydantic import BaseModel, ConfigDict


class ContractModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class HealthResponse(ContractModel):
    status: Literal["ok"] = "ok"
    api_version: str = "v1"
    engine_version: str | None = None


class ApiErrorBody(ContractModel):
    code: str
    message: str
    details: dict[str, Any] | None
    trace_id: str | None


class ApiError(ContractModel):
    error: ApiErrorBody

