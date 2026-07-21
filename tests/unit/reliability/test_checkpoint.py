import asyncio
import sqlite3


def _state(run_id: str = "run-1"):
    from app.modules.reliability.models import ReliabilityRunState

    return ReliabilityRunState(
        run_id=run_id,
        checkpoint_namespace="reliability",
        graph_version="reliability-1",
        next_stage="round_2_candidates",
        completed_stages=("round_1_candidates", "round_1_complete"),
        last_completed_event_seq=7,
        elapsed_run_ms=1200,
        elapsed_model_ms=800,
        extra_transport_retry_count=1,
    )


def test_checkpoint_round_trip_is_versioned_and_deterministic(tmp_path) -> None:
    from app.modules.reliability.checkpoint import CheckpointAdapter

    async def exercise() -> None:
        adapter = CheckpointAdapter(tmp_path / "checkpoints.db")
        await adapter.start()
        await adapter.start()
        state = _state()
        await adapter.put(state)
        loaded = await adapter.get("run-1", "reliability", "reliability-1")
        assert loaded == state
        assert loaded.model_dump_json() == state.model_dump_json()
        assert await adapter.get("run-1", "reliability", "reliability-2") is None
        await adapter.stop()
        await adapter.stop()
        with sqlite3.connect(tmp_path / "checkpoints.db") as connection:
            tables = {
                row[0]
                for row in connection.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                )
            }
        assert "checkpoints" in tables
        assert "runs" not in tables and "run_events" not in tables

    asyncio.run(exercise())


def test_checkpoint_adapter_uses_one_connection_for_concurrent_access(tmp_path) -> None:
    from app.modules.reliability.checkpoint import CheckpointAdapter

    async def exercise() -> None:
        adapter = CheckpointAdapter(tmp_path / "checkpoints.db")
        await adapter.start()
        connection = adapter.connection
        await asyncio.gather(*(adapter.put(_state(f"run-{index}")) for index in range(5)))
        loaded = await asyncio.gather(
            *(
                adapter.get(f"run-{index}", "reliability", "reliability-1")
                for index in range(5)
            )
        )
        assert all(item is not None for item in loaded)
        assert adapter.connection is connection
        await adapter.stop()

    asyncio.run(exercise())


def test_checkpoint_adapter_retries_transient_lock_with_a_bound(tmp_path) -> None:
    import aiosqlite

    from app.modules.reliability.checkpoint import CheckpointAdapter

    async def exercise() -> None:
        adapter = CheckpointAdapter(tmp_path / "checkpoints.db")
        await adapter.start()
        saver = adapter._saver
        original = saver.aput
        attempts = 0

        async def locked_twice(*args, **kwargs):
            nonlocal attempts
            attempts += 1
            if attempts < 3:
                raise aiosqlite.OperationalError("database is locked")
            return await original(*args, **kwargs)

        saver.aput = locked_twice
        await adapter.put(_state())
        assert attempts == 3
        await adapter.stop()

    asyncio.run(exercise())
