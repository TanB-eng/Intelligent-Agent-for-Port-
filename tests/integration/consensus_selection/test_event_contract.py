import asyncio
from pathlib import Path

from app.modules.run_api_frontend.persistence import Database
from app.modules.run_api_frontend.writer import DatabaseWriter, RunEventWriter

from factories import snapshot


def test_consensus_events_use_committed_run_event_writer_sequence(tmp_path: Path) -> None:
    async def exercise() -> None:
        frozen = snapshot()
        database = Database(tmp_path / "app.db")
        await database.initialize()
        writer = DatabaseWriter(database)
        await writer.start()
        await writer.create_run(
            run_id="run-1",
            scenario_id=frozen.scenario_id,
            strategy="multi_agent",
            snapshot_json=frozen.model_dump(mode="json"),
            snapshot_hash=frozen.snapshot_hash,
            created_at="2026-07-20T00:00:00Z",
        )
        events = RunEventWriter(writer)
        written = []
        for event_type in (
            "responses_collected",
            "option_selected",
            "replay_passed",
            "report_finalized",
        ):
            written.append(
                await events.append(
                    "run-1",
                    "consensus_selection",
                    event_type,
                    "单轮共识事件",
                    {"event_type": event_type},
                )
            )
        assert tuple(item.seq for item in written) == (1, 2, 3, 4)
        await writer.stop()
        await database.dispose()

    asyncio.run(exercise())
