from dataclasses import dataclass
from functools import cmp_to_key
from math import gcd

from .models import EvaluationMetricSummary, ExactRatio


@dataclass(frozen=True)
class ExactSample:
    pairing_key: str
    value: ExactRatio | None


class StatisticsBuilder:
    def summarize(
        self,
        *,
        metric_name: str,
        strategy: str,
        samples: tuple[ExactSample, ...],
        unit: str,
        paired_baseline: tuple[ExactSample, ...] | None = None,
    ) -> EvaluationMetricSummary:
        values = tuple(item.value for item in samples if item.value is not None)
        if not values:
            raise ValueError("metric has no available samples")
        q1, median, q3 = _three_point_summary(values)
        paired_median = None
        if paired_baseline is not None:
            baseline = {item.pairing_key: item.value for item in paired_baseline}
            differences = tuple(
                _subtract(item.value, baseline[item.pairing_key])
                for item in samples
                if item.value is not None
                and item.pairing_key in baseline
                and baseline[item.pairing_key] is not None
            )
            if differences:
                _, paired_median, _ = _three_point_summary(differences)
        return EvaluationMetricSummary(
            metric_name=metric_name,
            strategy=strategy,
            sample_count=len(values),
            median_numerator=median.numerator,
            median_denominator=median.denominator,
            q1_numerator=q1.numerator,
            q1_denominator=q1.denominator,
            q3_numerator=q3.numerator,
            q3_denominator=q3.denominator,
            paired_delta_median_numerator=(
                paired_median.numerator if paired_median is not None else None
            ),
            paired_delta_median_denominator=(
                paired_median.denominator if paired_median is not None else None
            ),
            unit=unit,
        )


def _three_point_summary(
    values: tuple[ExactRatio, ...],
) -> tuple[ExactRatio, ExactRatio, ExactRatio]:
    ordered = tuple(sorted(values, key=cmp_to_key(_compare)))
    return ordered[0], ordered[len(ordered) // 2], ordered[-1]


def _compare(left: ExactRatio, right: ExactRatio) -> int:
    difference = (
        left.numerator * right.denominator
        - right.numerator * left.denominator
    )
    return (difference > 0) - (difference < 0)


def _subtract(left: ExactRatio, right: ExactRatio) -> ExactRatio:
    numerator = (
        left.numerator * right.denominator
        - right.numerator * left.denominator
    )
    denominator = left.denominator * right.denominator
    divisor = gcd(abs(numerator), denominator)
    return ExactRatio(
        numerator=numerator // divisor,
        denominator=denominator // divisor,
    )
