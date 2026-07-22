from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    SecretStr,
    StrictInt,
    StrictStr,
    field_validator,
)

from app.modules.scenario_data import canonical_json_sha256


class EvaluationConfig(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    mode: Literal["fake", "real"]
    scenario_ids: tuple[StrictStr, ...] = Field(min_length=10, max_length=10)
    fcfs_repeats: Literal[1] = 1
    single_agent_repeats: Literal[3] = 3
    multi_agent_repeats: Literal[3] = 3
    concurrency: StrictInt = Field(ge=1, le=2)
    model_name: StrictStr
    prompt_versions: dict[StrictStr, StrictStr]
    engine_version: StrictStr
    metrics_version: StrictStr
    max_input_tokens_per_call: StrictInt = Field(ge=0)
    max_output_tokens_per_call: StrictInt = Field(ge=0)
    input_cost_cents_per_1k_tokens: StrictInt = Field(ge=0)
    output_cost_cents_per_1k_tokens: StrictInt = Field(ge=0)
    config_path: StrictStr | None = Field(default=None, exclude=True, repr=False)
    llm_api_key: SecretStr | None = Field(default=None, exclude=True, repr=False)

    @field_validator("scenario_ids", mode="before")
    @classmethod
    def normalize_scenarios(cls, value):
        if isinstance(value, (tuple, list)):
            if len(set(value)) != 10:
                raise ValueError("evaluation requires ten distinct scenarios")
            return tuple(sorted(value))
        return value

    def hash_payload(self) -> dict:
        return self.model_dump(
            mode="json",
            exclude={"config_path", "llm_api_key"},
        )


def evaluation_config_hash(config: EvaluationConfig) -> str:
    return canonical_json_sha256(config.hash_payload())
