from typing import Callable

from app.modules.concessions_fallback import GraphResumeCursor

from .budget import ActiveTimeBudget
from .model_client import ReliableStructuredModelClient, RunAttemptController
from .models import CHECKPOINT_NAMESPACE, GRAPH_VERSION, ReliabilityRunState


class ReliabilityRunner:
    def __init__(
        self,
        *,
        checkpoint_adapter,
        runtime_factory: Callable,
        model_client,
        clock,
    ) -> None:
        self._checkpoints = checkpoint_adapter
        self._runtime_factory = runtime_factory
        self._model_client = model_client
        self._clock = clock
        self._runtimes = {}

    async def __call__(self, run_id, snapshot):
        return await self._run(run_id, snapshot)

    async def run_evaluation(self, run_id, snapshot, reference, repeat_index):
        return await self._run(
            run_id,
            snapshot,
            evaluation_context=(reference, repeat_index),
        )

    async def _run(self, run_id, snapshot, *, evaluation_context=None):
        await self._checkpoints.start()
        restored = await self._checkpoints.get(
            run_id, CHECKPOINT_NAMESPACE, GRAPH_VERSION
        )
        attempts = RunAttemptController(
            clock=self._clock,
            extra_transport_retry_count=(
                restored.extra_transport_retry_count if restored else 0
            ),
        )
        budget = ActiveTimeBudget(
            clock=self._clock,
            restored_elapsed_ms=restored.elapsed_run_ms if restored else 0,
        )
        budget.resume()
        runtime = self._runtime_factory(
            ReliableStructuredModelClient(self._model_client, attempts)
        )
        self._runtimes[run_id] = runtime

        async def checkpoint(cursor: GraphResumeCursor) -> None:
            budget.pause()
            state = ReliabilityRunState(
                run_id=run_id,
                checkpoint_namespace=CHECKPOINT_NAMESPACE,
                graph_version=GRAPH_VERSION,
                next_stage=_next_stage(cursor.completed_stages[-1]),
                completed_stages=cursor.completed_stages,
                last_completed_event_seq=cursor.event_seq,
                elapsed_run_ms=budget.elapsed_ms,
                elapsed_model_ms=sum(item.elapsed_ms for item in attempts.audits),
                extra_transport_retry_count=attempts.extra_transport_retry_count,
                model_calls=tuple(attempts.audits),
                graph_cursor=cursor,
            )
            await self._checkpoints.put(state)
            budget.resume()

        resume_cursor = restored.graph_cursor if restored else None
        runtime_options = {
            "stage_hook": checkpoint,
            "resume_cursor": resume_cursor,
        }
        if evaluation_context is not None:
            reference, repeat_index = evaluation_context
            runtime_options.update(
                reference=reference,
                repeat_index=repeat_index,
            )
        return await runtime.run(run_id, snapshot, **runtime_options)

    async def read_bundle(self, run_id: str):
        await self._checkpoints.start()
        state = await self._checkpoints.get(
            run_id, CHECKPOINT_NAMESPACE, GRAPH_VERSION
        )
        runtime = self._runtimes.get(run_id)
        base = await runtime.read_bundle(run_id) if runtime is not None else None
        if state is None:
            return base
        return {
            **(base or {}),
            "reliability_stage": state.completed_stages[-1]
            if state.completed_stages
            else None,
            "last_completed_event_seq": state.last_completed_event_seq,
            "elapsed_run_ms": state.elapsed_run_ms,
            "elapsed_model_ms": state.elapsed_model_ms,
            "model_call_count": state.model_call_count,
            "extra_transport_retry_count": state.extra_transport_retry_count,
            "soft_budget_triggered": state.soft_budget_triggered,
            "hard_budget_triggered": state.hard_budget_triggered,
            "degradation_reason": state.degradation_reason,
            "replay_available": state.replay_available,
            "graph_version": state.graph_version,
            "model_calls": tuple(item.model_dump(mode="json") for item in state.model_calls),
        }


def register_reliability_provider(run_service, runner: ReliabilityRunner) -> None:
    run_service.register_strategy_executor(
        "multi_agent",
        runner,
        runner,
        priority=8,
        owner_module="module-08-reliability",
    )


def _next_stage(stage: str) -> str:
    stages = (
        "round_1_candidates",
        "round_1_complete",
        "concessions_generated",
        "concessions_applied",
        "round_2_candidates",
        "round_2_complete",
    )
    index = stages.index(stage)
    return stages[index + 1] if index + 1 < len(stages) else "finalize_run"
