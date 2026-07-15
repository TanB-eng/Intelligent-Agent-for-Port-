from collections.abc import Mapping
from typing import Any

from app.modules.scenario_data import canonical_json_sha256

from .models import ResolvedPolicy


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
