import pytest
from pydantic import ValidationError

from app.modules.deterministic_engine import (
    ENGINE_VERSION,
    METRICS_VERSION,
    POLICY_SCHEMA_VERSION,
    CargoCompletion,
    EfficiencyMetrics,
    ExpectedHashes,
    Infeasible,
    InfeasibleReason,
    PolicyStartWindow,
    RecoveryPlan,
    ReplayResult,
    ResolvedPolicy,
    SimulationResult,
    VesselAssignment,
)


HASH_A = "a" * 64
HASH_B = "b" * 64
HASH_C = "c" * 64


def policy(**updates: object) -> ResolvedPolicy:
    payload: dict[str, object] = {
        "policy_schema_version": POLICY_SCHEMA_VERSION,
        "vessel_priority_order": ("vessel-1",),
        "berth_preferences": {"vessel-1": ()},
        "requested_crane_counts": {"vessel-1": 2},
        "start_windows": {
            "vessel-1": PolicyStartWindow(
                earliest_minute=0,
                latest_minute=4320,
            )
        },
        "accepted_delay_minutes": {"vessel-1": None},
        "protected_cargo_batch_ids": (),
        "cargo_orders": {"vessel-1": ("cargo-1",)},
        "source_action_ids": (),
        "snapshot_hash": HASH_A,
        "engine_version": ENGINE_VERSION,
        "policy_hash": HASH_B,
    }
    payload.update(updates)
    return ResolvedPolicy(**payload)


def plan() -> RecoveryPlan:
    return RecoveryPlan(
        assignments=(
            VesselAssignment(
                vessel_id="vessel-1",
                berth_id="berth-1",
                start_minute=0,
                end_minute=30,
                crane_count=2,
            ),
        ),
        cargo_completions=(
            CargoCompletion(
                cargo_batch_id="cargo-1",
                vessel_id="vessel-1",
                sequence=0,
                completion_minute=30,
                met_connection_deadline=None,
            ),
        ),
        snapshot_hash=HASH_A,
        policy_hash=HASH_B,
        engine_version=ENGINE_VERSION,
        plan_hash=HASH_C,
    )


def metrics() -> EfficiencyMetrics:
    return EfficiencyMetrics(
        urgent_ontime_teu=0,
        urgent_total_teu=0,
        urgent_missed_teu=0,
        total_vessel_delay_minutes=0,
        max_vessel_delay_minutes=0,
        recovery_minutes=30,
        simulated_loss_cents=0,
        changed_berth_count=0,
    )


def test_version_constants_are_fixed() -> None:
    assert POLICY_SCHEMA_VERSION == "1.0"
    assert ENGINE_VERSION == "engine-1"
    assert METRICS_VERSION == "metrics-1"


def test_models_are_frozen_and_forbid_extra_fields() -> None:
    resolved = policy()

    with pytest.raises(ValidationError):
        resolved.policy_hash = HASH_C

    with pytest.raises(ValidationError):
        ResolvedPolicy(**resolved.model_dump(), unknown_field=True)


def test_nullable_accepted_delay_is_part_of_policy_contract() -> None:
    assert policy().accepted_delay_minutes == {"vessel-1": None}


def test_unordered_policy_ids_are_sorted_and_deduplicated() -> None:
    resolved = policy(
        protected_cargo_batch_ids=("cargo-z", "cargo-a", "cargo-z"),
        source_action_ids=("action-z", "action-a", "action-z"),
    )

    assert resolved.protected_cargo_batch_ids == ("cargo-a", "cargo-z")
    assert resolved.source_action_ids == ("action-a", "action-z")


def test_infeasible_reasons_are_closed_deduplicated_and_sorted() -> None:
    result = Infeasible(
        reasons=(
            InfeasibleReason(
                code="planning_horizon_exceeded",
                entity_type="vessel",
                entity_id="vessel-z",
            ),
            InfeasibleReason(
                code="no_compatible_berth",
                entity_type="vessel",
                entity_id="vessel-a",
            ),
            InfeasibleReason(
                code="no_compatible_berth",
                entity_type="vessel",
                entity_id="vessel-a",
            ),
        )
    )

    assert [
        (reason.code, reason.entity_type, reason.entity_id)
        for reason in result.reasons
    ] == [
        ("no_compatible_berth", "vessel", "vessel-a"),
        ("planning_horizon_exceeded", "vessel", "vessel-z"),
    ]

    with pytest.raises(ValidationError):
        InfeasibleReason(
            code="free_form_reason",
            entity_type="vessel",
            entity_id="vessel-a",
        )


def test_simulation_result_has_efficiency_only_feasible_shape() -> None:
    result = SimulationResult(
        feasible=True,
        plan=plan(),
        infeasible_reasons=(),
        efficiency_metrics=metrics(),
        metrics_version=METRICS_VERSION,
        metrics_hash=HASH_A,
    )

    assert "coordination_metrics" not in SimulationResult.model_fields


def test_simulation_result_requires_null_outputs_when_infeasible() -> None:
    reason = InfeasibleReason(
        code="planning_horizon_exceeded",
        entity_type="scenario",
        entity_id="scenario-1",
    )
    result = SimulationResult(
        feasible=False,
        plan=None,
        infeasible_reasons=(reason,),
        efficiency_metrics=None,
        metrics_version=METRICS_VERSION,
        metrics_hash=None,
    )

    assert result.plan is None

    with pytest.raises(ValidationError):
        SimulationResult(
            feasible=False,
            plan=plan(),
            infeasible_reasons=(reason,),
            efficiency_metrics=metrics(),
            metrics_version=METRICS_VERSION,
            metrics_hash=HASH_A,
        )


def test_expected_hashes_and_replay_result_preserve_null_infeasible_hashes() -> None:
    reason = InfeasibleReason(
        code="planning_horizon_exceeded",
        entity_type="scenario",
        entity_id="scenario-1",
    )
    result = SimulationResult(
        feasible=False,
        plan=None,
        infeasible_reasons=(reason,),
        efficiency_metrics=None,
        metrics_version=METRICS_VERSION,
        metrics_hash=None,
    )
    expected = ExpectedHashes(
        policy_hash=HASH_A,
        plan_hash=None,
        metrics_hash=None,
    )
    replayed = ReplayResult(
        plan=None,
        result=result,
        policy_hash_match=True,
        plan_hash_match=True,
        metrics_hash_match=True,
        all_match=True,
    )

    assert expected.plan_hash is None
    assert replayed.all_match
