import asyncio
from pathlib import Path

import pytest
from sqlalchemy import inspect, select, text


def test_schema_has_only_owned_tables_and_sqlite_pragmas(tmp_path: Path) -> None:
    from app.modules.run_api_frontend.persistence import Database

    async def exercise() -> None:
        database = Database(tmp_path / "app.db")
        await database.initialize()
        async with database.engine.connect() as connection:
            tables = await connection.run_sync(lambda sync: inspect(sync).get_table_names())
            journal = (await connection.execute(text("PRAGMA journal_mode"))).scalar_one()
            foreign_keys = (await connection.execute(text("PRAGMA foreign_keys"))).scalar_one()
            indexes = await connection.run_sync(
                lambda sync: inspect(sync).get_indexes("runs")
            )
        assert tables == ["run_events", "runs"]
        assert journal.lower() == "wal"
        assert foreign_keys == 1
        assert any(item["name"] == "uq_runs_active_slot" for item in indexes)
        await database.dispose()

    asyncio.run(exercise())


def test_database_writer_commits_events_and_sequences(tmp_path: Path) -> None:
    from app.modules.run_api_frontend.persistence import Database
    from app.modules.run_api_frontend.writer import DatabaseWriter, RunEventWriter

    async def exercise() -> None:
        database = Database(tmp_path / "app.db")
        await database.initialize()
        writer = DatabaseWriter(database)
        await writer.start()
        await writer.create_run(
            run_id="run-1",
            scenario_id="competition-main",
            strategy="fcfs",
            snapshot_json={"scenario_id": "competition-main"},
            snapshot_hash="a" * 64,
            created_at="2026-07-19T00:00:00Z",
        )
        events = RunEventWriter(writer)
        first = await events.append(
            "run-1", "freeze_snapshot", "snapshot_frozen", "已冻结", {}
        )
        second = await events.append(
            "run-1", "calculate_baseline", "run_started", "已开始", {}
        )
        assert (first.seq, second.seq) == (1, 2)
        with pytest.raises(ValueError):
            await events.append("missing", "stage", "event", "missing", {})
        await writer.stop()
        await database.dispose()

    asyncio.run(exercise())


def test_active_slot_allows_only_one_active_run(tmp_path: Path) -> None:
    from app.modules.run_api_frontend.errors import RunAlreadyActiveError
    from app.modules.run_api_frontend.persistence import Database
    from app.modules.run_api_frontend.writer import DatabaseWriter

    async def exercise() -> None:
        database = Database(tmp_path / "app.db")
        await database.initialize()
        writer = DatabaseWriter(database)
        await writer.start()
        await writer.create_run(
            run_id="run-1",
            scenario_id="competition-main",
            strategy="fcfs",
            snapshot_json={},
            snapshot_hash="a" * 64,
            created_at="2026-07-19T00:00:00Z",
        )
        with pytest.raises(RunAlreadyActiveError):
            await writer.create_run(
                run_id="run-2",
                scenario_id="competition-main",
                strategy="fcfs",
                snapshot_json={},
                snapshot_hash="b" * 64,
                created_at="2026-07-19T00:00:01Z",
            )
        await writer.finish_run("run-1", status="completed", feasible=False)
        await writer.create_run(
            run_id="run-2",
            scenario_id="competition-main",
            strategy="fcfs",
            snapshot_json={},
            snapshot_hash="b" * 64,
            created_at="2026-07-19T00:00:02Z",
        )
        await writer.stop()
        await database.dispose()

    asyncio.run(exercise())


def test_writer_rolls_back_failed_command_and_concurrent_create(tmp_path: Path) -> None:
    from app.modules.run_api_frontend.errors import RunAlreadyActiveError
    from app.modules.run_api_frontend.persistence import Database, RunRow
    from app.modules.run_api_frontend.writer import DatabaseWriter

    async def exercise() -> None:
        database = Database(tmp_path / "app.db")
        await database.initialize()
        writer = DatabaseWriter(database)
        await writer.start()

        async def broken(session):
            session.add(
                RunRow(
                    run_id="rolled-back",
                    scenario_id="competition-main",
                    strategy="fcfs",
                    status="queued",
                    stage="freeze_snapshot",
                    degraded=False,
                    active_slot=1,
                    snapshot_json={},
                    snapshot_hash="a" * 64,
                    replay_mode=False,
                    created_at="2026-07-19T00:00:00Z",
                    updated_at="2026-07-19T00:00:00Z",
                )
            )
            await session.flush()
            raise RuntimeError("force rollback")

        with pytest.raises(RuntimeError, match="force rollback"):
            await writer.submit(broken)
        async with database.sessions() as session:
            assert await session.scalar(
                select(RunRow).where(RunRow.run_id == "rolled-back")
            ) is None

        async def create(run_id: str) -> str:
            try:
                await writer.create_run(
                    run_id=run_id,
                    scenario_id="competition-main",
                    strategy="fcfs",
                    snapshot_json={},
                    snapshot_hash="b" * 64,
                    created_at="2026-07-19T00:00:01Z",
                )
                return "created"
            except RunAlreadyActiveError:
                return "conflict"

        assert sorted(await asyncio.gather(create("run-1"), create("run-2"))) == [
            "conflict",
            "created",
        ]
        await writer.stop()
        await database.dispose()

    asyncio.run(exercise())
