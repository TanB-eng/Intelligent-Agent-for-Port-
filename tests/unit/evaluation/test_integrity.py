import pytest
from pydantic import ValidationError

from app.modules.evaluation import EvaluationResult

from factories import HASH, option


def group():
    metrics = option().result.efficiency_metrics
    return tuple(
        EvaluationResult(
            evaluation_result_id=f"result-{strategy}",
            evaluation_id="evaluation-1",
            strategy_run_id=f"run-{strategy}",
            scenario_id="scenario-1",
            repeat_index=0,
            strategy=strategy,
            reference_preference_set_id="reference-1",
            preference_set_hash=HASH,
            snapshot_hash=HASH,
            policy_hash=HASH,
            plan_hash=HASH,
            metrics_hash=HASH,
            engine_version="engine-1",
            metrics_version="metrics-1",
            feasible=True,
            efficiency_metrics=metrics,
            coordination_outcome=None,
            excluded=False,
            exclusion_reason=None,
        )
        for strategy in ("fcfs", "single_agent", "multi_agent")
    )


@pytest.mark.parametrize(
    ("field", "value", "reason"),
    (
        ("preference_set_hash", "b" * 64, "hash_mismatch"),
        ("snapshot_hash", "b" * 64, "hash_mismatch"),
        ("engine_version", "engine-2", "version_mismatch"),
        ("metrics_version", "metrics-2", "version_mismatch"),
    ),
)
def test_source_group_fault_injection_fails_before_publication(field, value, reason):
    from app.modules.evaluation.runner import (
        EvaluationIntegrityError,
        validate_source_groups,
    )

    values = list(group())
    values[-1] = values[-1].model_copy(update={field: value})

    with pytest.raises(EvaluationIntegrityError) as captured:
        validate_source_groups(tuple(values))
    assert captured.value.reason == reason


def test_source_group_requires_exactly_one_of_each_strategy():
    from app.modules.evaluation.runner import (
        EvaluationIntegrityError,
        validate_source_groups,
    )

    with pytest.raises(EvaluationIntegrityError) as captured:
        validate_source_groups(group()[:-1])
    assert captured.value.reason == "partial_failure"


def test_infeasible_observation_is_valid_and_exclusion_reasons_are_closed():
    value = group()[0].model_copy(
        update={
            "policy_hash": None,
            "plan_hash": None,
            "metrics_hash": None,
            "feasible": False,
            "efficiency_metrics": None,
            "coordination_outcome": None,
        }
    )
    assert EvaluationResult.model_validate(value.model_dump(mode="json")).feasible is False
    with pytest.raises(ValidationError):
        EvaluationResult.model_validate(
            {
                **value.model_dump(mode="json"),
                "excluded": True,
                "exclusion_reason": "silent_sample_drop",
            }
        )
