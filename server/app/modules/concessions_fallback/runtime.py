import asyncio
from typing import Any

from app.core.model_client import OpenAICompatibleClient, StructuredModelRequest
from app.modules.consensus_selection import (
    CoordinatorSelector,
    NegotiationResponse,
    OpenAICoordinatorModel,
    SingleRoundSubgraph,
    create_consensus_service,
)
from app.modules.proposals_candidates import (
    CandidateIntegrityError,
    OpenAIProposalModel,
    ReferencePreferenceSet,
    create_candidate_runtime,
)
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
            self._consensus = await create_consensus_service(self._gateway)
            concession_repository = ConcessionRepository(self._gateway)
            self._concessions = ConcessionService(concession_repository)
            await self._concessions.initialize()
            self._initialized = True

    async def __call__(
        self, run_id: str, snapshot: ScenarioSnapshot
    ) -> StrategyExecutionResult:
        return await self.run(run_id, snapshot)

    async def run(
        self,
        run_id: str,
        snapshot: ScenarioSnapshot,
        *,
        stage_hook=None,
        resume_cursor=None,
        reference: ReferencePreferenceSet | None = None,
        repeat_index: int = 0,
    ) -> StrategyExecutionResult:
        await self._initialize()
        if reference is None:
            if repeat_index != 0:
                raise CandidateIntegrityError(
                    "reference preference set is required for nonzero repeat"
                )
            reference = await self._proposals.collect_and_validate(
                run_id,
                snapshot,
                repeat_index=0,
            )
        else:
            archived = await self._candidates.get_reference_set(
                reference.reference_preference_set_id
            )
            if archived is None or archived != reference:
                raise CandidateIntegrityError("reference preference set mismatch")
            if reference.scenario_id != snapshot.scenario_id:
                raise CandidateIntegrityError("reference scenario mismatch")
            if reference.repeat_index != repeat_index:
                raise CandidateIntegrityError("reference repeat index mismatch")
            if any(
                proposal.run_id != run_id
                for proposal in reference.proposals_by_role.values()
            ):
                raise CandidateIntegrityError("reference proposal run mismatch")
            if any(
                proposal.snapshot_hash != snapshot.snapshot_hash
                for proposal in reference.proposals_by_role.values()
            ):
                raise CandidateIntegrityError("reference snapshot mismatch")
        self._snapshots.put(run_id, snapshot)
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
            event_seq_reader=self._events,
        )
        if stage_hook is None and resume_cursor is None:
            result = await graph.run(run_id, snapshot)
        else:
            result = await graph.run(
                run_id,
                snapshot,
                stage_hook=stage_hook,
                resume_cursor=resume_cursor,
            )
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
        module05 = await self._consensus.read_bundle(run_id)
        module06 = await self._concessions.read_bundle(run_id)
        if (
            module05 is None
            and not module06.get("concessions")
            and module06.get("two_round_coordination_result") is None
        ):
            return None
        return {
            "negotiation_responses": [],
            "selected_option": None,
            "coordination_outcome": None,
            "decision_trace": None,
            **(module05 or {}),
            **module06,
        }


def build_default_runtime(gateway, events) -> ConcessionRuntime:
    from app.core.config import Settings

    client = OpenAICompatibleClient(Settings())
    return build_runtime(gateway, events, client)


def build_runtime(gateway, events, client) -> ConcessionRuntime:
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
