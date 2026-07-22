import asyncio
from pathlib import Path

import pytest

from app.modules.proposals_candidates import AgentProposal, ReferencePreferenceSet
from app.modules.scenario_data import ScenarioService

from fakes import (
    ROLES,
    RecordingCandidateRepository,
    RecordingEventWriter,
    proposal_payload,
)
from fixtures.competition_main_candidate_golden import BALANCED_POLICY_HASH


SCENARIOS = Path(__file__).resolve().parents[3] / "server" / "data" / "scenarios"


def reference(snapshot) -> ReferencePreferenceSet:
    return ReferencePreferenceSet(
        reference_preference_set_id="reference-1",
        scenario_id=snapshot.scenario_id,
        repeat_index=0,
        proposals_by_role={
            role: AgentProposal.model_validate(proposal_payload(role, snapshot))
            for role in ROLES
        },
        preference_set_hash="a" * 64,
    )


def test_candidate_service_reads_persisted_reference_without_mutation() -> None:
    from app.modules.proposals_candidates.candidate_service import CandidateService

    async def exercise() -> None:
        frozen = ScenarioService(SCENARIOS).get_scenario("competition-main")
        archived = reference(frozen)
        repository = RecordingCandidateRepository()
        repository.reference = archived
        events = RecordingEventWriter()
        service = CandidateService(repository, events)

        assert await service.get_reference_set(
            archived.reference_preference_set_id
        ) == archived
        assert repository.published == []
        assert events.events == []

    asyncio.run(exercise())


def test_candidate_service_returns_none_for_missing_reference_without_mutation() -> None:
    from app.modules.proposals_candidates.candidate_service import CandidateService

    async def exercise() -> None:
        repository = RecordingCandidateRepository()
        events = RecordingEventWriter()
        service = CandidateService(repository, events)

        assert await service.get_reference_set("reference-missing") is None
        assert repository.published == []
        assert events.events == []

    asyncio.run(exercise())


def test_candidate_service_uses_real_engine_and_replay() -> None:
    from app.modules.proposals_candidates.candidate_service import CandidateService

    async def exercise() -> None:
        snapshot = ScenarioService(SCENARIOS).get_scenario("competition-main")
        repository = RecordingCandidateRepository()
        events = RecordingEventWriter()
        service = CandidateService(repository, events)
        candidate_set = await service.generate(
            "run-1", snapshot, reference(snapshot), round_index=1
        )

        assert 2 <= len(candidate_set.options) <= 6
        assert tuple(option.option_id for option in candidate_set.options) == tuple(
            sorted(option.option_id for option in candidate_set.options)
        )
        assert all(option.result.feasible for option in candidate_set.options)
        assert all(option.result.plan == option.plan for option in candidate_set.options)
        assert repository.published[0]["candidate_set"] == candidate_set
        assert len(repository.published[0]["evaluations"]) >= len(candidate_set.options)
        balanced = next(
            item
            for item in repository.published[0]["evaluations"]
            if "balance_best" in item.retained_slot_codes
        )
        assert balanced.policy.policy_hash == BALANCED_POLICY_HASH
        assert BALANCED_POLICY_HASH in {item.policy_hash for item in candidate_set.options}
        assert events.events[0][2] == "candidate_set_created"
        assert await service.get_current_set("run-1", 1) == candidate_set

    asyncio.run(exercise())


def test_candidate_service_rejects_replay_hash_mismatch(monkeypatch) -> None:
    import app.modules.proposals_candidates.candidate_service as service_module
    from app.modules.proposals_candidates.candidate_service import (
        CandidateIntegrityError,
        CandidateService,
    )

    class Mismatch:
        all_match = False

    async def exercise() -> None:
        snapshot = ScenarioService(SCENARIOS).get_scenario("competition-main")
        monkeypatch.setattr(service_module, "replay", lambda *args: Mismatch())
        with pytest.raises(CandidateIntegrityError, match="replay"):
            await CandidateService(
                RecordingCandidateRepository(), RecordingEventWriter()
            ).generate("run-1", snapshot, reference(snapshot), round_index=1)

    asyncio.run(exercise())


def test_candidate_service_publishes_explicit_empty_set() -> None:
    from app.modules.proposals_candidates.candidate_service import CandidateService

    class EmptyEnumerator:
        def enumerate(self, snapshot, reference):
            return ()

    async def exercise() -> None:
        snapshot = ScenarioService(SCENARIOS).get_scenario("competition-main")
        repository = RecordingCandidateRepository()
        service = CandidateService(
            repository,
            RecordingEventWriter(),
            enumerator=EmptyEnumerator(),
        )
        candidate_set = await service.generate(
            "run-1", snapshot, reference(snapshot), round_index=1
        )
        assert candidate_set.options == ()
        assert repository.published[0]["evaluations"] == ()

    asyncio.run(exercise())


def test_concession_regeneration_uses_effective_actions_but_scores_original() -> None:
    from app.modules.deterministic_engine import build_fcfs_policy
    from app.modules.proposals_candidates.candidate_service import CandidateService

    class Detector:
        def __init__(self):
            self.references = []

        def detect(self, snapshot, reference):
            self.references.append(reference)
            return ()

    class Enumerator:
        def enumerate(self, snapshot, reference):
            return (build_fcfs_policy(snapshot),)

    class Scorer:
        def __init__(self):
            self.references = []

        def score(self, snapshot, policy, plan, reference):
            self.references.append(reference)
            return {"port": None, "carrier": None, "cargo_owner": None}

    async def exercise() -> None:
        snapshot = ScenarioService(SCENARIOS).get_scenario("competition-main")
        original = reference(snapshot)
        before = original.model_dump(mode="json")
        effective = {
            role: tuple(proposal.actions)
            for role, proposal in original.proposals_by_role.items()
        }
        crane = next(
            action
            for action in effective["port"]
            if action.action_id == "action-port-cranes"
        )
        relaxed = crane.model_copy(
            update={
                "parameters": crane.parameters.model_copy(
                    update={"crane_count": crane.parameters.crane_count - 1}
                )
            }
        )
        effective["port"] = tuple(
            relaxed if action.action_id == relaxed.action_id else action
            for action in effective["port"]
        )
        repository = RecordingCandidateRepository()
        repository.reference = original
        detector = Detector()
        scorer = Scorer()
        service = CandidateService(
            repository,
            RecordingEventWriter(),
            detector=detector,
            enumerator=Enumerator(),
            scorer=scorer,
        )
        first = await service.generate("run-1", snapshot, original, round_index=1)
        second, diagnostic = await service.regenerate_after_concessions(
            "run-1",
            snapshot,
            original,
            effective,
            supersedes_candidate_set_id=first.candidate_set_id,
            concession_ids=("concession-2", "concession-1", "concession-1"),
        )
        assert original.model_dump(mode="json") == before
        assert detector.references[-1].proposals_by_role["port"].actions != original.proposals_by_role["port"].actions
        assert scorer.references[-1] is original
        assert second.round_index == 2
        assert second.supersedes_candidate_set_id == first.candidate_set_id
        assert second.created_from_concession_ids == ("concession-1", "concession-2")
        assert not ({item.option_id for item in first.options} & {item.option_id for item in second.options})
        assert diagnostic is None

    asyncio.run(exercise())


def test_concession_regeneration_returns_deterministic_empty_diagnostic() -> None:
    from app.modules.deterministic_engine import build_fcfs_policy
    from app.modules.proposals_candidates.candidate_service import CandidateService

    class NoConflicts:
        def detect(self, snapshot, reference):
            return ()

    class FcfsOnly:
        def enumerate(self, snapshot, reference):
            return (build_fcfs_policy(snapshot),)

    async def exercise() -> None:
        snapshot = ScenarioService(SCENARIOS).get_scenario("regression-27")
        original = reference(snapshot)
        repository = RecordingCandidateRepository()
        repository.reference = original
        service = CandidateService(
            repository,
            RecordingEventWriter(),
            detector=NoConflicts(),
            enumerator=FcfsOnly(),
        )
        first, first_diagnostic = await service.generate_with_diagnostic(
            "run-1", snapshot, original, round_index=1
        )
        assert first.options == ()
        assert first_diagnostic is not None
        assert first_diagnostic.feasible is False
        assert first_diagnostic.plan is None
        effective = {
            role: tuple(proposal.actions)
            for role, proposal in original.proposals_by_role.items()
        }
        second, diagnostic = await service.regenerate_after_concessions(
            "run-1",
            snapshot,
            original,
            effective,
            supersedes_candidate_set_id=first.candidate_set_id,
            concession_ids=("concession-1",),
        )
        assert second.options == ()
        assert diagnostic is not None
        assert diagnostic.feasible is False
        assert diagnostic.plan is None

    asyncio.run(exercise())
