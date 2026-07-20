import asyncio
from pathlib import Path

from sqlalchemy import inspect

from factories import snapshot, workspace
from graph_fakes import infeasible_result


def test_owned_schema_and_atomic_batch_round_trip(tmp_path: Path) -> None:
    from app.modules.concessions_fallback import (
        ConcessionBatchResult,
        ConcessionRepository,
        ConcessionService,
    )
    from app.modules.run_api_frontend.persistence import Database
    from app.modules.run_api_frontend.service import AppPersistenceGateway
    from app.modules.run_api_frontend.writer import DatabaseWriter

    async def exercise() -> None:
        database = Database(tmp_path / "app.db")
        await database.initialize()
        async with database.engine.connect() as connection:
            before = await connection.run_sync(lambda sync: inspect(sync).get_columns("runs"))
        writer = DatabaseWriter(database)
        await writer.start()
        repository = ConcessionRepository(AppPersistenceGateway(database, writer))
        await repository.initialize()
        async with database.engine.connect() as connection:
            tables = await connection.run_sync(lambda sync: inspect(sync).get_table_names())
            after = await connection.run_sync(lambda sync: inspect(sync).get_columns("runs"))
        assert tables == ["concessions", "run_events", "runs"]
        assert [item["name"] for item in before] == [item["name"] for item in after]

        service = ConcessionService(repository)
        generated = await service.generate("run-1", workspace(), snapshot())
        assert await repository.list_for_run("run-1") == tuple(
            sorted(generated, key=lambda item: item.concession_id)
        )
        selected = generated[:2]
        result = ConcessionBatchResult(
            applied=True,
            concession_ids=tuple(item.concession_id for item in selected),
            updated_action_ids=tuple(item.target_action_id for item in selected),
            source_candidate_set_id="set-1",
            result_candidate_set_id=None,
            realized_effect=None,
            error_code=None,
        )
        assert await repository.apply_batch("run-1", selected, result) == result
        realized = await service.record_realized_effect(
            "run-1",
            result_candidate_set_id="set-2",
            realized_effect={"total_vessel_delay_minutes_delta": -30},
        )
        assert realized.result_candidate_set_id == "set-2"
        assert realized.realized_effect == {"total_vessel_delay_minutes_delta": -30}
        stored = await repository.list_for_run("run-1")
        assert tuple(item.concession_id for item in stored) == tuple(
            sorted(item.concession_id for item in generated)
        )
        assert await repository.get_applied_action_ids("run-1") == tuple(
            sorted(item.target_action_id for item in selected)
        )
        bundle = await repository.read_bundle("run-1")
        assert bundle["concession_batch_result"]["result_candidate_set_id"] == "set-2"

        from app.modules.concessions_fallback import TwoRoundCoordinationResult

        infeasible = TwoRoundCoordinationResult(
            run_id="run-without-concessions",
            status="infeasible",
            round_count=1,
            candidate_set_id="set-empty",
            superseded_candidate_set_id=None,
            selected_option=None,
            applied_concession_ids=(),
            concession_batch_result=None,
            result=infeasible_result(),
        )
        await service.save_coordination_result(
            "run-without-concessions", infeasible
        )
        marker_bundle = await repository.read_bundle("run-without-concessions")
        assert marker_bundle["concessions"] == ()
        assert marker_bundle["concession_batch_result"] is None
        assert marker_bundle["two_round_coordination_result"]["status"] == "infeasible"
        await writer.stop()
        await database.dispose()

    asyncio.run(exercise())
