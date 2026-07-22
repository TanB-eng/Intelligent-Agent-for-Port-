import json
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, StrictInt, StrictStr, model_validator

from .models import EntityId, ModelMode, NonNegativeInt, Sha256Hex


class AuditModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class AuditObservationTrace(AuditModel):
    evaluation_result_id: EntityId
    strategy_run_id: EntityId
    reference_preference_set_id: EntityId
    preference_set_hash: Sha256Hex
    snapshot_hash: Sha256Hex
    policy_hash: Sha256Hex | None
    plan_hash: Sha256Hex | None
    metrics_hash: Sha256Hex | None


class EvaluationAuditArtifact(AuditModel):
    evaluation_id: EntityId
    evaluation_config_hash: Sha256Hex
    mode: ModelMode
    configured_model: StrictStr
    actual_model_versions: tuple[StrictStr, ...]
    prompt_versions: dict[StrictStr, StrictStr]
    engine_version: StrictStr
    metrics_version: StrictStr
    model_call_count: NonNegativeInt
    input_tokens: NonNegativeInt
    output_tokens: NonNegativeInt
    elapsed_ms: NonNegativeInt
    estimated_cost_cents: NonNegativeInt
    actual_cost_cents: StrictInt | None
    strategy_run_ids: tuple[EntityId, ...] = Field(min_length=70, max_length=70)
    observations: tuple[AuditObservationTrace, ...]

    @model_validator(mode="after")
    def validate_run_ids(self):
        if len(set(self.strategy_run_ids)) != 70:
            raise ValueError("audit requires 70 distinct strategy run IDs")
        return self


class EvaluationAuditWriter:
    def __init__(self, artifact_root: Path) -> None:
        self._root = artifact_root

    def write(self, artifact: EvaluationAuditArtifact) -> str:
        relative = Path("evaluation") / f"{artifact.evaluation_id}.json"
        target = self._root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(
            json.dumps(
                artifact.model_dump(mode="json"),
                ensure_ascii=False,
                indent=2,
                sort_keys=True,
            )
            + "\n",
            encoding="utf-8",
        )
        return relative.as_posix()
