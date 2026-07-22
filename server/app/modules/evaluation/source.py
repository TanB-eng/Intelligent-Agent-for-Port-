from dataclasses import dataclass

from app.modules.proposals_candidates import ReferencePreferenceSet
from app.modules.scenario_data import ScenarioSnapshot, canonical_json_sha256


@dataclass(frozen=True)
class SourceGroup:
    repeat_index: int
    reference: ReferencePreferenceSet
    multi_run_id: str
    single_run_id: str


@dataclass(frozen=True)
class PreparedScenario:
    snapshot: ScenarioSnapshot
    groups: tuple[SourceGroup, ...]


class SourcePreparer:
    def __init__(self, scenarios, run_port, proposals) -> None:
        self._scenarios = scenarios
        self._runs = run_port
        self._proposals = proposals

    async def prepare_scenario(
        self,
        evaluation_id: str,
        scenario_id: str,
    ) -> PreparedScenario:
        snapshot = self.freeze_scenario(scenario_id)
        groups = [
            await self.prepare_group(
                evaluation_id,
                snapshot,
                repeat_index,
            )
            for repeat_index in range(3)
        ]
        return PreparedScenario(snapshot=snapshot, groups=tuple(groups))

    def freeze_scenario(self, scenario_id: str) -> ScenarioSnapshot:
        return self._scenarios.get_scenario(scenario_id)

    async def prepare_group(
        self,
        evaluation_id: str,
        snapshot: ScenarioSnapshot,
        repeat_index: int,
    ) -> SourceGroup:
        multi_run_id = _strategy_run_id(
            evaluation_id,
            snapshot.scenario_id,
            "multi_agent",
            repeat_index,
        )
        await self._runs.create(
            run_id=multi_run_id,
            strategy="multi_agent",
            snapshot=snapshot,
            reference_preference_set_id=None,
        )
        await self._runs.mark_running(multi_run_id)
        reference = await self._proposals.collect_and_validate(
            multi_run_id,
            snapshot,
            repeat_index=repeat_index,
        )
        await self._runs.bind_reference_preference_set(
            multi_run_id,
            reference.reference_preference_set_id,
        )
        single_run_id = _strategy_run_id(
            evaluation_id,
            snapshot.scenario_id,
            "single_agent",
            repeat_index,
        )
        await self._runs.create(
            run_id=single_run_id,
            strategy="single_agent",
            snapshot=snapshot,
            reference_preference_set_id=reference.reference_preference_set_id,
        )
        return SourceGroup(
            repeat_index=repeat_index,
            reference=reference,
            multi_run_id=multi_run_id,
            single_run_id=single_run_id,
        )


def _strategy_run_id(
    evaluation_id: str,
    scenario_id: str,
    strategy: str,
    repeat_index: int,
) -> str:
    digest = canonical_json_sha256(
        {
            "evaluation_id": evaluation_id,
            "scenario_id": scenario_id,
            "strategy": strategy,
            "repeat_index": repeat_index,
        }
    )
    return f"run-{strategy}-{digest[:16]}"
