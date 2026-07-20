import asyncio
from copy import deepcopy
from pathlib import Path

from app.modules.concessions_fallback import (
    Concession,
    ConcessionChoice,
    ConcessionRepository,
    ConcessionService,
)
from app.modules.proposals_candidates import create_candidate_runtime
from app.modules.run_api_frontend.persistence import Database
from app.modules.run_api_frontend.service import AppPersistenceGateway
from app.modules.run_api_frontend.writer import DatabaseWriter, RunEventWriter
from app.modules.scenario_data import ScenarioService

from fakes import proposal_payload


SCENARIOS = Path(__file__).resolve().parents[3] / "server" / "data" / "scenarios"
ROLES = ("port", "carrier", "cargo_owner")


class ConflictProposalModel:
    async def propose(self, role, snapshot, *, repair_errors=()):
        payload = deepcopy(proposal_payload(role, snapshot))
        if role == "carrier":
            payload["actions"] = [
                {
                    "action_id": "action-carrier-window-c1",
                    "action_type": "request_start_window",
                    "target_entity_ids": ["vessel-c1"],
                    "source_refs": ["snapshot.vessels"],
                    "rationale": "一号船请求重开前窗口",
                    "parameters": {"vessel_id": "vessel-c1", "earliest_minute": 390, "latest_minute": 430},
                },
                {
                    "action_id": "action-carrier-window-c2",
                    "action_type": "request_start_window",
                    "target_entity_ids": ["vessel-c2"],
                    "source_refs": ["snapshot.vessels"],
                    "rationale": "二号船请求更早窗口",
                    "parameters": {"vessel_id": "vessel-c2", "earliest_minute": 410, "latest_minute": 450},
                },
                {
                    "action_id": "action-carrier-window-c3",
                    "action_type": "request_start_window",
                    "target_entity_ids": ["vessel-c3"],
                    "source_refs": ["snapshot.vessels"],
                    "rationale": "三号船请求重开前窗口",
                    "parameters": {"vessel_id": "vessel-c3", "earliest_minute": 430, "latest_minute": 470},
                },
            ]
        if role == "cargo_owner":
            order = next(
                item for item in payload["actions"] if item["action_type"] == "set_cargo_order"
            )
            order["parameters"]["ordered_batch_ids"].reverse()
        return payload


async def exercise_concessions(database_path: Path, selected_roles: set[str]):
    snapshot = ScenarioService(SCENARIOS).get_scenario("competition-main")
    database = Database(database_path)
    await database.initialize()
    writer = DatabaseWriter(database)
    await writer.start()
    await writer.create_run(
        run_id="run-1",
        scenario_id=snapshot.scenario_id,
        strategy="multi_agent",
        snapshot_json=snapshot.model_dump(mode="json"),
        snapshot_hash=snapshot.snapshot_hash,
        created_at="2026-07-20T00:00:00Z",
    )
    gateway = AppPersistenceGateway(database, writer)
    proposals, candidates = await create_candidate_runtime(
        gateway,
        RunEventWriter(writer),
        ConflictProposalModel(),
    )
    reference = await proposals.collect_and_validate(
        "run-1", snapshot, repeat_index=0
    )
    original_dump = reference.model_dump(mode="json")
    first = await candidates.generate("run-1", snapshot, reference, round_index=1)
    workspace = await candidates.get_workspace("run-1", 1)
    assert workspace is not None

    concession_repository = ConcessionRepository(gateway)
    concessions = ConcessionService(concession_repository)
    await concessions.initialize()
    offered = await concessions.generate("run-1", workspace, snapshot)
    by_role = {
        role: next(
            item
            for item in offered
            if item.owner_agent == role
            and (role != "carrier" or item.target_action_id == "action-carrier-window-c2")
        )
        for role in ROLES
    }

    duplicate = Concession.model_validate(
        {
            **by_role["port"].model_dump(mode="json"),
            "concession_id": "concession-conflicting-copy",
            "owner_agent": "carrier",
        }
    )
    await concession_repository.save_generated("run-1", (duplicate,))
    failed, _ = await concessions.apply_choices(
        "run-1",
        reference,
        (
            ConcessionChoice(agent_role="port", round_index=1, candidate_set_id=first.candidate_set_id, selected_concession_id=by_role["port"].concession_id),
            ConcessionChoice(agent_role="carrier", round_index=1, candidate_set_id=first.candidate_set_id, selected_concession_id=duplicate.concession_id),
        ),
    )
    assert failed.applied is False
    assert failed.error_code == "CONCESSION_BATCH_CONFLICT"
    assert await concession_repository.get_applied_action_ids("run-1") == ()

    choices = tuple(
        ConcessionChoice(
            agent_role=role,
            round_index=1,
            candidate_set_id=first.candidate_set_id,
            selected_concession_id=(by_role[role].concession_id if role in selected_roles else None),
        )
        for role in ROLES
    )
    batch, effective = await concessions.apply_choices("run-1", reference, choices)
    assert batch.applied is True
    second, _ = await candidates.regenerate_after_concessions(
        "run-1",
        snapshot,
        reference,
        effective,
        supersedes_candidate_set_id=first.candidate_set_id,
        concession_ids=batch.concession_ids,
    )
    await writer.stop()
    await database.dispose()
    return reference, original_dump, first, second, effective, batch


def test_competition_main_changes_actions_preserves_hash_and_carrier_ablation(tmp_path: Path) -> None:
    with_carrier = asyncio.run(
        exercise_concessions(tmp_path / "with-carrier.db", {"port", "carrier"})
    )
    without_carrier = asyncio.run(
        exercise_concessions(tmp_path / "without-carrier.db", {"port"})
    )

    reference, original_dump, first, second, effective, batch = with_carrier
    assert reference.model_dump(mode="json") == original_dump
    assert reference.preference_set_hash == original_dump["preference_set_hash"]
    assert batch.concession_ids
    assert second.candidate_set_id != first.candidate_set_id
    assert second.supersedes_candidate_set_id == first.candidate_set_id
    assert second.created_from_concession_ids == batch.concession_ids
    assert any(
        tuple(effective[role]) != tuple(reference.proposals_by_role[role].actions)
        for role in ROLES
    )

    carrier_policies = {item.policy_hash for item in second.options}
    no_carrier_policies = {item.policy_hash for item in without_carrier[3].options}
    assert carrier_policies != no_carrier_policies
