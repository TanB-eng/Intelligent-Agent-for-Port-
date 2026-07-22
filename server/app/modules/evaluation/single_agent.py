from typing import Any, Protocol

from pydantic import BaseModel, ConfigDict, ValidationError

from app.modules.deterministic_engine import ExpectedHashes, replay
from app.modules.proposals_candidates import (
    ProposalCandidateWorkspace,
    ReferencePreferenceSet,
    ResolutionOption,
)

from .models import RoleEvaluation, SingleAgentResult


class _Selection(BaseModel):
    model_config = ConfigDict(extra="forbid")
    option_id: str


class SingleAgentArmError(RuntimeError):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


class SelectionModel(Protocol):
    async def select(
        self,
        workspace: ProposalCandidateWorkspace,
        reference: ReferencePreferenceSet,
        *,
        repair_errors: tuple[str, ...] = (),
    ) -> dict[str, Any]: ...


class RoleEvaluator(Protocol):
    async def evaluate(
        self,
        role: str,
        selected_option: ResolutionOption,
        reference: ReferencePreferenceSet,
    ) -> dict[str, Any]: ...


class ReplayVerifier:
    def verify(self, snapshot, selected_option: ResolutionOption):
        return replay(
            snapshot,
            selected_option.policy,
            ExpectedHashes(
                policy_hash=selected_option.policy_hash,
                plan_hash=selected_option.plan_hash,
                metrics_hash=selected_option.metrics_hash,
            ),
        )


class SingleAgentArm:
    def __init__(
        self,
        selector: SelectionModel,
        evaluator: RoleEvaluator,
        *,
        verifier=None,
    ) -> None:
        self._selector = selector
        self._evaluator = evaluator
        self._verifier = verifier or ReplayVerifier()

    async def run(
        self,
        snapshot,
        workspace: ProposalCandidateWorkspace,
        reference: ReferencePreferenceSet,
    ) -> SingleAgentResult:
        options = {item.option_id: item for item in workspace.candidate_set.options}
        if not options:
            raise SingleAgentArmError("empty_candidate_set", "empty candidate set")
        errors: tuple[str, ...] = ()
        selected = None
        for _ in range(2):
            try:
                payload = await self._selector.select(
                    workspace, reference, repair_errors=errors
                )
                choice = _Selection.model_validate(payload)
                selected = options.get(choice.option_id)
                if selected is None:
                    raise ValueError("option_id must belong to current candidate set")
                break
            except (ValidationError, ValueError) as error:
                errors = (str(error),)
        if selected is None:
            raise SingleAgentArmError(
                "invalid_selection", "invalid selection after one repair"
            )

        replay_result = self._verifier.verify(snapshot, selected)
        if isinstance(replay_result, bool):
            all_match = replay_result
            feasible = True
        else:
            all_match = replay_result.all_match
            feasible = replay_result.result.feasible
        if not all_match:
            raise SingleAgentArmError("replay_mismatch", "selected option replay mismatch")
        if not feasible:
            raise SingleAgentArmError(
                "infeasible_result", "selected option replay is infeasible"
            )

        evaluations = []
        try:
            for role in ("port", "carrier", "cargo_owner"):
                payload = await self._evaluator.evaluate(role, selected, reference)
                evaluations.append(RoleEvaluation(agent_role=role, **payload))
        except Exception as error:
            raise SingleAgentArmError(
                "role_evaluation_failed", "required role evaluation failed"
            ) from error
        return SingleAgentResult(
            selected_option=selected, role_evaluations=tuple(evaluations)
        )
