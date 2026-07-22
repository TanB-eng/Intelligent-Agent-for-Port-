import asyncio
from types import SimpleNamespace

from app.modules.consensus_selection import CoordinationOutcome
from app.modules.evaluation import RoleEvaluation, SingleAgentResult, SourceGroup
from app.modules.proposals_candidates import RatioCount

from factories import HASH, option, reference, snapshot, workspace


class ActivityCounter:
    def __init__(self):
        self.active = 0
        self.maximum = 0

    async def enter(self, delay=0):
        self.active += 1
        self.maximum = max(self.maximum, self.active)
        await asyncio.sleep(delay)

    def exit(self):
        self.active -= 1


def outcome():
    counts = {
        role: RatioCount(numerator=1, denominator=1)
        for role in ("port", "carrier", "cargo_owner")
    }
    return CoordinationOutcome(
        stakeholder_acceptance_count=3,
        unanimous_consensus=True,
        objecting_agent_count=0,
        overridden_objection_count=0,
        forced_selection=False,
        applied_concession_count=0,
        role_preference_satisfaction=counts,
        min_role_preference_satisfaction=RatioCount(numerator=1, denominator=1),
    )


def test_evaluation_runner_builds_10_scenario_graph_with_concurrency_two_and_stable_pairing():
    from app.modules.evaluation.fcfs import FcfsArm
    from app.modules.evaluation.runner import EvaluationRunner

    counter = ActivityCounter()
    base_option = option()
    selected_plan = base_option.plan.model_copy(update={"engine_version": "engine-1"})
    selected = base_option.model_copy(
        update={
            "policy": base_option.policy.model_copy(update={"engine_version": "engine-1"}),
            "plan": selected_plan,
            "result": base_option.result.model_copy(
                update={
                    "plan": selected_plan,
                    "metrics_version": "metrics-1",
                }
            ),
        }
    )

    class Sources:
        def __init__(self):
            self.freeze_calls = []
            self.runs = None

        def freeze_scenario(self, scenario_id):
            self.freeze_calls.append(scenario_id)
            return snapshot().model_copy(update={"scenario_id": scenario_id})

        async def prepare_group(self, evaluation_id, frozen, repeat_index):
            multi_run_id = f"multi-{frozen.scenario_id}-{repeat_index}"
            single_run_id = f"single-{frozen.scenario_id}-{repeat_index}"
            source = reference({}).model_copy(
                update={
                    "scenario_id": frozen.scenario_id,
                    "repeat_index": repeat_index,
                    "reference_preference_set_id": (
                        f"reference-{frozen.scenario_id}-{repeat_index}"
                    ),
                    "proposals_by_role": {
                        role: proposal.model_copy(
                            update={
                                "run_id": multi_run_id,
                                "snapshot_hash": frozen.snapshot_hash,
                            }
                        )
                        for role, proposal in reference({}).proposals_by_role.items()
                    },
                }
            )
            await self.runs.create(
                run_id=multi_run_id,
                strategy="multi_agent",
                snapshot=frozen,
                reference_preference_set_id=None,
            )
            await self.runs.mark_running(multi_run_id)
            await self.runs.create(
                run_id=single_run_id,
                strategy="single_agent",
                snapshot=frozen,
                reference_preference_set_id=source.reference_preference_set_id,
            )
            return SourceGroup(
                repeat_index=repeat_index,
                reference=source,
                multi_run_id=multi_run_id,
                single_run_id=single_run_id,
            )

    class Runs:
        def __init__(self):
            self.calls = []

        async def create(self, **values):
            self.calls.append(("create", values))

        async def mark_running(self, run_id):
            self.calls.append(("mark_running", run_id))

        async def complete(self, run_id, result, selection_mode):
            self.calls.append(("complete", run_id, selection_mode))

    class Multi:
        async def run_evaluation(self, run_id, frozen, source, repeat_index):
            await counter.enter(0.001 if repeat_index == 0 else 0)
            counter.exit()
            return SimpleNamespace(result=selected.result, selection_mode="consensus")

        async def read_bundle(self, run_id):
            return {"coordination_outcome": outcome().model_dump(mode="json")}

    class Candidates:
        async def get_workspace(self, run_id, round_index):
            return workspace(selected).model_copy(update={"run_id": run_id})

    class Single:
        async def run(self, frozen, source_workspace, source_reference):
            await counter.enter()
            counter.exit()
            return SingleAgentResult(
                selected_option=selected,
                role_evaluations=tuple(
                    RoleEvaluation(
                        agent_role=role,
                        accepted=True,
                        rationale="accepted",
                    )
                    for role in ("port", "carrier", "cargo_owner")
                ),
            )

    sources = Sources()
    runs = Runs()
    sources.runs = runs
    runner = EvaluationRunner(
        source_preparer=sources,
        run_port=runs,
        candidate_service=Candidates(),
        single_arm=Single(),
        multi_runner=Multi(),
        fcfs_arm=FcfsArm(runs),
        concurrency=2,
    )
    scenario_ids = tuple(f"scenario-{index}" for index in range(10))

    execution = asyncio.run(runner.run("evaluation-1", scenario_ids))

    assert sources.freeze_calls == list(scenario_ids)
    assert counter.maximum <= 2
    assert len(execution.runs.runs) == 70
    assert len(execution.observations.observations) == 90
    assert len([call for call in runs.calls if call[0] == "create"]) == 70
    assert len([call for call in runs.calls if call[0] == "complete"]) == 70
    for scenario_id in scenario_ids:
        for repeat_index in range(3):
            paired = tuple(
                item
                for item in execution.observations.observations
                if item.scenario_id == scenario_id
                and item.repeat_index == repeat_index
            )
            assert {item.strategy for item in paired} == {
                "fcfs",
                "single_agent",
                "multi_agent",
            }
            assert len({item.preference_set_hash for item in paired}) == 1
            assert len({item.snapshot_hash for item in paired}) == 1
