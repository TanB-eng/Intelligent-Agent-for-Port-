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
