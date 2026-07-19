from pathlib import Path

from app.modules.deterministic_engine import build_schedule, simulate
from app.modules.proposals_candidates import AgentProposal, ReferencePreferenceSet
from app.modules.scenario_data import ScenarioService

from fakes import ROLES, proposal_payload


SCENARIOS = Path(__file__).resolve().parents[3] / "server" / "data" / "scenarios"


def test_preference_scorer_covers_all_seven_action_semantics() -> None:
    from app.modules.proposals_candidates.candidates import CandidatePolicyEnumerator
    from app.modules.proposals_candidates.preference import PreferenceScorer

    snapshot = ScenarioService(SCENARIOS).get_scenario("competition-main")
    reference = ReferencePreferenceSet(
        reference_preference_set_id="reference-1",
        scenario_id=snapshot.scenario_id,
        repeat_index=0,
        proposals_by_role={
            role: AgentProposal.model_validate(proposal_payload(role, snapshot))
            for role in ROLES
        },
        preference_set_hash="a" * 64,
    )
    feasible = None
    for policy in CandidatePolicyEnumerator().enumerate(snapshot, reference):
        plan = build_schedule(snapshot, policy)
        result = simulate(snapshot, plan)
        if result.feasible:
            feasible = (policy, result.plan)
            break
    assert feasible is not None
    policy, plan = feasible
    scorer = PreferenceScorer()
    counts = scorer.score(snapshot, policy, plan, reference)
    assert {role: value.denominator for role, value in counts.items()} == {
        "port": 5,
        "carrier": 2,
        "cargo_owner": 2,
    }

    changed = policy.model_copy(
        update={"vessel_priority_order": tuple(reversed(policy.vessel_priority_order))}
    )
    changed_counts = scorer.score(snapshot, changed, plan, reference)
    assert changed_counts["port"].numerator <= counts["port"].numerator


def test_ratio_comparison_uses_integer_cross_multiplication() -> None:
    from app.modules.proposals_candidates import RatioCount
    from app.modules.proposals_candidates.preference import compare_ratios

    assert compare_ratios(
        RatioCount(numerator=2, denominator=3),
        RatioCount(numerator=3, denominator=5),
    ) > 0
