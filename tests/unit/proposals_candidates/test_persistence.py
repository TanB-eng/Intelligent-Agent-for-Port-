import asyncio
from pathlib import Path

import pytest
from sqlalchemy import inspect

from app.modules.deterministic_engine import build_fcfs_policy, build_schedule, simulate
from app.modules.proposals_candidates import (
    CandidateEvaluation,
    CandidateSet,
    Conflict,
    RatioCount,
    ReferencePreferenceSet,
)
from app.modules.run_api_frontend.persistence import Database
from app.modules.run_api_frontend.service import AppPersistenceGateway
from app.modules.run_api_frontend.writer import DatabaseWriter
from app.modules.scenario_data import ScenarioService

from test_models import option, proposal


SCENARIOS = Path(__file__).resolve().parents[3] / "server" / "data" / "scenarios"


def test_owned_schema_and_contract_round_trips(tmp_path: Path) -> None:
    from app.modules.proposals_candidates.persistence import ProposalCandidateRepository

    async def exercise() -> None:
        database = Database(tmp_path / "app.db")
        await database.initialize()
        async with database.engine.connect() as connection:
            before_columns = await connection.run_sync(
                lambda sync: inspect(sync).get_columns("runs")
            )

        writer = DatabaseWriter(database)
        await writer.start()
        repository = ProposalCandidateRepository(
            AppPersistenceGateway(database, writer)
        )
        await repository.initialize()

        async with database.engine.connect() as connection:
            tables = await connection.run_sync(lambda sync: inspect(sync).get_table_names())
            after_columns = await connection.run_sync(
                lambda sync: inspect(sync).get_columns("runs")
            )
            evaluation_fks = await connection.run_sync(
                lambda sync: inspect(sync).get_foreign_keys("candidate_evaluations")
            )
        assert tables == [
            "agent_proposals",
            "candidate_evaluations",
            "candidate_sets",
            "conflicts",
            "reference_preference_sets",
            "run_events",
            "runs",
        ]
        assert [item["name"] for item in before_columns] == [
            item["name"] for item in after_columns
        ]
        assert evaluation_fks[0]["referred_table"] == "candidate_sets"

        proposals = {role: proposal(role) for role in ("port", "carrier", "cargo_owner")}
        reference = ReferencePreferenceSet(
            reference_preference_set_id="reference-1",
            scenario_id="competition-main",
            repeat_index=0,
            proposals_by_role=proposals,
            preference_set_hash="a" * 64,
        )
        await repository.save_reference_set(reference)
        assert await repository.get_reference_set("reference-1") == reference

        selected = option()
        candidate_set = CandidateSet(
            candidate_set_id="set-1",
            round_index=1,
            options=(selected,),
            supersedes_candidate_set_id=None,
            created_from_action_ids=("action-port-0",),
            created_from_concession_ids=(),
        )
        frozen = ScenarioService(SCENARIOS).get_scenario("competition-main")
        policy = build_fcfs_policy(frozen)
        plan = build_schedule(frozen, policy)
        result = simulate(frozen, plan)
        evaluation = CandidateEvaluation(
            candidate_id="candidate-1",
            policy=policy,
            result=result,
            role_preference_counts={
                "port": RatioCount(numerator=1, denominator=1),
                "carrier": None,
                "cargo_owner": RatioCount(numerator=1, denominator=2),
            },
            pareto_dominated=False,
            retained_slot_codes=("port_best",),
        )
        conflict = Conflict(
            conflict_id="conflict-1",
            conflict_type="crane",
            participant_roles=("port", "carrier"),
            action_ids=("action-carrier-0", "action-port-0"),
            resource_ids=("cranes",),
            start_minute=480,
            end_minute=600,
            description="岸桥软需求超过容量",
        )
        await repository.publish_candidate_set(
            run_id="run-1",
            conflicts=(conflict,),
            evaluations=(evaluation,),
            candidate_set=candidate_set,
        )
        assert await repository.get_candidate_set("run-1", 1) == candidate_set
        assert await repository.list_conflicts("run-1") == (conflict,)
        assert await repository.list_evaluations("set-1") == (evaluation,)

        await repository.publish_candidate_set(
            run_id="run-1",
            conflicts=(conflict,),
            evaluations=(evaluation,),
            candidate_set=candidate_set,
        )
        assert await repository.get_candidate_set("run-1", 1) == candidate_set

        selected_round_two = selected.model_copy(
            update={"option_id": "option-2", "candidate_set_id": "set-2"}
        )
        second_set = CandidateSet(
            candidate_set_id="set-2",
            round_index=2,
            options=(selected_round_two,),
            supersedes_candidate_set_id="set-1",
            created_from_action_ids=("action-port-0",),
            created_from_concession_ids=("concession-1",),
        )
        await repository.publish_candidate_set(
            run_id="run-1",
            conflicts=(conflict,),
            evaluations=(evaluation,),
            candidate_set=second_set,
        )
        assert await repository.get_candidate_set("run-1", 2) == second_set
        assert await repository.list_conflicts("run-1") == (conflict,)

        failed_set = CandidateSet(
            candidate_set_id="set-failed",
            round_index=1,
            options=(),
            supersedes_candidate_set_id=None,
            created_from_action_ids=(),
            created_from_concession_ids=(),
        )
        with pytest.raises(ValueError, match="conflict_id"):
            await repository.publish_candidate_set(
                run_id="run-2",
                conflicts=(conflict,),
                evaluations=(),
                candidate_set=failed_set,
            )
        assert await repository.get_candidate_set("run-2", 1) is None

        await writer.stop()
        await database.dispose()

    asyncio.run(exercise())
