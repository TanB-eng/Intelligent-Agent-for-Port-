import pytest

from app.modules.deterministic_engine import (
    EngineInvariantError,
    Infeasible,
    InfeasibleReason,
    RecoveryPlan,
    build_fcfs_policy,
    build_schedule,
    calculate_plan_hash,
    simulate,
)

from factories import cargo, snapshot, vessel
from test_scheduler import open_berth


def test_simulation_uses_original_end_for_total_and_max_delay() -> None:
    frozen = snapshot(
        vessels=(
            vessel("vessel-1", original_end_minute=600),
            vessel("vessel-2", original_end_minute=120),
        ),
        cargo_batches=(
            cargo("cargo-1", vessel_id="vessel-1"),
            cargo("cargo-2", vessel_id="vessel-2"),
        ),
        berths=(open_berth("berth-1"), open_berth("berth-2")),
    )
    plan = build_schedule(frozen, build_fcfs_policy(frozen))
    assert isinstance(plan, RecoveryPlan)

    result = simulate(frozen, plan)

    assert result.efficiency_metrics is not None
    assert result.efficiency_metrics.total_vessel_delay_minutes == 375
    assert result.efficiency_metrics.max_vessel_delay_minutes == 375


def test_simulation_counts_deadline_cargo_with_inclusive_boundary() -> None:
    frozen = snapshot(
        cargo_batches=(
            cargo(criticality="emergency", deadline=495),
        )
    )
    plan = build_schedule(frozen, build_fcfs_policy(frozen))
    assert isinstance(plan, RecoveryPlan)

    metrics = simulate(frozen, plan).efficiency_metrics

    assert metrics is not None
    assert metrics.urgent_total_teu == 10
    assert metrics.urgent_ontime_teu == 10
    assert metrics.urgent_missed_teu == 0


def test_simulation_represents_zero_urgent_denominator_as_zero_counts() -> None:
    frozen = snapshot()
    plan = build_schedule(frozen, build_fcfs_policy(frozen))
    assert isinstance(plan, RecoveryPlan)

    metrics = simulate(frozen, plan).efficiency_metrics

    assert metrics is not None
    assert metrics.urgent_total_teu == 0
    assert metrics.urgent_ontime_teu == 0
    assert metrics.urgent_missed_teu == 0


def test_simulation_recovery_berth_change_and_loss_are_integer_formulas() -> None:
    frozen = snapshot(
        vessels=(vessel(original_berth_id="berth-z"),),
        cargo_batches=(
            cargo(criticality="emergency", deadline=494),
        ),
        berths=(open_berth("berth-a"), open_berth("berth-z")),
    )
    plan = build_schedule(frozen, build_fcfs_policy(frozen))
    assert isinstance(plan, RecoveryPlan)

    metrics = simulate(frozen, plan).efficiency_metrics

    assert metrics is not None
    assert metrics.recovery_minutes == 15
    assert metrics.changed_berth_count == 1
    assert metrics.total_vessel_delay_minutes == 375
    assert metrics.urgent_missed_teu == 10
    assert metrics.simulated_loss_cents == 187_500


def test_simulate_feasible_result_contains_efficiency_only() -> None:
    frozen = snapshot()
    plan = build_schedule(frozen, build_fcfs_policy(frozen))
    assert isinstance(plan, RecoveryPlan)

    result = simulate(frozen, plan)

    assert result.feasible is True
    assert result.plan == plan
    assert result.infeasible_reasons == ()
    assert result.efficiency_metrics is not None
    assert result.metrics_hash is not None
    assert "coordination_metrics" not in result.model_dump()
    assert "coordination_outcome" not in result.model_dump()


def test_simulate_infeasible_result_has_no_plan_metrics_or_hash() -> None:
    frozen = snapshot()
    infeasible = Infeasible(
        reasons=(
            InfeasibleReason(
                code="planning_horizon_exceeded",
                entity_type="vessel",
                entity_id="vessel-1",
            ),
        )
    )

    result = simulate(frozen, infeasible)

    assert result.feasible is False
    assert result.plan is None
    assert result.infeasible_reasons == infeasible.reasons
    assert result.efficiency_metrics is None
    assert result.metrics_hash is None


def test_simulate_rejects_invalid_purported_plan() -> None:
    frozen = snapshot()
    plan = build_schedule(frozen, build_fcfs_policy(frozen))
    assert isinstance(plan, RecoveryPlan)
    changed = plan.model_copy(
        update={
            "assignments": (
                plan.assignments[0].model_copy(update={"end_minute": 496}),
            )
        }
    )
    changed = changed.model_copy(
        update={"plan_hash": calculate_plan_hash(changed)}
    )

    with pytest.raises(EngineInvariantError):
        simulate(frozen, changed)
