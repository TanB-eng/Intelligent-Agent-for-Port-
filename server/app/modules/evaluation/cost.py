from dataclasses import dataclass
from typing import Literal


SCENARIO_COUNT = 10
SOURCE_GROUP_COUNT = 30
STRATEGY_RUN_COUNT = 70

# Per source group: proposals (6), single selection/repair (2), three
# single-arm role evaluations (3), two-round responses (12), concession
# choices (6), and coordinator selection/repair in both rounds (4).
MODEL_CALLS_PER_SOURCE_GROUP = 33


@dataclass(frozen=True)
class CostAssumptions:
    max_input_tokens_per_call: int
    max_output_tokens_per_call: int
    input_cost_cents_per_1k_tokens: int
    output_cost_cents_per_1k_tokens: int

    def __post_init__(self) -> None:
        if any(value < 0 for value in self.__dict__.values()):
            raise ValueError("cost assumptions must be non-negative")


@dataclass(frozen=True)
class CostEstimate:
    scenario_count: int
    strategy_run_count: int
    source_group_count: int
    model_call_upper_bound: int
    input_token_upper_bound: int
    output_token_upper_bound: int
    cost_upper_bound_cents: int


class CostEstimator:
    def estimate(
        self,
        assumptions: CostAssumptions,
        *,
        mode: Literal["fake", "real"] = "real",
    ) -> CostEstimate:
        calls = SOURCE_GROUP_COUNT * MODEL_CALLS_PER_SOURCE_GROUP
        input_tokens = calls * assumptions.max_input_tokens_per_call
        output_tokens = calls * assumptions.max_output_tokens_per_call
        cost = 0
        if mode == "real":
            cost = _ceil_div(
                input_tokens * assumptions.input_cost_cents_per_1k_tokens,
                1_000,
            ) + _ceil_div(
                output_tokens * assumptions.output_cost_cents_per_1k_tokens,
                1_000,
            )
        return CostEstimate(
            scenario_count=SCENARIO_COUNT,
            strategy_run_count=STRATEGY_RUN_COUNT,
            source_group_count=SOURCE_GROUP_COUNT,
            model_call_upper_bound=calls,
            input_token_upper_bound=input_tokens,
            output_token_upper_bound=output_tokens,
            cost_upper_bound_cents=cost,
        )


def _ceil_div(numerator: int, denominator: int) -> int:
    return (numerator + denominator - 1) // denominator
