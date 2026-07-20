from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictInt, StrictStr, field_validator, model_validator

from app.modules.proposals_candidates import RatioCount


EntityId = Annotated[StrictStr, Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$")]
Sha256Hex = Annotated[StrictStr, Field(pattern=r"^[0-9a-f]{64}$")]
AgentRole = Literal["port", "carrier", "cargo_owner"]
_ROLE_ORDER = {"port": 0, "carrier": 1, "cargo_owner": 2}
RejectionReason = Literal[
    "preference_violation", "delay_exceeded", "cargo_deadline_risk", "other_bounded"
]
TriggerReason = Literal[
    "single_consensus",
    "multiple_consensus",
    "no_consensus",
    "invalid_coordinator_output",
    "time_budget",
]


class FrozenModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


def _stable_ids(value: object) -> object:
    if isinstance(value, (list, tuple)):
        return tuple(sorted(set(value)))
    return value


class Rejection(FrozenModel):
    option_id: EntityId
    reason_code: RejectionReason
    blocking_action_ids: tuple[EntityId, ...]

    _actions = field_validator("blocking_action_ids", mode="before")(_stable_ids)


class NegotiationResponse(FrozenModel):
    response_id: EntityId
    agent_role: AgentRole
    round_index: Literal[1, 2]
    candidate_set_id: EntityId
    acceptable_option_ids: tuple[EntityId, ...]
    rejections: tuple[Rejection, ...]
    selected_concession_id: EntityId | None

    _acceptable = field_validator("acceptable_option_ids", mode="before")(_stable_ids)

    @field_validator("rejections", mode="after")
    @classmethod
    def sort_rejections(cls, value: tuple[Rejection, ...]) -> tuple[Rejection, ...]:
        if len({item.option_id for item in value}) != len(value):
            raise ValueError("duplicate rejected option")
        return tuple(sorted(value, key=lambda item: item.option_id))

    @model_validator(mode="after")
    def validate_response(self) -> "NegotiationResponse":
        rejected = {item.option_id for item in self.rejections}
        if rejected.intersection(self.acceptable_option_ids):
            raise ValueError("accepted and rejected options must be disjoint")
        if self.round_index == 2 and self.selected_concession_id is not None:
            raise ValueError("round two cannot select a concession")
        return self


class OverriddenObjection(FrozenModel):
    agent_role: AgentRole
    option_id: EntityId
    reason_code: RejectionReason


class SelectedOption(FrozenModel):
    option_id: EntityId
    candidate_set_id: EntityId
    selection_mode: Literal["consensus", "coordinator", "deterministic_fallback"]
    trigger_reason: TriggerReason
    rationale: Annotated[StrictStr, Field(min_length=1, max_length=200)]
    objecting_agents: tuple[AgentRole, ...]
    overridden_objections: tuple[OverriddenObjection, ...]
    consensus_set_option_ids: tuple[EntityId, ...]

    _consensus = field_validator("consensus_set_option_ids", mode="before")(_stable_ids)

    @field_validator("objecting_agents", mode="before")
    @classmethod
    def normalize_objectors(cls, value: object) -> object:
        if isinstance(value, (list, tuple)):
            return tuple(sorted(set(value), key=_ROLE_ORDER.__getitem__))
        return value

    @field_validator("overridden_objections", mode="after")
    @classmethod
    def sort_overrides(
        cls, value: tuple[OverriddenObjection, ...]
    ) -> tuple[OverriddenObjection, ...]:
        return tuple(
            sorted(
                value,
                key=lambda item: (
                    _ROLE_ORDER[item.agent_role],
                    item.option_id,
                    item.reason_code,
                ),
            )
        )


RolePreferenceSatisfaction = dict[AgentRole, RatioCount | None]


class CoordinationOutcome(FrozenModel):
    stakeholder_acceptance_count: Annotated[StrictInt, Field(ge=0, le=3)]
    unanimous_consensus: StrictBool
    objecting_agent_count: Annotated[StrictInt, Field(ge=0, le=3)]
    overridden_objection_count: Annotated[StrictInt, Field(ge=0, le=3)]
    forced_selection: StrictBool
    applied_concession_count: Annotated[StrictInt, Field(ge=0)]
    role_preference_satisfaction: RolePreferenceSatisfaction
    min_role_preference_satisfaction: RatioCount | None

    @model_validator(mode="after")
    def validate_counts(self) -> "CoordinationOutcome":
        if set(self.role_preference_satisfaction) != {"port", "carrier", "cargo_owner"}:
            raise ValueError("role satisfaction requires all roles")
        if self.stakeholder_acceptance_count + self.objecting_agent_count != 3:
            raise ValueError("accepting and objecting counts must total three")
        if self.unanimous_consensus != (self.stakeholder_acceptance_count == 3):
            raise ValueError("unanimous flag does not match acceptance count")
        values = [item for item in self.role_preference_satisfaction.values() if item is not None]
        expected = values[0] if values else None
        for value in values[1:]:
            if value.numerator * expected.denominator < expected.numerator * value.denominator:
                expected = value
        if self.min_role_preference_satisfaction != expected:
            raise ValueError("minimum role satisfaction does not match role counts")
        return self


class DecisionTrace(FrozenModel):
    run_id: EntityId
    proposal_ids: tuple[EntityId, ...]
    conflict_ids: tuple[EntityId, ...]
    candidate_set_ids: tuple[EntityId, ...]
    response_ids: tuple[EntityId, ...]
    concession_ids: tuple[EntityId, ...]
    selected_option_id: EntityId
    policy_hash: Sha256Hex
    plan_hash: Sha256Hex
    metrics_hash: Sha256Hex
    event_seq_start: Annotated[StrictInt, Field(ge=1)]
    event_seq_end: Annotated[StrictInt, Field(ge=1)]
    coordination_outcome: CoordinationOutcome

    _proposal_ids = field_validator(
        "proposal_ids", "conflict_ids", "candidate_set_ids", "response_ids", "concession_ids", mode="before"
    )(_stable_ids)

    @model_validator(mode="after")
    def validate_sequence(self) -> "DecisionTrace":
        if self.event_seq_end < self.event_seq_start:
            raise ValueError("event sequence range is inverted")
        return self


class DecisionContext(FrozenModel):
    candidate_set_ids: tuple[EntityId, ...] = ()
    response_ids: tuple[EntityId, ...] = ()
    concession_ids: tuple[EntityId, ...] = ()
    event_seq_start: Annotated[StrictInt, Field(ge=1)] | None = None
    applied_concession_count: Annotated[StrictInt, Field(ge=0)] = 0

    _ids = field_validator(
        "candidate_set_ids", "response_ids", "concession_ids", mode="before"
    )(_stable_ids)


class SingleRoundResult(FrozenModel):
    run_id: EntityId
    candidate_set_id: EntityId
    status: Literal["selected", "no_consensus", "empty_candidate_set"]
    response_ids: tuple[EntityId, ...]
    consensus_set_option_ids: tuple[EntityId, ...]
    selected_option: SelectedOption | None
    event_seq_start: Annotated[StrictInt, Field(ge=1)] | None

    _response_ids = field_validator("response_ids", "consensus_set_option_ids", mode="before")(_stable_ids)

    @model_validator(mode="after")
    def validate_status(self) -> "SingleRoundResult":
        if (self.status == "selected") != (self.selected_option is not None):
            raise ValueError("selected status and selected_option must agree")
        if self.status == "empty_candidate_set" and self.response_ids:
            raise ValueError("empty candidate set cannot have responses")
        if (self.status == "empty_candidate_set") != (self.event_seq_start is None):
            raise ValueError("only an empty candidate set has no response event")
        return self
