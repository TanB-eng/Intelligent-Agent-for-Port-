from dataclasses import dataclass


class FakeMonotonicClock:
    def __init__(self, value: float = 0.0) -> None:
        self.value = value

    def __call__(self) -> float:
        return self.value

    def advance(self, seconds: float) -> None:
        self.value += seconds


@dataclass
class ScriptedModelClient:
    responses: list[dict]

    async def complete(self, request):
        return self.responses.pop(0)


PUBLIC_RUN_ID = "run-reliability-fixture"
PUBLIC_RESULT_ID = "result-reliability-fixture"
