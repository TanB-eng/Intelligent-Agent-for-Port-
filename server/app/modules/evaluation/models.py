from datetime import datetime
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

from app.modules.consensus_selection import CoordinationOutcome
from app.modules.deterministic_engine import EfficiencyMetrics
from app.modules.proposals_candidates import ResolutionOption


EntityId = Annotated[StrictStr, Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$")]
Sha256Hex = Annotated[StrictStr, Field(pattern=r"^[0-9a-f]{64}$")]
NonNegativeInt = Annotated[StrictInt, Field(ge=0)]
PositiveInt = Annotated[StrictInt, Field(ge=1)]
AgentRole = Literal["port", "carrier", "cargo_owner"]
Strategy = Literal["fcfs", "single_agent", "multi_agent"]
EvaluationStatus = Literal["queued", "running", "completed", "failed"]
ExclusionReason = Literal[
    "partial_failure", "version_mismatch", "hash_mismatch", "unavailable_metric"
]
EvaluationErrorCode = Literal[
    "invalid_selection",
    "empty_candidate_set",
    "infeasible_result",
    "replay_mismatch",
    "role_evaluation_failed",
    "source_mismatch",
]
MetricUnit = Literal["teu", "minute", "cents", "count", "ratio"]
ModelMode = Literal["fake", "real", "not_run"]


class FrozenModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class ExactRatio(FrozenModel):
    numerator: StrictInt
    denominator: PositiveInt


class StrictPreferenceCounts(FrozenModel):
    by_role: dict[AgentRole, ExactRatio | None]
    minimum: ExactRatio | None
    applied_concession_count: NonNegativeInt
    fallback_covered_count: NonNegativeInt

    @field_validator("by_role")
    @classmethod
    def require_roles(cls, value):
        if set(value) != {"port", "carrier", "cargo_owner"}:
            raise ValueError("strict counts require all business roles")
        return value


class CostAudit(FrozenModel):
    mode: ModelMode
    estimated_cost_cents: NonNegativeInt
    actual_cost_cents: NonNegativeInt | None


class ModelAudit(FrozenModel):
    configured_model: StrictStr
    actual_model_versions: tuple[StrictStr, ...]
    call_count: NonNegativeInt
    input_tokens: NonNegativeInt
    output_tokens: NonNegativeInt
    elapsed_ms: NonNegativeInt

    @field_validator("actual_model_versions", mode="before")
    @classmethod
    def normalize_versions(cls, value):
        if isinstance(value, (tuple, list)):
            return tuple(sorted(set(value)))
        return value


class EvaluationRun(FrozenModel):
    evaluation_id: EntityId
    status: EvaluationStatus
    scenario_ids: tuple[EntityId, ...] = Field(min_length=10, max_length=10)
    fcfs_repeats: Literal[1]
    single_agent_repeats: Literal[3]
    multi_agent_repeats: Literal[3]
    model_name: StrictStr
    actual_model_versions: tuple[StrictStr, ...]
    prompt_versions: dict[StrictStr, StrictStr]
    engine_version: StrictStr
    metrics_version: StrictStr
    evaluation_config_hash: Sha256Hex
    estimated_model_call_upper_bound: NonNegativeInt
    estimated_cost_upper_bound_cents: NonNegativeInt
    real_model_confirmed: StrictBool
    started_at: datetime
    completed_at: datetime | None

    @field_validator("scenario_ids")
    @classmethod
    def unique_scenarios(cls, value):
        if len(set(value)) != 10:
            raise ValueError("evaluation requires ten distinct scenarios")
        return value

    @model_validator(mode="after")
    def validate_completion(self):
        if (self.status == "completed") != (self.completed_at is not None):
            raise ValueError("only completed evaluations have completed_at")
        return self


class StrategyRunReference(FrozenModel):
    strategy_run_id: EntityId
    scenario_id: EntityId
    repeat_index: Annotated[StrictInt, Field(ge=0, le=2)]
    strategy: Strategy

    @model_validator(mode="after")
    def validate_fcfs_repeat(self):
        if self.strategy == "fcfs" and self.repeat_index != 0:
            raise ValueError("FCFS executes once per scenario")
        return self


class StrategyRunArchive(FrozenModel):
    runs: tuple[StrategyRunReference, ...] = Field(min_length=70, max_length=70)

    @model_validator(mode="after")
    def validate_archive(self):
        if len({item.strategy_run_id for item in self.runs}) != 70:
            raise ValueError("strategy run IDs must be distinct")
        expected = {"fcfs": 10, "single_agent": 30, "multi_agent": 30}
        actual = {key: sum(item.strategy == key for item in self.runs) for key in expected}
        if actual != expected:
            raise ValueError("strategy archive requires 10/30/30 runs")
        if len({(item.strategy, item.scenario_id, item.repeat_index) for item in self.runs}) != 70:
            raise ValueError("strategy run keys must be unique")
        return self


class EvaluationResult(FrozenModel):
    evaluation_result_id: EntityId
    evaluation_id: EntityId
    strategy_run_id: EntityId
    scenario_id: EntityId
    repeat_index: Annotated[StrictInt, Field(ge=0, le=2)]
    strategy: Strategy
    reference_preference_set_id: EntityId
    preference_set_hash: Sha256Hex
    snapshot_hash: Sha256Hex
    policy_hash: Sha256Hex | None
    plan_hash: Sha256Hex | None
    metrics_hash: Sha256Hex | None
    engine_version: StrictStr
    metrics_version: StrictStr
    feasible: StrictBool
    efficiency_metrics: EfficiencyMetrics | None
    coordination_outcome: CoordinationOutcome | None
    excluded: StrictBool
    exclusion_reason: ExclusionReason | None

    @model_validator(mode="after")
    def validate_exclusion(self):
        if self.excluded != (self.exclusion_reason is not None):
            raise ValueError("excluded and exclusion_reason must agree")
        if self.feasible and any(value is None for value in (self.policy_hash, self.plan_hash, self.metrics_hash, self.efficiency_metrics)):
            raise ValueError("feasible observation requires result hashes and metrics")
        if not self.feasible and any((self.policy_hash, self.plan_hash, self.metrics_hash, self.efficiency_metrics)):
            raise ValueError("infeasible observation cannot expose result values")
        return self


class EvaluationObservationArchive(FrozenModel):
    observations: tuple[EvaluationResult, ...] = Field(min_length=90, max_length=90)

    @model_validator(mode="after")
    def validate_observations(self):
        if len({item.evaluation_result_id for item in self.observations}) != 90:
            raise ValueError("evaluation result IDs must be distinct")
        keys = {(item.strategy, item.scenario_id, item.repeat_index) for item in self.observations}
        if len(keys) != 90:
            raise ValueError("evaluation observation keys must be unique")
        expected = {"fcfs": 30, "single_agent": 30, "multi_agent": 30}
        actual = {key: sum(item.strategy == key for item in self.observations) for key in expected}
        if actual != expected:
            raise ValueError("observation archive requires 30 observations per strategy")
        return self


class EvaluationMetricSummary(FrozenModel):
    metric_name: StrictStr
    strategy: Strategy
    sample_count: NonNegativeInt
    median_numerator: StrictInt
    median_denominator: PositiveInt
    q1_numerator: StrictInt
    q1_denominator: PositiveInt
    q3_numerator: StrictInt
    q3_denominator: PositiveInt
    paired_delta_median_numerator: StrictInt | None
    paired_delta_median_denominator: PositiveInt | None
    unit: MetricUnit

    @model_validator(mode="after")
    def validate_paired_delta(self):
        if (self.paired_delta_median_numerator is None) != (self.paired_delta_median_denominator is None):
            raise ValueError("paired delta numerator and denominator must both be null or present")
        return self


class EvaluationReport(FrozenModel):
    evaluation: EvaluationRun
    metrics: tuple[EvaluationMetricSummary, ...]
    feasibility_rates: dict[Strategy, ExactRatio]
    preference_set_hash_check_passed: StrictBool
    coordination_hypothesis_met: StrictBool
    efficiency_non_inferiority_met: StrictBool
    allowed_claim: StrictStr
    model_call_count: NonNegativeInt
    elapsed_ms: NonNegativeInt
    estimated_cost_cents: NonNegativeInt
    audit_artifact_path: StrictStr

    @model_validator(mode="after")
    def validate_report(self):
        if self.evaluation.status != "completed":
            raise ValueError("report requires a completed evaluation")
        if set(self.feasibility_rates) != {"fcfs", "single_agent", "multi_agent"}:
            raise ValueError("report requires all strategy feasibility rates")
        if not self.audit_artifact_path or self.audit_artifact_path.startswith(("/", "\\")) or ":" in self.audit_artifact_path:
            raise ValueError("audit artifact path must be relative")
        return self


class EvaluationReportRecord(FrozenModel):
    report: EvaluationReport
    strategy_run_ids: tuple[EntityId, ...] = Field(min_length=70, max_length=70)
    observation_ids: tuple[EntityId, ...] = Field(min_length=90, max_length=90)
    reference_preference_set_ids: tuple[EntityId, ...] = Field(min_length=30, max_length=30)
    preference_set_hashes: tuple[Sha256Hex, ...]
    snapshot_hashes: tuple[Sha256Hex, ...]
    evaluation_config_hash: Sha256Hex

    @model_validator(mode="after")
    def validate_trace(self):
        if len(set(self.strategy_run_ids)) != 70:
            raise ValueError("report trace requires 70 distinct strategy runs")
        if len(set(self.observation_ids)) != 90:
            raise ValueError("report trace requires 90 distinct observations")
        if len(set(self.reference_preference_set_ids)) != 30:
            raise ValueError("report trace requires 30 distinct references")
        if self.evaluation_config_hash != self.report.evaluation.evaluation_config_hash:
            raise ValueError("report trace config hash mismatch")
        return self


class RoleEvaluation(FrozenModel):
    agent_role: AgentRole
    accepted: StrictBool
    rationale: Annotated[StrictStr, Field(min_length=1, max_length=200)]


class SingleAgentResult(FrozenModel):
    selected_option: ResolutionOption
    role_evaluations: tuple[RoleEvaluation, ...] = Field(min_length=3, max_length=3)

    @field_validator("role_evaluations")
    @classmethod
    def validate_roles(cls, value):
        if tuple(item.agent_role for item in value) != ("port", "carrier", "cargo_owner"):
            raise ValueError("single-agent result requires evaluations in role order")
        return value
