from app.modules.deterministic_engine import (
    ENGINE_VERSION,
    METRICS_VERSION,
    MetricProvenance,
    PlanProvenance,
    PolicyProvenance,
    build_metric_provenance,
    build_plan_provenance,
    build_policy_provenance,
)


HASH_A = "a" * 64


def test_policy_provenance_sorts_unordered_sources() -> None:
    provenance = build_policy_provenance(
        policy_field="requested_crane_counts.vessel-1",
        action_ids=("action-z", "action-a", "action-z"),
        concession_ids=("concession-b", "concession-a"),
        default_rule_ids=("fcfs-cranes",),
    )

    assert isinstance(provenance, PolicyProvenance)
    assert provenance.action_ids == ("action-a", "action-z")
    assert provenance.concession_ids == ("concession-a", "concession-b")


def test_plan_provenance_records_rule_and_engine_version() -> None:
    provenance = build_plan_provenance(
        plan_field="assignments.vessel-1",
        policy_hash=HASH_A,
        scheduler_rule_id="scheduler-earliest-slot",
    )

    assert provenance == PlanProvenance(
        plan_field="assignments.vessel-1",
        policy_hash=HASH_A,
        scheduler_rule_id="scheduler-earliest-slot",
        engine_version=ENGINE_VERSION,
    )


def test_metric_provenance_sorts_input_fields() -> None:
    provenance = build_metric_provenance(
        metric_name="simulated_loss_cents",
        plan_hash=HASH_A,
        formula_id="metrics-loss-v1",
        input_fields=("urgent_missed_teu", "total_vessel_delay_minutes"),
    )

    assert provenance == MetricProvenance(
        metric_name="simulated_loss_cents",
        plan_hash=HASH_A,
        formula_id="metrics-loss-v1",
        metrics_version=METRICS_VERSION,
        input_fields=("total_vessel_delay_minutes", "urgent_missed_teu"),
    )
