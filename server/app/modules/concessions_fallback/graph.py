from typing import Literal, Protocol

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.modules.consensus_selection import (
    DecisionContext,
    DeterministicFallback,
    NegotiationResponse,
    SingleRoundResult,
)
from app.modules.deterministic_engine import SimulationResult
from app.modules.proposals_candidates import (
    ProposalAction,
    ProposalCandidateWorkspace,
    ReferencePreferenceSet,
)
from app.modules.scenario_data import ScenarioSnapshot

from .models import Concession, ConcessionBatchResult, ConcessionChoice, TwoRoundCoordinationResult


GRAPH_STAGES = (
    "round_1_candidates",
    "round_1_complete",
    "concessions_generated",
    "concessions_applied",
    "round_2_candidates",
    "round_2_complete",
)


class GraphResumeCursor(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    run_id: str
    round_index: Literal[1, 2]
    completed_stages: tuple[str, ...]
    event_seq: int = Field(default=0, ge=0)
    first_candidate_set_id: str | None = None
    second_candidate_set_id: str | None = None
    first_round_result: SingleRoundResult | None = None
    second_round_result: SingleRoundResult | None = None
    first_diagnostic: SimulationResult | None = None
    second_diagnostic: SimulationResult | None = None
    concession_batch_result: ConcessionBatchResult | None = None
    effective_actions_by_role: dict[str, tuple[ProposalAction, ...]] | None = None
    final_result: TwoRoundCoordinationResult | None = None

    @model_validator(mode="after")
    def validate_cursor(self) -> "GraphResumeCursor":
        stages = self.completed_stages
        if stages != GRAPH_STAGES[: len(stages)]:
            raise ValueError("graph stages must be completed in order")
        if self.round_index == 1 and len(stages) > 2:
            raise ValueError("round one cursor cannot contain later stages")
        if len(stages) >= 1 and self.first_candidate_set_id is None:
            raise ValueError("first candidate set is required")
        if len(stages) >= 2 and self.first_round_result is None:
            raise ValueError("first round result is required")
        if len(stages) >= 4 and self.concession_batch_result is None:
            raise ValueError("concession batch result is required")
        if len(stages) >= 5 and self.second_candidate_set_id is None:
            raise ValueError("second candidate set is required")
        if len(stages) == len(GRAPH_STAGES) and self.final_result is None:
            raise ValueError("terminal result is required")
        return self


class ConcessionChoiceProvider(Protocol):
    async def choose(
        self,
        role: str,
        offered: tuple[Concession, ...],
        workspace: ProposalCandidateWorkspace,
    ) -> ConcessionChoice: ...


class TwoRoundCoordinationGraph:
    def __init__(
        self,
        *,
        candidates,
        single_round,
        consensus,
        concessions,
        reference: ReferencePreferenceSet,
        choice_provider: ConcessionChoiceProvider,
        fallback: DeterministicFallback | None = None,
        event_seq_reader=None,
    ) -> None:
        self._candidates = candidates
        self._single_round = single_round
        self._consensus = consensus
        self._concessions = concessions
        self._reference = reference
        self._choice_provider = choice_provider
        self._fallback = fallback or DeterministicFallback()
        self._event_seq_reader = event_seq_reader

    async def run(
        self,
        run_id: str,
        snapshot: ScenarioSnapshot,
        *,
        stage_hook=None,
        resume_cursor: GraphResumeCursor | None = None,
    ) -> TwoRoundCoordinationResult:
        cursor = await self._validate_cursor(run_id, resume_cursor)
        if cursor and len(cursor.completed_stages) == len(GRAPH_STAGES):
            return cursor.final_result

        first_workspace = await self._require_workspace(run_id, 1) if cursor else None
        if cursor and cursor.first_candidate_set_id != first_workspace.candidate_set.candidate_set_id:
            raise ValueError("candidate lineage mismatch")
        if cursor is None:
            first_set, first_diagnostic = await self._candidates.generate_with_diagnostic(
                run_id, snapshot, self._reference, round_index=1
            )
            first_workspace = await self._require_workspace(run_id, 1)
            await self._emit(stage_hook, self._cursor(run_id, (GRAPH_STAGES[0],), first_set_id=first_set.candidate_set_id, first_diagnostic=first_diagnostic))
        else:
            first_set = first_workspace.candidate_set
            first_diagnostic = cursor.first_diagnostic

        if cursor and len(cursor.completed_stages) >= 2:
            first = cursor.first_round_result
        else:
            first = await self._single_round.run(run_id, round_index=1, fallback_on_no_consensus=False)
            await self._emit(stage_hook, self._cursor(run_id, GRAPH_STAGES[:2], first_set_id=first_set.candidate_set_id, first=first, first_diagnostic=first_diagnostic))
        if first.status == "selected":
            return self._selected_result(first, first_workspace, None)

        offered = await self._concessions.list_for_run(run_id) if cursor and len(cursor.completed_stages) >= 3 else await self._concessions.generate(run_id, first_workspace, snapshot)
        if not cursor or len(cursor.completed_stages) < 3:
            await self._emit(stage_hook, self._cursor(run_id, GRAPH_STAGES[:3], first_set_id=first_set.candidate_set_id, first=first, first_diagnostic=first_diagnostic))
        if cursor and len(cursor.completed_stages) >= 4:
            batch = cursor.concession_batch_result
            effective = cursor.effective_actions_by_role
        else:
            if first.status == "empty_candidate_set":
                choices = await self._empty_set_choices(first_workspace, offered)
            else:
                first_responses = await self._responses_for_set(run_id, first_set.candidate_set_id)
                choices = tuple(
                    ConcessionChoice(
                        agent_role=response.agent_role,
                        round_index=1,
                        candidate_set_id=first_set.candidate_set_id,
                        selected_concession_id=response.selected_concession_id,
                    )
                    for response in first_responses
                )
            batch, effective = await self._concessions.apply_choices(run_id, self._reference, choices)
            await self._emit(stage_hook, self._cursor(run_id, GRAPH_STAGES[:4], first_set_id=first_set.candidate_set_id, first=first, first_diagnostic=first_diagnostic, batch=batch, effective=effective))
        if not batch.applied:
            if first.status == "empty_candidate_set":
                result = self._infeasible_result(run_id, round_count=1, candidate_set_id=first_set.candidate_set_id, superseded_candidate_set_id=None, diagnostic=first_diagnostic, batch=batch, concession_ids=())
                await self._concessions.save_coordination_result(run_id, result)
                return result
            return await self._finalize_fallback(run_id, first, first_workspace, batch, concession_ids=(), round_count=1)

        if cursor and len(cursor.completed_stages) >= 5:
            second_workspace = await self._require_workspace(run_id, 2)
            second_set = second_workspace.candidate_set
            if second_workspace.candidate_set.candidate_set_id != cursor.second_candidate_set_id:
                raise ValueError("candidate lineage mismatch")
            second_diagnostic = cursor.second_diagnostic
        else:
            second_set, second_diagnostic = await self._candidates.regenerate_after_concessions(
                run_id, snapshot, self._reference, effective,
                supersedes_candidate_set_id=first_set.candidate_set_id,
                concession_ids=batch.concession_ids,
            )
            batch = await self._concessions.record_realized_effect(run_id, result_candidate_set_id=second_set.candidate_set_id, realized_effect={"formal_option_count": len(second_set.options)})
            second_workspace = await self._require_workspace(run_id, 2)
            await self._emit(stage_hook, self._cursor(run_id, GRAPH_STAGES[:5], first_set_id=first_set.candidate_set_id, second_set_id=second_set.candidate_set_id, first=first, first_diagnostic=first_diagnostic, second_diagnostic=second_diagnostic, batch=batch, effective=effective))
        if not second_set.options:
            result = self._infeasible_result(run_id, round_count=2, candidate_set_id=second_set.candidate_set_id, superseded_candidate_set_id=first_set.candidate_set_id, diagnostic=second_diagnostic, batch=batch, concession_ids=batch.concession_ids)
            await self._concessions.save_coordination_result(run_id, result)
            return result

        context = DecisionContext(candidate_set_ids=(first_set.candidate_set_id,), response_ids=first.response_ids, concession_ids=batch.concession_ids, event_seq_start=first.event_seq_start, applied_concession_count=len(batch.concession_ids))
        second = cursor.second_round_result if cursor and len(cursor.completed_stages) >= 6 else await self._single_round.run(run_id, round_index=2, fallback_on_no_consensus=False, decision_context=context)
        second_workspace = await self._require_workspace(run_id, 2)
        if second.status == "selected":
            result = self._selected_result(second, second_workspace, batch)
            await self._concessions.save_coordination_result(run_id, result)
        elif second.status == "empty_candidate_set":
            raise RuntimeError("round two became empty after the regeneration gate")
        else:
            result = await self._finalize_fallback(run_id, second, second_workspace, batch, concession_ids=batch.concession_ids, round_count=2, decision_context=context)
        await self._emit(stage_hook, self._cursor(run_id, GRAPH_STAGES, first_set_id=first_set.candidate_set_id, second_set_id=second_set.candidate_set_id, first=first, second=second, first_diagnostic=first_diagnostic, second_diagnostic=second_diagnostic, batch=batch, effective=effective, final_result=result))
        return result

    async def _validate_cursor(self, run_id, cursor):
        if cursor is not None and cursor.run_id != run_id:
            raise ValueError("resume cursor run mismatch")
        current_seq = getattr(self._event_seq_reader, "current_seq", None)
        if cursor is not None and current_seq is not None:
            if await current_seq(run_id) != cursor.event_seq:
                raise ValueError("event cursor mismatch")
        return cursor

    @staticmethod
    def _cursor(run_id, stages, *, first_set_id=None, second_set_id=None, first=None, second=None, first_diagnostic=None, second_diagnostic=None, batch=None, effective=None, final_result=None):
        return GraphResumeCursor(run_id=run_id, round_index=2 if len(stages) > 2 else 1, completed_stages=tuple(stages), first_candidate_set_id=first_set_id, second_candidate_set_id=second_set_id, first_round_result=first, second_round_result=second, first_diagnostic=first_diagnostic, second_diagnostic=second_diagnostic, concession_batch_result=batch, effective_actions_by_role=effective, final_result=final_result)

    async def _emit(self, hook, cursor):
        if hook is not None:
            current_seq = getattr(self._event_seq_reader, "current_seq", None)
            if current_seq is not None:
                cursor = cursor.model_copy(update={"event_seq": await current_seq(cursor.run_id)})
            await hook(cursor)

    async def _empty_set_choices(
        self,
        workspace: ProposalCandidateWorkspace,
        offered: tuple[Concession, ...],
    ) -> tuple[ConcessionChoice, ...]:
        roles = tuple(sorted({item.owner_agent for item in offered}))
        return tuple(
            [
                await self._choice_provider.choose(
                    role,
                    tuple(item for item in offered if item.owner_agent == role),
                    workspace,
                )
                for role in roles
            ]
        )

    async def _responses_for_set(
        self, run_id: str, candidate_set_id: str
    ) -> tuple[NegotiationResponse, ...]:
        responses = await self._consensus.list_responses(run_id)
        return tuple(
            item for item in responses if item.candidate_set_id == candidate_set_id
        )

    async def _require_workspace(
        self, run_id: str, round_index: int
    ) -> ProposalCandidateWorkspace:
        workspace = await self._candidates.get_workspace(run_id, round_index)
        if workspace is None:
            raise RuntimeError("candidate workspace disappeared")
        return workspace

    async def _finalize_fallback(
        self,
        run_id: str,
        intercepted: SingleRoundResult,
        workspace: ProposalCandidateWorkspace,
        batch: ConcessionBatchResult,
        *,
        concession_ids: tuple[str, ...],
        round_count: int,
        decision_context: DecisionContext | None = None,
    ) -> TwoRoundCoordinationResult:
        responses = await self._responses_for_set(
            run_id, workspace.candidate_set.candidate_set_id
        )
        selected = self._fallback.select(
            workspace.candidate_set,
            responses,
            "no_consensus",
        )
        context = decision_context or DecisionContext(
            candidate_set_ids=(workspace.candidate_set.candidate_set_id,),
            response_ids=intercepted.response_ids,
            concession_ids=concession_ids,
            event_seq_start=intercepted.event_seq_start,
            applied_concession_count=len(concession_ids),
        )
        finalized = await self._single_round.finalize_selection(
            run_id,
            workspace,
            responses,
            selected,
            decision_context=context,
        )
        result = self._selected_result(finalized, workspace, batch)
        await self._concessions.save_coordination_result(run_id, result)
        return result

    @staticmethod
    def _selected_result(
        selected_round: SingleRoundResult,
        workspace: ProposalCandidateWorkspace,
        batch: ConcessionBatchResult | None,
    ) -> TwoRoundCoordinationResult:
        selected = selected_round.selected_option
        if selected is None:
            raise RuntimeError("selected round has no selected option")
        option = next(
            item
            for item in workspace.candidate_set.options
            if item.option_id == selected.option_id
        )
        return TwoRoundCoordinationResult(
            run_id=selected_round.run_id,
            status="selected",
            round_count=workspace.candidate_set.round_index,
            candidate_set_id=workspace.candidate_set.candidate_set_id,
            superseded_candidate_set_id=workspace.candidate_set.supersedes_candidate_set_id,
            selected_option=selected,
            applied_concession_ids=batch.concession_ids if batch and batch.applied else (),
            concession_batch_result=batch,
            result=option.result,
        )

    @staticmethod
    def _infeasible_result(
        run_id: str,
        *,
        round_count: int,
        candidate_set_id: str,
        superseded_candidate_set_id: str | None,
        diagnostic,
        batch: ConcessionBatchResult,
        concession_ids: tuple[str, ...],
    ) -> TwoRoundCoordinationResult:
        if diagnostic is None or diagnostic.feasible or diagnostic.plan is not None:
            raise RuntimeError("empty candidate set lacks deterministic diagnostic")
        return TwoRoundCoordinationResult(
            run_id=run_id,
            status="infeasible",
            round_count=round_count,
            candidate_set_id=candidate_set_id,
            superseded_candidate_set_id=superseded_candidate_set_id,
            selected_option=None,
            applied_concession_ids=concession_ids,
            concession_batch_result=batch,
            result=diagnostic,
        )
