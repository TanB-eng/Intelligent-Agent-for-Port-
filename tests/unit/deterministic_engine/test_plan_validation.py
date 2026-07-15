from app.modules.deterministic_engine import (
    CargoCompletion,
    PolicyStartWindow,
    RecoveryPlan,
    VesselAssignment,
    build_fcfs_policy,
    build_schedule,
    calculate_plan_hash,
    calculate_policy_hash,
    validate_plan,
)
from app.modules.scenario_data import Berth, ResourceCapacityInterval

from factories import cargo, snapshot, vessel
from test_scheduler import open_berth


def rehash_plan(plan: RecoveryPlan, **updates: object) -> RecoveryPlan:
    candidate = plan.model_copy(update=updates)
    return candidate.model_copy(
        update={"plan_hash": calculate_plan_hash(candidate)}
    )


def rehash_policy(policy, **updates):
    candidate = policy.model_copy(update=updates)
    return candidate.model_copy(
        update={"policy_hash": calculate_policy_hash(candidate)}
    )


def reason_codes(snapshot_value, policy, plan) -> set[str]:
    return {reason.code for reason in validate_plan(snapshot_value, policy, plan)}


def test_generated_plan_has_full_coverage_and_validates_empty() -> None:
    frozen = snapshot()
    policy = build_fcfs_policy(frozen)
    plan = build_schedule(frozen, policy)

    assert isinstance(plan, RecoveryPlan)
    assert validate_plan(frozen, policy, plan) == ()


def test_validate_plan_detects_missing_entity_coverage() -> None:
    frozen = snapshot()
    policy = build_fcfs_policy(frozen)
    plan = build_schedule(frozen, policy)
    assert isinstance(plan, RecoveryPlan)

    missing_assignment = rehash_plan(plan, assignments=())
    missing_completion = rehash_plan(plan, cargo_completions=())

    assert "duration_rule_violated" in reason_codes(
        frozen, policy, missing_assignment
    )
    assert "cargo_completion_rule_violated" in reason_codes(
        frozen, policy, missing_completion
    )


def test_validate_plan_detects_incompatible_berth() -> None:
    frozen = snapshot(
        berths=(
            open_berth(
                "berth-1",
                compatible_vessel_ids=("vessel-other",),
            ),
        )
    )
    policy = build_fcfs_policy(frozen)
    assignment = VesselAssignment(
        vessel_id="vessel-1",
        berth_id="berth-1",
        start_minute=480,
        end_minute=495,
        crane_count=2,
    )
    plan = RecoveryPlan(
        assignments=(assignment,),
        cargo_completions=(
            CargoCompletion(
                cargo_batch_id="cargo-1",
                vessel_id="vessel-1",
                sequence=0,
                completion_minute=495,
                met_connection_deadline=None,
            ),
        ),
        snapshot_hash=frozen.snapshot_hash,
        policy_hash=policy.policy_hash,
        engine_version=policy.engine_version,
        plan_hash="0" * 64,
    )
    plan = rehash_plan(plan)

    assert "no_compatible_berth" in reason_codes(frozen, policy, plan)


def test_validate_plan_detects_eta_reopening_duration_and_availability() -> None:
    frozen = snapshot(berths=(open_berth("berth-1", start_minute=500),))
    policy = build_fcfs_policy(frozen)
    base = build_schedule(frozen, policy)
    assert isinstance(base, RecoveryPlan)
    assignment = base.assignments[0]

    before_eta = rehash_plan(
        base,
        assignments=(assignment.model_copy(update={"start_minute": 479}),),
    )
    before_reopen = rehash_plan(
        base,
        assignments=(
            assignment.model_copy(
                update={"start_minute": 480, "end_minute": 495}
            ),
        ),
    )
    wrong_duration = rehash_plan(
        base,
        assignments=(assignment.model_copy(update={"end_minute": 516}),),
    )

    assert "assignment_before_eta" in reason_codes(frozen, policy, before_eta)
    assert "assignment_before_reopen" in reason_codes(
        frozen, policy, before_eta
    )
    assert "berth_unavailable" in reason_codes(frozen, policy, before_reopen)
    assert "duration_rule_violated" in reason_codes(
        frozen, policy, wrong_duration
    )


def test_validate_plan_detects_cargo_formula_violation() -> None:
    frozen = snapshot()
    policy = build_fcfs_policy(frozen)
    base = build_schedule(frozen, policy)
    assert isinstance(base, RecoveryPlan)
    completion = base.cargo_completions[0].model_copy(
        update={"completion_minute": 496}
    )
    changed = rehash_plan(base, cargo_completions=(completion,))

    assert "cargo_completion_rule_violated" in reason_codes(
        frozen, policy, changed
    )


def test_validate_plan_detects_duplicate_entity_coverage() -> None:
    frozen = snapshot()
    policy = build_fcfs_policy(frozen)
    base = build_schedule(frozen, policy)
    assert isinstance(base, RecoveryPlan)
    changed = rehash_plan(
        base,
        assignments=(base.assignments[0], base.assignments[0]),
        cargo_completions=(
            base.cargo_completions[0],
            base.cargo_completions[0],
        ),
    )

    codes = reason_codes(frozen, policy, changed)
    assert "duration_rule_violated" in codes
    assert "cargo_completion_rule_violated" in codes


def test_validate_plan_detects_berth_overlap_and_crane_capacity() -> None:
    frozen = snapshot(
        vessels=(vessel("vessel-1"), vessel("vessel-2")),
        cargo_batches=(
            cargo("cargo-1", vessel_id="vessel-1"),
            cargo("cargo-2", vessel_id="vessel-2"),
        ),
        crane_capacity=3,
    )
    policy = build_fcfs_policy(frozen)
    base = build_schedule(frozen, policy)
    assert isinstance(base, RecoveryPlan)
    simultaneous = tuple(
        item.model_copy(update={"start_minute": 480, "end_minute": 495})
        for item in base.assignments
    )
    changed = rehash_plan(base, assignments=simultaneous)

    codes = reason_codes(frozen, policy, changed)
    assert "berth_overlap" in codes
    assert "crane_capacity_exceeded" in codes


def test_validate_plan_detects_horizon_and_binding_policy_constraints() -> None:
    frozen = snapshot(
        cargo_batches=(cargo(criticality="emergency", deadline=494),)
    )
    baseline_policy = build_fcfs_policy(frozen)
    base = build_schedule(frozen, baseline_policy)
    assert isinstance(base, RecoveryPlan)
    policy = rehash_policy(
        baseline_policy,
        start_windows={
            "vessel-1": PolicyStartWindow(
                earliest_minute=600,
                latest_minute=600,
            )
        },
        accepted_delay_minutes={"vessel-1": 0},
        protected_cargo_batch_ids=("cargo-1",),
    )
    beyond_horizon = rehash_plan(
        base,
        policy_hash=policy.policy_hash,
        assignments=(
            base.assignments[0].model_copy(
                update={"start_minute": 4800, "end_minute": 4815}
            ),
        ),
    )

    codes = reason_codes(frozen, policy, beyond_horizon)
    assert "planning_horizon_exceeded" in codes
    assert "start_window_unsatisfied" in codes
    assert "accepted_delay_exceeded" in codes
    assert "protected_cargo_deadline_missed" in codes
