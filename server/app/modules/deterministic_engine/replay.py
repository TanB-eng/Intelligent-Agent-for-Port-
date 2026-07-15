from app.modules.scenario_data import ScenarioSnapshot

from .models import ExpectedHashes, RecoveryPlan, ReplayResult, ResolvedPolicy
from .scheduler import build_schedule
from .simulation import simulate


def replay(
    snapshot: ScenarioSnapshot,
    policy: ResolvedPolicy,
    expected_hashes: ExpectedHashes,
) -> ReplayResult:
    schedule = build_schedule(snapshot, policy)
    result = simulate(snapshot, schedule)
    plan = schedule if isinstance(schedule, RecoveryPlan) else None
    actual_plan_hash = None if plan is None else plan.plan_hash
    actual_metrics_hash = result.metrics_hash
    policy_match = policy.policy_hash == expected_hashes.policy_hash
    plan_match = actual_plan_hash == expected_hashes.plan_hash
    metrics_match = actual_metrics_hash == expected_hashes.metrics_hash
    return ReplayResult(
        plan=plan,
        result=result,
        policy_hash_match=policy_match,
        plan_hash_match=plan_match,
        metrics_hash_match=metrics_match,
        all_match=policy_match and plan_match and metrics_match,
    )
