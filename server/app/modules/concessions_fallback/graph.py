from typing import Protocol

from app.modules.consensus_selection import (
    DecisionContext,
    DeterministicFallback,
    NegotiationResponse,
    SingleRoundResult,
)
from app.modules.proposals_candidates import ProposalCandidateWorkspace, ReferencePreferenceSet
from app.modules.scenario_data import ScenarioSnapshot

from .models import Concession, ConcessionBatchResult, ConcessionChoice, TwoRoundCoordinationResult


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
    ) -> None:
        self._candidates = candidates
        self._single_round = single_round
        self._consensus = consensus
        self._concessions = concessions
        self._reference = reference
        self._choice_provider = choice_provider
        self._fallback = fallback or DeterministicFallback()

    async def run(
        self, run_id: str, snapshot: ScenarioSnapshot
    ) -> TwoRoundCoordinationResult:
        first_set, first_diagnostic = await self._candidates.generate_with_diagnostic(
            run_id,
            snapshot,
            self._reference,
            round_index=1,
        )
        first_workspace = await self._require_workspace(run_id, 1)
        first = await self._single_round.run(
            run_id,
            round_index=1,
            fallback_on_no_consensus=False,
        )
        if first.status == "selected":
            return self._selected_result(first, first_workspace, None)

        offered = await self._concessions.generate(run_id, first_workspace, snapshot)
        if first.status == "empty_candidate_set":
            choices = await self._empty_set_choices(first_workspace, offered)
        else:
            first_responses = await self._responses_for_set(
                run_id, first_set.candidate_set_id
            )
            choices = tuple(
                ConcessionChoice(
                    agent_role=response.agent_role,
                    round_index=1,
                    candidate_set_id=first_set.candidate_set_id,
                    selected_concession_id=response.selected_concession_id,
                )
                for response in first_responses
            )

        batch, effective = await self._concessions.apply_choices(
            run_id,
            self._reference,
            choices,
        )
        if not batch.applied:
            if first.status == "empty_candidate_set":
                result = self._infeasible_result(
                    run_id,
                    round_count=1,
                    candidate_set_id=first_set.candidate_set_id,
                    superseded_candidate_set_id=None,
                    diagnostic=first_diagnostic,
                    batch=batch,
                    concession_ids=(),
                )
                await self._concessions.save_coordination_result(run_id, result)
                return result
            return await self._finalize_fallback(
                run_id,
                first,
                first_workspace,
                batch,
                concession_ids=(),
                round_count=1,
            )

        concession_ids = batch.concession_ids
        second_set, second_diagnostic = await self._candidates.regenerate_after_concessions(
            run_id,
            snapshot,
            self._reference,
            effective,
            supersedes_candidate_set_id=first_set.candidate_set_id,
            concession_ids=concession_ids,
        )
        batch = await self._concessions.record_realized_effect(
            run_id,
            result_candidate_set_id=second_set.candidate_set_id,
            realized_effect={"formal_option_count": len(second_set.options)},
        )
        if not second_set.options:
            result = self._infeasible_result(
                run_id,
                round_count=2,
                candidate_set_id=second_set.candidate_set_id,
                superseded_candidate_set_id=first_set.candidate_set_id,
                diagnostic=second_diagnostic,
                batch=batch,
                concession_ids=concession_ids,
            )
            await self._concessions.save_coordination_result(run_id, result)
            return result

        context = DecisionContext(
            candidate_set_ids=(first_set.candidate_set_id,),
            response_ids=first.response_ids,
            concession_ids=concession_ids,
            event_seq_start=first.event_seq_start,
            applied_concession_count=len(concession_ids),
        )
        second = await self._single_round.run(
            run_id,
            round_index=2,
            fallback_on_no_consensus=False,
            decision_context=context,
        )
        second_workspace = await self._require_workspace(run_id, 2)
        if second.status == "selected":
            result = self._selected_result(second, second_workspace, batch)
            await self._concessions.save_coordination_result(run_id, result)
            return result
        if second.status == "empty_candidate_set":
            raise RuntimeError("round two became empty after the regeneration gate")
        return await self._finalize_fallback(
            run_id,
            second,
            second_workspace,
            batch,
            concession_ids=concession_ids,
            round_count=2,
            decision_context=context,
        )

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
