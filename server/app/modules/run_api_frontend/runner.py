import asyncio
from collections.abc import Awaitable, Callable


class RunWorker:
    def __init__(self, execute: Callable[[str], Awaitable[None]]) -> None:
        self._execute = execute
        self._queue: asyncio.Queue[str | None] = asyncio.Queue()
        self._task: asyncio.Task[None] | None = None

    async def start(self) -> None:
        if self._task is None:
            self._task = asyncio.create_task(self._run())

    async def enqueue(self, run_id: str) -> None:
        if self._task is None:
            raise RuntimeError("run worker is not started")
        await self._queue.put(run_id)

    async def stop(self) -> None:
        if self._task is None:
            return
        await self._queue.join()
        await self._queue.put(None)
        await self._task
        self._task = None

    async def _run(self) -> None:
        while True:
            run_id = await self._queue.get()
            if run_id is None:
                self._queue.task_done()
                break
            try:
                await self._execute(run_id)
            finally:
                self._queue.task_done()
