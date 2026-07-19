import asyncio
from pathlib import Path

import pytest
from sqlalchemy import text


def test_gateway_shares_infrastructure_and_single_writer(tmp_path: Path) -> None:
    from app.modules.run_api_frontend.persistence import Database
    from app.modules.run_api_frontend.service import AppPersistenceGateway, RunService
    from app.modules.run_api_frontend.writer import DatabaseWriter
    from app.modules.scenario_data import ScenarioService

    scenarios = Path(__file__).resolve().parents[3] / "server" / "data" / "scenarios"

    async def exercise() -> None:
        database = Database(tmp_path / "app.db")
        writer = DatabaseWriter(database)
        service = RunService(ScenarioService(scenarios), database, writer)
        gateway = service.persistence

        assert isinstance(gateway, AppPersistenceGateway)
        assert gateway.engine is database.engine
        assert gateway.sessions is database.sessions
        assert not hasattr(gateway, "runs")
        assert not hasattr(gateway, "run_events")

        await service.start()

        async def broken(session):
            await session.execute(text("CREATE TABLE rolled_back (id INTEGER)"))
            raise RuntimeError("force rollback")

        with pytest.raises(RuntimeError, match="force rollback"):
            await gateway.submit(broken)

        async def succeeds(session):
            return (await session.execute(text("SELECT 7"))).scalar_one()

        assert await gateway.submit(succeeds) == 7
        await service.stop()
        await database.dispose()

    asyncio.run(exercise())
