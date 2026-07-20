import asyncio
from typing import Any

from app.core.model_client import OpenAICompatibleClient, StructuredModelRequest
from app.modules.proposals_candidates import (
    OpenAIProposalModel,
    ProposalCandidateWorkspace,
    create_candidate_runtime,
)
from app.modules.run_api_frontend import StrategyExecutionResult
from app.modules.scenario_data import ScenarioSnapshot

from .models import AgentRole, NegotiationResponse
from .persistence import ConsensusRepository
from .selection import CoordinatorSelector, OpenAICoordinatorModel
from .service import ConsensusService
from .workflow import SingleRoundSubgraph


class OpenAIOptionEvaluator:
    def __init__(self, client: OpenAICompatibleClient) -> None:
        self._client = client

    async def evaluate(
        self, role: AgentRole, workspace: ProposalCandidateWorkspace
    ) -> NegotiationResponse:
        response = await self._client.complete(
            StructuredModelRequest(
                purpose=f"Return json option evaluation for {role}",
                prompt_version="negotiation-response-v1",
                input_payload={
                    "agent_role": role,
                    "candidate_set": workspace.candidate_set.model_dump(mode="json"),
                    "proposals": [item.model_dump(mode="json") for item in workspace.proposals],
                },
                output_schema_name="NegotiationResponse",
                max_output_tokens=400,
            )
        )
        payload = dict(response.json_payload)
        payload.setdefault(
            "response_id",
            f"response-{role}-{workspace.candidate_set.candidate_set_id}"[:64],
        )
        payload["agent_role"] = role
        payload["round_index"] = workspace.candidate_set.round_index
        payload["candidate_set_id"] = workspace.candidate_set.candidate_set_id
        payload.setdefault("selected_concession_id", None)
        return NegotiationResponse.model_validate(payload)


class _SnapshotReader:
    def __init__(self) -> None:
        self._values: dict[str, ScenarioSnapshot] = {}

    def put(self, run_id: str, snapshot: ScenarioSnapshot) -> None:
        self._values[run_id] = snapshot

    async def get_snapshot(self, run_id: str) -> ScenarioSnapshot:
        return self._values[run_id]


class ConsensusRuntime:
    def __init__(
        self,
        *,
        gateway,
        events,
        proposal_model,
        evaluator,
        coordinator,
    ) -> None:
        self._gateway = gateway
        self._events = events
        self._proposal_model = proposal_model
        self._evaluator = evaluator
        self._coordinator = coordinator
        self._lock = asyncio.Lock()
        self._initialized = False
        self._snapshots = _SnapshotReader()

    async def _initialize(self) -> None:
        if self._initialized:
            return
        async with self._lock:
            if self._initialized:
                return
            self._proposals, self._candidates = await create_candidate_runtime(
                self._gateway,
                self._events,
                self._proposal_model,
            )
            self._repository = ConsensusRepository(self._gateway)
            await self._repository.initialize()
            self._consensus = ConsensusService(self._repository)
            self._initialized = True

    async def __call__(
        self, run_id: str, snapshot: ScenarioSnapshot
    ) -> StrategyExecutionResult:
        await self._initialize()
        self._snapshots.put(run_id, snapshot)
        reference = await self._proposals.collect_and_validate(
            run_id,
            snapshot,
            repeat_index=0,
        )
        await self._candidates.generate(run_id, snapshot, reference, round_index=1)
        graph = SingleRoundSubgraph(
            candidates=self._candidates,
            snapshots=self._snapshots,
            evaluator=self._evaluator,
            consensus=self._consensus,
            selector=CoordinatorSelector(self._coordinator),
            events=self._events,
        )
        result = await graph.run(run_id, fallback_on_no_consensus=True)
        if result.status != "selected" or result.selected_option is None:
            raise RuntimeError("single-round run did not select a formal option")
        workspace = await self._candidates.get_workspace(run_id, 1)
        if workspace is None:
            raise RuntimeError("candidate workspace disappeared")
        selected = next(
            item
            for item in workspace.candidate_set.options
            if item.option_id == result.selected_option.option_id
        )
        return StrategyExecutionResult(
            result=selected.result,
            selection_mode=result.selected_option.selection_mode,
        )

    async def read_bundle(self, run_id: str) -> dict[str, Any] | None:
        await self._initialize()
        selected = await self._repository.get_selected(run_id)
        trace = await self._repository.get_trace(run_id)
        responses = await self._repository.list_responses(run_id)
        if selected is None and trace is None and not responses:
            return None
        return {
            "negotiation_responses": [item.model_dump(mode="json") for item in responses],
            "selected_option": selected.model_dump(mode="json") if selected else None,
            "coordination_outcome": (
                trace.coordination_outcome.model_dump(mode="json") if trace else None
            ),
            "decision_trace": trace.model_dump(mode="json") if trace else None,
        }


def build_default_runtime(gateway, events) -> ConsensusRuntime:
    from app.core.config import Settings

    client = OpenAICompatibleClient(Settings())
    return ConsensusRuntime(
        gateway=gateway,
        events=events,
        proposal_model=OpenAIProposalModel(client),
        evaluator=OpenAIOptionEvaluator(client),
        coordinator=OpenAICoordinatorModel(client),
    )
