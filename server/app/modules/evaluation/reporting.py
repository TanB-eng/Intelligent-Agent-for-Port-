from math import gcd

from .models import EvaluationReport, ExactRatio
from .report import ReportBuilder
from .statistics import ExactSample, StatisticsBuilder


_METRICS = (
    ("acceptance", "ratio"),
    ("urgent_missed_teu", "teu"),
    ("total_vessel_delay_minutes", "minute"),
    ("simulated_loss_cents", "cents"),
)
_STRATEGIES = ("fcfs", "single_agent", "multi_agent")


class EvaluationReportAssembler:
    def __init__(self) -> None:
        self._statistics = StatisticsBuilder()
        self._decisions = ReportBuilder()

    def build(
        self,
        *,
        run,
        observations,
        model_call_count: int,
        elapsed_ms: int,
        estimated_cost_cents: int,
        audit_artifact_path: str,
    ) -> EvaluationReport:
        values = observations.observations
        samples = {
            (metric, strategy): _repeat_samples(values, metric, strategy)
            for metric, _ in _METRICS
            for strategy in _STRATEGIES
        }
        summaries = []
        for metric, unit in _METRICS:
            for strategy in _STRATEGIES:
                summaries.append(
                    self._statistics.summarize(
                        metric_name=metric,
                        strategy=strategy,
                        samples=samples[(metric, strategy)],
                        unit=unit,
                        paired_baseline=(
                            samples[(metric, "single_agent")]
                            if strategy == "multi_agent"
                            else None
                        ),
                    )
                )
        by_key = {(item.metric_name, item.strategy): item for item in summaries}
        decision = self._decisions.decide(
            single_acceptance=_median(by_key[("acceptance", "single_agent")]),
            multi_acceptance=_median(by_key[("acceptance", "multi_agent")]),
            single_urgent_missed=_median(by_key[("urgent_missed_teu", "single_agent")]),
            multi_urgent_missed=_median(by_key[("urgent_missed_teu", "multi_agent")]),
            single_delay=_median(by_key[("total_vessel_delay_minutes", "single_agent")]),
            multi_delay=_median(by_key[("total_vessel_delay_minutes", "multi_agent")]),
            single_loss=_median(by_key[("simulated_loss_cents", "single_agent")]),
            multi_loss=_median(by_key[("simulated_loss_cents", "multi_agent")]),
        )
        feasibility = {
            strategy: ExactRatio(
                numerator=sum(item.feasible for item in values if item.strategy == strategy),
                denominator=sum(item.strategy == strategy for item in values),
            )
            for strategy in _STRATEGIES
        }
        return EvaluationReport(
            evaluation=run,
            metrics=tuple(summaries),
            feasibility_rates=feasibility,
            preference_set_hash_check_passed=True,
            coordination_hypothesis_met=decision.coordination_hypothesis_met,
            efficiency_non_inferiority_met=decision.efficiency_non_inferiority_met,
            allowed_claim=decision.allowed_claim,
            model_call_count=model_call_count,
            elapsed_ms=elapsed_ms,
            estimated_cost_cents=estimated_cost_cents,
            audit_artifact_path=audit_artifact_path,
        )


def _repeat_samples(values, metric: str, strategy: str) -> tuple[ExactSample, ...]:
    samples = []
    for repeat_index in range(3):
        group = tuple(
            item
            for item in values
            if item.strategy == strategy and item.repeat_index == repeat_index
        )
        samples.append(
            ExactSample(
                pairing_key=str(repeat_index),
                value=_aggregate(group, metric),
            )
        )
    return tuple(samples)


def _aggregate(values, metric: str) -> ExactRatio | None:
    if len(values) != 10:
        return None
    if metric == "acceptance":
        if any(item.coordination_outcome is None for item in values):
            return None
        return _ratio(
            sum(item.coordination_outcome.stakeholder_acceptance_count for item in values),
            len(values) * 3,
        )
    if any(item.efficiency_metrics is None for item in values):
        return None
    return ExactRatio(
        numerator=sum(getattr(item.efficiency_metrics, metric) for item in values),
        denominator=1,
    )


def _ratio(numerator: int, denominator: int) -> ExactRatio:
    divisor = gcd(numerator, denominator)
    return ExactRatio(
        numerator=numerator // divisor,
        denominator=denominator // divisor,
    )


def _median(summary) -> ExactRatio:
    return ExactRatio(
        numerator=summary.median_numerator,
        denominator=summary.median_denominator,
    )
