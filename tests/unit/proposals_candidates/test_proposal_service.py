import asyncio
from pathlib import Path

import pytest

from app.modules.scenario_data import ScenarioService

from fakes import (
    ROLES,
    RecordingEventWriter,
    RecordingReferenceRepository,
    ScriptedProposalModel,
    proposal_payload,
)


SCENARIOS = Path(__file__).resolve().parents[3] / "server" / "data" / "scenarios"


def test_collector_runs_roles_concurrently_and_persists_canonical_reference() -> None:
    from app.modules.proposals_candidates.service import ProposalService

    async def exercise() -> None:
        snapshot = ScenarioService(SCENARIOS).get_scenario("competition-main")
        model = ScriptedProposalModel(
            {role: [proposal_payload(role, snapshot)] for role in ROLES}
        )
        repository = RecordingReferenceRepository()
        events = RecordingEventWriter()
        service = ProposalService(model, repository, events)
        reference = await service.collect_and_validate(
            "run-1", snapshot, repeat_index=0
        )

        assert model.max_active == 3
        assert tuple(reference.proposals_by_role) == ROLES
        assert len(repository.values) == 1
        assert events.events[0][2] == "proposals_collected"
        assert set(events.events[0][4]) == {
            "reference_preference_set_id",
            "preference_set_hash",
            "proposal_ids",
        }

        def audit_changed_payload(role):
            payload = proposal_payload(role, snapshot)
            payload["model_version"] = "fake-v2"
            payload["actions"] = list(reversed(payload["actions"]))
            for action in payload["actions"]:
                action["rationale"] = "不同的审计理由"
                action["source_refs"] = list(reversed(action["source_refs"]))
                action["target_entity_ids"] = list(
                    reversed(action["target_entity_ids"])
                )
            return payload

        reversed_model = ScriptedProposalModel(
            {role: [audit_changed_payload(role)] for role in ROLES}
        )
        reversed_reference = await ProposalService(
            reversed_model, RecordingReferenceRepository(), RecordingEventWriter()
        ).collect_and_validate("run-1", snapshot, repeat_index=0)
        assert reversed_reference.preference_set_hash == reference.preference_set_hash

    asyncio.run(exercise())


def test_collector_repairs_once_and_rejects_incomplete_set() -> None:
    from app.modules.proposals_candidates.service import ProposalCollectionError, ProposalService

    async def exercise() -> None:
        snapshot = ScenarioService(SCENARIOS).get_scenario("competition-main")
        scripts = {role: [proposal_payload(role, snapshot)] for role in ROLES}
        scripts["carrier"] = [
            proposal_payload("carrier", snapshot, invalid="extra"),
            proposal_payload("carrier", snapshot),
        ]
        model = ScriptedProposalModel(scripts)
        service = ProposalService(
            model,
            RecordingReferenceRepository(),
            RecordingEventWriter(),
        )
        assert (
            await service.collect_and_validate("run-1", snapshot, repeat_index=0)
        ).proposals_by_role["carrier"].agent_role == "carrier"
        assert model.calls["carrier"] == 2
        assert model.repairs["carrier"][0] == ()
        assert model.repairs["carrier"][1]

        failed_scripts = {role: [proposal_payload(role, snapshot)] for role in ROLES}
        failed_scripts["carrier"] = [
            proposal_payload("carrier", snapshot, invalid="extra"),
            proposal_payload("carrier", snapshot, invalid="extra"),
        ]
        repository = RecordingReferenceRepository()
        with pytest.raises(ProposalCollectionError):
            await ProposalService(
                ScriptedProposalModel(failed_scripts),
                repository,
                RecordingEventWriter(),
            ).collect_and_validate("run-1", snapshot, repeat_index=0)
        assert repository.values == []

    asyncio.run(exercise())


def test_collector_propagates_transport_failure_without_persistence() -> None:
    from app.modules.proposals_candidates.service import ProposalCollectionError, ProposalService

    async def exercise() -> None:
        snapshot = ScenarioService(SCENARIOS).get_scenario("competition-main")
        scripts = {role: [proposal_payload(role, snapshot)] for role in ROLES}
        scripts["port"] = [TimeoutError("model unavailable")]
        repository = RecordingReferenceRepository()
        with pytest.raises(ProposalCollectionError) as captured:
            await ProposalService(
                ScriptedProposalModel(scripts),
                repository,
                RecordingEventWriter(),
            ).collect_and_validate("run-1", snapshot, repeat_index=0)
        assert captured.value.code == "MODEL_UNAVAILABLE"
        assert repository.values == []

    asyncio.run(exercise())
