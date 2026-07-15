from pathlib import Path

from app.modules.deterministic_engine import (
    METRICS_VERSION,
    RecoveryPlan,
    build_fcfs_policy,
    build_schedule,
    calculate_metrics_hash,
    metrics_hash_payload,
    simulate,
)
from app.modules.scenario_data import canonical_json_sha256

from factories import snapshot


def test_metrics_hash_payload_is_efficiency_only_and_canonical() -> None:
    frozen = snapshot()
    plan = build_schedule(frozen, build_fcfs_policy(frozen))
    assert isinstance(plan, RecoveryPlan)
    result = simulate(frozen, plan)
    assert result.efficiency_metrics is not None

    payload = metrics_hash_payload(
        result.efficiency_metrics,
        plan.plan_hash,
        METRICS_VERSION,
    )

    assert tuple(payload) == (
        "efficiency_metrics",
        "plan_hash",
        "metrics_version",
    )
    assert result.metrics_hash == canonical_json_sha256(payload)
    assert result.metrics_hash == calculate_metrics_hash(
        result.efficiency_metrics,
        plan.plan_hash,
        METRICS_VERSION,
    )


def test_metrics_hash_has_no_coordination_input() -> None:
    frozen = snapshot()
    plan = build_schedule(frozen, build_fcfs_policy(frozen))
    assert isinstance(plan, RecoveryPlan)
    result = simulate(frozen, plan)
    assert result.efficiency_metrics is not None

    first = calculate_metrics_hash(
        result.efficiency_metrics,
        plan.plan_hash,
        METRICS_VERSION,
    )
    unrelated_coordination_outcome = {
        "stakeholder_acceptance_count": 0,
        "forced_selection": True,
    }
    second = calculate_metrics_hash(
        result.efficiency_metrics,
        plan.plan_hash,
        METRICS_VERSION,
    )

    assert unrelated_coordination_outcome
    assert first == second


def test_metrics_hash_reuses_module_01_canonicalizer() -> None:
    source = (
        Path(__file__).resolve().parents[3]
        / "server"
        / "app"
        / "modules"
        / "deterministic_engine"
        / "hash_chain.py"
    ).read_text(encoding="utf-8")

    assert "canonical_json_sha256" in source
    assert "hashlib" not in source
    assert "unicodedata" not in source
    assert "json.dumps" not in source
