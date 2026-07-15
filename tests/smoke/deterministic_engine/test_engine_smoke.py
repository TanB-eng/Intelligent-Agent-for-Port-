from pathlib import Path

from app.modules.deterministic_engine import (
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


def test_default_fcfs_infeasible_override_and_replay_smoke() -> None:
    service = ScenarioService(SCENARIO_DIRECTORY)
    frozen = service.get_scenario("competition-main")
    policy = build_fcfs_policy(frozen)
    plan = build_schedule(frozen, policy)
    assert isinstance(plan, RecoveryPlan)
    result = simulate(frozen, plan)
    assert result.metrics_hash is not None
    assert replay(
        frozen,
        policy,
        ExpectedHashes(
            policy_hash=policy.policy_hash,
            plan_hash=plan.plan_hash,
            metrics_hash=result.metrics_hash,
        ),
    ).all_match

    constrained = service.freeze_snapshot(
        "competition-main",
        ScenarioOverrides(
            closure_minutes=480,
            closed_berth_ids=(),
            available_crane_count=1,
        ),
    )
    assert isinstance(
        build_schedule(constrained, build_fcfs_policy(constrained)),
        Infeasible,
    )
