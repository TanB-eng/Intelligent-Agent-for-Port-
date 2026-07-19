import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, TypeVar

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from .errors import RunAlreadyActiveError, RunNotFoundError, RunValidationError
from .models import RunEvent
from .persistence import Database, RunEventRow, RunRow


T = TypeVar("T")
Command = Callable[[AsyncSession], Awaitable[T]]


@dataclass
class _Item:
    command: Command[Any]
    future: asyncio.Future[Any]


class DatabaseWriter:
    def __init__(self, database: Database) -> None:
        self.database = database
        self._queue: asyncio.Queue[_Item | None] = asyncio.Queue()
        self._task: asyncio.Task[None] | None = None

    async def start(self) -> None:
        if self._task is None:
            self._task = asyncio.create_task(self._run())

    async def stop(self) -> None:
        if self._task is None:
            return
        await self._queue.put(None)
        await self._task
        self._task = None

    async def submit(self, command: Command[T]) -> T:
        if self._task is None:
            raise RuntimeError("database writer is not started")
        future: asyncio.Future[T] = asyncio.get_running_loop().create_future()
        await self._queue.put(_Item(command=command, future=future))
        return await future

    async def _run(self) -> None:
        while True:
            item = await self._queue.get()
            if item is None:
                self._queue.task_done()
                break
            try:
                async with self.database.sessions() as session:
                    async with session.begin():
                        result = await item.command(session)
                item.future.set_result(result)
            except Exception as error:
                item.future.set_exception(error)
            finally:
                self._queue.task_done()

    async def create_run(
        self,
        *,
        run_id: str,
        scenario_id: str,
        strategy: str,
        snapshot_json: dict,
        snapshot_hash: str,
        created_at: str,
        reference_preference_set_id: str | None = None,
    ) -> None:
        async def command(session: AsyncSession) -> None:
            session.add(
                RunRow(
                    run_id=run_id,
                    scenario_id=scenario_id,
                    strategy=strategy,
                    reference_preference_set_id=reference_preference_set_id,
                    status="queued",
                    stage="freeze_snapshot",
                    feasible=None,
                    selection_mode=None,
                    degraded=False,
                    active_slot=1,
                    snapshot_json=snapshot_json,
                    snapshot_hash=snapshot_hash,
                    result_json=None,
                    pause_reason=None,
                    failure_json=None,
                    replay_mode=False,
                    created_at=created_at,
                    updated_at=created_at,
                )
            )
            try:
                await session.flush()
            except IntegrityError as error:
                constraint = str(error.orig).lower()
                if "runs.active_slot" in constraint:
                    raise RunAlreadyActiveError("已有活动运行") from error
                raise

        await self.submit(command)

    async def set_running(self, run_id: str, updated_at: str) -> None:
        async def command(session: AsyncSession) -> None:
            row = await session.get(RunRow, run_id)
            if row is None:
                raise RunNotFoundError("运行不存在", {"run_id": run_id})
            if row.status != "queued":
                raise RunValidationError("运行状态迁移非法")
            row.status = "running"
            row.stage = "calculate_baseline"
            row.updated_at = updated_at

        await self.submit(command)

    async def finish_run(
        self,
        run_id: str,
        *,
        status: str,
        feasible: bool | None,
        result_json: dict | None = None,
        failure_json: dict | None = None,
        updated_at: str | None = None,
    ) -> None:
        timestamp = updated_at or _utc_now()

        async def command(session: AsyncSession) -> None:
            row = await session.get(RunRow, run_id)
            if row is None:
                raise RunNotFoundError("运行不存在", {"run_id": run_id})
            if status not in {"completed", "failed"}:
                raise RunValidationError("终态非法")
            row.status = status
            row.stage = "finalize_run"
            row.feasible = feasible
            row.selection_mode = "fcfs" if status == "completed" else None
            row.result_json = result_json
            row.failure_json = failure_json
            row.active_slot = None
            row.updated_at = timestamp

        await self.submit(command)

    async def finish_run_with_event(
        self,
        run_id: str,
        *,
        status: str,
        feasible: bool | None,
        event_type: str,
        summary: str,
        payload: dict[str, Any],
        result_json: dict | None = None,
        failure_json: dict | None = None,
        updated_at: str | None = None,
    ) -> RunEvent:
        if len(summary) > 200:
            raise RunValidationError("事件摘要过长")
        timestamp = updated_at or _utc_now()

        async def command(session: AsyncSession) -> RunEvent:
            row = await session.get(RunRow, run_id)
            if row is None:
                raise RunNotFoundError("运行不存在", {"run_id": run_id})
            if status not in {"completed", "failed"}:
                raise RunValidationError("终态非法")
            current = await session.scalar(
                select(func.max(RunEventRow.seq)).where(RunEventRow.run_id == run_id)
            )
            final_event = RunEvent(
                run_id=run_id,
                seq=(current or 0) + 1,
                stage="finalize_run",
                event_type=event_type,
                summary=summary,
                payload=payload,
                created_at=datetime.fromisoformat(timestamp.replace("Z", "+00:00")),
            )
            row.status = status
            row.stage = "finalize_run"
            row.feasible = feasible
            row.selection_mode = "fcfs" if status == "completed" else None
            row.result_json = result_json
            row.failure_json = failure_json
            row.active_slot = None
            row.updated_at = timestamp
            session.add(
                RunEventRow(
                    run_id=run_id,
                    seq=final_event.seq,
                    stage=final_event.stage,
                    event_type=event_type,
                    summary=summary,
                    payload_json=payload,
                    created_at=timestamp,
                )
            )
            await session.flush()
            return final_event

        return await self.submit(command)


class RunEventWriter:
    def __init__(self, writer: DatabaseWriter) -> None:
        self.writer = writer

    async def append(
        self,
        run_id: str,
        stage: str,
        event_type: str,
        summary: str,
        payload: dict[str, Any],
    ) -> RunEvent:
        if len(summary) > 200:
            raise RunValidationError("事件摘要过长")
        created_at = _utc_now()

        async def command(session: AsyncSession) -> RunEvent:
            if await session.get(RunRow, run_id) is None:
                raise RunNotFoundError("运行不存在", {"run_id": run_id})
            current = await session.scalar(
                select(func.max(RunEventRow.seq)).where(RunEventRow.run_id == run_id)
            )
            event = RunEvent(
                run_id=run_id,
                seq=(current or 0) + 1,
                stage=stage,
                event_type=event_type,
                summary=summary,
                payload=payload,
                created_at=datetime.fromisoformat(created_at.replace("Z", "+00:00")),
            )
            session.add(
                RunEventRow(
                    run_id=run_id,
                    seq=event.seq,
                    stage=stage,
                    event_type=event_type,
                    summary=summary,
                    payload_json=payload,
                    created_at=created_at,
                )
            )
            await session.flush()
            return event

        return await self.writer.submit(command)


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
