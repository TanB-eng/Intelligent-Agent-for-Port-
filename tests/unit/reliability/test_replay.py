import asyncio
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace


def test_replay_loader_selects_latest_compatible_source_and_is_read_only() -> None:
    from app.modules.run_api_frontend import RunDetail
    from app.modules.reliability.replay import ReplayLoader

    now = datetime.now(timezone.utc)
    requested = SimpleNamespace(
        run_id="run-requested",
        scenario_id="competition-main",
        strategy="multi_agent",
        graph_version="reliability-1",
    )
    old = SimpleNamespace(
        run_id="run-old", updated_at=now - timedelta(seconds=1)
    )
    latest = SimpleNamespace(run_id="run-latest", updated_at=now)
    source = RunDetail.model_construct(
        run_id="run-latest",
        scenario_id="competition-main",
        strategy="multi_agent",
        graph_version="reliability-1",
        replay_mode=False,
    )

    class Runs:
        writes = 0

        async def get_run(self, run_id):
            return requested if run_id == "run-requested" else source

        async def list_runs(self, *, status):
            assert status == "completed"
            return SimpleNamespace(items=(old, latest))

        class events:
            @staticmethod
            async def list_after(run_id, seq):
                return ()

    bundle = asyncio.run(ReplayLoader(Runs()).load("run-requested"))
    assert bundle.mode == "historical_replay"
    assert bundle.source_run_id == "run-latest"
    assert bundle.run.replay_mode is True
    assert Runs.writes == 0


def test_replay_loader_rejects_missing_compatible_source() -> None:
    import pytest

    from app.modules.reliability.replay import ReplayLoader, ReplayNotFoundError

    class Runs:
        async def get_run(self, run_id):
            return SimpleNamespace(
                run_id=run_id,
                scenario_id="competition-main",
                strategy="multi_agent",
                graph_version="reliability-1",
            )

        async def list_runs(self, *, status):
            return SimpleNamespace(items=())

    with pytest.raises(ReplayNotFoundError):
        asyncio.run(ReplayLoader(Runs()).load("run-1"))
