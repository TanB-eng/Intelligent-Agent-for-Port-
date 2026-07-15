from app.modules.deterministic_engine import (
    Infeasible,
    PolicyStartWindow,
    RecoveryPlan,
    build_fcfs_policy,
    build_schedule,
    calculate_duration_minutes,
    calculate_policy_hash,
)
from app.modules.scenario_data import Berth, ResourceCapacityInterval

from factories import cargo, snapshot, vessel


def rehash_policy(policy, **updates):
    candidate = policy.model_copy(update=updates)
    return candidate.model_copy(
        update={"policy_hash": calculate_policy_hash(candidate)}
    )


def open_berth(
    berth_id: str,
    *,
    start_minute: int = 480,
    compatible_vessel_ids: tuple[str, ...] = (),
) -> Berth:
    return Berth(
        berth_id=berth_id,
        name=berth_id,
        compatible_vessel_ids=compatible_vessel_ids,
        availability=(
            ResourceCapacityInterval(
                start_minute=0,
                end_minute=start_minute,
                capacity=0,
            ),
            ResourceCapacityInterval(
                start_minute=start_minute,
                end_minute=4800,
                capacity=1,
            ),
        ),
    )


def test_duration_uses_integer_ceiling_then_quarter_hour_rounding() -> None:
    assert calculate_duration_minutes(1, 2, 20) == 15
    assert calculate_duration_minutes(10, 2, 20) == 15
    assert calculate_duration_minutes(11, 2, 20) == 30


def test_cargo_completion_uses_cumulative_teu_and_inclusive_deadline() -> None:
    frozen = snapshot(
        vessels=(vessel(workload_teu=20),),
        cargo_batches=(
            cargo("cargo-1", teu=10, deadline=495, sequence=0),
            cargo("cargo-2", teu=10, deadline=509, sequence=1),
        ),
    )

    plan = build_schedule(frozen, build_fcfs_policy(frozen))

    assert isinstance(plan, RecoveryPlan)
    assert [item.completion_minute for item in plan.cargo_completions] == [
        495,
        510,
    ]
    assert [item.met_connection_deadline for item in plan.cargo_completions] == [
        True,
        False,
    ]


def test_scheduler_uses_earliest_minute_and_berth_id_tie_break() -> None:
    frozen = snapshot(
        berths=(open_berth("berth-b"), open_berth("berth-a")),
    )

    plan = build_schedule(frozen, build_fcfs_policy(frozen))

    assert isinstance(plan, RecoveryPlan)
    assert plan.assignments[0].start_minute == 480
    assert plan.assignments[0].berth_id == "berth-a"


def test_scheduler_uses_preference_then_compatible_fallback() -> None:
    frozen = snapshot(
        berths=(
            open_berth("berth-a"),
            open_berth("berth-b", start_minute=500),
        ),
    )
    policy = rehash_policy(
        build_fcfs_policy(frozen),
        berth_preferences={"vessel-1": ("berth-b",)},
    )

    plan = build_schedule(frozen, policy)

    assert isinstance(plan, RecoveryPlan)
    assert plan.assignments[0].berth_id == "berth-a"
    assert plan.assignments[0].start_minute == 480


def test_scheduler_uses_preferred_berth_at_same_earliest_minute() -> None:
    frozen = snapshot(
        berths=(open_berth("berth-a"), open_berth("berth-b")),
    )
    policy = rehash_policy(
        build_fcfs_policy(frozen),
        berth_preferences={"vessel-1": ("berth-b",)},
    )

    plan = build_schedule(frozen, policy)

    assert isinstance(plan, RecoveryPlan)
    assert plan.assignments[0].berth_id == "berth-b"
    assert plan.assignments[0].start_minute == 480


def test_scheduler_allows_touching_half_open_berth_intervals() -> None:
    frozen = snapshot(
        vessels=(vessel("vessel-2"), vessel("vessel-1")),
        cargo_batches=(
            cargo("cargo-2", vessel_id="vessel-2"),
            cargo("cargo-1", vessel_id="vessel-1"),
        ),
    )

    plan = build_schedule(frozen, build_fcfs_policy(frozen))

    assert isinstance(plan, RecoveryPlan)
    assert [(item.vessel_id, item.start_minute, item.end_minute) for item in plan.assignments] == [
        ("vessel-1", 480, 495),
        ("vessel-2", 495, 510),
    ]


def test_scheduler_enforces_event_scanned_crane_capacity() -> None:
    frozen = snapshot(
        vessels=(vessel("vessel-1"), vessel("vessel-2")),
        cargo_batches=(
            cargo("cargo-1", vessel_id="vessel-1"),
            cargo("cargo-2", vessel_id="vessel-2"),
        ),
        berths=(open_berth("berth-a"), open_berth("berth-b")),
        crane_capacity=3,
    )

    plan = build_schedule(frozen, build_fcfs_policy(frozen))

    assert isinstance(plan, RecoveryPlan)
    assert [item.start_minute for item in plan.assignments] == [480, 495]


def test_scheduler_obeys_compiled_berth_reopening() -> None:
    frozen = snapshot(berths=(open_berth("berth-1", start_minute=503),))

    plan = build_schedule(frozen, build_fcfs_policy(frozen))

    assert isinstance(plan, RecoveryPlan)
    assert plan.assignments[0].start_minute == 503


def test_scheduler_uses_policy_order_but_serializes_by_vessel_id() -> None:
    frozen = snapshot(
        vessels=(vessel("vessel-1"), vessel("vessel-2")),
        cargo_batches=(
            cargo("cargo-1", vessel_id="vessel-1"),
            cargo("cargo-2", vessel_id="vessel-2"),
        ),
    )
    policy = rehash_policy(
        build_fcfs_policy(frozen),
        vessel_priority_order=("vessel-2", "vessel-1"),
    )

    plan = build_schedule(frozen, policy)

    assert isinstance(plan, RecoveryPlan)
    assert [item.vessel_id for item in plan.assignments] == [
        "vessel-1",
        "vessel-2",
    ]
    assert [item.start_minute for item in plan.assignments] == [495, 480]


def test_scheduler_ignores_desired_recovery_assertion_fields() -> None:
    first_snapshot = snapshot(snapshot_hash="a" * 64)
    changed_vessel = vessel().model_copy(
        update={
            "desired_recovery_window": {
                "start_minute": 900,
                "end_minute": 1000,
            },
            "desired_crane_count": 4,
        }
    )
    second_snapshot = snapshot(
        vessels=(changed_vessel,),
        snapshot_hash="b" * 64,
    )

    first = build_schedule(first_snapshot, build_fcfs_policy(first_snapshot))
    second = build_schedule(second_snapshot, build_fcfs_policy(second_snapshot))

    assert isinstance(first, RecoveryPlan)
    assert isinstance(second, RecoveryPlan)
    assert first.assignments == second.assignments
    assert first.cargo_completions == second.cargo_completions


def test_scheduler_returns_start_window_infeasible_without_plan() -> None:
    frozen = snapshot()
    policy = rehash_policy(
        build_fcfs_policy(frozen),
        start_windows={
            "vessel-1": PolicyStartWindow(
                earliest_minute=0,
                latest_minute=479,
            )
        },
    )

    result = build_schedule(frozen, policy)

    assert isinstance(result, Infeasible)
    assert "start_window_unsatisfied" in {reason.code for reason in result.reasons}


def test_scheduler_returns_accepted_delay_infeasible_without_plan() -> None:
    frozen = snapshot()
    policy = rehash_policy(
        build_fcfs_policy(frozen),
        accepted_delay_minutes={"vessel-1": 0},
    )

    result = build_schedule(frozen, policy)

    assert isinstance(result, Infeasible)
    assert "accepted_delay_exceeded" in {reason.code for reason in result.reasons}


def test_scheduler_returns_protected_deadline_infeasible_without_plan() -> None:
    frozen = snapshot(
        cargo_batches=(
            cargo(criticality="emergency", deadline=494),
        )
    )
    policy = rehash_policy(
        build_fcfs_policy(frozen),
        protected_cargo_batch_ids=("cargo-1",),
    )

    result = build_schedule(frozen, policy)

    assert isinstance(result, Infeasible)
    assert result.reasons[0].code == "protected_cargo_deadline_missed"
    assert result.reasons[0].entity_id == "cargo-1"


def test_scheduler_returns_horizon_infeasible_without_plan() -> None:
    frozen = snapshot(
        vessels=(vessel(workload_teu=6000),),
        cargo_batches=(cargo(teu=6000),),
    )

    result = build_schedule(frozen, build_fcfs_policy(frozen))

    assert isinstance(result, Infeasible)
    assert "planning_horizon_exceeded" in {reason.code for reason in result.reasons}


def test_fcfs_does_not_rescue_fixed_crane_infeasibility() -> None:
    frozen = snapshot(crane_capacity=1)

    result = build_schedule(frozen, build_fcfs_policy(frozen))

    assert isinstance(result, Infeasible)
    assert "crane_capacity_exceeded" in {reason.code for reason in result.reasons}


def test_infeasible_reasons_repeat_in_closed_stable_order() -> None:
    frozen = snapshot(crane_capacity=1)
    policy = build_fcfs_policy(frozen)

    first = build_schedule(frozen, policy)
    second = build_schedule(frozen, policy)

    assert isinstance(first, Infeasible)
    assert first == second
    assert first.reasons == tuple(
        sorted(
            first.reasons,
            key=lambda reason: (reason.code, reason.entity_type, reason.entity_id),
        )
    )
