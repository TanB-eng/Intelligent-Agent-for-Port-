import json
from pathlib import Path


def test_audit_writer_emits_relative_redacted_artifact(tmp_path) -> None:
    from app.modules.evaluation.audit import (
        AuditObservationTrace,
        EvaluationAuditArtifact,
        EvaluationAuditWriter,
    )

    artifact = EvaluationAuditArtifact(
        evaluation_id="evaluation-1",
        evaluation_config_hash="a" * 64,
        mode="fake",
        configured_model="evaluation-fake",
        actual_model_versions=("evaluation-fake-v1",),
        prompt_versions={"selection": "selection-v1"},
        engine_version="engine-1",
        metrics_version="metrics-1",
        model_call_count=0,
        input_tokens=0,
        output_tokens=0,
        elapsed_ms=0,
        estimated_cost_cents=0,
        actual_cost_cents=0,
        strategy_run_ids=tuple(f"run-{index}" for index in range(70)),
        observations=(
            AuditObservationTrace(
                evaluation_result_id="result-1",
                strategy_run_id="run-1",
                reference_preference_set_id="reference-1",
                preference_set_hash="a" * 64,
                snapshot_hash="b" * 64,
                policy_hash="c" * 64,
                plan_hash="d" * 64,
                metrics_hash="e" * 64,
            ),
        ),
    )

    relative_path = EvaluationAuditWriter(tmp_path).write(artifact)
    assert relative_path == "evaluation/evaluation-1.json"
    payload = json.loads((tmp_path / relative_path).read_text(encoding="utf-8"))
    serialized = json.dumps(payload, ensure_ascii=False).lower()
    assert payload["actual_cost_cents"] == 0
    assert len(payload["strategy_run_ids"]) == 70
    assert payload["observations"][0]["strategy_run_id"] == "run-1"
    assert str(tmp_path).lower() not in serialized
    forbidden = (
        "llm_api_key",
        "api-key-secret",
        "input_payload",
        "raw_response",
        "reasoning",
        "chain_of_thought",
        "full_prompt",
    )
    assert not any(value in serialized for value in forbidden)


def test_committed_fake_audit_contains_70_runs_and_90_redacted_observations() -> None:
    from app.modules.evaluation.audit import EvaluationAuditArtifact

    path = Path(__file__).resolve().parents[2] / "artifacts/evaluation/fake-evaluation.json"
    raw = path.read_text(encoding="utf-8")
    artifact = EvaluationAuditArtifact.model_validate_json(raw)
    assert len(artifact.strategy_run_ids) == 70
    assert len(artifact.observations) == 90
    assert artifact.mode == "fake"
    assert artifact.estimated_cost_cents == artifact.actual_cost_cents == 0
