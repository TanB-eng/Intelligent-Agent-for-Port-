import asyncio
import os
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace


def test_restart_loads_committed_cursor_and_skips_completed_runtime_work(tmp_path) -> None:
    from app.modules.concessions_fallback import GraphResumeCursor
    from app.modules.reliability import CheckpointAdapter, ReliabilityRunner

    calls = []

    class Runtime:
        async def run(self, run_id, snapshot, *, stage_hook, resume_cursor):
            calls.append(resume_cursor.completed_stages if resume_cursor else ())
            if resume_cursor is None:
                await stage_hook(
                    GraphResumeCursor(
                        run_id=run_id,
                        round_index=1,
                        completed_stages=("round_1_candidates",),
                        event_seq=2,
                        first_candidate_set_id="set-1",
                    )
                )
                raise SystemExit("simulated process interruption")
            return SimpleNamespace(result="continued", selection_mode="consensus")

        async def read_bundle(self, run_id):
            return {}

    async def exercise():
        adapter = CheckpointAdapter(tmp_path / "checkpoints.db")
        first = ReliabilityRunner(
            checkpoint_adapter=adapter,
            runtime_factory=lambda client: Runtime(),
            model_client=object(),
            clock=lambda: 0.0,
        )
        try:
            await first("run-1", object())
        except SystemExit:
            pass
        await adapter.stop()

        resumed_adapter = CheckpointAdapter(tmp_path / "checkpoints.db")
        resumed = ReliabilityRunner(
            checkpoint_adapter=resumed_adapter,
            runtime_factory=lambda client: Runtime(),
            model_client=object(),
            clock=lambda: 0.0,
        )
        result = await resumed("run-1", object())
        await resumed_adapter.stop()
        return result

    result = asyncio.run(exercise())
    assert result.result == "continued"
    assert calls == [(), ("round_1_candidates",)]


def test_subprocess_exit_leaves_committed_checkpoint_for_next_process(tmp_path) -> None:
    checkpoint_path = tmp_path / "checkpoints.db"
    server_root = Path(__file__).resolve().parents[3] / "server"
    script = """
import asyncio, os
from pathlib import Path
from app.modules.concessions_fallback import GraphResumeCursor
from app.modules.consensus_selection import SingleRoundResult
from app.modules.reliability import CheckpointAdapter, ReliabilityRunState

async def main():
    adapter = CheckpointAdapter(Path(os.environ['CHECKPOINT_PATH']))
    await adapter.start()
    first = SingleRoundResult(
        run_id='run-1', candidate_set_id='set-1', status='no_consensus',
        response_ids=(), consensus_set_option_ids=(), selected_option=None,
        event_seq_start=2,
    )
    cursor = GraphResumeCursor(
        run_id='run-1', round_index=1,
        completed_stages=('round_1_candidates', 'round_1_complete'), event_seq=2,
        first_candidate_set_id='set-1', first_round_result=first,
    )
    await adapter.put(ReliabilityRunState(
        run_id='run-1', checkpoint_namespace='reliability',
        graph_version='reliability-1', next_stage='concessions_generated',
        completed_stages=cursor.completed_stages,
        last_completed_event_seq=2, elapsed_run_ms=10,
        elapsed_model_ms=0, extra_transport_retry_count=0,
        graph_cursor=cursor,
    ))
    os._exit(17)

asyncio.run(main())
"""
    environment = {
        **os.environ,
        "PYTHONPATH": str(server_root),
        "CHECKPOINT_PATH": str(checkpoint_path),
    }
    completed = subprocess.run(
        [sys.executable, "-c", script],
        env=environment,
        check=False,
        capture_output=True,
        text=True,
    )
    assert completed.returncode == 17

    from app.modules.reliability import CheckpointAdapter

    async def load():
        adapter = CheckpointAdapter(checkpoint_path)
        await adapter.start()
        state = await adapter.get("run-1", "reliability", "reliability-1")
        await adapter.stop()
        return state

    state = asyncio.run(load())
    assert state.graph_cursor.completed_stages == (
        "round_1_candidates",
        "round_1_complete",
    )
    assert state.last_completed_event_seq == 2
