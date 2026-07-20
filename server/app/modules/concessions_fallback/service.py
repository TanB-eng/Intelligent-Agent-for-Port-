from app.modules.proposals_candidates import (
    ProposalAction,
    ProposalCandidateWorkspace,
    ReferencePreferenceSet,
)
from app.modules.scenario_data import ScenarioSnapshot, canonical_json_sha256

from .models import (
    AgentRole,
    Concession,
    ConcessionBatchResult,
    ConcessionChoice,
    TwoRoundCoordinationResult,
)
from .validation import ConcessionBatchValidator, ConcessionDomainError


class ConcessionService:
    def __init__(self, repository, *, validator: ConcessionBatchValidator | None = None) -> None:
        self.repository = repository
        self._validator = validator or ConcessionBatchValidator()

    async def initialize(self) -> None:
        await self.repository.initialize()

    async def generate(
        self,
        run_id: str,
        workspace: ProposalCandidateWorkspace,
        snapshot: ScenarioSnapshot,
    ) -> tuple[Concession, ...]:
        result = self.preview(run_id, workspace, snapshot)
        await self.repository.save_generated(run_id, result)
        return result

    def preview(
        self,
        run_id: str,
        workspace: ProposalCandidateWorkspace,
        snapshot: ScenarioSnapshot,
    ) -> tuple[Concession, ...]:
        conflicts_by_action = {
            action_id: conflict
            for conflict in workspace.conflicts
            for action_id in conflict.action_ids
        }
        cargo = {item.cargo_batch_id: item for item in snapshot.cargo_batches}
        generated = []
        for proposal in workspace.proposals:
            for action in proposal.actions:
                conflict = conflicts_by_action.get(action.action_id)
                if conflict is None:
                    continue
                patch = _patch_for_action(action, snapshot, cargo)
                if patch is None:
                    continue
                patch_type, values, predicted = patch
                identity = {
                    "run_id": run_id,
                    "candidate_set_id": workspace.candidate_set.candidate_set_id,
                    "conflict_id": conflict.conflict_id,
                    "owner_agent": proposal.agent_role,
                    "target_action_id": action.action_id,
                    "patch_type": patch_type,
                    "patch": values,
                }
                generated.append(
                    Concession(
                        concession_id=f"concession-{canonical_json_sha256(identity)[:16]}",
                        candidate_set_id=workspace.candidate_set.candidate_set_id,
                        conflict_id=conflict.conflict_id,
                        owner_agent=proposal.agent_role,
                        target_action_id=action.action_id,
                        patch_type=patch_type,
                        patch=values,
                        predicted_effect=predicted,
                    )
                )
        return tuple(generated)

    async def list_for_run(self, run_id: str) -> tuple[Concession, ...]:
        return await self.repository.list_for_run(run_id)

    async def apply_choices(
        self,
        run_id: str,
        reference: ReferencePreferenceSet,
        choices: tuple[ConcessionChoice, ...],
    ) -> tuple[ConcessionBatchResult, dict[AgentRole, tuple[ProposalAction, ...]]]:
        if any(choice.round_index != 1 for choice in choices):
            raise ConcessionDomainError(
                "SECOND_ROUND_CONCESSION_FORBIDDEN",
                "concessions are only valid in round one",
            )
        offered = await self.repository.list_for_run(run_id)
        source_set_id = choices[0].candidate_set_id if choices else (
            offered[0].candidate_set_id if offered else "missing-set"
        )
        try:
            validated = self._validator.validate(
                reference,
                offered,
                choices,
                already_applied_action_ids=await self.repository.get_applied_action_ids(run_id),
            )
        except ConcessionDomainError as error:
            if error.code == "SECOND_ROUND_CONCESSION_FORBIDDEN":
                raise
            return (
                ConcessionBatchResult(
                    applied=False,
                    concession_ids=(),
                    updated_action_ids=(),
                    source_candidate_set_id=source_set_id,
                    result_candidate_set_id=None,
                    realized_effect=None,
                    error_code=error.code,
                ),
                {
                    role: tuple(proposal.actions)
                    for role, proposal in reference.proposals_by_role.items()
                },
            )
        if not validated.concessions:
            return (
                ConcessionBatchResult(
                    applied=False,
                    concession_ids=(),
                    updated_action_ids=(),
                    source_candidate_set_id=source_set_id,
                    result_candidate_set_id=None,
                    realized_effect=None,
                    error_code="NO_CONCESSION_SELECTED",
                ),
                validated.effective_actions_by_role,
            )
        result = ConcessionBatchResult(
            applied=True,
            concession_ids=tuple(item.concession_id for item in validated.concessions),
            updated_action_ids=tuple(item.target_action_id for item in validated.concessions),
            source_candidate_set_id=source_set_id,
            result_candidate_set_id=None,
            realized_effect=None,
            error_code=None,
        )
        stored = await self.repository.apply_batch(
            run_id, validated.concessions, result
        )
        return stored, validated.effective_actions_by_role

    async def read_bundle(self, run_id: str) -> dict:
        return await self.repository.read_bundle(run_id)

    async def record_realized_effect(
        self,
        run_id: str,
        *,
        result_candidate_set_id: str,
        realized_effect: dict[str, int],
    ) -> ConcessionBatchResult:
        return await self.repository.record_realized_effect(
            run_id,
            result_candidate_set_id=result_candidate_set_id,
            realized_effect=realized_effect,
        )

    async def save_coordination_result(
        self, run_id: str, result: TwoRoundCoordinationResult
    ) -> None:
        await self.repository.save_coordination_result(run_id, result)


def _patch_for_action(action, snapshot, cargo):
    parameters = action.parameters
    if action.action_type == "set_vessel_priority":
        if len(parameters.ordered_vessel_ids) < 2:
            return None
        return (
            "lower_vessel_priority_one",
            {"vessel_id": parameters.ordered_vessel_ids[0], "new_rank": 1},
            {"priority_rank_delta": 1},
        )
    if action.action_type == "set_berth_preference":
        return (
            "remove_berth_preference",
            {"ordered_berth_ids": None},
            {"preference_removed": 1},
        )
    if action.action_type == "request_crane_count" and parameters.crane_count > 1:
        return (
            "reduce_crane_one",
            {"crane_count": parameters.crane_count - 1},
            {"crane_count_delta": -1},
        )
    if action.action_type == "request_start_window":
        latest = min(parameters.latest_minute + 30, snapshot.planning_horizon_minutes)
        if latest == parameters.latest_minute:
            return None
        return (
            "extend_window_30",
            {"latest_minute": latest},
            {"window_minutes_delta": latest - parameters.latest_minute},
        )
    if action.action_type == "accept_delay":
        maximum = min(parameters.max_delay_minutes + 30, snapshot.planning_horizon_minutes)
        if maximum == parameters.max_delay_minutes:
            return None
        return (
            "extend_window_30",
            {"max_delay_minutes": maximum},
            {"delay_minutes_delta": maximum - parameters.max_delay_minutes},
        )
    if action.action_type == "set_cargo_order":
        values = list(parameters.ordered_batch_ids)
        cargo_id = next(
            (
                item
                for item in values[:-1]
                if item in cargo and cargo[item].criticality != "emergency"
            ),
            None,
        )
        if cargo_id is None:
            return None
        return (
            "lower_non_emergency_cargo_one",
            {"cargo_batch_id": cargo_id, "new_rank": values.index(cargo_id) + 1},
            {"cargo_rank_delta": 1},
        )
    return None
