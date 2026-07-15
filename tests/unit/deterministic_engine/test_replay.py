import pytest

from app.modules.deterministic_engine import (
    ExpectedHashes,
    Infeasible,
    RecoveryPlan,
    build_fcfs_policy,
    build_schedule,
    replay,
    simulate,
)

from factories import snapshot


def feasible_expected_hashes():
    frozen = snapshot()
    policy = build_fcfs_policy(frozen)
    plan = build_schedule(frozen, policy)
    assert isinstance(plan, RecoveryPlan)
    result = simulate(frozen, plan)
    assert result.metrics_hash is not None
    return frozen, policy, ExpectedHashes(
        policy_hash=policy.policy_hash,
        plan_hash=plan.plan_hash,
        metrics_hash=result.metrics_hash,
    )


def test_replay_feasible_expected_hashes_all_match() -> None:
    frozen, policy, expected = feasible_expected_hashes()

    result = replay(frozen, policy, expected)

    assert result.plan is not None
    assert result.result.feasible is True
    assert result.policy_hash_match is True
    assert result.plan_hash_match is True
    assert result.metrics_hash_match is True
    assert result.all_match is True


@pytest.mark.parametrize(
    "field",
    ["policy_hash", "plan_hash", "metrics_hash"],
)
def test_replay_reports_each_tampered_digest_individually(field: str) -> None:
    frozen, policy, expected = feasible_expected_hashes()
    tampered = expected.model_copy(update={field: "f" * 64})

    result = replay(frozen, policy, tampered)

    assert getattr(result, f"{field}_match") is False
    assert result.all_match is False


def test_replay_infeasible_matches_nullable_plan_and_metrics_hashes() -> None:
    frozen = snapshot(crane_capacity=1)
    policy = build_fcfs_policy(frozen)
    schedule = build_schedule(frozen, policy)
    assert isinstance(schedule, Infeasible)
    expected = ExpectedHashes(
        policy_hash=policy.policy_hash,
        plan_hash=None,
        metrics_hash=None,
    )

    result = replay(frozen, policy, expected)

    assert result.plan is None
    assert result.result.feasible is False
    assert result.policy_hash_match is True
    assert result.plan_hash_match is True
    assert result.metrics_hash_match is True
    assert result.all_match is True


def test_replay_infeasible_detects_non_null_expected_hashes() -> None:
    frozen = snapshot(crane_capacity=1)
    policy = build_fcfs_policy(frozen)
    expected = ExpectedHashes(
        policy_hash=policy.policy_hash,
        plan_hash="e" * 64,
        metrics_hash="d" * 64,
    )

    result = replay(frozen, policy, expected)

    assert result.plan_hash_match is False
    assert result.metrics_hash_match is False
    assert result.all_match is False
