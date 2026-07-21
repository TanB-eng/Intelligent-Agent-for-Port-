from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.modules.concessions_fallback import GraphResumeCursor
from app.modules.run_api_frontend import RunDetail, RunEvent


RELIABILITY_CONTRACT_VERSION = "1.1"
CHECKPOINT_NAMESPACE = "reliability"
GRAPH_VERSION = "reliability-1"


class ReliabilityModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class ModelCallAudit(ReliabilityModel):
    purpose: str
    prompt_version: str
    configured_model: str
    actual_model_version: str | None
    input_tokens: int = Field(ge=0)
    output_tokens: int = Field(ge=0)
    elapsed_ms: int = Field(ge=0)
    attempt_kind: Literal["initial", "repair", "transport_retry"]
    outcome: Literal[
        "success", "validation_error", "transport_error", "cancelled"
    ]


class ReliabilityRunState(ReliabilityModel):
    run_id: str
    checkpoint_namespace: str = Field(min_length=1)
    graph_version: str = Field(min_length=1)
    next_stage: str = Field(min_length=1)
    completed_stages: tuple[str, ...]
    last_completed_event_seq: int = Field(ge=0)
    elapsed_run_ms: int = Field(ge=0)
    elapsed_model_ms: int = Field(ge=0)
    extra_transport_retry_count: int = Field(ge=0, le=2)
    model_calls: tuple[ModelCallAudit, ...] = ()
    soft_budget_triggered: bool = False
    hard_budget_triggered: bool = False
    degradation_reason: Literal[
        "time_budget",
        "model_unavailable",
        "storage_busy",
        "process_restarted",
    ] | None = None
    replay_available: bool = False
    graph_cursor: GraphResumeCursor | None = None

    @property
    def model_call_count(self) -> int:
        return len(self.model_calls)

    @model_validator(mode="after")
    def validate_stage_cursor(self) -> "ReliabilityRunState":
        if len(set(self.completed_stages)) != len(self.completed_stages):
            raise ValueError("completed stages must be unique")
        if self.next_stage in self.completed_stages:
            raise ValueError("next stage cannot already be completed")
        return self


class HeartbeatPayload(ReliabilityModel):
    run_id: str
    last_event_seq: int = Field(ge=0)


class ResumeRunResponse(ReliabilityModel):
    run_id: str
    status: Literal["queued"] = "queued"
    resume_from_stage: str
    last_completed_event_seq: int = Field(ge=0)


class ReplayBundle(ReliabilityModel):
    mode: Literal["historical_replay"] = "historical_replay"
    requested_run_id: str
    source_run_id: str
    source_contract_version: str
    run: RunDetail
    events: tuple[RunEvent, ...]

    @model_validator(mode="after")
    def validate_replay(self) -> "ReplayBundle":
        if self.run.run_id != self.source_run_id or not self.run.replay_mode:
            raise ValueError("replay source detail is inconsistent")
        sequence = tuple(event.seq for event in self.events)
        if sequence != tuple(sorted(set(sequence))):
            raise ValueError("replay events must be ordered and unique")
        if any(event.run_id != self.source_run_id for event in self.events):
            raise ValueError("replay event belongs to another run")
        return self
