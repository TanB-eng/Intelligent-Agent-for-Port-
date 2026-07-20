from pathlib import Path

from app.modules.deterministic_engine import build_fcfs_policy, build_schedule, simulate
from app.modules.proposals_candidates import CandidateSet, RatioCount, ResolutionOption
from app.modules.scenario_data import ScenarioService


SCENARIOS = Path(__file__).resolve().parents[3] / "server" / "data" / "scenarios"


def snapshot():
    return ScenarioService(SCENARIOS).get_scenario("competition-main")


def option(option_id: str = "option-1", candidate_set_id: str = "set-1"):
    frozen = snapshot()
    policy = build_fcfs_policy(frozen)
    plan = build_schedule(frozen, policy)
    result = simulate(frozen, plan)
    assert result.feasible and result.plan is not None and result.metrics_hash is not None
    return ResolutionOption(
        option_id=option_id,
        candidate_set_id=candidate_set_id,
        policy=policy,
        plan=plan,
        result=result,
        policy_hash=policy.policy_hash,
        plan_hash=plan.plan_hash,
        metrics_hash=result.metrics_hash,
    )


def candidate_set(*option_ids: str) -> CandidateSet:
    return CandidateSet(
        candidate_set_id="set-1",
        round_index=1,
        options=tuple(sorted((option(item) for item in option_ids), key=lambda item: item.option_id)),
        supersedes_candidate_set_id=None,
        created_from_action_ids=("action-1",),
        created_from_concession_ids=(),
    )


def role_counts():
    return {
        "port": RatioCount(numerator=1, denominator=2),
        "carrier": None,
        "cargo_owner": RatioCount(numerator=1, denominator=1),
    }
