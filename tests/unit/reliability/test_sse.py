import asyncio
from datetime import datetime, timezone


def _event(seq: int):
    from app.modules.run_api_frontend import RunEvent

    return RunEvent(
        run_id="run-1",
        seq=seq,
        stage=f"stage-{seq}",
        event_type="progress",
        summary=f"event {seq}",
        payload={"seq": seq},
        created_at=datetime.now(timezone.utc),
    )


def test_sse_broker_catches_up_then_rereads_notifications_without_duplicates() -> None:
    from app.modules.reliability.sse import SseBroker

    class Runs:
        async def get_run(self, run_id):
            return object()

        class events:
            calls = 0
            subscriber = asyncio.Queue()

            @classmethod
            async def list_after(cls, run_id, seq):
                cls.calls += 1
                return (_event(1),) if cls.calls == 1 else ((_event(2),) if seq < 2 else ())

            @classmethod
            def subscribe(cls, run_id):
                cls.subscriber.put_nowait(2)
                return cls.subscriber

            @classmethod
            def unsubscribe(cls, run_id, subscriber):
                cls.unsubscribed = True

    async def exercise():
        stream = SseBroker(Runs()).stream("run-1", 0)
        first = await anext(stream)
        second = await anext(stream)
        await stream.aclose()
        return first, second

    first, second = asyncio.run(exercise())
    assert first.startswith("id: 1\nevent: run_event\ndata: ")
    assert second.startswith("id: 2\nevent: run_event\ndata: ")
    assert "\n\n" in first and "\ndata:" not in first.split("data: ", 1)[1].rstrip("\n")
    assert Runs.events.unsubscribed is True


def test_sse_heartbeat_is_liveness_only_and_allocates_no_event() -> None:
    from app.modules.reliability.sse import SseBroker

    class Runs:
        async def get_run(self, run_id):
            return object()

        class events:
            subscriber = asyncio.Queue()

            @staticmethod
            async def list_after(run_id, seq):
                return ()

            @classmethod
            def subscribe(cls, run_id):
                return cls.subscriber

            @staticmethod
            def unsubscribe(run_id, subscriber):
                pass

    async def timeout(awaitable, timeout):
        awaitable.close()
        raise asyncio.TimeoutError

    async def exercise():
        stream = SseBroker(Runs(), wait_for=timeout).stream("run-1", 7)
        heartbeat = await anext(stream)
        await stream.aclose()
        return heartbeat

    heartbeat = asyncio.run(exercise())
    assert heartbeat == 'event: heartbeat\ndata: {"run_id":"run-1","last_event_seq":7}\n\n'

