from pydantic import Field, StrictStr, field_validator
from typing import Annotated

from .models import EntityId, FrozenModel, Sha256Hex
from .versions import ENGINE_VERSION, METRICS_VERSION


NonEmptyStr = Annotated[StrictStr, Field(min_length=1)]


class PolicyProvenance(FrozenModel):
    policy_field: NonEmptyStr
    action_ids: tuple[EntityId, ...]
    concession_ids: tuple[EntityId, ...]
    default_rule_ids: tuple[NonEmptyStr, ...]

    @field_validator(
        "action_ids",
        "concession_ids",
        "default_rule_ids",
        mode="before",
    )
    @classmethod
    def normalize_ids(cls, value: object) -> object:
        if isinstance(value, (list, tuple)):
            return tuple(sorted(set(value)))
        return value


class PlanProvenance(FrozenModel):
    plan_field: NonEmptyStr
    policy_hash: Sha256Hex
    scheduler_rule_id: NonEmptyStr
    engine_version: StrictStr


class MetricProvenance(FrozenModel):
    metric_name: NonEmptyStr
    plan_hash: Sha256Hex
    formula_id: NonEmptyStr
    metrics_version: StrictStr
    input_fields: tuple[NonEmptyStr, ...]

    @field_validator("input_fields", mode="before")
    @classmethod
    def normalize_input_fields(cls, value: object) -> object:
        if isinstance(value, (list, tuple)):
            return tuple(sorted(set(value)))
        return value


def build_policy_provenance(
    *,
    policy_field: str,
    action_ids: tuple[str, ...] = (),
    concession_ids: tuple[str, ...] = (),
    default_rule_ids: tuple[str, ...] = (),
) -> PolicyProvenance:
    return PolicyProvenance(
        policy_field=policy_field,
        action_ids=action_ids,
        concession_ids=concession_ids,
        default_rule_ids=default_rule_ids,
    )


def build_plan_provenance(
    *,
    plan_field: str,
    policy_hash: str,
    scheduler_rule_id: str,
) -> PlanProvenance:
    return PlanProvenance(
        plan_field=plan_field,
        policy_hash=policy_hash,
        scheduler_rule_id=scheduler_rule_id,
        engine_version=ENGINE_VERSION,
    )


def build_metric_provenance(
    *,
    metric_name: str,
    plan_hash: str,
    formula_id: str,
    input_fields: tuple[str, ...],
) -> MetricProvenance:
    return MetricProvenance(
        metric_name=metric_name,
        plan_hash=plan_hash,
        formula_id=formula_id,
        metrics_version=METRICS_VERSION,
        input_fields=input_fields,
    )
