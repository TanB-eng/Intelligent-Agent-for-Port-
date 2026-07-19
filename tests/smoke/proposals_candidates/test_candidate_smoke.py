import asyncio
from pathlib import Path

from pipeline_fixture import run_pipeline


def test_proposal_conflict_candidate_smoke(tmp_path: Path) -> None:
    async def exercise() -> None:
        database, writer, _, candidate_set, workspace, _ = await run_pipeline(
            tmp_path / "app.db"
        )
        assert workspace is not None
        assert workspace.conflicts
        assert len(candidate_set.options) >= 2
        assert all(option.result.feasible for option in candidate_set.options)
        await writer.stop()
        await database.dispose()

    asyncio.run(exercise())
