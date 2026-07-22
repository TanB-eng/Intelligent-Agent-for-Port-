import asyncio
from types import SimpleNamespace

import pytest

from factories import reference, snapshot
from graph_fakes import candidate_workspace, infeasible_result


class ProposalService:
    def __init__(self) -> None:
        self.calls = []

    async def collect_and_validate(self, run_id, frozen, *, repeat_index):
        self.calls.append((run_id, frozen.snapshot_hash, repeat_index))
        return reference()


class TerminalGraph:
    def __init__(self, value) -> None:
        self.value = value
        self.calls = []

    async def run(self, run_id, frozen):
        self.calls.append((run_id, frozen.snapshot_hash))
        return self.value


class ReferenceReader:
    def __init__(self, archived) -> None:
        self.archived = archived
        self.calls = []

    async def get_reference_set(self, reference_preference_set_id):
        self.calls.append(reference_preference_set_id)
        return self.archived


def test_runtime_returns_selected_or_infeasible_strategy_result(monkeypatch) -> None:
    import app.modules.concessions_fallback.runtime as runtime_module
    from app.modules.concessions_fallback import ConcessionRuntime, TwoRoundCoordinationResult
    from app.modules.consensus_selection import SelectedOption

    workspace = candidate_workspace("set-1", 1, "option-1")
    option = workspace.candidate_set.options[0]
    selected = SelectedOption(
        option_id=option.option_id,
        candidate_set_id="set-1",
        selection_mode="consensus",
        trigger_reason="single_consensus",
        rationale="三方共同接受",
        objecting_agents=(),
        overridden_objections=(),
        consensus_set_option_ids=(option.option_id,),
    )
    selected_terminal = TwoRoundCoordinationResult(
        run_id="run-1",
        status="selected",
        round_count=1,
        candidate_set_id="set-1",
        superseded_candidate_set_id=None,
        selected_option=selected,
        applied_concession_ids=(),
        concession_batch_result=None,
        result=option.result,
    )
    infeasible_terminal = TwoRoundCoordinationResult(
        run_id="run-2",
        status="infeasible",
        round_count=1,
        candidate_set_id="set-empty",
        superseded_candidate_set_id=None,
        selected_option=None,
        applied_concession_ids=(),
        concession_batch_result=None,
        result=infeasible_result(),
    )

    async def exercise(terminal):
        proposal_service = ProposalService()
        graph = TerminalGraph(terminal)
        monkeypatch.setattr(
            runtime_module,
            "TwoRoundCoordinationGraph",
            lambda **kwargs: graph,
        )
        runtime = ConcessionRuntime(
            gateway=object(),
            events=object(),
            proposal_model=object(),
            evaluator=object(),
            coordinator=object(),
            choice_provider=object(),
        )
        runtime._initialized = True
        runtime._proposals = proposal_service
        runtime._candidates = object()
        runtime._consensus = object()
        runtime._concessions = object()
        result = await runtime(terminal.run_id, snapshot())
        return result, proposal_service, graph

    selected_result, proposal_service, graph = asyncio.run(exercise(selected_terminal))
    assert selected_result.selection_mode == "consensus"
    assert selected_result.result == option.result
    assert proposal_service.calls[0][2] == 0
    assert len(graph.calls) == 1

    infeasible_strategy, _, _ = asyncio.run(exercise(infeasible_terminal))
    assert infeasible_strategy.selection_mode is None
    assert infeasible_strategy.result.feasible is False


def test_runtime_read_bundle_combines_module05_and_module06_public_reads() -> None:
    from app.modules.concessions_fallback import ConcessionRuntime

    class Consensus:
        async def read_bundle(self, run_id):
            return None

    class Concessions:
        async def read_bundle(self, run_id):
            return {
                "concessions": (),
                "concession_batch_result": None,
                "two_round_coordination_result": {"status": "infeasible"},
            }

    async def exercise():
        runtime = ConcessionRuntime(
            gateway=object(),
            events=object(),
            proposal_model=object(),
            evaluator=object(),
            coordinator=object(),
            choice_provider=object(),
        )
        runtime._initialized = True
        runtime._consensus = Consensus()
        runtime._concessions = Concessions()
        return await runtime.read_bundle("run-1")

    bundle = asyncio.run(exercise())
    assert bundle["negotiation_responses"] == []
    assert bundle["two_round_coordination_result"]["status"] == "infeasible"


def test_default_option_evaluator_previews_concessions_without_persisting() -> None:
    from app.modules.concessions_fallback import (
        OpenAIConcessionOptionEvaluator,
    )
    from graph_fakes import offered_concession

    workspace = candidate_workspace("set-1", 1, "option-1")

    class Client:
        def __init__(self) -> None:
            self.requests = []

        async def complete(self, request):
            self.requests.append(request)
            return SimpleNamespace(
                json_payload={
                    "acceptable_option_ids": ["option-1"],
                    "rejections": [],
                    "selected_concession_id": "concession-port",
                }
            )

    preview_calls = []

    async def preview(value):
        preview_calls.append(value.candidate_set.candidate_set_id)
        return (offered_concession(),)

    async def exercise():
        client = Client()
        evaluator = OpenAIConcessionOptionEvaluator(client, preview)
        response = await evaluator.evaluate("port", workspace)
        return client, response

    client, response = asyncio.run(exercise())
    assert preview_calls == ["set-1"]
    assert response.selected_concession_id == "concession-port"
    assert client.requests[0].input_payload["concessions"][0]["concession_id"] == "concession-port"


def test_router_declares_empty_descriptor_and_priority_six_registration() -> None:
    from pathlib import Path

    source = (
        Path(__file__).resolve().parents[3]
        / "server/app/modules/concessions_fallback/router.py"
    ).read_text(encoding="utf-8")
    assert "priority=6" in source
    assert 'owner_module="module-06-concessions-fallback"' in source
    assert "APIRouter()" in source
    assert "@router." not in source


def test_runtime_factory_uses_injected_client_for_every_model_port(monkeypatch) -> None:
    import app.modules.concessions_fallback.runtime as runtime_module
    from app.modules.concessions_fallback import build_runtime

    client = object()
    runtime = build_runtime(object(), object(), client=client)

    assert runtime._proposal_model._client is client
    assert runtime._evaluator._client is client
    assert runtime._coordinator._client is client
    assert runtime._choice_provider._client is client

    default_client = object()
    monkeypatch.setattr(runtime_module, "OpenAICompatibleClient", lambda settings: default_client)
    default = runtime_module.build_default_runtime(object(), object())
    assert default._proposal_model._client is default_client
    assert default._evaluator._client is default_client
    assert default._coordinator._client is default_client
    assert default._choice_provider._client is default_client


def test_runtime_public_run_forwards_hook_and_resume_without_changing_legacy_call(monkeypatch) -> None:
    import app.modules.concessions_fallback.runtime as runtime_module
    from app.modules.concessions_fallback import ConcessionRuntime

    terminal = SimpleNamespace(
        result=infeasible_result(),
        selected_option=None,
    )

    class Graph:
        def __init__(self, **kwargs):
            self.calls = []

        async def run(self, run_id, frozen, *, stage_hook=None, resume_cursor=None):
            self.calls.append((run_id, stage_hook, resume_cursor))
            return terminal

    graphs = []

    def build_graph(**kwargs):
        graph = Graph(**kwargs)
        graphs.append(graph)
        return graph

    monkeypatch.setattr(runtime_module, "TwoRoundCoordinationGraph", build_graph)

    async def exercise():
        runtime = ConcessionRuntime(
            gateway=object(),
            events=object(),
            proposal_model=object(),
            evaluator=object(),
            coordinator=object(),
            choice_provider=object(),
        )
        runtime._initialized = True
        runtime._proposals = ProposalService()
        runtime._candidates = SimpleNamespace(get_workspace=lambda *args: None)
        runtime._consensus = object()
        runtime._concessions = object()
        legacy = await runtime("run-1", snapshot())
        hook = object()
        continued = await runtime.run("run-2", snapshot(), stage_hook=hook)
        return legacy, continued, hook

    legacy, continued, hook = asyncio.run(exercise())
    assert legacy.result == continued.result == terminal.result
    assert graphs[0].calls == [("run-1", None, None)]
    assert graphs[1].calls == [("run-2", hook, None)]


def test_runtime_reuses_valid_persisted_reference_without_collecting_proposals(
    monkeypatch,
) -> None:
    import app.modules.concessions_fallback.runtime as runtime_module
    from app.modules.concessions_fallback import ConcessionRuntime

    archived = reference()
    terminal = SimpleNamespace(result=infeasible_result(), selected_option=None)
    graph_inputs = []

    class Graph(TerminalGraph):
        pass

    def build_graph(**kwargs):
        graph_inputs.append(kwargs)
        return Graph(terminal)

    monkeypatch.setattr(runtime_module, "TwoRoundCoordinationGraph", build_graph)

    async def exercise():
        proposals = ProposalService()
        candidates = ReferenceReader(archived)
        runtime = ConcessionRuntime(
            gateway=object(),
            events=object(),
            proposal_model=object(),
            evaluator=object(),
            coordinator=object(),
            choice_provider=object(),
        )
        runtime._initialized = True
        runtime._proposals = proposals
        runtime._candidates = candidates
        runtime._consensus = object()
        runtime._concessions = object()

        result = await runtime.run(
            "run-1",
            snapshot(),
            reference=archived,
            repeat_index=0,
        )
        return result, proposals, candidates

    result, proposals, candidates = asyncio.run(exercise())
    assert result.result == terminal.result
    assert proposals.calls == []
    assert candidates.calls == [archived.reference_preference_set_id]
    assert graph_inputs[0]["reference"] is archived


def test_runtime_rejects_injected_reference_mismatch_before_downstream_writes(
    monkeypatch,
) -> None:
    import app.modules.concessions_fallback.runtime as runtime_module
    from app.modules.concessions_fallback import ConcessionRuntime
    from app.modules.proposals_candidates import CandidateIntegrityError

    frozen = snapshot()
    original = reference()
    proposal_mismatch = original.model_copy(
        update={
            "proposals_by_role": {
                **original.proposals_by_role,
                "port": original.proposals_by_role["port"].model_copy(
                    update={"run_id": "run-other"}
                ),
            }
        }
    )
    snapshot_mismatch = original.model_copy(
        update={
            "proposals_by_role": {
                role: proposal.model_copy(update={"snapshot_hash": "b" * 64})
                for role, proposal in original.proposals_by_role.items()
            }
        }
    )
    cases = (
        (original.model_copy(update={"scenario_id": "scenario-other"}), original, 0),
        (proposal_mismatch, proposal_mismatch, 0),
        (snapshot_mismatch, snapshot_mismatch, 0),
        (original, original, 1),
        (original, original.model_copy(update={"preference_set_hash": "b" * 64}), 0),
        (original, None, 0),
    )
    graph_calls = []
    monkeypatch.setattr(
        runtime_module,
        "TwoRoundCoordinationGraph",
        lambda **kwargs: graph_calls.append(kwargs),
    )

    async def exercise(injected, persisted, repeat_index):
        proposals = ProposalService()
        candidates = ReferenceReader(persisted)
        runtime = ConcessionRuntime(
            gateway=object(),
            events=object(),
            proposal_model=object(),
            evaluator=object(),
            coordinator=object(),
            choice_provider=object(),
        )
        runtime._initialized = True
        runtime._proposals = proposals
        runtime._candidates = candidates
        runtime._consensus = object()
        runtime._concessions = object()

        with pytest.raises(CandidateIntegrityError, match="reference"):
            await runtime.run(
                "run-1",
                frozen,
                reference=injected,
                repeat_index=repeat_index,
            )
        assert proposals.calls == []
        assert runtime._snapshots._values == {}

    for injected, persisted, repeat_index in cases:
        asyncio.run(exercise(injected, persisted, repeat_index))
    assert graph_calls == []
