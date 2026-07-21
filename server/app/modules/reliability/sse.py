import asyncio
import json
from typing import Callable

from .models import HeartbeatPayload


class SseBroker:
    def __init__(self, runs, *, wait_for: Callable = asyncio.wait_for) -> None:
        self._runs = runs
        self._wait_for = wait_for

    async def stream(self, run_id: str, after_seq: int = 0):
        await self._runs.get_run(run_id)
        last_seq = after_seq
        for event in await self._runs.events.list_after(run_id, last_seq):
            if event.seq > last_seq:
                last_seq = event.seq
                yield _event_frame(event)

        subscriber = self._runs.events.subscribe(run_id)
        try:
            for event in await self._runs.events.list_after(run_id, last_seq):
                if event.seq > last_seq:
                    last_seq = event.seq
                    yield _event_frame(event)
            while True:
                try:
                    await self._wait_for(subscriber.get(), timeout=15)
                except asyncio.TimeoutError:
                    yield _heartbeat_frame(run_id, last_seq)
                    continue
                for event in await self._runs.events.list_after(run_id, last_seq):
                    if event.seq > last_seq:
                        last_seq = event.seq
                        yield _event_frame(event)
        finally:
            self._runs.events.unsubscribe(run_id, subscriber)


def _event_frame(event) -> str:
    return (
        f"id: {event.seq}\n"
        "event: run_event\n"
        f"data: {event.model_dump_json()}\n\n"
    )


def _heartbeat_frame(run_id: str, last_seq: int) -> str:
    payload = HeartbeatPayload(run_id=run_id, last_event_seq=last_seq)
    data = json.dumps(payload.model_dump(mode="json"), separators=(",", ":"))
    return f"event: heartbeat\ndata: {data}\n\n"
