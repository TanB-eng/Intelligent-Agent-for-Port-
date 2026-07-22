import json

import pytest
from pydantic import ValidationError


def config_payload(*, mode: str = "real", concurrency: int = 2) -> dict:
    return {
        "mode": mode,
        "scenario_ids": [f"scenario-{index}" for index in range(10)],
        "concurrency": concurrency,
        "model_name": "evaluation-model",
        "max_input_tokens_per_call": 4_000,
        "max_output_tokens_per_call": 600,
        "input_cost_cents_per_1k_tokens": 1,
        "output_cost_cents_per_1k_tokens": 2,
    }


def test_real_cli_without_cost_confirmation_exits_before_clients_or_runs(tmp_path) -> None:
    from app.modules.evaluation.cli import run_cli

    config_path = tmp_path / "evaluation.json"
    config_path.write_text(json.dumps(config_payload()), encoding="utf-8")
    constructors = []
    runner_calls = []
    transport_calls = []
    output = []

    class Client:
        async def complete(self, request):
            transport_calls.append(request)

    def build_client(config, api_key):
        constructors.append((config, api_key))
        return Client()

    def build_runner(config, client):
        runner_calls.append((config, client))
        return object()

    exit_code = run_cli(
        ["--config", str(config_path)],
        environ={"LLM_API_KEY": "must-not-be-read-before-confirmation"},
        real_client_factory=build_client,
        runner_factory=build_runner,
        output=output.append,
    )

    assert exit_code == 2
    assert constructors == []
    assert runner_calls == []
    assert transport_calls == []
    preview = "\n".join(output)
    assert "scenarios=10" in preview
    assert "strategy_runs=70" in preview
    assert "model_calls_upper_bound=990" in preview
    assert "cost_upper_bound_cents=5148" in preview


def test_cli_config_rejects_concurrency_above_two() -> None:
    from app.modules.evaluation.cli import EvaluationCliConfig

    with pytest.raises(ValidationError, match="less than or equal to 2"):
        EvaluationCliConfig.model_validate(config_payload(concurrency=3))


def test_fake_cli_runs_without_confirmation_or_network_client(tmp_path) -> None:
    from app.modules.evaluation import CostAudit
    from app.modules.evaluation.cli import run_cli
    from app.modules.evaluation.fake_model import FakeModelAdapter

    config_path = tmp_path / "evaluation.json"
    config_path.write_text(
        json.dumps(config_payload(mode="fake")),
        encoding="utf-8",
    )
    runner_calls = []
    output = []

    class Runner:
        async def run(self):
            runner_calls.append("run")
            return CostAudit(
                mode="fake",
                estimated_cost_cents=0,
                actual_cost_cents=0,
            )

    def reject_real_client(config, api_key):
        raise AssertionError("fake mode constructed a real network client")

    def build_runner(config, client):
        assert isinstance(client, FakeModelAdapter)
        return Runner()

    exit_code = run_cli(
        ["--config", str(config_path)],
        environ={},
        real_client_factory=reject_real_client,
        runner_factory=build_runner,
        output=output.append,
    )

    assert exit_code == 0
    assert runner_calls == ["run"]
    assert "cost_upper_bound_cents=0" in output
    assert "status=completed mode=fake estimated_cost_cents=0 actual_cost_cents=0" in output


@pytest.mark.parametrize("api_key", [None, "", "   "])
def test_confirmed_real_cli_without_credentials_is_not_run_before_factories(
    tmp_path,
    api_key,
) -> None:
    from app.modules.evaluation.cli import run_cli

    config_path = tmp_path / "evaluation.json"
    config_path.write_text(json.dumps(config_payload()), encoding="utf-8")
    constructors = []
    runner_calls = []
    output = []
    environment = {} if api_key is None else {"LLM_API_KEY": api_key}

    exit_code = run_cli(
        ["--config", str(config_path), "--confirm-cost"],
        environ=environment,
        real_client_factory=lambda *args: constructors.append(args),
        runner_factory=lambda *args: runner_calls.append(args),
        output=output.append,
    )

    assert exit_code == 3
    assert constructors == []
    assert runner_calls == []
    assert output[-1] == "status=skipped/not-run reason=missing LLM_API_KEY"


def test_confirmed_real_cli_uses_default_factories_and_root_dotenv(
    tmp_path,
    monkeypatch,
) -> None:
    from app.modules.evaluation import CostAudit
    from app.modules.evaluation import cli as cli_module

    config_path = tmp_path / "evaluation.json"
    config_path.write_text(json.dumps(config_payload()), encoding="utf-8")
    dotenv_path = tmp_path / ".env"
    dotenv_path.write_text(
        "LLM_API_KEY=dotenv-secret\n"
        "LLM_BASE_URL=https://dotenv.example/v1\n"
        "LLM_MODEL=dotenv-model\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(cli_module, "_DOTENV_PATH", dotenv_path, raising=False)
    monkeypatch.setenv("LLM_MODEL", "process-model")
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    monkeypatch.delenv("LLM_BASE_URL", raising=False)
    captured = {}

    class Runner:
        async def run(self):
            return CostAudit(
                mode="real",
                estimated_cost_cents=5_148,
                actual_cost_cents=17,
            )

    def build_client(config, settings):
        captured["client_config"] = config
        captured["settings"] = settings
        return object()

    def build_runner(config, client):
        captured["runner_config"] = config
        captured["client"] = client
        return Runner()

    monkeypatch.setattr(
        cli_module,
        "_default_real_client_factory",
        build_client,
        raising=False,
    )
    monkeypatch.setattr(
        cli_module,
        "_default_runner_factory",
        build_runner,
        raising=False,
    )
    output = []

    exit_code = cli_module.run_cli(
        ["--config", str(config_path), "--confirm-cost"],
        output=output.append,
    )

    assert exit_code == 0
    settings = captured["settings"]
    assert settings.llm_api_key.get_secret_value() == "dotenv-secret"
    assert settings.llm_base_url == "https://dotenv.example/v1"
    assert settings.llm_model == "process-model"
    assert captured["client_config"].model_name == "process-model"
    assert captured["runner_config"].model_name == "process-model"
    assert "dotenv-secret" not in "\n".join(output)


def test_unconfirmed_real_cli_does_not_load_dotenv_or_default_factories(
    tmp_path,
    monkeypatch,
) -> None:
    from app.modules.evaluation import cli as cli_module

    config_path = tmp_path / "evaluation.json"
    config_path.write_text(json.dumps(config_payload()), encoding="utf-8")
    calls = []
    monkeypatch.setattr(
        cli_module,
        "_load_settings",
        lambda *args: calls.append("settings"),
        raising=False,
    )
    monkeypatch.setattr(
        cli_module,
        "_default_real_client_factory",
        lambda *args: calls.append("client"),
        raising=False,
    )
    monkeypatch.setattr(
        cli_module,
        "_default_runner_factory",
        lambda *args: calls.append("runner"),
        raising=False,
    )

    exit_code = cli_module.run_cli(["--config", str(config_path)])

    assert exit_code == 2
    assert calls == []


def test_committed_real_execution_config_is_closed_and_non_secret() -> None:
    from pathlib import Path

    from app.modules.evaluation.cli import EvaluationCliConfig

    path = (
        Path(__file__).resolve().parents[2]
        / "artifacts"
        / "evaluation"
        / "real-evaluation-config.json"
    )
    raw = path.read_text(encoding="utf-8")
    config = EvaluationCliConfig.model_validate_json(raw)
    assert config.mode == "real"
    assert len(config.scenario_ids) == 10
    assert "LLM_API_KEY" not in raw
    assert "LLM_BASE_URL" not in raw
