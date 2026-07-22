from dataclasses import dataclass

from .models import ExactRatio


@dataclass(frozen=True)
class ReportDecision:
    coordination_hypothesis_met: bool
    efficiency_non_inferiority_met: bool
    allowed_claim: str


class ReportBuilder:
    COORDINATION_WITHOUT_MATERIAL_SACRIFICE = (
        "Multi-agent coordination improved acceptance without material efficiency sacrifice."
    )
    COORDINATION_EFFICIENCY_TRADE_OFF = (
        "Multi-agent coordination improved acceptance with an efficiency trade-off."
    )
    NO_COORDINATION_SUPERIORITY = (
        "No multi-agent coordination superiority claim is allowed."
    )

    def decide(
        self,
        *,
        single_acceptance: ExactRatio,
        multi_acceptance: ExactRatio,
        single_urgent_missed: ExactRatio,
        multi_urgent_missed: ExactRatio,
        single_delay: ExactRatio,
        multi_delay: ExactRatio,
        single_loss: ExactRatio,
        multi_loss: ExactRatio,
    ) -> ReportDecision:
        coordination = _difference_at_least(
            multi_acceptance,
            single_acceptance,
            ExactRatio(numerator=1, denominator=10),
        )
        efficiency = (
            _less_than_or_equal(multi_urgent_missed, single_urgent_missed)
            and _within_ratio(multi_delay, single_delay, 11, 10)
            and _within_ratio(multi_loss, single_loss, 11, 10)
        )
        if not coordination:
            claim = self.NO_COORDINATION_SUPERIORITY
        elif efficiency:
            claim = self.COORDINATION_WITHOUT_MATERIAL_SACRIFICE
        else:
            claim = self.COORDINATION_EFFICIENCY_TRADE_OFF
        return ReportDecision(
            coordination_hypothesis_met=coordination,
            efficiency_non_inferiority_met=efficiency,
            allowed_claim=claim,
        )


def _difference_at_least(
    left: ExactRatio,
    right: ExactRatio,
    threshold: ExactRatio,
) -> bool:
    numerator = (
        left.numerator * right.denominator
        - right.numerator * left.denominator
    )
    denominator = left.denominator * right.denominator
    return numerator * threshold.denominator >= threshold.numerator * denominator


def _less_than_or_equal(left: ExactRatio, right: ExactRatio) -> bool:
    return left.numerator * right.denominator <= right.numerator * left.denominator


def _within_ratio(
    value: ExactRatio,
    baseline: ExactRatio,
    limit_numerator: int,
    limit_denominator: int,
) -> bool:
    return (
        value.numerator * baseline.denominator * limit_denominator
        <= baseline.numerator * value.denominator * limit_numerator
    )
