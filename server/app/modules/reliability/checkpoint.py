from pathlib import Path
from typing import Awaitable, Callable, TypeVar

import aiosqlite
from langgraph.checkpoint.base import empty_checkpoint
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver

from .models import ReliabilityRunState


T = TypeVar("T")


class CheckpointAdapter:
    def __init__(self, path: Path) -> None:
        self.path = path
        self._connection: aiosqlite.Connection | None = None
        self._saver: AsyncSqliteSaver | None = None

    @property
    def connection(self) -> aiosqlite.Connection:
        if self._connection is None:
            raise RuntimeError("checkpoint adapter is not started")
        return self._connection

    async def start(self) -> None:
        if self._connection is not None:
            return
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._connection = await aiosqlite.connect(self.path)
        self._saver = AsyncSqliteSaver(self._connection)
        await self._saver.setup()

    async def stop(self) -> None:
        if self._connection is None:
            return
        await self._connection.close()
        self._connection = None
        self._saver = None

    async def put(self, state: ReliabilityRunState) -> None:
        saver = self._require_saver()
        checkpoint = empty_checkpoint()
        checkpoint["channel_values"] = {
            "reliability_state": state.model_dump(mode="json")
        }
        await self._retry(
            lambda: saver.aput(
                self._config(
                    state.run_id, state.checkpoint_namespace, state.graph_version
                ),
                checkpoint,
                {},
                {},
            )
        )

    async def get(
        self, run_id: str, checkpoint_namespace: str, graph_version: str
    ) -> ReliabilityRunState | None:
        saver = self._require_saver()
        checkpoint = await self._retry(
            lambda: saver.aget(
                self._config(run_id, checkpoint_namespace, graph_version)
            )
        )
        if checkpoint is None:
            return None
        value = checkpoint.get("channel_values", {}).get("reliability_state")
        return ReliabilityRunState.model_validate(value) if value is not None else None

    def _require_saver(self) -> AsyncSqliteSaver:
        if self._saver is None:
            raise RuntimeError("checkpoint adapter is not started")
        return self._saver

    @staticmethod
    async def _retry(operation: Callable[[], Awaitable[T]]) -> T:
        for attempt in range(3):
            try:
                return await operation()
            except aiosqlite.OperationalError as error:
                if "locked" not in str(error).lower() or attempt == 2:
                    raise
        raise RuntimeError("unreachable")

    @staticmethod
    def _config(run_id: str, namespace: str, graph_version: str) -> dict:
        return {
            "configurable": {
                "thread_id": run_id,
                "checkpoint_ns": f"{namespace}:{graph_version}",
            }
        }
