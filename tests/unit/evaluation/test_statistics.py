from app.modules.evaluation import ExactRatio


def test_exact_statistics_sort_cross_denominator_values_for_n_three() -> None:
    from app.modules.evaluation.statistics import ExactSample, StatisticsBuilder

    summary = StatisticsBuilder().summarize(
        metric_name="acceptance",
        strategy="multi_agent",
        samples=(
            ExactSample(pairing_key="group-2", value=ExactRatio(numerator=2, denominator=3)),
            ExactSample(pairing_key="group-1", value=ExactRatio(numerator=1, denominator=2)),
            ExactSample(pairing_key="group-3", value=ExactRatio(numerator=3, denominator=4)),
        ),
        unit="ratio",
    )

    assert (summary.q1_numerator, summary.q1_denominator) == (1, 2)
    assert (summary.median_numerator, summary.median_denominator) == (2, 3)
    assert (summary.q3_numerator, summary.q3_denominator) == (3, 4)
    assert summary.sample_count == 3


def test_paired_differences_are_computed_within_group_before_summary() -> None:
    from app.modules.evaluation.statistics import ExactSample, StatisticsBuilder

    samples = (
        ExactSample(pairing_key="a", value=ExactRatio(numerator=2, denominator=3)),
        ExactSample(pairing_key="b", value=ExactRatio(numerator=3, denominator=4)),
        ExactSample(pairing_key="c", value=ExactRatio(numerator=4, denominator=5)),
    )
    baseline = (
        ExactSample(pairing_key="a", value=ExactRatio(numerator=1, denominator=2)),
        ExactSample(pairing_key="b", value=ExactRatio(numerator=2, denominator=3)),
        ExactSample(pairing_key="c", value=ExactRatio(numerator=3, denominator=4)),
    )

    summary = StatisticsBuilder().summarize(
        metric_name="acceptance",
        strategy="multi_agent",
        samples=samples,
        paired_baseline=baseline,
        unit="ratio",
    )

    assert (
        summary.paired_delta_median_numerator,
        summary.paired_delta_median_denominator,
    ) == (1, 12)


def test_unavailable_values_are_excluded_but_sample_count_is_preserved() -> None:
    from app.modules.evaluation.statistics import ExactSample, StatisticsBuilder

    summary = StatisticsBuilder().summarize(
        metric_name="urgent_ontime_rate",
        strategy="fcfs",
        samples=(
            ExactSample(pairing_key="a", value=None),
            ExactSample(pairing_key="b", value=ExactRatio(numerator=1, denominator=2)),
            ExactSample(pairing_key="c", value=ExactRatio(numerator=2, denominator=3)),
        ),
        unit="ratio",
    )

    assert summary.sample_count == 2
    assert (summary.q1_numerator, summary.q1_denominator) == (1, 2)
    assert (summary.q3_numerator, summary.q3_denominator) == (2, 3)


def test_statistics_production_source_has_no_inference_fields_or_dependencies() -> None:
    from pathlib import Path

    source = (
        Path(__file__).resolve().parents[3]
        / "server/app/modules/evaluation/statistics.py"
    ).read_text(encoding="utf-8").lower()
    forbidden = ("p_value", "p-value", "scipy", "statsmodels", "significance_test")
    assert not any(value in source for value in forbidden)
