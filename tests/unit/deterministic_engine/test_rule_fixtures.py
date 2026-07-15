import pytest

from app.modules.deterministic_engine import (
    Infeasible,
    RecoveryPlan,
    build_schedule,
    replay,
    validate_plan,
)

from fixtures.rule_cases import RULE_CASES, tampered_replay_case


@pytest.mark.parametrize("case", RULE_CASES, ids=lambda case: case.name)
def test_rule_fixture_is_field_identical_across_repeated_runs(case) -> None:
    first = build_schedule(case.snapshot, case.policy)
    second = build_schedule(case.snapshot, case.policy)

    assert first == second
    assert isinstance(first, case.expected_type)
    if isinstance(first, RecoveryPlan):
        assert validate_plan(case.snapshot, case.policy, first) == ()
    else:
        assert isinstance(first, Infeasible)


@pytest.mark.parametrize("case", RULE_CASES, ids=lambda case: case.name)
def test_rule_fixture_matches_its_reviewed_outcome(case) -> None:
    schedule = build_schedule(case.snapshot, case.policy)

    case.assert_outcome(schedule)


def test_hash_tampering_fixture_changes_only_the_expected_match() -> None:
    frozen, policy, expected = tampered_replay_case()

    result = replay(frozen, policy, expected)

    assert result.policy_hash_match is True
    assert result.plan_hash_match is False
    assert result.metrics_hash_match is True
    assert result.all_match is False
