import pytest

from app.modules.evaluation import ExactRatio


def ratio(numerator, denominator=1):
    return ExactRatio(numerator=numerator, denominator=denominator)


def test_report_decision_threshold_equalities_pass() -> None:
    from app.modules.evaluation.report import ReportBuilder

    decision = ReportBuilder().decide(
        single_acceptance=ratio(1, 2),
        multi_acceptance=ratio(3, 5),
        single_urgent_missed=ratio(10),
        multi_urgent_missed=ratio(10),
        single_delay=ratio(100),
        multi_delay=ratio(110),
        single_loss=ratio(1_000),
        multi_loss=ratio(1_100),
    )

    assert decision.coordination_hypothesis_met is True
    assert decision.efficiency_non_inferiority_met is True
    assert decision.allowed_claim == ReportBuilder.COORDINATION_WITHOUT_MATERIAL_SACRIFICE


@pytest.mark.parametrize(
    ("updates", "efficiency_met"),
    (
        ({}, True),
        ({"multi_urgent_missed": ratio(11)}, False),
        ({"multi_delay": ratio(111)}, False),
        ({"multi_loss": ratio(1_101)}, False),
    ),
)
def test_report_decision_efficiency_truth_combinations(updates, efficiency_met) -> None:
    from app.modules.evaluation.report import ReportBuilder

    values = {
        "single_acceptance": ratio(1, 2),
        "multi_acceptance": ratio(7, 10),
        "single_urgent_missed": ratio(10),
        "multi_urgent_missed": ratio(10),
        "single_delay": ratio(100),
        "multi_delay": ratio(100),
        "single_loss": ratio(1_000),
        "multi_loss": ratio(1_000),
    }
    values.update(updates)
    decision = ReportBuilder().decide(**values)

    assert decision.coordination_hypothesis_met is True
    assert decision.efficiency_non_inferiority_met is efficiency_met
    assert decision.allowed_claim == (
        ReportBuilder.COORDINATION_WITHOUT_MATERIAL_SACRIFICE
        if efficiency_met
        else ReportBuilder.COORDINATION_EFFICIENCY_TRADE_OFF
    )


def test_report_decision_below_acceptance_threshold_forbids_superiority_claim() -> None:
    from app.modules.evaluation.report import ReportBuilder

    decision = ReportBuilder().decide(
        single_acceptance=ratio(1, 2),
        multi_acceptance=ratio(59, 100),
        single_urgent_missed=ratio(10),
        multi_urgent_missed=ratio(9),
        single_delay=ratio(100),
        multi_delay=ratio(90),
        single_loss=ratio(1_000),
        multi_loss=ratio(900),
    )

    assert decision.coordination_hypothesis_met is False
    assert decision.efficiency_non_inferiority_met is True
    assert decision.allowed_claim == ReportBuilder.NO_COORDINATION_SUPERIORITY
    assert "improved acceptance" not in decision.allowed_claim.lower()
