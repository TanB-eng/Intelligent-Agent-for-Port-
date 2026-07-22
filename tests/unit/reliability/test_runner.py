import asyncio
import inspect
from pathlib import Path
from types import SimpleNamespace


class Checkpoints:
    def __init__(self, state=None):
        self.state = state
        self.puts = []

    async def start(self):
        pass

    async def get(self, *args):
        return self.state

    async def put(self, state):
        self.state = state
        self.puts.append(state)


def test_priority8_registration_uses_complete_runner_and_reader() -> None:
    from app.modules.reliability.runner import register_reliability_provider

    calls = []

    class Service:
        def register_strategy_executor(self, *args, **kwargs):
            calls.append((args, kwargs))

    runner = object()
    register_reliability_provider(Service(), runner)
    assert calls == [
        (
            ("multi_agent", runner, runner),
            {"priority": 8, "owner_module": "module-08-reliability"},
        )
    ]


def test_module03_selects_priority8_in_every_registration_order_and_rejects_ties() -> None:
    import itertools

    import pytest

    from app.modules.run_api_frontend.service import RunService

    providers = ((5, "module-05"), (6, "module-06"), (8, "module-08"))
    for order in itertools.permutations(providers):
        service = RunService.__new__(RunService)
        service._strategy_providers = {}
        service._strategy_executors = {}
        service._coordination_readers = {}
        executors = {}
        for priority, owner in order:
            executors[priority] = object()
            service.register_strategy_executor(
                "multi_agent",
                executors[priority],
                executors[priority],
                priority=priority,
                owner_module=owner,
            )
        assert service._strategy_executors["multi_agent"] is executors[8]
        with pytest.raises(ValueError, match="priority already registered"):
            service.register_strategy_executor(
                "multi_agent", object(), object(), priority=8, owner_module="duplicate"
            )


def test_reliability_runner_checkpoints_complete_module06_graph_and_composes_read_bundle() -> None:
    from app.core.model_client import StructuredModelResponse
    from app.modules.concessions_fallback import GraphResumeCursor
    from app.modules.reliability.runner import ReliabilityRunner

    terminal = SimpleNamespace(result="business-result", selection_mode="consensus")

    class Runtime:
        def __init__(self):
            self.calls = []

        async def run(self, run_id, snapshot, *, stage_hook, resume_cursor):
            self.calls.append((run_id, snapshot, resume_cursor))
            await stage_hook(
                GraphResumeCursor(
                    run_id=run_id,
                    round_index=1,
                    completed_stages=("round_1_candidates",),
                    event_seq=3,
                    first_candidate_set_id="set-1",
                )
            )
            return terminal

        async def read_bundle(self, run_id):
            return {"two_round_coordination_result": {"status": "selected"}}

    runtime = Runtime()
    checkpoints = Checkpoints()
    client = SimpleNamespace(
        complete=lambda request: StructuredModelResponse(
            json_payload={},
            configured_model="model",
            actual_model_version="model-v1",
            input_tokens=0,
            output_tokens=0,
            elapsed_ms=0,
        )
    )
    runner = ReliabilityRunner(
        checkpoint_adapter=checkpoints,
        runtime_factory=lambda reliable_client: runtime,
        model_client=client,
        clock=lambda: 0.0,
    )

    result = asyncio.run(runner("run-1", object()))
    bundle = asyncio.run(runner.read_bundle("run-1"))
    assert result is terminal
    assert runtime.calls[0][0] == "run-1"
    assert len(checkpoints.puts) == 1
    assert checkpoints.puts[0].last_completed_event_seq == 3
    assert bundle["two_round_coordination_result"] == {"status": "selected"}
    assert bundle["reliability_stage"] == "round_1_candidates"
    assert bundle["graph_version"] == "reliability-1"


def test_reliability_runner_forwards_evaluation_context_through_shared_execution() -> None:
    from app.modules.concessions_fallback import GraphResumeCursor
    from app.modules.reliability.runner import ReliabilityRunner

    terminal = object()
    reference = object()
    snapshot = object()

    class Runtime:
        def __init__(self):
            self.calls = []

        async def run(self, run_id, frozen, **kwargs):
            self.calls.append((run_id, frozen, kwargs))
            await kwargs["stage_hook"](
                GraphResumeCursor(
                    run_id=run_id,
                    round_index=1,
                    completed_stages=("round_1_candidates",),
                    event_seq=4,
                    first_candidate_set_id="set-1",
                )
            )
            return terminal

    runtime = Runtime()
    checkpoints = Checkpoints()
    runner = ReliabilityRunner(
        checkpoint_adapter=checkpoints,
        runtime_factory=lambda reliable_client: runtime,
        model_client=object(),
        clock=lambda: 0.0,
    )

    result = asyncio.run(
        runner.run_evaluation("run-1", snapshot, reference, repeat_index=2)
    )

    assert result is terminal
    assert runtime.calls[0][0:2] == ("run-1", snapshot)
    assert runtime.calls[0][2]["reference"] is reference
    assert runtime.calls[0][2]["repeat_index"] == 2
    assert runtime.calls[0][2]["resume_cursor"] is None
    assert checkpoints.puts[0].last_completed_event_seq == 4


def test_reliability_evaluation_entry_preserves_legacy_signature_and_router_boundary() -> None:
    from app.modules.reliability.runner import ReliabilityRunner

    assert tuple(inspect.signature(ReliabilityRunner.__call__).parameters) == (
        "self",
        "run_id",
        "snapshot",
    )
    source = (
        Path(__file__).resolve().parents[3]
        / "server/app/modules/reliability/runner.py"
    ).read_text(encoding="utf-8")
    assert "from .router" not in source
    assert "router._runner" not in source
