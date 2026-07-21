from .models import RELIABILITY_CONTRACT_VERSION, ReplayBundle


class ReplayNotFoundError(RuntimeError):
    code = "NOT_FOUND"


class ReplayLoader:
    def __init__(self, runs) -> None:
        self._runs = runs

    async def load(self, requested_run_id: str) -> ReplayBundle:
        requested = await self._runs.get_run(requested_run_id)
        page = await self._runs.list_runs(status="completed")
        candidates = sorted(page.items, key=lambda item: item.run_id)
        candidates.sort(key=lambda item: item.updated_at, reverse=True)
        for candidate in candidates:
            source = await self._runs.get_run(candidate.run_id)
            if not _compatible(requested, source):
                continue
            events = await self._runs.events.list_after(source.run_id, 0)
            return ReplayBundle(
                requested_run_id=requested_run_id,
                source_run_id=source.run_id,
                source_contract_version=RELIABILITY_CONTRACT_VERSION,
                run=source.model_copy(update={"replay_mode": True}),
                events=tuple(events),
            )
        raise ReplayNotFoundError("compatible historical run not found")


def _compatible(requested, source) -> bool:
    if requested.graph_version is None or source.graph_version is None:
        return False
    return (
        requested.scenario_id == source.scenario_id
        and requested.strategy == source.strategy
        and _major(requested.graph_version) == _major(source.graph_version)
    )


def _major(version: str | None) -> str | None:
    if version is None:
        return None
    return version.split(".", 1)[0]
