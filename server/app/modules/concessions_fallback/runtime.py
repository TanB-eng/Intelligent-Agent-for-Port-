import asyncio
from typing import Any

from app.core.model_client import OpenAICompatibleClient, StructuredModelRequest
from app.modules.consensus_selection import (
    ConsensusRepository,
    ConsensusService,
    CoordinatorSelector,
    NegotiationResponse,
    OpenAICoordinatorModel,
    SingleRoundSubgraph,
)
from app.modules.proposals_candidates import OpenAIProposalModel, create_candidate_runtime
from app.modules.run_api_frontend import StrategyExecutionResult
from app.modules.scenario_data import ScenarioSnapshot

from .graph import TwoRoundCoordinationGraph
from .models import ConcessionChoice
from .persistence import ConcessionRepository
from .service import ConcessionService


class OpenAIConcessionOptionEvaluator:
    def __init__(self, client: OpenAICompatibleClient, preview) -> None:
        self._client = client
        self._preview = preview

    async def evaluate(self, role, workspace) -> NegotiationResponse:
        offered = (
            await self._preview(workspace)
            if workspace.candidate_set.round_index == 1
            else ()
        )
        response = await self._client.complete(
            StructuredModelRequest(
                purpose=f"Return json option evaluation for {role}",
                prompt_version="negotiation-response-v1",
                input_payload={
                    "agent_role": role,
                    "candidate_set": workspace.candidate_set.model_dump(mode="json"),
                    "proposals": [
                        item.model_dump(mode="json") for item in workspace.proposals
                    ],
                    "conflicts": [
                        item.model_dump(mode="json") for item in workspace.conflicts
                    ],
                    "concessions": [item.model_dump(mode="json") for item in offered],
                },
                output_schema_name="NegotiationResponse",
                max_output_tokens=500,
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


class OpenAIConcessionChoiceProvider:
    def __init__(self, client: OpenAICompatibleClient) -> None:
        self._client = client

    async def choose(self, role, offered, workspace) -> ConcessionChoice:
        response = await self._client.complete(
            StructuredModelRequest(
                purpose=f"Return json concession choice for {role}",
                prompt_version="concession-choice-v1",
                input_payload={
                    "agent_role": role,
                    "candidate_set_id": workspace.candidate_set.candidate_set_id,
                    "concessions": [item.model_dump(mode="json") for item in offered],
                },
                output_schema_name="ConcessionChoice",
                max_output_tokens=160,
            )
        )
        payload = dict(response.json_payload)
        payload["agent_role"] = role
        payload["round_index"] = 1
        payload["candidate_set_id"] = workspace.candidate_set.candidate_set_id
        payload.setdefault("selected_concession_id", None)
        return ConcessionChoice.model_validate(payload)


class _SnapshotReader:
    def __init__(self) -> None:
        self._values: dict[str, ScenarioSnapshot] = {}

    def put(self, run_id: str, snapshot: ScenarioSnapshot) -> None:
        self._values[run_id] = snapshot

    async def get_snapshot(self, run_id: str) -> ScenarioSnapshot:
        return self._values[run_id]


class ConcessionRuntime:
    def __init__(
        self,
        *,
        gateway,
        events,
        proposal_model,
        evaluator,
        coordinator,
        choice_provider,
    ) -> None:
        self._gateway = gateway
        self._events = events
        self._proposal_model = proposal_model
        self._evaluator = evaluator
        self._coordinator = coordinator
        self._choice_provider = choice_provider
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
            concession_repository = ConcessionRepository(self._gateway)
            self._concessions = ConcessionService(concession_repository)
            await self._concessions.initialize()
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
        single_round = SingleRoundSubgraph(
            candidates=self._candidates,
            snapshots=self._snapshots,
            evaluator=self._evaluator,
            consensus=self._consensus,
            selector=CoordinatorSelector(self._coordinator),
            events=self._events,
        )
        graph = TwoRoundCoordinationGraph(
            candidates=self._candidates,
            single_round=single_round,
            consensus=self._consensus,
            concessions=self._concessions,
            reference=reference,
            choice_provider=self._choice_provider,
        )
        result = await graph.run(run_id, snapshot)
        return StrategyExecutionResult(
            result=result.result,
            selection_mode=(
                result.selected_option.selection_mode
                if result.selected_option is not None
                else None
            ),
        )

    async def preview_concessions(self, workspace):
        await self._initialize()
        snapshot = await self._snapshots.get_snapshot(workspace.run_id)
        return self._concessions.preview(workspace.run_id, workspace, snapshot)

    async def read_bundle(self, run_id: str) -> dict[str, Any] | None:
        await self._initialize()
        selected = await self._repository.get_selected(run_id)
        trace = await self._repository.get_trace(run_id)
        responses = await self._repository.list_responses(run_id)
        module06 = await self._concessions.read_bundle(run_id)
        if (
            selected is None
            and trace is None
            and not responses
            and not module06.get("concessions")
            and module06.get("two_round_coordination_result") is None
        ):
            return None
        return {
            "negotiation_responses": [item.model_dump(mode="json") for item in responses],
            "selected_option": selected.model_dump(mode="json") if selected else None,
            "coordination_outcome": (
                trace.coordination_outcome.model_dump(mode="json") if trace else None
            ),
            "decision_trace": trace.model_dump(mode="json") if trace else None,
            **module06,
        }


def build_default_runtime(gateway, events) -> ConcessionRuntime:
    from app.core.config import Settings

    client = OpenAICompatibleClient(Settings())
    runtime = ConcessionRuntime(
        gateway=gateway,
        events=events,
        proposal_model=OpenAIProposalModel(client),
        evaluator=None,
        coordinator=OpenAICoordinatorModel(client),
        choice_provider=OpenAIConcessionChoiceProvider(client),
    )
    runtime._evaluator = OpenAIConcessionOptionEvaluator(
        client,
        runtime.preview_concessions,
    )
    return runtime
