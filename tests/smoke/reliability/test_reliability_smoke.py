import asyncio
from datetime import datetime, timezone
from types import SimpleNamespace


def test_committed_sse_reconnect_and_paused_resume_use_public_cursors() -> None:
    from app.modules.reliability.models import ReliabilityRunState
    from app.modules.reliability.recovery import ResumeCoordinator
    from app.modules.reliability.sse import SseBroker
    from app.modules.run_api_frontend import RunEvent

    event = RunEvent(
        run_id="run-1", seq=2, stage="round_1_complete", event_type="progress",
        summary="committed", payload={}, created_at=datetime.now(timezone.utc),
    )

    class Runs:
        queued = []

        async def get_run(self, run_id):
            return SimpleNamespace(status="paused")

        async def queue_resume(self, run_id, *, expected_last_event_seq):
            self.queued.append((run_id, expected_last_event_seq))

        class events:
            @staticmethod
            async def list_after(run_id, seq):
                return (event,) if seq < 2 else ()

            @staticmethod
            async def current_seq(run_id):
                return 2

            @staticmethod
            def subscribe(run_id):
                return asyncio.Queue()

            @staticmethod
            def unsubscribe(run_id, subscriber):
                pass

    state = ReliabilityRunState(
        run_id="run-1", checkpoint_namespace="reliability",
        graph_version="reliability-1", next_stage="round_2_candidates",
        completed_stages=("round_1_complete",), last_completed_event_seq=2,
        elapsed_run_ms=100, elapsed_model_ms=50, extra_transport_retry_count=0,
    )

    class Checkpoints:
        async def start(self): pass
        async def get(self, *args): return state

    async def exercise():
        stream = SseBroker(Runs()).stream("run-1", 1)
        frame = await anext(stream)
        await stream.aclose()
        response = await ResumeCoordinator(Runs(), Checkpoints()).resume("run-1")
        return frame, response

    frame, response = asyncio.run(exercise())
    assert frame.startswith("id: 2\nevent: run_event")
    assert response.status == "queued"
    assert Runs.queued == [("run-1", 2)]


def test_budget_retry_and_historical_replay_truth_boundaries() -> None:
    import httpx

    from app.modules.reliability.budget import BudgetController
    from app.modules.reliability.model_client import (
        ModelUnavailableError,
        ReliableStructuredModelClient,
        RunAttemptController,
    )
    from app.core.model_client import StructuredModelRequest

    assert BudgetController().decide(55_000, has_candidates=True) == "fallback"
    assert BudgetController().decide(55_000, has_candidates=False) == "pause_soft"
    assert BudgetController().decide(85_000, has_candidates=True) == "pause_hard"
    assert BudgetController.hard_pause(has_compatible_replay=False).replay_available is False
    assert BudgetController.hard_pause(has_compatible_replay=True).replay_available is True

    class Client:
        calls = 0
        async def complete(self, request):
            self.calls += 1
            raise httpx.ReadTimeout("exhausted")

    request = StructuredModelRequest(
        purpose="proposal_port", prompt_version="v1", input_payload={},
        output_schema_name="Proposal", max_output_tokens=100,
    )
    client = Client()
    controller = RunAttemptController(clock=lambda: 0.0, extra_transport_retry_count=2)
    try:
        asyncio.run(ReliableStructuredModelClient(client, controller).complete(request))
    except ModelUnavailableError:
        pass
    else:
        raise AssertionError("exhausted retry ledger was ignored")
    assert client.calls == 1
