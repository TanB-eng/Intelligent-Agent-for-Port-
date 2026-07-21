from .models import (
    CHECKPOINT_NAMESPACE,
    GRAPH_VERSION,
    ResumeRunResponse,
)


class RunNotResumableError(RuntimeError):
    code = "RUN_NOT_RESUMABLE"

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


class StartupRecoveryCoordinator:
    def __init__(self, runs) -> None:
        self._runs = runs

    async def scan(self) -> None:
        for status in ("queued", "running"):
            page = await self._runs.list_runs(status=status)
            for run in page.items:
                event_seq = await self._runs.events.current_seq(run.run_id)
                await self._runs.pause_interrupted(
                    run.run_id,
                    stage=run.stage,
                    expected_last_event_seq=event_seq,
                    reason="process_restarted",
                )


class ResumeCoordinator:
    def __init__(self, runs, checkpoints) -> None:
        self._runs = runs
        self._checkpoints = checkpoints

    async def resume(self, run_id: str) -> ResumeRunResponse:
        detail = await self._runs.get_run(run_id)
        if detail.status != "paused":
            raise RunNotResumableError("checkpoint_incompatible")
        await self._checkpoints.start()
        state = await self._checkpoints.get(
            run_id, CHECKPOINT_NAMESPACE, GRAPH_VERSION
        )
        if state is None:
            raise RunNotResumableError("checkpoint_missing")
        if state.graph_version != GRAPH_VERSION:
            raise RunNotResumableError("checkpoint_incompatible")
        current_seq = await self._runs.events.current_seq(run_id)
        if current_seq != state.last_completed_event_seq:
            raise RunNotResumableError("event_cursor_mismatch")
        await self._runs.queue_resume(
            run_id,
            expected_last_event_seq=state.last_completed_event_seq,
        )
        return ResumeRunResponse(
            run_id=run_id,
            resume_from_stage=state.next_stage,
            last_completed_event_seq=state.last_completed_event_seq,
        )
