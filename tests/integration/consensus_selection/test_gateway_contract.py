import asyncio
from pathlib import Path

from sqlalchemy import inspect

from app.modules.consensus_selection import ConsensusRepository
from app.modules.run_api_frontend.persistence import Database
from app.modules.run_api_frontend.service import AppPersistenceGateway
from app.modules.run_api_frontend.writer import DatabaseWriter


def test_repository_uses_shared_gateway_and_only_owned_metadata(tmp_path: Path) -> None:
    async def exercise() -> None:
        database = Database(tmp_path / "app.db")
        await database.initialize()
        writer = DatabaseWriter(database)
        await writer.start()
        gateway = AppPersistenceGateway(database, writer)
        repository = ConsensusRepository(gateway)
        assert gateway.engine is database.engine
        assert gateway.sessions is database.sessions
        await repository.initialize()
        async with database.engine.connect() as connection:
            tables = await connection.run_sync(lambda sync: inspect(sync).get_table_names())
        assert set(tables) - {"runs", "run_events"} == {
            "negotiation_responses",
            "selected_options",
            "decision_traces",
        }
        await writer.stop()
        await database.dispose()

    asyncio.run(exercise())


def test_public_service_factory_hides_repository_construction(tmp_path: Path) -> None:
    from app.modules.consensus_selection import create_consensus_service

    async def exercise() -> None:
        database = Database(tmp_path / "app.db")
        await database.initialize()
        writer = DatabaseWriter(database)
        await writer.start()
        service = await create_consensus_service(
            AppPersistenceGateway(database, writer)
        )
        assert await service.read_bundle("missing-run") is None
        async with database.engine.connect() as connection:
            tables = await connection.run_sync(lambda sync: inspect(sync).get_table_names())
        assert set(tables) - {"runs", "run_events"} == {
            "negotiation_responses",
            "selected_options",
            "decision_traces",
        }
        await writer.stop()
        await database.dispose()

    asyncio.run(exercise())
