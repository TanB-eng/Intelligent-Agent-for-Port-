from app.modules.consensus_selection import CoordinationOutcome
from app.modules.proposals_candidates import RatioCount

from test_publication import publication_values


def coordination(accepted: int) -> CoordinationOutcome:
    ratio = RatioCount(numerator=accepted, denominator=3)
    return CoordinationOutcome(
        stakeholder_acceptance_count=accepted,
        unanimous_consensus=accepted == 3,
        objecting_agent_count=3 - accepted,
        overridden_objection_count=0,
        forced_selection=True,
        applied_concession_count=0,
        role_preference_satisfaction={
            role: ratio for role in ("port", "carrier", "cargo_owner")
        },
        min_role_preference_satisfaction=ratio,
    )


def test_report_assembler_builds_three_repeat_summaries_and_preregistered_claim() -> None:
    from app.modules.evaluation.reporting import EvaluationReportAssembler

    run, _, archive, _ = publication_values()
    accepted = {"fcfs": 0, "single_agent": 1, "multi_agent": 2}
    observations = archive.model_copy(
        update={
            "observations": tuple(
                item.model_copy(
                    update={"coordination_outcome": coordination(accepted[item.strategy])}
                )
                for item in archive.observations
            )
        }
    )

    report = EvaluationReportAssembler().build(
        run=run,
        observations=observations,
        model_call_count=123,
        elapsed_ms=456,
        estimated_cost_cents=789,
        audit_artifact_path="evaluation/evaluation-1.json",
    )

    assert len(report.metrics) == 12
    multi_acceptance = next(
        item
        for item in report.metrics
        if item.metric_name == "acceptance" and item.strategy == "multi_agent"
    )
    assert multi_acceptance.sample_count == 3
    assert (multi_acceptance.median_numerator, multi_acceptance.median_denominator) == (2, 3)
    assert (
        multi_acceptance.paired_delta_median_numerator,
        multi_acceptance.paired_delta_median_denominator,
    ) == (1, 3)
    assert report.feasibility_rates["multi_agent"].numerator == 30
    assert report.feasibility_rates["multi_agent"].denominator == 30
    assert report.coordination_hypothesis_met is True
    assert report.efficiency_non_inferiority_met is True
    assert "without material efficiency sacrifice" in report.allowed_claim
