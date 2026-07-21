import asyncio
from types import SimpleNamespace


def _state(*, version="reliability-1", event_seq=4):
    from app.modules.reliability.models import ReliabilityRunState

    return ReliabilityRunState(
        run_id="run-1",
        checkpoint_namespace="reliability",
        graph_version=version,
        next_stage="round_2_candidates",
        completed_stages=("round_1_complete",),
        last_completed_event_seq=event_seq,
        elapsed_run_ms=100,
        elapsed_model_ms=50,
        extra_transport_retry_count=0,
    )


def test_startup_scan_pauses_only_queued_and_running_without_execution() -> None:
    from app.modules.reliability.recovery import StartupRecoveryCoordinator

    class Runs:
        def __init__(self):
            self.paused = []

        async def list_runs(self, *, status, **kwargs):
            values = {
                "queued": (SimpleNamespace(run_id="run-q", stage="collect_proposals"),),
                "running": (SimpleNamespace(run_id="run-r", stage="round_1_complete"),),
            }
            return SimpleNamespace(items=values[status])

        async def pause_interrupted(self, run_id, **kwargs):
            self.paused.append((run_id, kwargs))

        class events:
            @staticmethod
            async def current_seq(run_id):
                return 2 if run_id == "run-q" else 5

    runs = Runs()
    asyncio.run(StartupRecoveryCoordinator(runs).scan())
    assert runs.paused == [
        (
            "run-q",
            {
                "stage": "collect_proposals",
                "expected_last_event_seq": 2,
                "reason": "process_restarted",
            },
        ),
        (
            "run-r",
            {
                "stage": "round_1_complete",
                "expected_last_event_seq": 5,
                "reason": "process_restarted",
            },
        ),
    ]


def test_resume_coordinator_validates_before_queueing() -> None:
    from app.modules.reliability.recovery import ResumeCoordinator, RunNotResumableError

    class Runs:
        def __init__(self, status="paused", current_seq=4):
            self.status = status
            self.current_seq = current_seq
            self.queued = []

        async def get_run(self, run_id):
            return SimpleNamespace(status=self.status)

        async def queue_resume(self, run_id, *, expected_last_event_seq):
            self.queued.append((run_id, expected_last_event_seq))

        class events:
            pass

    async def exercise():
        runs = Runs()
        runs.events.current_seq = lambda run_id: _async_value(4)
        checkpoints = Checkpoints(_state())
        response = await ResumeCoordinator(runs, checkpoints).resume("run-1")
        assert response.status == "queued"
        assert runs.queued == [("run-1", 4)]

        runs = Runs(status="completed")
        runs.events.current_seq = lambda run_id: _async_value(4)
        try:
            await ResumeCoordinator(runs, checkpoints).resume("run-1")
        except RunNotResumableError as error:
            assert error.reason == "checkpoint_incompatible"
        else:
            raise AssertionError("terminal run resumed")

        runs = Runs(current_seq=5)
        runs.events.current_seq = lambda run_id: _async_value(5)
        try:
            await ResumeCoordinator(runs, checkpoints).resume("run-1")
        except RunNotResumableError as error:
            assert error.reason == "event_cursor_mismatch"
        else:
            raise AssertionError("mismatched cursor resumed")
        assert runs.queued == []

    asyncio.run(exercise())


def test_corrupt_checkpoint_is_not_masked_or_queued() -> None:
    from app.modules.reliability.recovery import ResumeCoordinator

    class Runs:
        queued = []

        async def get_run(self, run_id):
            return SimpleNamespace(status="paused")

        async def queue_resume(self, *args, **kwargs):
            self.queued.append(args)

        class events:
            @staticmethod
            async def current_seq(run_id):
                return 4

    class Corrupt:
        async def start(self):
            pass

        async def get(self, *args):
            raise ValueError("corrupt checkpoint")

    runs = Runs()
    try:
        asyncio.run(ResumeCoordinator(runs, Corrupt()).resume("run-1"))
    except ValueError as error:
        assert "corrupt" in str(error)
    else:
        raise AssertionError("corrupt checkpoint was masked")
    assert runs.queued == []


async def _async_value(value):
    return value


class Checkpoints:
    def __init__(self, state):
        self.state = state

    async def start(self):
        pass

    async def get(self, *args):
        return self.state
