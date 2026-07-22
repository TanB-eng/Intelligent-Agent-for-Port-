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
        self._event_subscribers: dict[str, set[asyncio.Queue[int]]] = {}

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
        active_slot: int | None = 1,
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
                    active_slot=active_slot,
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

    async def bind_reference_preference_set(
        self, run_id: str, reference_preference_set_id: str
    ) -> None:
        async def command(session: AsyncSession) -> None:
            row = await session.get(RunRow, run_id)
            if row is None:
                raise RunNotFoundError("运行不存在", {"run_id": run_id})
            if row.status not in {"queued", "running"}:
                raise RunValidationError("运行状态迁移非法")
            if row.reference_preference_set_id not in {
                None,
                reference_preference_set_id,
            }:
                raise RunValidationError("参考偏好集不可换绑")
            row.reference_preference_set_id = reference_preference_set_id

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
        selection_mode: str | None = None,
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
            row.selection_mode = (
                selection_mode
                if status == "completed" and selection_mode is not None
                else ("fcfs" if status == "completed" else None)
            )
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

        event = await self.submit(command)
        self.notify_event(event)
        return event

    async def pause_run(
        self,
        run_id: str,
        *,
        stage: str,
        expected_last_event_seq: int,
        reason: str,
        updated_at: str | None = None,
    ) -> None:
        timestamp = updated_at or _utc_now()

        async def command(session: AsyncSession) -> None:
            row = await session.get(RunRow, run_id)
            if row is None:
                raise RunNotFoundError("运行不存在", {"run_id": run_id})
            if row.status not in {"queued", "running"}:
                raise RunValidationError("运行状态迁移非法")
            current = await session.scalar(
                select(func.max(RunEventRow.seq)).where(RunEventRow.run_id == run_id)
            )
            if (current or 0) != expected_last_event_seq:
                raise RunValidationError("运行事件游标不匹配")
            row.status = "paused"
            row.stage = stage
            row.pause_reason = reason
            row.degraded = True
            row.updated_at = timestamp

        await self.submit(command)

    async def queue_resume(
        self,
        run_id: str,
        *,
        expected_last_event_seq: int,
        updated_at: str | None = None,
    ) -> None:
        timestamp = updated_at or _utc_now()

        async def command(session: AsyncSession) -> None:
            row = await session.get(RunRow, run_id)
            if row is None:
                raise RunNotFoundError("运行不存在", {"run_id": run_id})
            if row.status != "paused" or row.active_slot != 1:
                raise RunValidationError("运行不可恢复")
            current = await session.scalar(
                select(func.max(RunEventRow.seq)).where(RunEventRow.run_id == run_id)
            )
            if (current or 0) != expected_last_event_seq:
                raise RunValidationError("运行事件游标不匹配")
            row.status = "queued"
            row.pause_reason = None
            row.updated_at = timestamp

        await self.submit(command)

    def subscribe_events(self, run_id: str) -> asyncio.Queue[int]:
        subscriber: asyncio.Queue[int] = asyncio.Queue()
        self._event_subscribers.setdefault(run_id, set()).add(subscriber)
        return subscriber

    def unsubscribe_events(self, run_id: str, subscriber: asyncio.Queue[int]) -> None:
        subscribers = self._event_subscribers.get(run_id)
        if subscribers is None:
            return
        subscribers.discard(subscriber)
        if not subscribers:
            self._event_subscribers.pop(run_id, None)

    def notify_event(self, event: RunEvent) -> None:
        for subscriber in tuple(self._event_subscribers.get(event.run_id, ())):
            try:
                subscriber.put_nowait(event.seq)
            except Exception:
                self.unsubscribe_events(event.run_id, subscriber)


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

        event = await self.writer.submit(command)
        self.writer.notify_event(event)
        return event

    async def list_events_after(self, run_id: str, seq: int) -> tuple[RunEvent, ...]:
        async with self.writer.database.sessions() as session:
            if await session.get(RunRow, run_id) is None:
                raise RunNotFoundError("运行不存在", {"run_id": run_id})
            rows = (
                await session.scalars(
                    select(RunEventRow)
                    .where(RunEventRow.run_id == run_id, RunEventRow.seq > seq)
                    .order_by(RunEventRow.seq)
                )
            ).all()
        return tuple(_event_from_row(row) for row in rows)

    async def current_seq(self, run_id: str) -> int:
        async with self.writer.database.sessions() as session:
            if await session.get(RunRow, run_id) is None:
                raise RunNotFoundError("运行不存在", {"run_id": run_id})
            current = await session.scalar(
                select(func.max(RunEventRow.seq)).where(RunEventRow.run_id == run_id)
            )
        return current or 0

    def subscribe(self, run_id: str) -> asyncio.Queue[int]:
        return self.writer.subscribe_events(run_id)

    def unsubscribe(self, run_id: str, subscriber: asyncio.Queue[int]) -> None:
        self.writer.unsubscribe_events(run_id, subscriber)


def _event_from_row(row: RunEventRow) -> RunEvent:
    return RunEvent(
        run_id=row.run_id,
        seq=row.seq,
        stage=row.stage,
        event_type=row.event_type,
        summary=row.summary,
        payload=row.payload_json,
        created_at=datetime.fromisoformat(row.created_at.replace("Z", "+00:00")),
    )


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
