from collections.abc import Mapping
from typing import Any

from app.modules.scenario_data import canonical_json_sha256

from .models import EfficiencyMetrics, RecoveryPlan, ResolvedPolicy


POLICY_HASH_FIELDS = (
    "policy_schema_version",
    "vessel_priority_order",
    "berth_preferences",
    "requested_crane_counts",
    "start_windows",
    "accepted_delay_minutes",
    "protected_cargo_batch_ids",
    "cargo_orders",
    "source_action_ids",
    "snapshot_hash",
    "engine_version",
)

PLAN_HASH_FIELDS = (
    "assignments",
    "cargo_completions",
    "snapshot_hash",
    "policy_hash",
    "engine_version",
)

METRICS_HASH_FIELDS = (
    "efficiency_metrics",
    "plan_hash",
    "metrics_version",
)


def _primitive(value: Any) -> Any:
    if hasattr(value, "model_dump"):
        return value.model_dump(mode="python")
    if isinstance(value, Mapping):
        return {key: _primitive(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return tuple(_primitive(item) for item in value)
    return value


def _policy_hash_payload_from_values(
    values: Mapping[str, Any],
) -> dict[str, Any]:
    return {
        field: _primitive(values[field])
        for field in POLICY_HASH_FIELDS
    }


def policy_hash_payload(policy: ResolvedPolicy) -> dict[str, Any]:
    return _policy_hash_payload_from_values(policy.model_dump(mode="python"))


def calculate_policy_hash(policy: ResolvedPolicy) -> str:
    return canonical_json_sha256(policy_hash_payload(policy))


def calculate_policy_hash_from_values(values: Mapping[str, Any]) -> str:
    return canonical_json_sha256(_policy_hash_payload_from_values(values))


def _plan_hash_payload_from_values(
    values: Mapping[str, Any],
) -> dict[str, Any]:
    return {
        field: _primitive(values[field])
        for field in PLAN_HASH_FIELDS
    }


def plan_hash_payload(plan: RecoveryPlan) -> dict[str, Any]:
    return _plan_hash_payload_from_values(plan.model_dump(mode="python"))


def calculate_plan_hash(plan: RecoveryPlan) -> str:
    return canonical_json_sha256(plan_hash_payload(plan))


def calculate_plan_hash_from_values(values: Mapping[str, Any]) -> str:
    return canonical_json_sha256(_plan_hash_payload_from_values(values))


def metrics_hash_payload(
    efficiency_metrics: EfficiencyMetrics,
    plan_hash: str,
    metrics_version: str,
) -> dict[str, Any]:
    values = {
        "efficiency_metrics": efficiency_metrics,
        "plan_hash": plan_hash,
        "metrics_version": metrics_version,
    }
    return {
        field: _primitive(values[field])
        for field in METRICS_HASH_FIELDS
    }


def calculate_metrics_hash(
    efficiency_metrics: EfficiencyMetrics,
    plan_hash: str,
    metrics_version: str,
) -> str:
    return canonical_json_sha256(
        metrics_hash_payload(
            efficiency_metrics,
            plan_hash,
            metrics_version,
        )
    )
