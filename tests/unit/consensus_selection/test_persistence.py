import asyncio
from pathlib import Path

import pytest
from sqlalchemy import inspect

from app.modules.run_api_frontend.persistence import Database
from app.modules.run_api_frontend.service import AppPersistenceGateway
from app.modules.run_api_frontend.writer import DatabaseWriter

from test_models import response


def test_owned_schema_atomic_round_trip_and_retry(tmp_path: Path) -> None:
    from app.modules.consensus_selection import (
        ConsensusRepository,
        CoordinationOutcome,
        DecisionTrace,
        SelectedOption,
    )
    from factories import option, role_counts

    async def exercise() -> None:
        database = Database(tmp_path / "app.db")
        await database.initialize()
        async with database.engine.connect() as connection:
            before = await connection.run_sync(lambda sync: inspect(sync).get_columns("runs"))
        writer = DatabaseWriter(database)
        await writer.start()
        repository = ConsensusRepository(AppPersistenceGateway(database, writer))
        await repository.initialize()
        async with database.engine.connect() as connection:
            tables = await connection.run_sync(lambda sync: inspect(sync).get_table_names())
            after = await connection.run_sync(lambda sync: inspect(sync).get_columns("runs"))
        assert tables == [
            "decision_traces",
            "negotiation_responses",
            "run_events",
            "runs",
            "selected_options",
        ]
        assert [item["name"] for item in before] == [item["name"] for item in after]

        batch = tuple(response(role) for role in ("port", "carrier", "cargo_owner"))
        stored = await repository.save_responses("run-1", batch)
        assert tuple(item.agent_role for item in stored) == (
            "port",
            "carrier",
            "cargo_owner",
        )
        assert await repository.save_responses("run-1", batch) == stored
        assert await repository.list_responses("run-1") == stored

        second = tuple(
            item.model_copy(
                update={
                    "response_id": f"response-round2-{item.agent_role}",
                    "round_index": 2,
                    "candidate_set_id": "set-2",
                }
            )
            for item in batch
        )
        stored_second = await repository.save_responses("run-1", second)
        assert stored_second == second
        assert await repository.save_responses("run-1", second) == second
        assert tuple(
            (item.round_index, item.agent_role)
            for item in await repository.list_responses("run-1")
        ) == (
            (1, "port"),
            (1, "carrier"),
            (1, "cargo_owner"),
            (2, "port"),
            (2, "carrier"),
            (2, "cargo_owner"),
        )

        changed = list(batch)
        changed[0] = changed[0].model_copy(update={"acceptable_option_ids": ()})
        with pytest.raises(ValueError):
            await repository.save_responses("run-1", tuple(changed))

        chosen = option()
        selected = SelectedOption(
            option_id="option-1",
            candidate_set_id="set-1",
            selection_mode="consensus",
            trigger_reason="single_consensus",
            rationale="三方共同接受",
            objecting_agents=(),
            overridden_objections=(),
            consensus_set_option_ids=("option-1",),
        )
        outcome = CoordinationOutcome(
            stakeholder_acceptance_count=3,
            unanimous_consensus=True,
            objecting_agent_count=0,
            overridden_objection_count=0,
            forced_selection=False,
            applied_concession_count=0,
            role_preference_satisfaction=role_counts(),
            min_role_preference_satisfaction={"numerator": 1, "denominator": 2},
        )
        trace = DecisionTrace(
            run_id="run-1",
            proposal_ids=(),
            conflict_ids=(),
            candidate_set_ids=("set-1",),
            response_ids=tuple(item.response_id for item in batch),
            concession_ids=(),
            selected_option_id="option-1",
            policy_hash=chosen.policy_hash,
            plan_hash=chosen.plan_hash,
            metrics_hash=chosen.metrics_hash,
            event_seq_start=1,
            event_seq_end=4,
            coordination_outcome=outcome,
        )
        await repository.save_decision("run-1", selected, trace)
        assert await repository.get_selected("run-1") == selected
        assert await repository.get_trace("run-1") == trace
        await writer.stop()
        await database.dispose()

    asyncio.run(exercise())
