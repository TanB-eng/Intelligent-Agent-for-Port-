from collections.abc import Mapping
from typing import Any, Protocol

from app.modules.deterministic_engine import (
    ExpectedHashes,
    RecoveryPlan,
    SimulationResult,
    build_schedule,
    replay,
    simulate,
)
from app.modules.scenario_data import ScenarioSnapshot, canonical_json_sha256

from .candidates import CandidatePolicyEnumerator
from .conflicts import ConflictDetector
from .models import (
    CandidateComparisonItem,
    CandidateEvaluation,
    CandidateSet,
    ProposalCandidateWorkspace,
    AgentProposal,
    AgentRole,
    ProposalAction,
    ReferencePreferenceSet,
    ResolutionOption,
)
from .preference import PreferenceScorer
from .selection import mark_pareto, protected_truncate


class CandidateRepository(Protocol):
    async def publish_candidate_set(self, **values) -> None: ...
    async def get_candidate_set(self, run_id: str, round_index: int): ...
    async def list_proposals(self, run_id: str): ...
    async def list_conflicts(self, run_id: str): ...
    async def list_evaluations(self, candidate_set_id: str): ...
    async def get_reference_set(self, reference_preference_set_id: str): ...


class CandidateEventWriter(Protocol):
    async def append(
        self,
        run_id: str,
        stage: str,
        event_type: str,
        summary: str,
        payload: dict[str, Any],
    ) -> Any: ...


class CandidateIntegrityError(RuntimeError):
    pass


class CandidateService:
    def __init__(
        self,
        repository: CandidateRepository,
        events: CandidateEventWriter,
        *,
        enumerator: CandidatePolicyEnumerator | None = None,
        detector: ConflictDetector | None = None,
        scorer: PreferenceScorer | None = None,
    ) -> None:
        self._repository = repository
        self._events = events
        self._enumerator = enumerator or CandidatePolicyEnumerator()
        self._detector = detector or ConflictDetector()
        self._scorer = scorer or PreferenceScorer()

    async def get_reference_set(
        self, reference_preference_set_id: str
    ) -> ReferencePreferenceSet | None:
        return await self._repository.get_reference_set(reference_preference_set_id)

    async def generate(
        self,
        run_id: str,
        snapshot: ScenarioSnapshot,
        reference: ReferencePreferenceSet,
        *,
        round_index: int,
    ) -> CandidateSet:
        candidate_set, _ = await self._generate(
            run_id,
            snapshot,
            generation_reference=reference,
            scoring_reference=reference,
            round_index=round_index,
            supersedes_candidate_set_id=None,
            concession_ids=(),
        )
        return candidate_set

    async def generate_with_diagnostic(
        self,
        run_id: str,
        snapshot: ScenarioSnapshot,
        reference: ReferencePreferenceSet,
        *,
        round_index: int,
    ) -> tuple[CandidateSet, SimulationResult | None]:
        if round_index != 1:
            raise CandidateIntegrityError("initial diagnostic requires round one")
        candidate_set, diagnostic = await self._generate(
            run_id,
            snapshot,
            generation_reference=reference,
            scoring_reference=reference,
            round_index=round_index,
            supersedes_candidate_set_id=None,
            concession_ids=(),
        )
        if not candidate_set.options and diagnostic is None:
            raise CandidateIntegrityError("empty generation lacks infeasible diagnostic")
        return candidate_set, diagnostic

    async def regenerate_after_concessions(
        self,
        run_id: str,
        snapshot: ScenarioSnapshot,
        reference: ReferencePreferenceSet,
        effective_actions_by_role: Mapping[AgentRole, tuple[ProposalAction, ...]],
        *,
        supersedes_candidate_set_id: str,
        concession_ids: tuple[str, ...],
    ) -> tuple[CandidateSet, SimulationResult | None]:
        current = await self.get_current_set(run_id, 1)
        if current is None or current.candidate_set_id != supersedes_candidate_set_id:
            raise CandidateIntegrityError("superseded candidate set is not current")
        archived = await self._repository.get_reference_set(
            reference.reference_preference_set_id
        )
        if archived is None or archived != reference:
            raise CandidateIntegrityError("reference preference set mismatch")
        if set(effective_actions_by_role) != set(reference.proposals_by_role):
            raise CandidateIntegrityError("effective actions require all roles")
        effective_proposals: dict[AgentRole, AgentProposal] = {
            role: reference.proposals_by_role[role].model_copy(
                update={"actions": tuple(effective_actions_by_role[role])}
            )
            for role in reference.proposals_by_role
        }
        effective_reference = reference.model_copy(
            update={"proposals_by_role": effective_proposals}
        )
        candidate_set, diagnostic = await self._generate(
            run_id,
            snapshot,
            generation_reference=effective_reference,
            scoring_reference=reference,
            round_index=2,
            supersedes_candidate_set_id=supersedes_candidate_set_id,
            concession_ids=tuple(sorted(set(concession_ids))),
        )
        if not candidate_set.options and diagnostic is None:
            raise CandidateIntegrityError("empty regeneration lacks infeasible diagnostic")
        return candidate_set, diagnostic

    async def _generate(
        self,
        run_id: str,
        snapshot: ScenarioSnapshot,
        *,
        generation_reference: ReferencePreferenceSet,
        scoring_reference: ReferencePreferenceSet,
        round_index: int,
        supersedes_candidate_set_id: str | None,
        concession_ids: tuple[str, ...],
    ) -> tuple[CandidateSet, SimulationResult | None]:
        conflicts = self._detector.detect(snapshot, generation_reference)
        policies = self._enumerator.enumerate(snapshot, generation_reference)
        evaluations = []
        for policy in policies:
            schedule = build_schedule(snapshot, policy)
            result = simulate(snapshot, schedule)
            counts = (
                self._scorer.score(snapshot, policy, result.plan, scoring_reference)
                if result.feasible and result.plan is not None
                else {"port": None, "carrier": None, "cargo_owner": None}
            )
            evaluations.append(
                CandidateEvaluation(
                    candidate_id=(
                        f"candidate-{policy.policy_hash[:16]}"
                        if round_index == 1
                        else f"candidate-r2-{policy.policy_hash[:16]}"
                    ),
                    policy=policy,
                    result=result,
                    role_preference_counts=counts,
                    pareto_dominated=False,
                    retained_slot_codes=(),
                )
            )
        marked = mark_pareto(tuple(evaluations))
        retained = protected_truncate(marked)
        retained_by_id = {item.candidate_id: item for item in retained}
        final_evaluations = tuple(
            retained_by_id.get(item.candidate_id, item) for item in marked
        )
        action_ids = tuple(
            sorted(
                action.action_id
                for proposal in generation_reference.proposals_by_role.values()
                for action in proposal.actions
            )
        )
        set_hash = canonical_json_sha256(
            {
                "run_id": run_id,
                "round_index": round_index,
                "policy_hashes": [item.policy.policy_hash for item in retained],
                "action_ids": action_ids,
                "supersedes_candidate_set_id": supersedes_candidate_set_id,
                "concession_ids": concession_ids,
            }
        )
        candidate_set_id = f"set-{set_hash[:16]}"
        options = []
        for item in retained:
            plan = item.result.plan
            if plan is None or item.result.metrics_hash is None:
                raise CandidateIntegrityError("retained candidate is not formal")
            verified = replay(
                snapshot,
                item.policy,
                ExpectedHashes(
                    policy_hash=item.policy.policy_hash,
                    plan_hash=plan.plan_hash,
                    metrics_hash=item.result.metrics_hash,
                ),
            )
            if not verified.all_match:
                raise CandidateIntegrityError("candidate replay hash mismatch")
            options.append(
                ResolutionOption(
                    option_id=(
                        f"option-{item.policy.policy_hash[:16]}"
                        if round_index == 1
                        else f"option-r2-{item.policy.policy_hash[:16]}"
                    ),
                    candidate_set_id=candidate_set_id,
                    policy=item.policy,
                    plan=plan,
                    result=item.result,
                    policy_hash=item.policy.policy_hash,
                    plan_hash=plan.plan_hash,
                    metrics_hash=item.result.metrics_hash,
                )
            )
        candidate_set = CandidateSet(
            candidate_set_id=candidate_set_id,
            round_index=round_index,
            options=tuple(sorted(options, key=lambda item: item.option_id)),
            supersedes_candidate_set_id=supersedes_candidate_set_id,
            created_from_action_ids=action_ids,
            created_from_concession_ids=concession_ids,
        )
        await self._repository.publish_candidate_set(
            run_id=run_id,
            conflicts=conflicts,
            evaluations=final_evaluations,
            candidate_set=candidate_set,
        )
        await self._events.append(
            run_id,
            "build_and_simulate_candidates" if round_index == 1 else "regenerate_candidates",
            "candidate_set_created",
            "候选集合已生成",
            {
                "candidate_set_id": candidate_set.candidate_set_id,
                "option_ids": [item.option_id for item in candidate_set.options],
                "conflict_ids": [item.conflict_id for item in conflicts],
            },
        )
        diagnostic = next(
            (
                item.result
                for item in sorted(final_evaluations, key=lambda value: value.candidate_id)
                if not item.result.feasible
            ),
            None,
        )
        return candidate_set, diagnostic

    async def get_current_set(self, run_id: str, round_index: int = 1):
        return await self._repository.get_candidate_set(run_id, round_index)

    async def get_workspace(
        self, run_id: str, round_index: int = 1
    ) -> ProposalCandidateWorkspace | None:
        candidate_set = await self.get_current_set(run_id, round_index)
        if candidate_set is None:
            return None
        evaluations = await self._repository.list_evaluations(
            candidate_set.candidate_set_id
        )
        by_hash = {item.policy.policy_hash: item for item in evaluations}
        comparison = tuple(
            CandidateComparisonItem(
                option=option,
                role_preference_counts=by_hash[option.policy_hash].role_preference_counts,
                retained_slot_codes=by_hash[option.policy_hash].retained_slot_codes,
            )
            for option in candidate_set.options
        )
        return ProposalCandidateWorkspace(
            run_id=run_id,
            proposals=await self._repository.list_proposals(run_id),
            conflicts=await self._repository.list_conflicts(run_id),
            candidate_set=candidate_set,
            comparison_items=comparison,
        )
