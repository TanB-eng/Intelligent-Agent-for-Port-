from typing import Any, Protocol

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from app.core.model_client import OpenAICompatibleClient, StructuredModelRequest
from app.modules.proposals_candidates import CandidateSet, ProposalCandidateWorkspace, RatioCount

from .models import (
    CoordinationOutcome,
    NegotiationResponse,
    OverriddenObjection,
    SelectedOption,
    TriggerReason,
)
from .service import consensus_option_ids


class CoordinatorChoice(BaseModel):
    model_config = ConfigDict(extra="forbid")

    option_id: str
    rationale: str = Field(min_length=1, max_length=200)


class StructuredCoordinator(Protocol):
    async def choose(
        self,
        consensus_ids: tuple[str, ...],
        workspace: ProposalCandidateWorkspace,
        *,
        repair_errors: tuple[str, ...] = (),
    ) -> dict[str, Any]: ...


class OpenAICoordinatorModel:
    def __init__(self, client: OpenAICompatibleClient) -> None:
        self._client = client

    async def choose(
        self,
        consensus_ids: tuple[str, ...],
        workspace: ProposalCandidateWorkspace,
        *,
        repair_errors: tuple[str, ...] = (),
    ) -> dict[str, Any]:
        response = await self._client.complete(
            StructuredModelRequest(
                purpose="Return json coordinator option selection",
                prompt_version="coordinator-v1",
                input_payload={
                    "consensus_option_ids": list(consensus_ids),
                    "options": [
                        {
                            "option_id": item.option.option_id,
                            "efficiency_metrics": item.option.result.efficiency_metrics.model_dump(mode="json"),
                            "role_preference_counts": {
                                role: value.model_dump(mode="json") if value else None
                                for role, value in item.role_preference_counts.items()
                            },
                        }
                        for item in workspace.comparison_items
                        if item.option.option_id in consensus_ids
                    ],
                    "repair_errors": list(repair_errors),
                },
                output_schema_name="CoordinatorChoice",
                max_output_tokens=250,
            )
        )
        return dict(response.json_payload)


def _objections(
    option_id: str, responses: tuple[NegotiationResponse, ...]
) -> tuple[OverriddenObjection, ...]:
    values = []
    for response in responses:
        if option_id in response.acceptable_option_ids:
            continue
        rejection = next(item for item in response.rejections if item.option_id == option_id)
        values.append(
            OverriddenObjection(
                agent_role=response.agent_role,
                option_id=option_id,
                reason_code=rejection.reason_code,
            )
        )
    return tuple(values)


class DeterministicFallback:
    def select(
        self,
        candidate_set: CandidateSet,
        responses: tuple[NegotiationResponse, ...],
        trigger_reason: TriggerReason,
    ) -> SelectedOption:
        if trigger_reason not in {
            "no_consensus",
            "invalid_coordinator_output",
            "time_budget",
        }:
            raise ValueError("invalid fallback trigger")
        if not candidate_set.options:
            raise ValueError("cannot select from an empty candidate set")

        def key(option):
            metrics = option.result.efficiency_metrics
            if metrics is None:
                raise ValueError("fallback option has no efficiency metrics")
            return (
                len(_objections(option.option_id, responses)),
                metrics.urgent_missed_teu,
                metrics.simulated_loss_cents,
                metrics.total_vessel_delay_minutes,
                metrics.recovery_minutes,
                option.option_id,
            )

        chosen = min(candidate_set.options, key=key)
        overridden = _objections(chosen.option_id, responses)
        return SelectedOption(
            option_id=chosen.option_id,
            candidate_set_id=candidate_set.candidate_set_id,
            selection_mode="deterministic_fallback",
            trigger_reason=trigger_reason,
            rationale="按确定性最小遗憾顺序选择",
            objecting_agents=tuple(item.agent_role for item in overridden),
            overridden_objections=overridden,
            consensus_set_option_ids=consensus_option_ids(responses),
        )


class CoordinatorSelector:
    def __init__(
        self,
        model: StructuredCoordinator,
        fallback: DeterministicFallback | None = None,
    ) -> None:
        self._model = model
        self._fallback = fallback or DeterministicFallback()

    async def select(
        self,
        workspace: ProposalCandidateWorkspace,
        responses: tuple[NegotiationResponse, ...],
    ) -> SelectedOption:
        consensus = consensus_option_ids(responses)
        if len(consensus) == 1:
            return SelectedOption(
                option_id=consensus[0],
                candidate_set_id=workspace.candidate_set.candidate_set_id,
                selection_mode="consensus",
                trigger_reason="single_consensus",
                rationale="三方共同接受该唯一选项",
                objecting_agents=(),
                overridden_objections=(),
                consensus_set_option_ids=consensus,
            )
        if not consensus:
            return self._fallback.select(workspace.candidate_set, responses, "no_consensus")

        errors: tuple[str, ...] = ()
        for _ in range(2):
            try:
                choice = CoordinatorChoice.model_validate(
                    await self._model.choose(consensus, workspace, repair_errors=errors)
                )
                if choice.option_id not in consensus:
                    raise ValueError("option_id must belong to consensus set")
                return SelectedOption(
                    option_id=choice.option_id,
                    candidate_set_id=workspace.candidate_set.candidate_set_id,
                    selection_mode="coordinator",
                    trigger_reason="multiple_consensus",
                    rationale=choice.rationale,
                    objecting_agents=(),
                    overridden_objections=(),
                    consensus_set_option_ids=consensus,
                )
            except (ValidationError, ValueError) as error:
                errors = (str(error),)
        return self._fallback.select(
            workspace.candidate_set, responses, "invalid_coordinator_output"
        )


def _minimum_ratio(values: list[RatioCount]) -> RatioCount | None:
    if not values:
        return None
    current = values[0]
    for value in values[1:]:
        if value.numerator * current.denominator < current.numerator * value.denominator:
            current = value
    return current


def build_coordination_outcome(
    workspace: ProposalCandidateWorkspace,
    responses: tuple[NegotiationResponse, ...],
    selected: SelectedOption,
    *,
    applied_concession_count: int = 0,
) -> CoordinationOutcome:
    accepting = sum(
        selected.option_id in response.acceptable_option_ids for response in responses
    )
    item = next(
        value
        for value in workspace.comparison_items
        if value.option.option_id == selected.option_id
    )
    ratios = [value for value in item.role_preference_counts.values() if value is not None]
    return CoordinationOutcome(
        stakeholder_acceptance_count=accepting,
        unanimous_consensus=accepting == 3,
        objecting_agent_count=3 - accepting,
        overridden_objection_count=len(selected.overridden_objections),
        forced_selection=selected.selection_mode == "deterministic_fallback",
        applied_concession_count=applied_concession_count,
        role_preference_satisfaction=item.role_preference_counts,
        min_role_preference_satisfaction=_minimum_ratio(ratios),
    )
