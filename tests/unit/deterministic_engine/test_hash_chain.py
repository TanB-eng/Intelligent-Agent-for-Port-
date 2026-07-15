from pathlib import Path

import pytest

from app.modules.deterministic_engine import (
    PolicyStartWindow,
    build_fcfs_policy,
    calculate_policy_hash,
    policy_hash_payload,
)
from app.modules.scenario_data import canonical_json_sha256

from factories import snapshot


def test_policy_hash_payload_is_explicit_and_canonical() -> None:
    resolved = build_fcfs_policy(snapshot())
    payload = policy_hash_payload(resolved)

    assert tuple(payload) == (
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
    assert calculate_policy_hash(resolved) == canonical_json_sha256(payload)
    assert resolved.policy_hash == calculate_policy_hash(resolved)


def test_policy_hash_changes_when_semantic_field_changes() -> None:
    first = build_fcfs_policy(snapshot())
    second = first.model_copy(
        update={
            "accepted_delay_minutes": {"vessel-1": 90},
        }
    )

    assert calculate_policy_hash(first) != calculate_policy_hash(second)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("policy_schema_version", "9.9"),
        ("vessel_priority_order", ("vessel-other",)),
        ("berth_preferences", {"vessel-1": ("berth-other",)}),
        ("requested_crane_counts", {"vessel-1": 1}),
        (
            "start_windows",
            {
                "vessel-1": PolicyStartWindow(
                    earliest_minute=481,
                    latest_minute=4800,
                )
            },
        ),
        ("accepted_delay_minutes", {"vessel-1": 90}),
        ("protected_cargo_batch_ids", ("cargo-other",)),
        ("cargo_orders", {"vessel-1": ("cargo-other",)}),
        ("source_action_ids", ("action-1",)),
        ("snapshot_hash", "b" * 64),
        ("engine_version", "engine-other"),
    ],
)
def test_policy_hash_is_sensitive_to_every_payload_field(
    field: str,
    value: object,
) -> None:
    resolved = build_fcfs_policy(snapshot())
    changed = resolved.model_copy(update={field: value})

    assert calculate_policy_hash(resolved) != calculate_policy_hash(changed)


def test_policy_hash_preserves_ordered_arrays() -> None:
    first = build_fcfs_policy(snapshot())
    second = first.model_copy(
        update={"cargo_orders": {"vessel-1": ("cargo-b", "cargo-a")}}
    )
    third = first.model_copy(
        update={"cargo_orders": {"vessel-1": ("cargo-a", "cargo-b")}}
    )

    assert calculate_policy_hash(second) != calculate_policy_hash(third)


def test_policy_hash_normalizes_unordered_id_sets_through_model() -> None:
    baseline = build_fcfs_policy(snapshot()).model_dump()
    baseline["source_action_ids"] = ("action-b", "action-a", "action-b")
    first = build_fcfs_policy(snapshot()).__class__(**baseline)
    baseline["source_action_ids"] = ("action-a", "action-b")
    second = build_fcfs_policy(snapshot()).__class__(**baseline)

    assert first.source_action_ids == ("action-a", "action-b")
    assert calculate_policy_hash(first) == calculate_policy_hash(second)


def test_hash_chain_does_not_define_a_second_canonicalizer() -> None:
    source = (
        Path(__file__).resolve().parents[3]
        / "server"
        / "app"
        / "modules"
        / "deterministic_engine"
        / "hash_chain.py"
    ).read_text(encoding="utf-8")

    assert "canonical_json_sha256" in source
    assert "hashlib" not in source
    assert "unicodedata" not in source
    assert "json.dumps" not in source
