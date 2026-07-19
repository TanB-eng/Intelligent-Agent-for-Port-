import asyncio
from pathlib import Path

from pipeline_fixture import run_pipeline


def test_real_engine_shared_database_pipeline(tmp_path: Path) -> None:
    async def exercise() -> None:
        database, writer, reference, candidate_set, workspace, detail = (
            await run_pipeline(tmp_path / "app.db")
        )
        assert tuple(reference.proposals_by_role) == (
            "port",
            "carrier",
            "cargo_owner",
        )
        assert workspace is not None
        assert workspace.candidate_set == candidate_set
        assert len(workspace.proposals) == 3
        assert len(workspace.conflicts) >= 1
        assert 2 <= len(workspace.comparison_items) <= 6
        assert all(item.option.result.feasible for item in workspace.comparison_items)
        assert all(item.option.plan == item.option.result.plan for item in workspace.comparison_items)
        assert detail.last_event_seq == 2
        await writer.stop()
        await database.dispose()

    asyncio.run(exercise())
