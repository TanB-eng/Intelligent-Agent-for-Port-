def config(**updates):
    from app.modules.evaluation.config import EvaluationConfig

    values = {
        "mode": "real",
        "scenario_ids": tuple(f"scenario-{index}" for index in range(10)),
        "concurrency": 2,
        "model_name": "evaluation-model",
        "prompt_versions": {"selection": "v1", "proposal": "v1"},
        "engine_version": "engine-v1",
        "metrics_version": "metrics-v1",
        "max_input_tokens_per_call": 4_000,
        "max_output_tokens_per_call": 600,
        "input_cost_cents_per_1k_tokens": 1,
        "output_cost_cents_per_1k_tokens": 2,
        "config_path": "C:/private/evaluation.json",
        "llm_api_key": "secret-one",
    }
    values.update(updates)
    return EvaluationConfig(**values)


def test_evaluation_config_hash_is_stable_and_excludes_secret_and_absolute_path() -> None:
    from app.modules.evaluation.config import evaluation_config_hash

    first = config()
    second = config(
        scenario_ids=tuple(reversed(first.scenario_ids)),
        prompt_versions={"proposal": "v1", "selection": "v1"},
        config_path="D:/another/private/path.json",
        llm_api_key="secret-two",
    )

    assert evaluation_config_hash(first) == evaluation_config_hash(second)
    payload = first.hash_payload()
    assert "llm_api_key" not in payload
    assert "config_path" not in payload
    assert "secret-one" not in str(payload)
    assert "C:/private" not in str(payload)


def test_evaluation_config_hash_changes_for_semantic_inputs() -> None:
    from app.modules.evaluation.config import evaluation_config_hash

    baseline = evaluation_config_hash(config())
    variants = (
        config(concurrency=1),
        config(model_name="evaluation-model-v2"),
        config(prompt_versions={"selection": "v2", "proposal": "v1"}),
        config(engine_version="engine-v2"),
        config(metrics_version="metrics-v2"),
        config(max_output_tokens_per_call=601),
    )

    assert all(evaluation_config_hash(value) != baseline for value in variants)
