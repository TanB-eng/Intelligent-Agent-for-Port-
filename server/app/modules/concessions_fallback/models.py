from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StrictBool,
    StrictInt,
    StrictStr,
    field_validator,
    model_validator,
)

from app.modules.consensus_selection import SelectedOption
from app.modules.deterministic_engine import SimulationResult


EntityId = Annotated[
    StrictStr,
    Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$"),
]
PatchType = Literal[
    "reduce_crane_one",
    "extend_window_30",
    "remove_berth_preference",
    "lower_vessel_priority_one",
    "lower_non_emergency_cargo_one",
]
AgentRole = Literal["port", "carrier", "cargo_owner"]
PatchValue = StrictInt | StrictStr | None


class FrozenModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


def _sorted_unique(value: object) -> object:
    if isinstance(value, (list, tuple)):
        return tuple(sorted(set(value)))
    return value


class Concession(FrozenModel):
    concession_id: EntityId
    candidate_set_id: EntityId
    conflict_id: EntityId
    owner_agent: AgentRole
    target_action_id: EntityId
    patch_type: PatchType
    patch: dict[StrictStr, PatchValue]
    predicted_effect: dict[StrictStr, StrictInt]


class ConcessionChoice(FrozenModel):
    agent_role: AgentRole
    round_index: Literal[1]
    candidate_set_id: EntityId
    selected_concession_id: EntityId | None


class ConcessionBatchResult(FrozenModel):
    applied: StrictBool
    concession_ids: tuple[EntityId, ...]
    updated_action_ids: tuple[EntityId, ...]
    source_candidate_set_id: EntityId
    result_candidate_set_id: EntityId | None
    realized_effect: dict[StrictStr, StrictInt] | None
    error_code: StrictStr | None

    _concessions = field_validator("concession_ids", mode="before")(_sorted_unique)
    _actions = field_validator("updated_action_ids", mode="before")(_sorted_unique)

    @model_validator(mode="after")
    def validate_result(self) -> "ConcessionBatchResult":
        if self.applied:
            if not self.concession_ids or self.error_code is not None:
                raise ValueError("applied batch requires concessions and no error")
        elif (
            self.concession_ids
            or self.updated_action_ids
            or self.error_code is None
            or self.result_candidate_set_id is not None
            or self.realized_effect is not None
        ):
            raise ValueError("failed batch requires only an error code")
        return self


class TwoRoundCoordinationResult(FrozenModel):
    run_id: EntityId
    status: Literal["selected", "infeasible"]
    round_count: Literal[1, 2]
    candidate_set_id: EntityId
    superseded_candidate_set_id: EntityId | None
    selected_option: SelectedOption | None
    applied_concession_ids: tuple[EntityId, ...]
    concession_batch_result: ConcessionBatchResult | None
    result: SimulationResult

    _concessions = field_validator(
        "applied_concession_ids", mode="before"
    )(_sorted_unique)

    @model_validator(mode="after")
    def validate_terminal(self) -> "TwoRoundCoordinationResult":
        if self.status == "selected":
            if self.selected_option is None or not self.result.feasible:
                raise ValueError("selected terminal requires a feasible selected option")
        elif self.selected_option is not None or self.result.feasible or self.result.plan is not None:
            raise ValueError("infeasible terminal cannot expose a selection or plan")
        if self.round_count == 1 and self.superseded_candidate_set_id is not None:
            raise ValueError("round one cannot supersede a candidate set")
        return self
