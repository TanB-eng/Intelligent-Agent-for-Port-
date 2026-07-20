from app.modules.concessions_fallback import (
    Concession,
    ConcessionBatchResult,
    ConcessionChoice,
)
from app.modules.consensus_selection import (
    DeterministicFallback,
    NegotiationResponse,
    Rejection,
    SelectedOption,
    SingleRoundResult,
)
from app.modules.deterministic_engine import build_fcfs_policy, build_schedule, simulate
from app.modules.proposals_candidates import (
    CandidateComparisonItem,
    CandidateSet,
    ProposalCandidateWorkspace,
    RatioCount,
    ResolutionOption,
)
from app.modules.scenario_data import ScenarioService

from factories import SCENARIOS, reference, snapshot


ROLES = ("port", "carrier", "cargo_owner")


def formal_option(option_id: str, candidate_set_id: str) -> ResolutionOption:
    frozen = snapshot()
    policy = build_fcfs_policy(frozen)
    plan = build_schedule(frozen, policy)
    result = simulate(frozen, plan)
    assert result.feasible and result.plan is not None and result.metrics_hash is not None
    return ResolutionOption(
        option_id=option_id,
        candidate_set_id=candidate_set_id,
        policy=policy,
        plan=plan,
        result=result,
        policy_hash=policy.policy_hash,
        plan_hash=plan.plan_hash,
        metrics_hash=result.metrics_hash,
    )


def candidate_workspace(
    candidate_set_id: str,
    round_index: int,
    *option_ids: str,
    supersedes: str | None = None,
    concession_ids: tuple[str, ...] = (),
) -> ProposalCandidateWorkspace:
    options = tuple(formal_option(item, candidate_set_id) for item in option_ids)
    base = __import__("factories").workspace()
    candidate_set = CandidateSet(
        candidate_set_id=candidate_set_id,
        round_index=round_index,
        options=options,
        supersedes_candidate_set_id=supersedes,
        created_from_action_ids=base.candidate_set.created_from_action_ids,
        created_from_concession_ids=concession_ids,
    )
    counts = {
        "port": RatioCount(numerator=1, denominator=1),
        "carrier": RatioCount(numerator=1, denominator=1),
        "cargo_owner": RatioCount(numerator=1, denominator=1),
    }
    return base.model_copy(
        update={
            "candidate_set": candidate_set,
            "comparison_items": tuple(
                CandidateComparisonItem(
                    option=item,
                    role_preference_counts=counts,
                    retained_slot_codes=(),
                )
                for item in options
            ),
        }
    )


def infeasible_result():
    frozen = ScenarioService(SCENARIOS).get_scenario("regression-27")
    result = simulate(frozen, build_schedule(frozen, build_fcfs_policy(frozen)))
    assert not result.feasible and result.plan is None
    return result


def responses(
    workspace: ProposalCandidateWorkspace,
    accepted: dict[str, tuple[str, ...]],
    selected_concessions: dict[str, str | None] | None = None,
) -> tuple[NegotiationResponse, ...]:
    option_ids = tuple(item.option_id for item in workspace.candidate_set.options)
    selected_concessions = selected_concessions or {}
    return tuple(
        NegotiationResponse(
            response_id=f"response-r{workspace.candidate_set.round_index}-{role}",
            agent_role=role,
            round_index=workspace.candidate_set.round_index,
            candidate_set_id=workspace.candidate_set.candidate_set_id,
            acceptable_option_ids=accepted[role],
            rejections=tuple(
                Rejection(
                    option_id=option_id,
                    reason_code="preference_violation",
                    blocking_action_ids=("action-port-crane",),
                )
                for option_id in option_ids
                if option_id not in accepted[role]
            ),
            selected_concession_id=selected_concessions.get(role),
        )
        for role in ROLES
    )


class FakeCandidates:
    def __init__(
        self,
        first: ProposalCandidateWorkspace,
        second: ProposalCandidateWorkspace | None = None,
        *,
        first_diagnostic=None,
        second_diagnostic=None,
    ) -> None:
        self.workspaces = {1: first}
        if second is not None:
            self.workspaces[2] = second
        self.first_diagnostic = first_diagnostic
        self.second_diagnostic = second_diagnostic
        self.generate_calls = []
        self.regenerate_calls = []

    async def generate_with_diagnostic(self, run_id, frozen, original, *, round_index):
        self.generate_calls.append((run_id, round_index))
        return self.workspaces[1].candidate_set, self.first_diagnostic

    async def get_workspace(self, run_id, round_index=1):
        return self.workspaces.get(round_index)

    async def regenerate_after_concessions(self, run_id, frozen, original, effective, **lineage):
        self.regenerate_calls.append(lineage)
        return self.workspaces[2].candidate_set, self.second_diagnostic


class FakeConsensus:
    def __init__(self, values: tuple[NegotiationResponse, ...]) -> None:
        self.values = values

    async def list_responses(self, run_id):
        return self.values


class FakeSingleRound:
    def __init__(self, workspaces, statuses, response_batches) -> None:
        self.workspaces = workspaces
        self.statuses = statuses
        self.response_batches = response_batches
        self.calls = []
        self.finalize_calls = []

    async def run(self, run_id, *, round_index=1, fallback_on_no_consensus, decision_context=None):
        self.calls.append((round_index, fallback_on_no_consensus, decision_context))
        workspace = self.workspaces[round_index]
        status = self.statuses[round_index]
        batch = self.response_batches.get(round_index, ())
        selected = None
        common = ()
        if status == "selected":
            selected = SelectedOption(
                option_id=workspace.candidate_set.options[0].option_id,
                candidate_set_id=workspace.candidate_set.candidate_set_id,
                selection_mode="consensus",
                trigger_reason="single_consensus",
                rationale="三方共同接受",
                objecting_agents=(),
                overridden_objections=(),
                consensus_set_option_ids=(workspace.candidate_set.options[0].option_id,),
            )
            common = selected.consensus_set_option_ids
        return SingleRoundResult(
            run_id=run_id,
            candidate_set_id=workspace.candidate_set.candidate_set_id,
            status=status,
            response_ids=tuple(item.response_id for item in batch),
            consensus_set_option_ids=common,
            selected_option=selected,
            event_seq_start=None if status == "empty_candidate_set" else round_index,
        )

    async def finalize_selection(self, run_id, workspace, batch, selected, decision_context=None):
        self.finalize_calls.append((workspace, batch, selected, decision_context))
        return SingleRoundResult(
            run_id=run_id,
            candidate_set_id=workspace.candidate_set.candidate_set_id,
            status="selected",
            response_ids=tuple(item.response_id for item in batch),
            consensus_set_option_ids=selected.consensus_set_option_ids,
            selected_option=selected,
            event_seq_start=decision_context.event_seq_start,
        )


class FakeConcessions:
    def __init__(self, *, apply: bool, offered: tuple[Concession, ...]) -> None:
        self.apply = apply
        self.offered = offered
        self.generate_calls = []
        self.apply_calls = []
        self.realized_calls = []
        self.saved_results = []

    async def generate(self, run_id, workspace, frozen):
        self.generate_calls.append(workspace.candidate_set.candidate_set_id)
        return self.offered

    async def list_for_run(self, run_id):
        return self.offered

    async def apply_choices(self, run_id, original, choices):
        self.apply_calls.append(choices)
        selected = tuple(
            choice.selected_concession_id
            for choice in choices
            if choice.selected_concession_id is not None
        )
        if not self.apply or not selected:
            return (
                ConcessionBatchResult(
                    applied=False,
                    concession_ids=(),
                    updated_action_ids=(),
                    source_candidate_set_id=choices[0].candidate_set_id,
                    result_candidate_set_id=None,
                    realized_effect=None,
                    error_code="NO_CONCESSION_SELECTED",
                ),
                {role: tuple(item.actions) for role, item in original.proposals_by_role.items()},
            )
        result = ConcessionBatchResult(
            applied=True,
            concession_ids=selected,
            updated_action_ids=("action-port-crane",),
            source_candidate_set_id=choices[0].candidate_set_id,
            result_candidate_set_id=None,
            realized_effect=None,
            error_code=None,
        )
        return result, {
            role: tuple(item.actions) for role, item in original.proposals_by_role.items()
        }

    async def record_realized_effect(self, run_id, **values):
        self.realized_calls.append(values)
        selected = self.apply_calls[0][0].selected_concession_id
        return ConcessionBatchResult(
            applied=True,
            concession_ids=(selected,),
            updated_action_ids=("action-port-crane",),
            source_candidate_set_id="set-1",
            result_candidate_set_id=values["result_candidate_set_id"],
            realized_effect=values["realized_effect"],
            error_code=None,
        )

    async def save_coordination_result(self, run_id, result):
        self.saved_results.append(result)


class FakeChoiceProvider:
    def __init__(self, selected_by_role: dict[str, str | None]) -> None:
        self.selected_by_role = selected_by_role
        self.calls = []

    async def choose(self, role, offered, workspace):
        self.calls.append((role, tuple(item.concession_id for item in offered)))
        return ConcessionChoice(
            agent_role=role,
            round_index=1,
            candidate_set_id=workspace.candidate_set.candidate_set_id,
            selected_concession_id=self.selected_by_role.get(role),
        )


class SpyFallback(DeterministicFallback):
    def __init__(self) -> None:
        self.calls = []

    def select(self, candidate_set, batch, trigger_reason):
        self.calls.append(candidate_set.candidate_set_id)
        return super().select(candidate_set, batch, trigger_reason)


def offered_concession(owner: str = "port") -> Concession:
    return Concession(
        concession_id=f"concession-{owner}",
        candidate_set_id="set-1",
        conflict_id="conflict-1",
        owner_agent=owner,
        target_action_id="action-port-crane",
        patch_type="reduce_crane_one",
        patch={"crane_count": 2},
        predicted_effect={"crane_count_delta": -1},
    )
