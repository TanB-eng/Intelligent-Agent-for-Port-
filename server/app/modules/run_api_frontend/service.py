import asyncio
from collections.abc import Awaitable, Callable
from datetime import datetime, timezone
from typing import Any, Protocol, TypeVar
from uuid import uuid4

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from app.core.contracts import ApiErrorBody
from app.modules.deterministic_engine import build_fcfs_policy, build_schedule, simulate
from app.modules.scenario_data import ScenarioDataError, ScenarioService, ScenarioSnapshot

from .errors import RunNotFoundError, RunValidationError
from .models import (
    AllowedOverrideRanges,
    CreateRunRequest,
    CreateRunResponse,
    EntitySetOverrideRange,
    IntegerOverrideRange,
    RunDetail,
    RunListResponse,
    ScenarioListResponse,
    ScenarioTemplateView,
    StrategyExecutionResult,
)
from .persistence import Database, RunEventRow, RunRow
from .read_models import read_run, read_runs
from .runner import RunWorker
from .writer import DatabaseWriter, RunEventWriter


T = TypeVar("T")


class StrategyExecutor(Protocol):
    async def __call__(
        self, run_id: str, snapshot
    ) -> StrategyExecutionResult: ...


class CoordinationReader(Protocol):
    async def read_bundle(self, run_id: str) -> dict[str, Any] | None: ...


class AppPersistenceGateway:
    def __init__(self, database: Database, writer: DatabaseWriter) -> None:
        self._database = database
        self._writer = writer

    @property
    def engine(self) -> AsyncEngine:
        return self._database.engine

    @property
    def sessions(self) -> async_sessionmaker[AsyncSession]:
        return self._database.sessions

    async def submit(
        self,
        command: Callable[[AsyncSession], Awaitable[T]],
    ) -> T:
        return await self._writer.submit(command)


class EvaluationRunPort:
    def __init__(self, service: "RunService") -> None:
        self._service = service

    async def create(
        self,
        *,
        run_id: str,
        strategy: str,
        snapshot: ScenarioSnapshot,
        reference_preference_set_id: str | None = None,
    ) -> CreateRunResponse:
        if strategy not in {"fcfs", "single_agent", "multi_agent"}:
            raise RunValidationError("评测策略非法")
        now = _utc_now()
        await self._service.writer.create_run(
            run_id=run_id,
            scenario_id=snapshot.scenario_id,
            strategy=strategy,
            reference_preference_set_id=reference_preference_set_id,
            snapshot_json=snapshot.model_dump(mode="json"),
            snapshot_hash=snapshot.snapshot_hash,
            created_at=now,
            active_slot=None,
        )
        await self._service.events.append(
            run_id,
            "freeze_snapshot",
            "snapshot_frozen",
            "评测场景快照已冻结",
            {"snapshot_hash": snapshot.snapshot_hash},
        )
        return CreateRunResponse(
            run_id=run_id,
            snapshot_hash=snapshot.snapshot_hash,
            created_at=datetime.fromisoformat(now.replace("Z", "+00:00")),
        )

    async def mark_running(self, run_id: str) -> None:
        await self._service.writer.set_running(run_id, _utc_now())
        detail = await self._service.get_run(run_id)
        await self._service.events.append(
            run_id,
            "calculate_baseline" if detail.strategy == "fcfs" else "collect_proposals",
            "run_started",
            "本地评测运行已开始",
            {},
        )

    async def bind_reference_preference_set(
        self, run_id: str, reference_preference_set_id: str
    ) -> None:
        await self._service.writer.bind_reference_preference_set(
            run_id, reference_preference_set_id
        )

    async def complete(self, run_id: str, result, selection_mode: str | None) -> None:
        await self._service.writer.finish_run_with_event(
            run_id,
            status="completed",
            feasible=result.feasible,
            result_json=result.model_dump(mode="json"),
            selection_mode=selection_mode,
            event_type="run_completed",
            summary="本地评测运行已完成",
            payload={"feasible": result.feasible, "metrics_hash": result.metrics_hash},
            updated_at=_utc_now(),
        )

    async def fail(self, run_id: str, failure: ApiErrorBody) -> None:
        await self._service.writer.finish_run_with_event(
            run_id,
            status="failed",
            feasible=None,
            failure_json=failure.model_dump(mode="json"),
            event_type="run_failed",
            summary="本地评测运行失败",
            payload={"trace_id": failure.trace_id},
            updated_at=_utc_now(),
        )


class RunService:
    def __init__(
        self,
        scenarios: ScenarioService,
        database: Database,
        writer: DatabaseWriter,
    ) -> None:
        self.scenarios = scenarios
        self.database = database
        self.writer = writer
        self.persistence = AppPersistenceGateway(database, writer)
        self.events = RunEventWriter(writer)
        self.evaluation = EvaluationRunPort(self)
        self._strategy_executors: dict[str, StrategyExecutor] = {}
        self._coordination_readers: dict[str, CoordinationReader] = {}
        self._strategy_providers: dict[
            str, dict[int, tuple[str, StrategyExecutor, CoordinationReader]]
        ] = {}
        self.worker = RunWorker(self._execute)

    def register_strategy_executor(
        self,
        strategy: str,
        executor: StrategyExecutor,
        reader: CoordinationReader,
        *,
        priority: int = 0,
        owner_module: str = "legacy",
    ) -> None:
        if strategy not in {"single_agent", "multi_agent"}:
            raise ValueError("only agent strategy extensions are supported")
        providers = self._strategy_providers.setdefault(strategy, {})
        if priority in providers:
            raise ValueError(
                f"strategy provider priority already registered: {strategy}/{priority}"
            )
        providers[priority] = (owner_module, executor, reader)
        selected_priority = max(providers)
        _, selected_executor, selected_reader = providers[selected_priority]
        self._strategy_executors[strategy] = selected_executor
        self._coordination_readers[strategy] = selected_reader

    async def start(self) -> None:
        await self.database.initialize()
        await self.writer.start()
        await self.worker.start()

    async def stop(self) -> None:
        await self.worker.stop()
        await self.writer.stop()

    def list_scenarios(self) -> ScenarioListResponse:
        items = self.scenarios.list_scenarios()
        return ScenarioListResponse(items=items, total=len(items))

    def get_scenario_template(self, scenario_id: str) -> ScenarioTemplateView:
        snapshot = self.scenarios.get_scenario(scenario_id)
        summary = next(
            item for item in self.scenarios.list_scenarios() if item.scenario_id == scenario_id
        )
        ranges = AllowedOverrideRanges(
            closure_minutes=IntegerOverrideRange(
                minimum=0,
                maximum=1440,
                default=summary.default_closure_minutes,
            ),
            closed_berth_ids=EntitySetOverrideRange(
                allowed_values=tuple(berth.berth_id for berth in snapshot.berths),
                default=snapshot.overrides.closed_berth_ids,
            ),
            available_crane_count=IntegerOverrideRange(
                minimum=1,
                maximum=max(interval.capacity for interval in snapshot.crane_capacity_calendar),
                default=snapshot.overrides.available_crane_count or summary.crane_capacity,
            ),
        )
        return ScenarioTemplateView.from_snapshot(snapshot, ranges)

    async def create_run(self, request: CreateRunRequest) -> CreateRunResponse:
        if request.strategy != "fcfs" and request.strategy not in self._strategy_executors:
            raise RunValidationError(
                "当前阶段不支持该策略",
                {
                    "field": "strategy",
                    "supported_values": ["fcfs", *sorted(self._strategy_executors)],
                },
            )
        try:
            snapshot = self.scenarios.freeze_snapshot(
                request.scenario_id,
                request.overrides,
            )
        except ScenarioDataError:
            raise
        now = _utc_now()
        run_id = f"run-{uuid4().hex}"
        await self.writer.create_run(
            run_id=run_id,
            scenario_id=request.scenario_id,
            strategy=request.strategy,
            reference_preference_set_id=request.reference_preference_set_id,
            snapshot_json=snapshot.model_dump(mode="json"),
            snapshot_hash=snapshot.snapshot_hash,
            created_at=now,
        )
        await self.events.append(
            run_id,
            "freeze_snapshot",
            "snapshot_frozen",
            "场景快照已冻结",
            {"snapshot_hash": snapshot.snapshot_hash},
        )
        await self.worker.enqueue(run_id)
        return CreateRunResponse(
            run_id=run_id,
            snapshot_hash=snapshot.snapshot_hash,
            created_at=datetime.fromisoformat(now.replace("Z", "+00:00")),
        )

    async def list_runs(
        self,
        *,
        limit: int = 20,
        offset: int = 0,
        status: str | None = None,
    ) -> RunListResponse:
        return await read_runs(
            self.database,
            limit=limit,
            offset=offset,
            status=status,
        )

    async def get_run(self, run_id: str) -> RunDetail:
        detail = await read_run(self.database, run_id)
        if detail is None:
            raise RunNotFoundError("运行不存在", {"run_id": run_id})
        reader = self._coordination_readers.get(detail.strategy)
        if reader is not None:
            bundle = await reader.read_bundle(run_id)
            if bundle is not None:
                detail = detail.model_copy(
                    update={
                        "selected_option": bundle.get("selected_option"),
                        "negotiation_responses": tuple(
                            bundle.get("negotiation_responses", ())
                        ),
                        "coordination_outcome": bundle.get("coordination_outcome"),
                        "decision_trace": bundle.get("decision_trace"),
                        "concessions": tuple(
                            sorted(
                                bundle.get("concessions", ()),
                                key=lambda item: item["concession_id"],
                            )
                        ),
                        "concession_batch_result": bundle.get(
                            "concession_batch_result"
                        ),
                        "two_round_coordination_result": bundle.get(
                            "two_round_coordination_result"
                        ),
                        "selection_mode": (
                            bundle.get("selected_option") or {}
                        ).get("selection_mode", detail.selection_mode),
                        "reliability_stage": bundle.get("reliability_stage"),
                        "last_completed_event_seq": bundle.get(
                            "last_completed_event_seq", 0
                        ),
                        "elapsed_run_ms": bundle.get("elapsed_run_ms", 0),
                        "elapsed_model_ms": bundle.get("elapsed_model_ms", 0),
                        "model_call_count": bundle.get("model_call_count", 0),
                        "extra_transport_retry_count": bundle.get(
                            "extra_transport_retry_count", 0
                        ),
                        "soft_budget_triggered": bundle.get(
                            "soft_budget_triggered", False
                        ),
                        "hard_budget_triggered": bundle.get(
                            "hard_budget_triggered", False
                        ),
                        "degradation_reason": bundle.get("degradation_reason"),
                        "replay_available": bundle.get("replay_available", False),
                        "graph_version": bundle.get("graph_version"),
                        "model_calls": tuple(bundle.get("model_calls", ())),
                    }
                )
        return detail

    async def pause_interrupted(
        self,
        run_id: str,
        *,
        stage: str,
        expected_last_event_seq: int,
        reason: str,
    ) -> None:
        await self.writer.pause_run(
            run_id,
            stage=stage,
            expected_last_event_seq=expected_last_event_seq,
            reason=reason,
        )

    async def queue_resume(
        self,
        run_id: str,
        *,
        expected_last_event_seq: int,
    ) -> None:
        await self.writer.queue_resume(
            run_id,
            expected_last_event_seq=expected_last_event_seq,
        )
        await self.worker.enqueue(run_id)

    async def wait_for_terminal(self, run_id: str) -> RunDetail:
        for _ in range(200):
            detail = await self.get_run(run_id)
            if detail.status in {"completed", "failed", "paused"}:
                return detail
            await asyncio.sleep(0.005)
        raise TimeoutError(f"run did not finish: {run_id}")

    async def _execute(self, run_id: str) -> None:
        try:
            detail = await self.get_run(run_id)
            await self.writer.set_running(run_id, _utc_now())
            is_fcfs = detail.strategy == "fcfs"
            await self.events.append(
                run_id,
                "calculate_baseline" if is_fcfs else "collect_proposals",
                "run_started",
                "FCFS 基线计算已开始" if is_fcfs else "多智能体单轮运行已开始",
                {},
            )
            if not is_fcfs:
                executor = self._strategy_executors[detail.strategy]
                execution = await executor(run_id, detail.snapshot)
                await self._finish_strategy_run(run_id, execution)
                return
            policy = build_fcfs_policy(detail.snapshot)
            schedule = build_schedule(detail.snapshot, policy)
            result = simulate(detail.snapshot, schedule)
            await self.writer.finish_run_with_event(
                run_id,
                status="completed",
                feasible=result.feasible,
                result_json=result.model_dump(mode="json"),
                event_type="run_completed",
                summary="FCFS 运行已完成",
                payload={
                    "feasible": result.feasible,
                    "metrics_hash": result.metrics_hash,
                },
                updated_at=_utc_now(),
            )
        except Exception as error:
            trace_id = uuid4().hex
            code = getattr(error, "code", "INTERNAL_ERROR")
            failure = ApiErrorBody(
                code=code,
                message=(
                    "最终候选重放完整性检查失败"
                    if code == "INTEGRITY_CHECK_FAILED"
                    else "运行执行失败"
                ),
                details=None,
                trace_id=trace_id,
            )
            await self.writer.finish_run_with_event(
                run_id,
                status="failed",
                feasible=None,
                failure_json=failure.model_dump(mode="json"),
                event_type="run_failed",
                summary="FCFS 运行失败",
                payload={"trace_id": trace_id},
                updated_at=_utc_now(),
            )

    async def _finish_strategy_run(
        self, run_id: str, execution: StrategyExecutionResult
    ) -> None:
        timestamp = _utc_now()

        async def command(session: AsyncSession) -> None:
            row = await session.get(RunRow, run_id)
            if row is None:
                raise RunNotFoundError("运行不存在", {"run_id": run_id})
            current = await session.scalar(
                select(func.max(RunEventRow.seq)).where(RunEventRow.run_id == run_id)
            )
            row.status = "completed"
            row.stage = "finalize_run"
            row.feasible = execution.result.feasible
            row.selection_mode = execution.selection_mode
            row.result_json = execution.result.model_dump(mode="json")
            row.failure_json = None
            row.active_slot = None
            row.updated_at = timestamp
            session.add(
                RunEventRow(
                    run_id=run_id,
                    seq=(current or 0) + 1,
                    stage="finalize_run",
                    event_type="run_completed",
                    summary="多智能体单轮运行已完成",
                    payload_json={
                        "feasible": execution.result.feasible,
                        "metrics_hash": execution.result.metrics_hash,
                    },
                    created_at=timestamp,
                )
            )
            await session.flush()

        await self.writer.submit(command)


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
