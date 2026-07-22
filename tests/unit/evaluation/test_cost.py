def test_cost_estimator_reports_fixed_main_batch_upper_bounds() -> None:
    from app.modules.evaluation.cost import CostAssumptions, CostEstimator

    estimate = CostEstimator().estimate(
        CostAssumptions(
            max_input_tokens_per_call=4_000,
            max_output_tokens_per_call=600,
            input_cost_cents_per_1k_tokens=1,
            output_cost_cents_per_1k_tokens=2,
        )
    )

    assert estimate.scenario_count == 10
    assert estimate.strategy_run_count == 70
    assert estimate.source_group_count == 30
    assert estimate.model_call_upper_bound == 990
    assert estimate.input_token_upper_bound == 3_960_000
    assert estimate.output_token_upper_bound == 594_000
    assert estimate.cost_upper_bound_cents == 5_148


def test_fake_cost_estimate_keeps_call_budget_but_has_zero_external_cost() -> None:
    from app.modules.evaluation.cost import CostAssumptions, CostEstimator

    estimate = CostEstimator().estimate(
        CostAssumptions(
            max_input_tokens_per_call=4_000,
            max_output_tokens_per_call=600,
            input_cost_cents_per_1k_tokens=1,
            output_cost_cents_per_1k_tokens=2,
        ),
        mode="fake",
    )

    assert estimate.model_call_upper_bound == 990
    assert estimate.cost_upper_bound_cents == 0
