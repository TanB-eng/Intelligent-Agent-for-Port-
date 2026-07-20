import asyncio
from typing import Protocol

from app.modules.proposals_candidates import ProposalCandidateWorkspace

from .models import AgentRole, NegotiationResponse
from .persistence import ConsensusRepository


ROLES: tuple[AgentRole, ...] = ("port", "carrier", "cargo_owner")
_ROLE_ORDER = {role: index for index, role in enumerate(ROLES)}


class ConsensusDomainError(ValueError):
    code = "VALIDATION_ERROR"


class ResponseBatchError(ConsensusDomainError):
    pass


class StaleCandidateSetError(ConsensusDomainError):
    code = "STALE_CANDIDATE_SET"


class UnknownOptionError(ConsensusDomainError):
    code = "UNKNOWN_OPTION_ID"


class CandidateWorkspaceReader(Protocol):
    async def get_workspace(
        self, run_id: str, round_index: int = 1
    ) -> ProposalCandidateWorkspace | None: ...


class OptionEvaluator(Protocol):
    async def evaluate(
        self, role: AgentRole, workspace: ProposalCandidateWorkspace
    ) -> NegotiationResponse: ...


def validate_response_batch(
    workspace: ProposalCandidateWorkspace,
    responses: tuple[NegotiationResponse, ...],
) -> tuple[NegotiationResponse, ...]:
    if len(responses) != 3 or {item.agent_role for item in responses} != set(ROLES):
        raise ResponseBatchError("response batch requires exactly one response per role")
    if len({item.response_id for item in responses}) != 3:
        raise ResponseBatchError("response IDs must be unique")
    candidate_set = workspace.candidate_set
    option_ids = {item.option_id for item in candidate_set.options}
    action_ids = set(candidate_set.created_from_action_ids)
    for response in responses:
        if response.candidate_set_id != candidate_set.candidate_set_id:
            raise StaleCandidateSetError("response references a stale candidate set")
        if response.round_index != candidate_set.round_index:
            raise ResponseBatchError("response round does not match candidate set")
        accepted = set(response.acceptable_option_ids)
        rejected = {item.option_id for item in response.rejections}
        unknown = (accepted | rejected) - option_ids
        if unknown:
            raise UnknownOptionError(f"unknown option IDs: {sorted(unknown)}")
        if accepted | rejected != option_ids or accepted & rejected:
            raise ResponseBatchError("response must classify every option exactly once")
        if any(set(item.blocking_action_ids) - action_ids for item in response.rejections):
            raise ResponseBatchError("rejection references an unknown blocking action")
    return tuple(sorted(responses, key=lambda item: _ROLE_ORDER[item.agent_role]))


def consensus_option_ids(
    responses: tuple[NegotiationResponse, ...],
) -> tuple[str, ...]:
    if not responses:
        return ()
    common = set(responses[0].acceptable_option_ids)
    for response in responses[1:]:
        common.intersection_update(response.acceptable_option_ids)
    return tuple(sorted(common))


class ConsensusService:
    def __init__(self, repository: ConsensusRepository) -> None:
        self.repository = repository

    async def collect(
        self,
        run_id: str,
        candidates: CandidateWorkspaceReader,
        evaluator: OptionEvaluator,
        *,
        round_index: int = 1,
    ) -> tuple[ProposalCandidateWorkspace, tuple[NegotiationResponse, ...]]:
        if round_index not in (1, 2):
            raise ResponseBatchError("round_index must be 1 or 2")
        workspace = await candidates.get_workspace(run_id, round_index)
        if workspace is None:
            raise StaleCandidateSetError("candidate workspace is unavailable")
        if not workspace.candidate_set.options:
            return workspace, ()
        responses = tuple(
            await asyncio.gather(
                *(evaluator.evaluate(role, workspace) for role in ROLES)
            )
        )
        ordered = validate_response_batch(workspace, responses)
        stored = await self.repository.save_responses(run_id, ordered)
        return workspace, stored

    async def list_responses(self, run_id: str) -> tuple[NegotiationResponse, ...]:
        return await self.repository.list_responses(run_id)

    async def read_bundle(self, run_id: str) -> dict | None:
        selected = await self.repository.get_selected(run_id)
        trace = await self.repository.get_trace(run_id)
        responses = await self.repository.list_responses(run_id)
        if selected is None and trace is None and not responses:
            return None
        return {
            "negotiation_responses": [
                item.model_dump(mode="json") for item in responses
            ],
            "selected_option": (
                selected.model_dump(mode="json") if selected else None
            ),
            "coordination_outcome": (
                trace.coordination_outcome.model_dump(mode="json")
                if trace
                else None
            ),
            "decision_trace": trace.model_dump(mode="json") if trace else None,
        }
