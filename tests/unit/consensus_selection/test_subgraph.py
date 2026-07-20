import asyncio
from types import SimpleNamespace

import pytest
from app.modules.proposals_candidates import CandidateComparisonItem, CandidateSet, ProposalCandidateWorkspace

from factories import option, role_counts, snapshot
from fakes import ROLES, ScriptedEvaluator, complete_response


def workspace(*option_ids: str):
    options = tuple(option(item) for item in option_ids)
    current = CandidateSet(
        candidate_set_id="set-1",
        round_index=1,
        options=options,
        supersedes_candidate_set_id=None,
        created_from_action_ids=("action-1",),
        created_from_concession_ids=(),
    )
    return ProposalCandidateWorkspace(
        run_id="run-1",
        proposals=(),
        conflicts=(),
        candidate_set=current,
        comparison_items=tuple(
            CandidateComparisonItem(
                option=item,
                role_preference_counts=role_counts(),
                retained_slot_codes=(),
            )
            for item in options
        ),
    )


class CandidateReader:
    def __init__(self, value):
        self.value = value

    async def get_workspace(self, run_id, round_index=1):
        return self.value


class SnapshotReader:
    async def get_snapshot(self, run_id):
        return snapshot()


class MemoryRepository:
    def __init__(self):
        self.responses = ()
        self.decisions = []

    async def save_responses(self, run_id, responses):
        self.responses = responses
        return responses

    async def list_responses(self, run_id):
        return self.responses

    async def save_decision(self, run_id, selected, trace):
        self.decisions.append((run_id, selected, trace))


class Events:
    def __init__(self):
        self.values = []

    async def append(self, run_id, stage, event_type, summary, payload):
        value = SimpleNamespace(seq=len(self.values) + 1)
        self.values.append((stage, event_type, summary, payload))
        return value


class Coordinator:
    async def choose(self, consensus_ids, workspace, *, repair_errors=()):
        return {"option_id": consensus_ids[0], "rationale": "选择共同接受方案"}


def make_graph(view, accepted_by_role):
    from app.modules.consensus_selection import (
        ConsensusService,
        CoordinatorSelector,
        SingleRoundSubgraph,
    )

    option_ids = tuple(item.option_id for item in view.candidate_set.options)
    evaluator = ScriptedEvaluator(
        {
            role: complete_response(role, accepted_by_role.get(role, ()), option_ids)
            for role in ROLES
        }
    )
    repository = MemoryRepository()
    events = Events()
    graph = SingleRoundSubgraph(
        candidates=CandidateReader(view),
        snapshots=SnapshotReader(),
        evaluator=evaluator,
        consensus=ConsensusService(repository),
        selector=CoordinatorSelector(Coordinator()),
        events=events,
    )
    return graph, evaluator, repository, events


def test_empty_and_interceptable_no_consensus_branches() -> None:
    empty_graph, evaluator, repository, _ = make_graph(workspace(), {})
    empty = asyncio.run(empty_graph.run("run-1", fallback_on_no_consensus=True))
    assert empty.status == "empty_candidate_set"
    assert evaluator.calls == []
    assert repository.decisions == []

    no_common = {
        "port": ("option-1",),
        "carrier": ("option-2",),
        "cargo_owner": (),
    }
    graph, _, repository, _ = make_graph(workspace("option-1", "option-2"), no_common)
    result = asyncio.run(graph.run("run-1", fallback_on_no_consensus=False))
    assert result.status == "no_consensus"
    assert result.selected_option is None
    assert result.event_seq_start == 1
    assert repository.decisions == []


def test_selected_branch_replays_persists_trace_and_events() -> None:
    accepted = {role: ("option-1",) for role in ROLES}
    graph, _, repository, events = make_graph(workspace("option-1"), accepted)
    result = asyncio.run(graph.run("run-1", fallback_on_no_consensus=True))
    assert result.status == "selected"
    assert len(repository.decisions) == 1
    trace = repository.decisions[0][2]
    assert trace.policy_hash == option().policy_hash
    assert trace.event_seq_start == 1
    assert trace.event_seq_end == 3
    assert [item[1] for item in events.values] == [
        "responses_collected",
        "option_selected",
        "replay_passed",
        "report_finalized",
    ]


def test_decision_context_combines_prior_references_and_concession_count() -> None:
    from app.modules.consensus_selection import DecisionContext

    accepted = {role: ("option-1",) for role in ROLES}
    graph, _, repository, _ = make_graph(workspace("option-1"), accepted)
    result = asyncio.run(
        graph.run(
            "run-1",
            fallback_on_no_consensus=True,
            decision_context=DecisionContext(
                candidate_set_ids=("set-0",),
                response_ids=("response-old",),
                concession_ids=("concession-1",),
                event_seq_start=1,
                applied_concession_count=1,
            ),
        )
    )

    assert result.status == "selected"
    trace = repository.decisions[0][2]
    assert trace.candidate_set_ids == ("set-0", "set-1")
    assert trace.response_ids == (
        "response-cargo_owner",
        "response-carrier",
        "response-old",
        "response-port",
    )
    assert trace.concession_ids == ("concession-1",)
    assert trace.coordination_outcome.applied_concession_count == 1


def test_intercepted_no_consensus_can_finalize_without_evaluating_again() -> None:
    from app.modules.consensus_selection import DecisionContext, DeterministicFallback

    view = workspace("option-1", "option-2")
    no_common = {
        "port": ("option-1",),
        "carrier": ("option-2",),
        "cargo_owner": (),
    }
    graph, evaluator, repository, _ = make_graph(view, no_common)
    intercepted = asyncio.run(
        graph.run("run-1", fallback_on_no_consensus=False)
    )
    responses = repository.responses
    selected = DeterministicFallback().select(
        view.candidate_set,
        responses,
        "no_consensus",
    )

    finalized = asyncio.run(
        graph.finalize_selection(
            "run-1",
            view,
            responses,
            selected,
            decision_context=DecisionContext(
                candidate_set_ids=(intercepted.candidate_set_id,),
                response_ids=intercepted.response_ids,
                concession_ids=(),
                event_seq_start=intercepted.event_seq_start,
                applied_concession_count=0,
            ),
        )
    )

    assert finalized.status == "selected"
    assert evaluator.calls == list(ROLES)
    assert len(repository.decisions) == 1


def test_replay_verifier_rejects_null_foreign_and_each_hash_tamper() -> None:
    from app.modules.consensus_selection import ReplayIntegrityError, ReplayVerifier

    verifier = ReplayVerifier()
    selected = option()
    assert verifier.verify(snapshot(), selected).all_match
    with pytest.raises(ReplayIntegrityError):
        verifier.verify(snapshot(), None)
    with pytest.raises(ReplayIntegrityError):
        verifier.verify(snapshot(), selected.model_copy(update={"candidate_set_id": "foreign"}), expected_candidate_set_id="set-1")
    for field in ("policy_hash", "plan_hash", "metrics_hash"):
        with pytest.raises(ReplayIntegrityError):
            verifier.verify(snapshot(), selected.model_copy(update={field: "f" * 64}))


def test_subgraph_rejects_round_outside_closed_set_before_evaluation() -> None:
    from app.modules.consensus_selection import ResponseBatchError

    accepted = {role: ("option-1",) for role in ROLES}
    graph, evaluator, _, _ = make_graph(workspace("option-1"), accepted)
    with pytest.raises(ResponseBatchError, match="round"):
        asyncio.run(
            graph.run(
                "run-1",
                round_index=3,
                fallback_on_no_consensus=False,
            )
        )
    assert evaluator.calls == []
