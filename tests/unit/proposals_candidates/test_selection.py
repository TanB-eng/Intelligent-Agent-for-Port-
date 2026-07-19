from pathlib import Path

from app.modules.deterministic_engine import (
    EfficiencyMetrics,
    build_fcfs_policy,
    build_schedule,
    simulate,
)
from app.modules.proposals_candidates import CandidateEvaluation, RatioCount
from app.modules.scenario_data import ScenarioService


SCENARIOS = Path(__file__).resolve().parents[3] / "server" / "data" / "scenarios"


def evaluation(
    candidate_id: str,
    metrics: tuple[int, int, int, int, int],
    counts=(1, 1, 1),
) -> CandidateEvaluation:
    snapshot = ScenarioService(SCENARIOS).get_scenario("competition-main")
    policy = build_fcfs_policy(snapshot)
    plan = build_schedule(snapshot, policy)
    result = simulate(snapshot, plan)
    urgent_missed, total_delay, max_delay, recovery, loss = metrics
    efficiency = EfficiencyMetrics(
        urgent_ontime_teu=10 - urgent_missed,
        urgent_total_teu=10,
        urgent_missed_teu=urgent_missed,
        total_vessel_delay_minutes=total_delay,
        max_vessel_delay_minutes=max_delay,
        recovery_minutes=recovery,
        simulated_loss_cents=loss,
        changed_berth_count=0,
    )
    result = result.model_copy(
        update={"efficiency_metrics": efficiency, "metrics_hash": candidate_id[-1] * 64}
    )
    roles = ("port", "carrier", "cargo_owner")
    return CandidateEvaluation(
        candidate_id=candidate_id,
        policy=policy.model_copy(update={"policy_hash": candidate_id[-1] * 64}),
        result=result,
        role_preference_counts={
            role: RatioCount(numerator=value, denominator=3)
            for role, value in zip(roles, counts, strict=True)
        },
        pareto_dominated=False,
        retained_slot_codes=(),
    )


def test_pareto_uses_exactly_five_minimized_metrics() -> None:
    from app.modules.proposals_candidates.selection import mark_pareto

    strong = evaluation("candidate-a", (0, 10, 10, 10, 10))
    dominated = evaluation("candidate-b", (1, 20, 20, 20, 20))
    tradeoff = evaluation("candidate-c", (0, 30, 5, 30, 30))
    marked = {item.candidate_id: item for item in mark_pareto((strong, dominated, tradeoff))}
    assert marked["candidate-a"].pareto_dominated is False
    assert marked["candidate-b"].pareto_dominated is True
    assert marked["candidate-c"].pareto_dominated is False


def test_six_slot_truncation_is_deterministic_and_protects_balance() -> None:
    from app.modules.proposals_candidates.selection import protected_truncate

    values = (
        evaluation("candidate-a", (0, 70, 70, 70, 70), (3, 0, 0)),
        evaluation("candidate-b", (1, 60, 60, 60, 60), (0, 3, 0)),
        evaluation("candidate-c", (2, 50, 50, 50, 50), (0, 0, 3)),
        evaluation("candidate-d", (3, 40, 40, 40, 40), (2, 2, 2)),
        evaluation("candidate-e", (4, 30, 30, 30, 30), (1, 1, 1)),
        evaluation("candidate-f", (5, 20, 20, 20, 20), (1, 1, 1)),
        evaluation("candidate-g", (6, 10, 10, 10, 10), (1, 1, 1)),
    )
    first = protected_truncate(values)
    second = protected_truncate(tuple(reversed(values)))
    assert first == second
    assert len(first) == 6
    by_id = {item.candidate_id: item for item in first}
    assert "balance_best" in by_id["candidate-d"].retained_slot_codes
    assert any("port_best" in item.retained_slot_codes for item in first)
    assert any("loss_best" in item.retained_slot_codes for item in first)
