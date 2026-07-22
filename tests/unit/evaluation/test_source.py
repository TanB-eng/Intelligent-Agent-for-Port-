import asyncio

from factories import reference, snapshot


def archived_reference(run_id, repeat_index):
    value = reference({})
    return value.model_copy(
        update={
            "repeat_index": repeat_index,
            "reference_preference_set_id": f"reference-{repeat_index}",
            "proposals_by_role": {
                role: proposal.model_copy(update={"run_id": run_id})
                for role, proposal in value.proposals_by_role.items()
            },
        }
    )


def test_source_preparer_freezes_once_and_collects_one_reference_per_repeat() -> None:
    from app.modules.evaluation.source import SourcePreparer

    frozen = snapshot()

    class Scenarios:
        def __init__(self):
            self.calls = []

        def get_scenario(self, scenario_id):
            self.calls.append(scenario_id)
            return frozen

    class Runs:
        def __init__(self):
            self.calls = []

        async def create(self, **values):
            self.calls.append(("create", values))

        async def mark_running(self, run_id):
            self.calls.append(("mark_running", run_id))

        async def bind_reference_preference_set(self, run_id, reference_id):
            self.calls.append(("bind", run_id, reference_id))

    class Proposals:
        def __init__(self):
            self.calls = []

        async def collect_and_validate(self, run_id, value, *, repeat_index):
            self.calls.append((run_id, value, repeat_index))
            return archived_reference(run_id, repeat_index)

    scenarios = Scenarios()
    runs = Runs()
    proposals = Proposals()
    preparer = SourcePreparer(scenarios, runs, proposals)

    prepared = asyncio.run(
        preparer.prepare_scenario("evaluation-1", "scenario-1")
    )

    assert scenarios.calls == ["scenario-1"]
    assert prepared.snapshot is frozen
    assert tuple(group.repeat_index for group in prepared.groups) == (0, 1, 2)
    assert len(proposals.calls) == 3
    assert all(call[1] is frozen for call in proposals.calls)
    assert len({group.reference.reference_preference_set_id for group in prepared.groups}) == 3

    create_calls = [call[1] for call in runs.calls if call[0] == "create"]
    assert len(create_calls) == 6
    for group in prepared.groups:
        multi = next(value for value in create_calls if value["run_id"] == group.multi_run_id)
        single = next(value for value in create_calls if value["run_id"] == group.single_run_id)
        assert multi["strategy"] == "multi_agent"
        assert multi["reference_preference_set_id"] is None
        assert single["strategy"] == "single_agent"
        assert single["reference_preference_set_id"] == group.reference.reference_preference_set_id
        bind_index = runs.calls.index(
            (
                "bind",
                group.multi_run_id,
                group.reference.reference_preference_set_id,
            )
        )
        single_create_index = runs.calls.index(("create", single))
        assert bind_index < single_create_index
