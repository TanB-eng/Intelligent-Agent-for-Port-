from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from app.modules.evaluation.models import (
    CostAudit,
    EvaluationMetricSummary,
    EvaluationObservationArchive,
    EvaluationReport,
    EvaluationResult,
    EvaluationRun,
    ExactRatio,
    ModelAudit,
    StrategyRunReference,
)


HASH = "a" * 64
NOW = datetime(2026, 7, 21, tzinfo=timezone.utc)


def test_closed_models_reject_unknown_fields():
    with pytest.raises(ValidationError):
        ExactRatio(numerator=1, denominator=2, surprise=True)


def test_exact_ratio_rejects_zero_denominator():
    with pytest.raises(ValidationError):
        ExactRatio(numerator=0, denominator=0)


def test_evaluation_run_locks_main_batch_shape_and_audit():
    run = EvaluationRun(
        evaluation_id="evaluation-1", status="running", scenario_ids=tuple(f"scenario-{i}" for i in range(10)),
        fcfs_repeats=1, single_agent_repeats=3, multi_agent_repeats=3,
        model_name="fake-v1", actual_model_versions=("fake-v1",), prompt_versions={"selection": "v1"},
        engine_version="engine-v1", metrics_version="metrics-v1", evaluation_config_hash=HASH,
        estimated_model_call_upper_bound=200, estimated_cost_upper_bound_cents=0,
        real_model_confirmed=False, started_at=NOW, completed_at=None,
    )
    assert len(run.scenario_ids) == 10


def test_strategy_run_reference_archive_requires_10_30_30_distinct_runs():
    refs = [StrategyRunReference(strategy_run_id=f"fcfs-{i}", scenario_id=f"scenario-{i}", repeat_index=0, strategy="fcfs") for i in range(10)]
    refs += [StrategyRunReference(strategy_run_id=f"single-{i}-{r}", scenario_id=f"scenario-{i}", repeat_index=r, strategy="single_agent") for i in range(10) for r in range(3)]
    refs += [StrategyRunReference(strategy_run_id=f"multi-{i}-{r}", scenario_id=f"scenario-{i}", repeat_index=r, strategy="multi_agent") for i in range(10) for r in range(3)]
    from app.modules.evaluation.models import StrategyRunArchive
    assert len(StrategyRunArchive(runs=refs).runs) == 70
    with pytest.raises(ValidationError):
        StrategyRunArchive(runs=refs[:-1])


def test_evaluation_observation_archive_requires_90_unique_observations():
    from factories import option

    observations = []
    metrics = option().result.efficiency_metrics
    for scenario in range(10):
        for repeat in range(3):
            for strategy in ("fcfs", "single_agent", "multi_agent"):
                observations.append(EvaluationResult(
                    evaluation_result_id=f"result-{strategy}-{scenario}-{repeat}", evaluation_id="evaluation-1",
                    strategy_run_id=f"run-{strategy}-{scenario}-{repeat}", scenario_id=f"scenario-{scenario}", repeat_index=repeat,
                    strategy=strategy, reference_preference_set_id=f"reference-{scenario}-{repeat}", preference_set_hash=HASH,
                    snapshot_hash=HASH, policy_hash=HASH, plan_hash=HASH, metrics_hash=HASH,
                    engine_version="engine-v1", metrics_version="metrics-v1", feasible=True, efficiency_metrics=metrics,
                    coordination_outcome=None, excluded=False, exclusion_reason=None,
                ))
    assert len(EvaluationObservationArchive(observations=observations).observations) == 90
    with pytest.raises(ValidationError):
        EvaluationObservationArchive(observations=observations[:-1])


def test_evaluation_report_matches_flat_public_contract():
    summary = EvaluationMetricSummary(
        metric_name="acceptance", strategy="single_agent", sample_count=3,
        median_numerator=2, median_denominator=3,
        q1_numerator=1, q1_denominator=3,
        q3_numerator=3, q3_denominator=3,
        paired_delta_median_numerator=None, paired_delta_median_denominator=None,
        unit="ratio",
    )
    evaluation = EvaluationRun(
        evaluation_id="evaluation-1", status="completed", scenario_ids=tuple(f"scenario-{i}" for i in range(10)),
        fcfs_repeats=1, single_agent_repeats=3, multi_agent_repeats=3,
        model_name="fake-v1", actual_model_versions=("fake-v1",), prompt_versions={"selection": "v1"},
        engine_version="engine-v1", metrics_version="metrics-v1", evaluation_config_hash=HASH,
        estimated_model_call_upper_bound=200, estimated_cost_upper_bound_cents=0,
        real_model_confirmed=False, started_at=NOW, completed_at=NOW,
    )
    report = EvaluationReport(
        evaluation=evaluation, metrics=(summary,),
        feasibility_rates={arm: ExactRatio(numerator=1, denominator=1) for arm in ("fcfs", "single_agent", "multi_agent")},
        preference_set_hash_check_passed=True, coordination_hypothesis_met=True, efficiency_non_inferiority_met=True,
        allowed_claim="registered claim", model_call_count=0, elapsed_ms=0, estimated_cost_cents=0,
        audit_artifact_path="evaluation/report.json",
    )
    assert report.evaluation.evaluation_id == "evaluation-1"
