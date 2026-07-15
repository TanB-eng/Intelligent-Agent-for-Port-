import pytest

from app.modules.deterministic_engine import (
    ENGINE_VERSION,
    POLICY_SCHEMA_VERSION,
    DeterministicEngineError,
    PolicyStartWindow,
    ResolvedPolicy,
    build_fcfs_policy,
    calculate_policy_hash,
    validate_policy,
)
from app.modules.scenario_data import Berth, ResourceCapacityInterval

from factories import SNAPSHOT_HASH, cargo, snapshot, vessel


def with_policy_updates(
    policy: ResolvedPolicy,
    **updates: object,
) -> ResolvedPolicy:
    candidate = policy.model_copy(update=updates)
    return candidate.model_copy(
        update={"policy_hash": calculate_policy_hash(candidate)}
    )


def test_fcfs_policy_has_unique_contract_defaults() -> None:
    second = vessel(
        "vessel-2",
        eta_minute=480,
        workload_teu=4,
        max_crane_count=1,
    )
    first = vessel(eta_minute=480)
    resolved = build_fcfs_policy(
        snapshot(
            vessels=(second, first),
            cargo_batches=(
                cargo(),
                cargo(
                    "cargo-2",
                    vessel_id="vessel-2",
                    teu=4,
                ),
            ),
        )
    )

    assert resolved.policy_schema_version == POLICY_SCHEMA_VERSION
    assert resolved.vessel_priority_order == ("vessel-1", "vessel-2")
    assert resolved.berth_preferences == {
        "vessel-1": (),
        "vessel-2": (),
    }
    assert resolved.requested_crane_counts == {
        "vessel-1": 2,
        "vessel-2": 1,
    }
    assert resolved.start_windows == {
        "vessel-1": PolicyStartWindow(
            earliest_minute=480,
            latest_minute=4800,
        ),
        "vessel-2": PolicyStartWindow(
            earliest_minute=480,
            latest_minute=4800,
        ),
    }
    assert resolved.accepted_delay_minutes == {
        "vessel-1": None,
        "vessel-2": None,
    }
    assert resolved.protected_cargo_batch_ids == ()
    assert resolved.cargo_orders == {
        "vessel-1": ("cargo-1",),
        "vessel-2": ("cargo-2",),
    }
    assert resolved.source_action_ids == ()
    assert resolved.snapshot_hash == SNAPSHOT_HASH
    assert resolved.engine_version == ENGINE_VERSION


def test_fcfs_does_not_reduce_cranes_to_available_capacity() -> None:
    resolved = build_fcfs_policy(snapshot(crane_capacity=1))

    assert resolved.requested_crane_counts["vessel-1"] == 2


def test_validate_policy_accepts_fcfs_policy() -> None:
    frozen = snapshot()

    validate_policy(frozen, build_fcfs_policy(frozen))


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("vessel_priority_order", ()),
        ("requested_crane_counts", {}),
        ("start_windows", {}),
        ("accepted_delay_minutes", {}),
        ("cargo_orders", {}),
    ],
)
def test_validate_policy_rejects_missing_vessel_coverage(
    field: str,
    value: object,
) -> None:
    frozen = snapshot()
    baseline = build_fcfs_policy(frozen).model_dump()
    baseline[field] = value
    candidate = ResolvedPolicy(**baseline)

    with pytest.raises(DeterministicEngineError) as captured:
        validate_policy(frozen, candidate)

    assert captured.value.code == "VALIDATION_ERROR"


def test_validate_policy_rejects_incompatible_berth_preference() -> None:
    frozen = snapshot(
        berths=(
            Berth(
                berth_id="berth-1",
                name="Berth 1",
                compatible_vessel_ids=("vessel-other",),
                availability=(
                    ResourceCapacityInterval(
                        start_minute=0,
                        end_minute=480,
                        capacity=0,
                    ),
                    ResourceCapacityInterval(
                        start_minute=480,
                        end_minute=4800,
                        capacity=1,
                    ),
                ),
            ),
        )
    )
    baseline = build_fcfs_policy(frozen).model_dump()
    baseline["berth_preferences"] = {"vessel-1": ("berth-1",)}
    candidate = ResolvedPolicy(**baseline)

    with pytest.raises(DeterministicEngineError):
        validate_policy(frozen, candidate)


@pytest.mark.parametrize(
    "vessel_priority_order",
    [
        ("vessel-unknown",),
        ("vessel-1", "vessel-1"),
    ],
)
def test_validate_policy_rejects_unknown_or_duplicate_priority_entities(
    vessel_priority_order: tuple[str, ...],
) -> None:
    frozen = snapshot()
    candidate = with_policy_updates(
        build_fcfs_policy(frozen),
        vessel_priority_order=vessel_priority_order,
    )

    with pytest.raises(DeterministicEngineError) as captured:
        validate_policy(frozen, candidate)

    assert captured.value.code == "VALIDATION_ERROR"


def test_validate_policy_rejects_extra_map_entity() -> None:
    frozen = snapshot()
    baseline = build_fcfs_policy(frozen)
    candidate = with_policy_updates(
        baseline,
        requested_crane_counts={
            **baseline.requested_crane_counts,
            "vessel-unknown": 1,
        },
    )

    with pytest.raises(DeterministicEngineError):
        validate_policy(frozen, candidate)


@pytest.mark.parametrize(
    "berth_preferences",
    [
        {"vessel-1": ("berth-unknown",)},
        {"vessel-1": ("berth-1", "berth-1")},
    ],
)
def test_validate_policy_rejects_unknown_or_duplicate_berth_preferences(
    berth_preferences: dict[str, tuple[str, ...]],
) -> None:
    frozen = snapshot()
    candidate = with_policy_updates(
        build_fcfs_policy(frozen),
        berth_preferences=berth_preferences,
    )

    with pytest.raises(DeterministicEngineError):
        validate_policy(frozen, candidate)


def test_validate_policy_rejects_crane_request_above_vessel_maximum() -> None:
    frozen = snapshot()
    candidate = with_policy_updates(
        build_fcfs_policy(frozen),
        requested_crane_counts={"vessel-1": 5},
    )

    with pytest.raises(DeterministicEngineError):
        validate_policy(frozen, candidate)


def test_validate_policy_rejects_protected_batch_without_deadline() -> None:
    frozen = snapshot()
    baseline = build_fcfs_policy(frozen).model_dump()
    baseline["protected_cargo_batch_ids"] = ("cargo-1",)
    candidate = ResolvedPolicy(**baseline)

    with pytest.raises(DeterministicEngineError):
        validate_policy(frozen, candidate)


def test_validate_policy_rejects_unknown_protected_batch() -> None:
    frozen = snapshot()
    candidate = with_policy_updates(
        build_fcfs_policy(frozen),
        protected_cargo_batch_ids=("cargo-unknown",),
    )

    with pytest.raises(DeterministicEngineError):
        validate_policy(frozen, candidate)


@pytest.mark.parametrize(
    "cargo_order",
    [
        (),
        ("cargo-unknown",),
        ("cargo-1", "cargo-1"),
    ],
)
def test_validate_policy_rejects_invalid_cargo_order(
    cargo_order: tuple[str, ...],
) -> None:
    frozen = snapshot()
    candidate = with_policy_updates(
        build_fcfs_policy(frozen),
        cargo_orders={"vessel-1": cargo_order},
    )

    with pytest.raises(DeterministicEngineError):
        validate_policy(frozen, candidate)


def test_validate_policy_accepts_legal_binding_constraints() -> None:
    frozen = snapshot(
        cargo_batches=(
            cargo(
                criticality="emergency",
                deadline=600,
            ),
        )
    )
    candidate = with_policy_updates(
        build_fcfs_policy(frozen),
        start_windows={
            "vessel-1": PolicyStartWindow(
                earliest_minute=600,
                latest_minute=600,
            )
        },
        accepted_delay_minutes={"vessel-1": 0},
        protected_cargo_batch_ids=("cargo-1",),
    )

    validate_policy(frozen, candidate)


def test_resolved_policy_sorts_unordered_id_sets() -> None:
    frozen = snapshot(
        cargo_batches=(
            cargo(
                criticality="emergency",
                deadline=600,
            ),
        )
    )
    baseline = build_fcfs_policy(frozen).model_dump()
    baseline["protected_cargo_batch_ids"] = ("cargo-1", "cargo-1")
    baseline["source_action_ids"] = ("action-b", "action-a", "action-b")

    candidate = ResolvedPolicy(**baseline)

    assert candidate.protected_cargo_batch_ids == ("cargo-1",)
    assert candidate.source_action_ids == ("action-a", "action-b")


def test_validate_policy_rejects_snapshot_or_policy_hash_mismatch() -> None:
    frozen = snapshot()
    baseline = build_fcfs_policy(frozen)

    wrong_snapshot = ResolvedPolicy(
        **{
            **baseline.model_dump(),
            "snapshot_hash": "b" * 64,
        }
    )
    with pytest.raises(DeterministicEngineError):
        validate_policy(frozen, wrong_snapshot)

    wrong_hash = ResolvedPolicy(
        **{
            **baseline.model_dump(),
            "policy_hash": "c" * 64,
        }
    )
    with pytest.raises(DeterministicEngineError):
        validate_policy(frozen, wrong_hash)


def test_validate_policy_rejects_wrong_engine_version() -> None:
    frozen = snapshot()
    candidate = with_policy_updates(
        build_fcfs_policy(frozen),
        engine_version="engine-other",
    )

    with pytest.raises(DeterministicEngineError):
        validate_policy(frozen, candidate)
