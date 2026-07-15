from pathlib import Path

from app.modules.deterministic_engine import (
    RecoveryPlan,
    build_fcfs_policy,
    build_schedule,
    calculate_plan_hash,
    plan_hash_payload,
)
from app.modules.scenario_data import canonical_json_sha256

from factories import cargo, snapshot, vessel


def test_plan_hash_payload_is_explicit_and_canonical() -> None:
    frozen = snapshot()
    plan = build_schedule(frozen, build_fcfs_policy(frozen))
    assert isinstance(plan, RecoveryPlan)

    payload = plan_hash_payload(plan)

    assert tuple(payload) == (
        "assignments",
        "cargo_completions",
        "snapshot_hash",
        "policy_hash",
        "engine_version",
    )
    assert calculate_plan_hash(plan) == canonical_json_sha256(payload)
    assert plan.plan_hash == calculate_plan_hash(plan)


def test_plan_hash_preserves_literal_array_order() -> None:
    frozen = snapshot(
        vessels=(vessel("vessel-1"), vessel("vessel-2")),
        cargo_batches=(
            cargo("cargo-1", vessel_id="vessel-1"),
            cargo("cargo-2", vessel_id="vessel-2"),
        ),
    )
    plan = build_schedule(frozen, build_fcfs_policy(frozen))
    assert isinstance(plan, RecoveryPlan)
    changed = plan.model_copy(
        update={"assignments": tuple(reversed(plan.assignments))}
    )

    assert calculate_plan_hash(plan) != calculate_plan_hash(changed)


def test_plan_hash_changes_with_assignment_semantics() -> None:
    frozen = snapshot()
    plan = build_schedule(frozen, build_fcfs_policy(frozen))
    assert isinstance(plan, RecoveryPlan)
    changed = plan.model_copy(
        update={
            "assignments": (
                plan.assignments[0].model_copy(update={"start_minute": 481}),
            )
        }
    )

    assert calculate_plan_hash(plan) != calculate_plan_hash(changed)


def test_plan_hash_reuses_module_01_canonicalizer() -> None:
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
