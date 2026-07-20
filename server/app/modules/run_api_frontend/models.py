from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.core.contracts import ApiErrorBody
from app.modules.deterministic_engine import SimulationResult
from app.modules.scenario_data import (
    Berth,
    CargoBatch,
    CostParameters,
    ResourceCapacityInterval,
    ScenarioOverrides,
    ScenarioSnapshot,
    ScenarioSummary,
    Vessel,
)


RunStatus = Literal["queued", "running", "paused", "completed", "failed"]
RunStrategy = Literal["fcfs", "single_agent", "multi_agent"]
SelectionMode = Literal[
    "consensus", "coordinator", "deterministic_fallback", "fcfs", "single_agent"
]


class ContractModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class IntegerOverrideRange(ContractModel):
    minimum: int
    maximum: int
    default: int

    @model_validator(mode="after")
    def validate_range(self) -> "IntegerOverrideRange":
        if not self.minimum <= self.default <= self.maximum:
            raise ValueError("default must be within range")
        return self


class EntitySetOverrideRange(ContractModel):
    allowed_values: tuple[str, ...]
    default: tuple[str, ...]

    @model_validator(mode="after")
    def validate_default(self) -> "EntitySetOverrideRange":
        if not set(self.default) <= set(self.allowed_values):
            raise ValueError("default must be a subset of allowed_values")
        if tuple(sorted(set(self.allowed_values))) != self.allowed_values:
            raise ValueError("allowed_values must be sorted and unique")
        if tuple(sorted(set(self.default))) != self.default:
            raise ValueError("default must be sorted and unique")
        return self


class AllowedOverrideRanges(ContractModel):
    closure_minutes: IntegerOverrideRange
    closed_berth_ids: EntitySetOverrideRange
    available_crane_count: IntegerOverrideRange


class ScenarioTemplateView(ContractModel):
    scenario_id: str
    scenario_version: str
    snapshot_schema_version: str
    scenario_start_at: str
    planning_horizon_minutes: int
    overrides: ScenarioOverrides
    berths: tuple[Berth, ...]
    crane_capacity_calendar: tuple[ResourceCapacityInterval, ...]
    vessels: tuple[Vessel, ...]
    cargo_batches: tuple[CargoBatch, ...]
    crane_rate_teu_per_hour: int
    cost_parameters: CostParameters
    allowed_override_ranges: AllowedOverrideRanges

    @classmethod
    def from_snapshot(
        cls,
        snapshot: ScenarioSnapshot,
        ranges: AllowedOverrideRanges,
    ) -> "ScenarioTemplateView":
        return cls.model_validate(
            {
                **snapshot.model_dump(exclude={"snapshot_hash"}),
                "allowed_override_ranges": ranges.model_dump(),
            }
        )


class ScenarioListResponse(ContractModel):
    items: tuple[ScenarioSummary, ...]
    total: int = Field(ge=0)


class CreateRunRequest(ContractModel):
    scenario_id: str = Field(min_length=1, max_length=64)
    overrides: ScenarioOverrides
    strategy: RunStrategy
    reference_preference_set_id: str | None


class CreateRunResponse(ContractModel):
    run_id: str
    status: Literal["queued"] = "queued"
    stage: Literal["freeze_snapshot"] = "freeze_snapshot"
    snapshot_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    created_at: datetime


class RunSummary(ContractModel):
    run_id: str
    scenario_id: str
    strategy: RunStrategy
    status: RunStatus
    stage: str
    feasible: bool | None
    selection_mode: SelectionMode | None
    degraded: bool
    created_at: datetime
    updated_at: datetime


class RunDetail(RunSummary):
    snapshot: ScenarioSnapshot
    selected_option: dict[str, Any] | None
    result: SimulationResult | None
    negotiation_responses: tuple[dict[str, Any], ...] = ()
    coordination_outcome: dict[str, Any] | None = None
    decision_trace: dict[str, Any] | None = None
    concessions: tuple[dict[str, Any], ...] = ()
    concession_batch_result: dict[str, Any] | None = None
    two_round_coordination_result: dict[str, Any] | None = None
    last_event_seq: int = Field(ge=0)
    pause_reason: str | None
    failure: ApiErrorBody | None
    replay_mode: bool
    reliability_stage: str | None = None
    last_completed_event_seq: int = Field(default=0, ge=0)
    elapsed_run_ms: int = Field(default=0, ge=0)
    elapsed_model_ms: int = Field(default=0, ge=0)
    model_call_count: int = Field(default=0, ge=0)
    extra_transport_retry_count: int = Field(default=0, ge=0, le=2)
    soft_budget_triggered: bool = False
    hard_budget_triggered: bool = False
    degradation_reason: Literal[
        "time_budget",
        "model_unavailable",
        "storage_busy",
        "process_restarted",
    ] | None = None
    replay_available: bool = False
    graph_version: str | None = None
    model_calls: tuple[dict[str, Any], ...] = ()


class StrategyExecutionResult(ContractModel):
    result: SimulationResult
    selection_mode: Literal["consensus", "coordinator", "deterministic_fallback"] | None


class RunListResponse(ContractModel):
    items: tuple[RunSummary, ...]
    total: int = Field(ge=0)
    limit: int = Field(ge=1, le=100)
    offset: int = Field(ge=0)


class RunEvent(ContractModel):
    run_id: str
    seq: int = Field(ge=1)
    stage: str
    event_type: str
    summary: str = Field(max_length=200)
    payload: dict[str, Any]
    created_at: datetime
