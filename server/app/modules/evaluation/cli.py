import argparse
import asyncio
import inspect
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, StrictInt, StrictStr, field_validator

from app.core.config import Settings

from .cost import CostAssumptions, CostEstimator
from .fake_model import FakeModelAdapter
from .models import CostAudit


_PROJECT_ROOT = Path(__file__).resolve().parents[4]
_DOTENV_PATH = _PROJECT_ROOT / ".env"


class EvaluationCliConfig(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    mode: Literal["fake", "real"]
    scenario_ids: tuple[StrictStr, ...] = Field(min_length=10, max_length=10)
    concurrency: StrictInt = Field(ge=1, le=2)
    model_name: StrictStr
    max_input_tokens_per_call: StrictInt = Field(ge=0)
    max_output_tokens_per_call: StrictInt = Field(ge=0)
    input_cost_cents_per_1k_tokens: StrictInt = Field(ge=0)
    output_cost_cents_per_1k_tokens: StrictInt = Field(ge=0)

    @field_validator("scenario_ids")
    @classmethod
    def require_distinct_scenarios(cls, value):
        if len(set(value)) != 10:
            raise ValueError("evaluation requires ten distinct scenarios")
        return value

    def cost_assumptions(self) -> CostAssumptions:
        return CostAssumptions(
            max_input_tokens_per_call=self.max_input_tokens_per_call,
            max_output_tokens_per_call=self.max_output_tokens_per_call,
            input_cost_cents_per_1k_tokens=self.input_cost_cents_per_1k_tokens,
            output_cost_cents_per_1k_tokens=self.output_cost_cents_per_1k_tokens,
        )


def run_cli(
    argv: Sequence[str],
    *,
    environ: Mapping[str, str] | None = None,
    real_client_factory: Callable | None = None,
    runner_factory: Callable | None = None,
    output: Callable[[str], None] = print,
) -> int:
    parser = argparse.ArgumentParser(prog="module-09-evaluation")
    parser.add_argument("--config", required=True)
    parser.add_argument("--confirm-cost", action="store_true")
    args = parser.parse_args(list(argv))

    config = EvaluationCliConfig.model_validate_json(
        Path(args.config).read_text(encoding="utf-8")
    )
    estimate = CostEstimator().estimate(
        config.cost_assumptions(),
        mode=config.mode,
    )
    _print_preview(estimate, output)

    if config.mode == "real" and not args.confirm_cost:
        return 2

    if config.mode == "fake":
        client = FakeModelAdapter()
    else:
        settings = _load_settings(environ)
        api_key = (
            settings.llm_api_key.get_secret_value()
            if settings.llm_api_key is not None
            else ""
        )
        if not api_key.strip():
            output("status=skipped/not-run reason=missing LLM_API_KEY")
            return 3
        config = config.model_copy(update={"model_name": settings.llm_model})
        client = (
            real_client_factory(config, api_key)
            if real_client_factory is not None
            else _default_real_client_factory(config, settings)
        )
    factory = runner_factory or _default_runner_factory
    result = _run(factory(config, client))
    if isinstance(result, CostAudit):
        output(
            "status=completed "
            f"mode={result.mode} "
            f"estimated_cost_cents={result.estimated_cost_cents} "
            f"actual_cost_cents={result.actual_cost_cents}"
        )
    return 0


def _print_preview(estimate, output: Callable[[str], None]) -> None:
    output(f"scenarios={estimate.scenario_count}")
    output(f"strategy_runs={estimate.strategy_run_count}")
    output(f"model_calls_upper_bound={estimate.model_call_upper_bound}")
    output(f"input_token_upper_bound={estimate.input_token_upper_bound}")
    output(f"output_token_upper_bound={estimate.output_token_upper_bound}")
    output(f"cost_upper_bound_cents={estimate.cost_upper_bound_cents}")


def _run(runner):
    result = runner.run()
    return asyncio.run(result) if inspect.isawaitable(result) else result


def _load_settings(environ: Mapping[str, str] | None) -> Settings:
    if environ is None:
        return Settings(_env_file=_DOTENV_PATH)
    return Settings.model_validate(
        {
            "llm_api_key": environ.get("LLM_API_KEY") or None,
            "llm_base_url": environ.get("LLM_BASE_URL", "https://api.deepseek.com"),
            "llm_model": environ.get("LLM_MODEL", "deepseek-chat"),
        }
    )


def _default_real_client_factory(config, settings: Settings):
    from app.core.model_client import OpenAICompatibleClient

    return OpenAICompatibleClient(settings)


def _default_runner_factory(config, client):
    from .composition import build_default_runner

    return build_default_runner(config, client)


def main() -> int:
    import sys

    return run_cli(sys.argv[1:])


if __name__ == "__main__":
    raise SystemExit(main())
