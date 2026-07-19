import asyncio
from collections.abc import Awaitable, Callable
from datetime import datetime, timezone
from typing import TypeVar
from uuid import uuid4

from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from app.core.contracts import ApiErrorBody
from app.modules.deterministic_engine import build_fcfs_policy, build_schedule, simulate
from app.modules.scenario_data import ScenarioDataError, ScenarioService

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
)
from .persistence import Database
from .read_models import read_run, read_runs
from .runner import RunWorker
from .writer import DatabaseWriter, RunEventWriter


T = TypeVar("T")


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
        self.worker = RunWorker(self._execute)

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
        if request.strategy != "fcfs":
            raise RunValidationError(
                "当前阶段仅支持 FCFS",
                {"field": "strategy", "supported_values": ["fcfs"]},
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
        return detail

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
            await self.events.append(
                run_id,
                "calculate_baseline",
                "run_started",
                "FCFS 基线计算已开始",
                {},
            )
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
        except Exception:
            trace_id = uuid4().hex
            failure = ApiErrorBody(
                code="INTERNAL_ERROR",
                message="运行执行失败",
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


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
