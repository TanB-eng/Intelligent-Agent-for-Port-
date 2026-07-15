from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StrictBool,
    StrictInt,
    StrictStr,
    field_validator,
    model_validator,
)

from .versions import POLICY_SCHEMA_VERSION


EntityId = Annotated[
    StrictStr,
    Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$"),
]
Sha256Hex = Annotated[StrictStr, Field(pattern=r"^[0-9a-f]{64}$")]
Minute = Annotated[StrictInt, Field(ge=0)]
NonNegativeInt = Annotated[StrictInt, Field(ge=0)]
PositiveInt = Annotated[StrictInt, Field(ge=1)]

InfeasibleReasonCode = Literal[
    "no_compatible_berth",
    "berth_unavailable",
    "berth_overlap",
    "crane_capacity_exceeded",
    "assignment_before_eta",
    "assignment_before_reopen",
    "duration_rule_violated",
    "start_window_unsatisfied",
    "accepted_delay_exceeded",
    "protected_cargo_deadline_missed",
    "cargo_completion_rule_violated",
    "planning_horizon_exceeded",
]
EntityType = Literal["scenario", "vessel", "berth", "cargo_batch"]


class FrozenModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class PolicyStartWindow(FrozenModel):
    earliest_minute: Minute
    latest_minute: Minute

    @model_validator(mode="after")
    def validate_window(self) -> "PolicyStartWindow":
        if self.earliest_minute > self.latest_minute:
            raise ValueError("earliest_minute must not exceed latest_minute")
        return self


class ResolvedPolicy(FrozenModel):
    policy_schema_version: Literal[POLICY_SCHEMA_VERSION]
    vessel_priority_order: tuple[EntityId, ...]
    berth_preferences: dict[EntityId, tuple[EntityId, ...]]
    requested_crane_counts: dict[EntityId, PositiveInt]
    start_windows: dict[EntityId, PolicyStartWindow]
    accepted_delay_minutes: dict[EntityId, NonNegativeInt | None]
    protected_cargo_batch_ids: tuple[EntityId, ...]
    cargo_orders: dict[EntityId, tuple[EntityId, ...]]
    source_action_ids: tuple[EntityId, ...]
    snapshot_hash: Sha256Hex
    engine_version: StrictStr
    policy_hash: Sha256Hex

    @field_validator(
        "protected_cargo_batch_ids",
        "source_action_ids",
        mode="before",
    )
    @classmethod
    def normalize_unordered_ids(cls, value: object) -> object:
        if isinstance(value, (list, tuple)):
            return tuple(sorted(set(value)))
        return value


class VesselAssignment(FrozenModel):
    vessel_id: EntityId
    berth_id: EntityId
    start_minute: Minute
    end_minute: Minute
    crane_count: PositiveInt

    @model_validator(mode="after")
    def validate_interval(self) -> "VesselAssignment":
        if self.start_minute >= self.end_minute:
            raise ValueError("start_minute must be less than end_minute")
        return self


class CargoCompletion(FrozenModel):
    cargo_batch_id: EntityId
    vessel_id: EntityId
    sequence: NonNegativeInt
    completion_minute: Minute
    met_connection_deadline: StrictBool | None


class RecoveryPlan(FrozenModel):
    assignments: tuple[VesselAssignment, ...]
    cargo_completions: tuple[CargoCompletion, ...]
    snapshot_hash: Sha256Hex
    policy_hash: Sha256Hex
    engine_version: StrictStr
    plan_hash: Sha256Hex

    @field_validator("assignments", mode="after")
    @classmethod
    def sort_assignments(
        cls,
        value: tuple[VesselAssignment, ...],
    ) -> tuple[VesselAssignment, ...]:
        return tuple(sorted(value, key=lambda item: item.vessel_id))

    @field_validator("cargo_completions", mode="after")
    @classmethod
    def sort_cargo_completions(
        cls,
        value: tuple[CargoCompletion, ...],
    ) -> tuple[CargoCompletion, ...]:
        return tuple(
            sorted(value, key=lambda item: (item.vessel_id, item.sequence))
        )


class InfeasibleReason(FrozenModel):
    code: InfeasibleReasonCode
    entity_type: EntityType
    entity_id: EntityId


class Infeasible(FrozenModel):
    reasons: tuple[InfeasibleReason, ...]

    @field_validator("reasons", mode="after")
    @classmethod
    def normalize_reasons(
        cls,
        value: tuple[InfeasibleReason, ...],
    ) -> tuple[InfeasibleReason, ...]:
        keyed = {
            (reason.code, reason.entity_type, reason.entity_id): reason
            for reason in value
        }
        if not keyed:
            raise ValueError("reasons must not be empty")
        return tuple(keyed[key] for key in sorted(keyed))


class EfficiencyMetrics(FrozenModel):
    urgent_ontime_teu: NonNegativeInt
    urgent_total_teu: NonNegativeInt
    urgent_missed_teu: NonNegativeInt
    total_vessel_delay_minutes: NonNegativeInt
    max_vessel_delay_minutes: NonNegativeInt
    recovery_minutes: NonNegativeInt
    simulated_loss_cents: NonNegativeInt
    changed_berth_count: NonNegativeInt

    @model_validator(mode="after")
    def validate_urgent_counts(self) -> "EfficiencyMetrics":
        if self.urgent_missed_teu != (
            self.urgent_total_teu - self.urgent_ontime_teu
        ):
            raise ValueError("urgent_missed_teu must equal total minus ontime")
        return self


class SimulationResult(FrozenModel):
    feasible: StrictBool
    plan: RecoveryPlan | None
    infeasible_reasons: tuple[InfeasibleReason, ...]
    efficiency_metrics: EfficiencyMetrics | None
    metrics_version: StrictStr
    metrics_hash: Sha256Hex | None

    @model_validator(mode="after")
    def validate_result_shape(self) -> "SimulationResult":
        if self.feasible:
            if self.plan is None:
                raise ValueError("feasible result requires plan")
            if self.infeasible_reasons:
                raise ValueError("feasible result cannot contain reasons")
            if self.efficiency_metrics is None or self.metrics_hash is None:
                raise ValueError("feasible result requires metrics and hash")
        else:
            if self.plan is not None:
                raise ValueError("infeasible result cannot contain plan")
            if not self.infeasible_reasons:
                raise ValueError("infeasible result requires reasons")
            if self.efficiency_metrics is not None or self.metrics_hash is not None:
                raise ValueError("infeasible result cannot contain metrics or hash")
        return self


class ExpectedHashes(FrozenModel):
    policy_hash: Sha256Hex
    plan_hash: Sha256Hex | None
    metrics_hash: Sha256Hex | None


class ReplayResult(FrozenModel):
    plan: RecoveryPlan | None
    result: SimulationResult
    policy_hash_match: StrictBool
    plan_hash_match: StrictBool
    metrics_hash_match: StrictBool
    all_match: StrictBool

    @model_validator(mode="after")
    def validate_all_match(self) -> "ReplayResult":
        expected = (
            self.policy_hash_match
            and self.plan_hash_match
            and self.metrics_hash_match
        )
        if self.all_match != expected:
            raise ValueError("all_match must equal individual hash matches")
        return self
