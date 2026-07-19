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

from app.modules.deterministic_engine import RecoveryPlan, ResolvedPolicy, SimulationResult


EntityId = Annotated[
    StrictStr,
    Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$"),
]
Sha256Hex = Annotated[StrictStr, Field(pattern=r"^[0-9a-f]{64}$")]
AgentRole = Literal["port", "carrier", "cargo_owner"]
ConflictType = Literal["berth", "crane", "time_window", "preference"]


class FrozenModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class RatioCount(FrozenModel):
    numerator: Annotated[StrictInt, Field(ge=0)]
    denominator: Annotated[StrictInt, Field(ge=1)]

    @model_validator(mode="after")
    def validate_ratio(self) -> "RatioCount":
        if self.numerator > self.denominator:
            raise ValueError("numerator must not exceed denominator")
        return self


class SetVesselPriorityParameters(FrozenModel):
    ordered_vessel_ids: tuple[EntityId, ...] = Field(min_length=1)


class SetBerthPreferenceParameters(FrozenModel):
    vessel_id: EntityId
    ordered_berth_ids: tuple[EntityId, ...] = Field(min_length=1)


class RequestCraneCountParameters(FrozenModel):
    vessel_id: EntityId
    crane_count: Annotated[StrictInt, Field(ge=1)]


class RequestStartWindowParameters(FrozenModel):
    vessel_id: EntityId
    earliest_minute: Annotated[StrictInt, Field(ge=0)]
    latest_minute: Annotated[StrictInt, Field(ge=0)]

    @model_validator(mode="after")
    def validate_window(self) -> "RequestStartWindowParameters":
        if self.earliest_minute > self.latest_minute:
            raise ValueError("earliest_minute must not exceed latest_minute")
        return self


class AcceptDelayParameters(FrozenModel):
    vessel_id: EntityId
    max_delay_minutes: Annotated[StrictInt, Field(ge=0)]


class ProtectCargoBatchParameters(FrozenModel):
    cargo_batch_id: EntityId


class SetCargoOrderParameters(FrozenModel):
    vessel_id: EntityId
    ordered_batch_ids: tuple[EntityId, ...] = Field(min_length=1)


class ProposalActionBase(FrozenModel):
    action_id: EntityId
    target_entity_ids: tuple[EntityId, ...] = Field(min_length=1)
    source_refs: tuple[StrictStr, ...] = Field(min_length=1)
    rationale: Annotated[StrictStr, Field(min_length=1, max_length=200)]


class SetVesselPriority(ProposalActionBase):
    action_type: Literal["set_vessel_priority"]
    parameters: SetVesselPriorityParameters


class SetBerthPreference(ProposalActionBase):
    action_type: Literal["set_berth_preference"]
    parameters: SetBerthPreferenceParameters


class RequestCraneCount(ProposalActionBase):
    action_type: Literal["request_crane_count"]
    parameters: RequestCraneCountParameters


class RequestStartWindow(ProposalActionBase):
    action_type: Literal["request_start_window"]
    parameters: RequestStartWindowParameters


class AcceptDelay(ProposalActionBase):
    action_type: Literal["accept_delay"]
    parameters: AcceptDelayParameters


class ProtectCargoBatch(ProposalActionBase):
    action_type: Literal["protect_cargo_batch"]
    parameters: ProtectCargoBatchParameters


class SetCargoOrder(ProposalActionBase):
    action_type: Literal["set_cargo_order"]
    parameters: SetCargoOrderParameters


ProposalAction = Annotated[
    SetVesselPriority
    | SetBerthPreference
    | RequestCraneCount
    | RequestStartWindow
    | AcceptDelay
    | ProtectCargoBatch
    | SetCargoOrder,
    Field(discriminator="action_type"),
]


class AgentProposal(FrozenModel):
    proposal_id: EntityId
    run_id: EntityId
    agent_role: AgentRole
    actions: tuple[ProposalAction, ...] = Field(min_length=1)
    snapshot_hash: Sha256Hex
    prompt_version: StrictStr
    model_version: StrictStr

    @field_validator("actions", mode="after")
    @classmethod
    def validate_unique_actions(
        cls, value: tuple[ProposalAction, ...]
    ) -> tuple[ProposalAction, ...]:
        if len({action.action_id for action in value}) != len(value):
            raise ValueError("duplicate action_id")
        return value


class Conflict(FrozenModel):
    conflict_id: EntityId
    conflict_type: ConflictType
    participant_roles: tuple[AgentRole, ...] = Field(min_length=1)
    action_ids: tuple[EntityId, ...] = Field(min_length=1)
    resource_ids: tuple[EntityId, ...]
    start_minute: Annotated[StrictInt, Field(ge=0)] | None
    end_minute: Annotated[StrictInt, Field(ge=0)] | None
    description: Annotated[StrictStr, Field(min_length=1, max_length=200)]

    @field_validator("participant_roles", "action_ids", "resource_ids", mode="before")
    @classmethod
    def normalize_unordered(cls, value: object) -> object:
        if isinstance(value, (list, tuple)):
            return tuple(sorted(set(value)))
        return value

    @model_validator(mode="after")
    def validate_interval(self) -> "Conflict":
        if (self.start_minute is None) != (self.end_minute is None):
            raise ValueError("conflict interval must be fully bounded or null")
        if self.start_minute is not None and self.start_minute >= self.end_minute:
            raise ValueError("conflict start must precede end")
        return self


RolePreferenceCounts = dict[AgentRole, RatioCount | None]


def _validate_role_counts(value: RolePreferenceCounts) -> RolePreferenceCounts:
    if set(value) != {"port", "carrier", "cargo_owner"}:
        raise ValueError("role preference counts must contain all business roles")
    return value


class CandidateEvaluation(FrozenModel):
    candidate_id: EntityId
    policy: ResolvedPolicy
    result: SimulationResult
    role_preference_counts: RolePreferenceCounts
    pareto_dominated: StrictBool
    retained_slot_codes: tuple[StrictStr, ...]

    _roles = field_validator("role_preference_counts")(_validate_role_counts)

    @field_validator("retained_slot_codes", mode="before")
    @classmethod
    def normalize_slots(cls, value: object) -> object:
        if isinstance(value, (list, tuple)):
            return tuple(sorted(set(value)))
        return value


class ResolutionOption(FrozenModel):
    option_id: EntityId
    candidate_set_id: EntityId
    policy: ResolvedPolicy
    plan: RecoveryPlan
    result: SimulationResult
    policy_hash: Sha256Hex
    plan_hash: Sha256Hex
    metrics_hash: Sha256Hex

    @model_validator(mode="after")
    def validate_hashes(self) -> "ResolutionOption":
        if not self.result.feasible or self.result.plan is None:
            raise ValueError("resolution option must be feasible")
        expected = (
            self.policy.policy_hash,
            self.plan.plan_hash,
            self.result.metrics_hash,
        )
        actual = (self.policy_hash, self.plan_hash, self.metrics_hash)
        if expected != actual or self.result.plan != self.plan:
            raise ValueError("resolution option hashes or plan do not match")
        return self


class CandidateSet(FrozenModel):
    candidate_set_id: EntityId
    round_index: Literal[1, 2]
    options: tuple[ResolutionOption, ...] = Field(max_length=6)
    supersedes_candidate_set_id: EntityId | None
    created_from_action_ids: tuple[EntityId, ...]
    created_from_concession_ids: tuple[EntityId, ...]

    @field_validator("created_from_action_ids", "created_from_concession_ids", mode="before")
    @classmethod
    def normalize_sources(cls, value: object) -> object:
        if isinstance(value, (list, tuple)):
            return tuple(sorted(set(value)))
        return value

    @model_validator(mode="after")
    def validate_set(self) -> "CandidateSet":
        if self.round_index == 1:
            if self.supersedes_candidate_set_id is not None:
                raise ValueError("round one cannot supersede another set")
            if self.created_from_concession_ids:
                raise ValueError("round one cannot include concessions")
        if any(option.candidate_set_id != self.candidate_set_id for option in self.options):
            raise ValueError("option candidate_set_id mismatch")
        if tuple(sorted(self.options, key=lambda item: item.option_id)) != self.options:
            raise ValueError("options must be sorted by option_id")
        return self


class ReferencePreferenceSet(FrozenModel):
    reference_preference_set_id: EntityId
    scenario_id: EntityId
    repeat_index: Annotated[StrictInt, Field(ge=0)]
    proposals_by_role: dict[AgentRole, AgentProposal]
    preference_set_hash: Sha256Hex

    @field_validator("proposals_by_role")
    @classmethod
    def validate_proposals(
        cls, value: dict[AgentRole, AgentProposal]
    ) -> dict[AgentRole, AgentProposal]:
        if set(value) != {"port", "carrier", "cargo_owner"}:
            raise ValueError("reference set requires all business roles")
        if any(role != proposal.agent_role for role, proposal in value.items()):
            raise ValueError("proposal role key mismatch")
        return value


class CandidateComparisonItem(FrozenModel):
    option: ResolutionOption
    role_preference_counts: RolePreferenceCounts
    retained_slot_codes: tuple[StrictStr, ...]

    _roles = field_validator("role_preference_counts")(_validate_role_counts)

    @field_validator("retained_slot_codes", mode="before")
    @classmethod
    def normalize_slots(cls, value: object) -> object:
        if isinstance(value, (list, tuple)):
            return tuple(sorted(set(value)))
        return value


class ProposalCandidateWorkspace(FrozenModel):
    run_id: EntityId
    proposals: tuple[AgentProposal, ...]
    conflicts: tuple[Conflict, ...]
    candidate_set: CandidateSet
    comparison_items: tuple[CandidateComparisonItem, ...]

    @field_validator("proposals", mode="after")
    @classmethod
    def sort_proposals(
        cls, value: tuple[AgentProposal, ...]
    ) -> tuple[AgentProposal, ...]:
        role_order = {"port": 0, "carrier": 1, "cargo_owner": 2}
        return tuple(sorted(value, key=lambda item: role_order[item.agent_role]))

    @field_validator("conflicts", mode="after")
    @classmethod
    def sort_conflicts(cls, value: tuple[Conflict, ...]) -> tuple[Conflict, ...]:
        return tuple(sorted(value, key=lambda item: item.conflict_id))

    @model_validator(mode="after")
    def validate_workspace(self) -> "ProposalCandidateWorkspace":
        if self.proposals and {proposal.agent_role for proposal in self.proposals} != {
            "port",
            "carrier",
            "cargo_owner",
        }:
            raise ValueError("workspace proposals must contain all roles")
        option_ids = tuple(option.option_id for option in self.candidate_set.options)
        item_ids = tuple(item.option.option_id for item in self.comparison_items)
        if option_ids != item_ids:
            raise ValueError("comparison items must match options in order")
        return self
