import asyncio

from app.modules.evaluation import PreparedScenario, SourceGroup

from factories import reference, snapshot


def group(repeat_index):
    value = reference({}).model_copy(
        update={
            "repeat_index": repeat_index,
            "reference_preference_set_id": f"reference-{repeat_index}",
            "preference_set_hash": f"{repeat_index + 1:x}" * 64,
        }
    )
    return SourceGroup(
        repeat_index=repeat_index,
        reference=value,
        multi_run_id=f"multi-{repeat_index}",
        single_run_id=f"single-{repeat_index}",
    )


def test_fcfs_executes_once_and_produces_three_repeat_scoring_observations() -> None:
    from app.modules.evaluation.fcfs import FcfsArm

    class Runs:
        def __init__(self):
            self.calls = []

        async def create(self, **values):
            self.calls.append(("create", values))

        async def mark_running(self, run_id):
            self.calls.append(("mark_running", run_id))

        async def complete(self, run_id, result, selection_mode):
            self.calls.append(("complete", run_id, result, selection_mode))

    runs = Runs()
    prepared = PreparedScenario(
        snapshot=snapshot(),
        groups=tuple(group(index) for index in range(3)),
    )

    observations = asyncio.run(
        FcfsArm(runs).execute("evaluation-1", prepared)
    )

    creates = [call for call in runs.calls if call[0] == "create"]
    completes = [call for call in runs.calls if call[0] == "complete"]
    assert len(creates) == len(completes) == 1
    assert creates[0][1]["strategy"] == "fcfs"
    assert creates[0][1]["reference_preference_set_id"] is None
    assert completes[0][3] is None
    assert len(observations) == 3
    assert len({item.evaluation_result_id for item in observations}) == 3
    assert len({item.strategy_run_id for item in observations}) == 1
    assert tuple(item.repeat_index for item in observations) == (0, 1, 2)
    assert tuple(item.reference_preference_set_id for item in observations) == (
        "reference-0",
        "reference-1",
        "reference-2",
    )
    assert tuple(item.preference_set_hash for item in observations) == (
        "1" * 64,
        "2" * 64,
        "3" * 64,
    )
    assert all(item.coordination_outcome is not None for item in observations)
