from typing import Any, Literal, Protocol

from app.modules.deterministic_engine import ExpectedHashes, ReplayResult, replay
from app.modules.proposals_candidates import ProposalCandidateWorkspace, ResolutionOption
from app.modules.scenario_data import ScenarioSnapshot

from .models import DecisionContext, DecisionTrace, NegotiationResponse, SelectedOption, SingleRoundResult
from .selection import CoordinatorSelector, build_coordination_outcome
from .service import CandidateWorkspaceReader, ConsensusService, OptionEvaluator, consensus_option_ids


class SnapshotReader(Protocol):
    async def get_snapshot(self, run_id: str) -> ScenarioSnapshot: ...


class EventWriter(Protocol):
    async def append(
        self,
        run_id: str,
        stage: str,
        event_type: str,
        summary: str,
        payload: dict[str, Any],
    ) -> Any: ...


class ReplayIntegrityError(RuntimeError):
    code = "INTEGRITY_CHECK_FAILED"


class ReplayVerifier:
    def verify(
        self,
        snapshot: ScenarioSnapshot,
        option: ResolutionOption | None,
        *,
        expected_candidate_set_id: str | None = None,
    ) -> ReplayResult:
        if option is None:
            raise ReplayIntegrityError("selected option is missing")
        if (
            expected_candidate_set_id is not None
            and option.candidate_set_id != expected_candidate_set_id
        ):
            raise ReplayIntegrityError("selected option belongs to another candidate set")
        result = replay(
            snapshot,
            option.policy,
            ExpectedHashes(
                policy_hash=option.policy_hash,
                plan_hash=option.plan_hash,
                metrics_hash=option.metrics_hash,
            ),
        )
        if not result.all_match:
            raise ReplayIntegrityError("selected option replay hash mismatch")
        return result


class SingleRoundSubgraph:
    def __init__(
        self,
        *,
        candidates: CandidateWorkspaceReader,
        snapshots: SnapshotReader,
        evaluator: OptionEvaluator,
        consensus: ConsensusService,
        selector: CoordinatorSelector,
        events: EventWriter,
        verifier: ReplayVerifier | None = None,
    ) -> None:
        self._candidates = candidates
        self._snapshots = snapshots
        self._evaluator = evaluator
        self._consensus = consensus
        self._selector = selector
        self._events = events
        self._verifier = verifier or ReplayVerifier()

    async def run(
        self,
        run_id: str,
        *,
        round_index: Literal[1, 2] = 1,
        fallback_on_no_consensus: bool,
        decision_context: DecisionContext | None = None,
    ) -> SingleRoundResult:
        workspace, responses = await self._consensus.collect(
            run_id,
            self._candidates,
            self._evaluator,
            round_index=round_index,
        )
        candidate_set = workspace.candidate_set
        if not candidate_set.options:
            return SingleRoundResult(
                run_id=run_id,
                candidate_set_id=candidate_set.candidate_set_id,
                status="empty_candidate_set",
                response_ids=(),
                consensus_set_option_ids=(),
                selected_option=None,
                event_seq_start=None,
            )

        response_event = await self._events.append(
            run_id,
            "collect_option_responses",
            "responses_collected",
            "三方候选评价已收集",
            {"response_ids": [item.response_id for item in responses]},
        )
        common = consensus_option_ids(responses)
        if not common and not fallback_on_no_consensus:
            return SingleRoundResult(
                run_id=run_id,
                candidate_set_id=candidate_set.candidate_set_id,
                status="no_consensus",
                response_ids=tuple(item.response_id for item in responses),
                consensus_set_option_ids=(),
                selected_option=None,
                event_seq_start=response_event.seq,
            )

        selected = await self._selector.select(workspace, responses)
        if decision_context is None:
            decision_context = DecisionContext(event_seq_start=response_event.seq)
        elif decision_context.event_seq_start is None:
            decision_context = decision_context.model_copy(
                update={"event_seq_start": response_event.seq}
            )
        return await self.finalize_selection(
            run_id,
            workspace,
            responses,
            selected,
            decision_context=decision_context,
        )

    async def finalize_selection(
        self,
        run_id: str,
        workspace: ProposalCandidateWorkspace,
        responses: tuple[NegotiationResponse, ...],
        selected: SelectedOption,
        decision_context: DecisionContext | None = None,
    ) -> SingleRoundResult:
        context = decision_context or DecisionContext()
        candidate_set = workspace.candidate_set
        selection_event = await self._events.append(
            run_id,
            "select_option",
            "option_selected",
            "最终候选已选择",
            selected.model_dump(mode="json"),
        )
        selected_option = next(
            item for item in candidate_set.options if item.option_id == selected.option_id
        )
        frozen = await self._snapshots.get_snapshot(run_id)
        try:
            self._verifier.verify(
                frozen,
                selected_option,
                expected_candidate_set_id=candidate_set.candidate_set_id,
            )
        except ReplayIntegrityError:
            await self._events.append(
                run_id,
                "replay_selected_option",
                "replay_failed",
                "最终候选重放完整性检查失败",
                {"option_id": selected.option_id},
            )
            raise
        replay_event = await self._events.append(
            run_id,
            "replay_selected_option",
            "replay_passed",
            "最终候选三哈希重放一致",
            {
                "policy_hash": selected_option.policy_hash,
                "plan_hash": selected_option.plan_hash,
                "metrics_hash": selected_option.metrics_hash,
            },
        )
        outcome = build_coordination_outcome(
            workspace,
            responses,
            selected,
            applied_concession_count=context.applied_concession_count,
        )
        event_seq_start = context.event_seq_start or selection_event.seq
        trace = DecisionTrace(
            run_id=run_id,
            proposal_ids=tuple(item.proposal_id for item in workspace.proposals),
            conflict_ids=tuple(item.conflict_id for item in workspace.conflicts),
            candidate_set_ids=(*context.candidate_set_ids, candidate_set.candidate_set_id),
            response_ids=(*context.response_ids, *(item.response_id for item in responses)),
            concession_ids=context.concession_ids,
            selected_option_id=selected.option_id,
            policy_hash=selected_option.policy_hash,
            plan_hash=selected_option.plan_hash,
            metrics_hash=selected_option.metrics_hash,
            event_seq_start=event_seq_start,
            event_seq_end=replay_event.seq,
            coordination_outcome=outcome,
        )
        await self._consensus.repository.save_decision(run_id, selected, trace)
        await self._events.append(
            run_id,
            "finalize_report",
            "report_finalized",
            "单轮决策报告已完成",
            {"selected_option_id": selected.option_id},
        )
        return SingleRoundResult(
            run_id=run_id,
            candidate_set_id=candidate_set.candidate_set_id,
            status="selected",
            response_ids=tuple(item.response_id for item in responses),
            consensus_set_option_ids=consensus_option_ids(responses),
            selected_option=selected,
            event_seq_start=event_seq_start,
        )
