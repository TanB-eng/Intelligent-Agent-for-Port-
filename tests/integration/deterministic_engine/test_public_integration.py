from pathlib import Path

import pytest

from app.modules.deterministic_engine import (
    DeterministicEngineError,
    ExpectedHashes,
    Infeasible,
    RecoveryPlan,
    build_fcfs_policy,
    build_schedule,
    replay,
    simulate,
)
from app.modules.scenario_data import ScenarioOverrides, ScenarioService


SCENARIO_DIRECTORY = (
    Path(__file__).resolve().parents[3] / "server" / "data" / "scenarios"
)


def test_scenario_service_to_fcfs_simulation_and_replay() -> None:
    frozen = ScenarioService(SCENARIO_DIRECTORY).get_scenario("competition-main")
    policy = build_fcfs_policy(frozen)
    plan = build_schedule(frozen, policy)
    assert isinstance(plan, RecoveryPlan)
    result = simulate(frozen, plan)
    assert result.metrics_hash is not None

    replayed = replay(
        frozen,
        policy,
        ExpectedHashes(
            policy_hash=policy.policy_hash,
            plan_hash=plan.plan_hash,
            metrics_hash=result.metrics_hash,
        ),
    )

    assert replayed.all_match is True


def test_scenario_service_override_can_be_business_infeasible() -> None:
    service = ScenarioService(SCENARIO_DIRECTORY)
    frozen = service.freeze_snapshot(
        "competition-main",
        ScenarioOverrides(
            closure_minutes=480,
            closed_berth_ids=(),
            available_crane_count=1,
        ),
    )

    schedule = build_schedule(frozen, build_fcfs_policy(frozen))

    assert isinstance(schedule, Infeasible)
    assert simulate(frozen, schedule).plan is None


def test_policy_from_another_snapshot_is_rejected() -> None:
    service = ScenarioService(SCENARIO_DIRECTORY)
    original = service.get_scenario("competition-main")
    changed = service.freeze_snapshot(
        "competition-main",
        ScenarioOverrides(
            closure_minutes=600,
            closed_berth_ids=(),
            available_crane_count=4,
        ),
    )
    policy = build_fcfs_policy(original)

    with pytest.raises(DeterministicEngineError) as captured:
        build_schedule(changed, policy)

    assert captured.value.details == {"reason": "snapshot_hash mismatch"}
