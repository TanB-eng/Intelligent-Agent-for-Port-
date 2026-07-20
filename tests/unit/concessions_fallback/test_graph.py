import asyncio

from factories import reference, snapshot
from graph_fakes import (
    ROLES,
    FakeCandidates,
    FakeChoiceProvider,
    FakeConcessions,
    FakeConsensus,
    FakeSingleRound,
    SpyFallback,
    candidate_workspace,
    infeasible_result,
    offered_concession,
    responses,
)


def build_graph(first, second, statuses, batches, *, apply, choice=None, diagnostics=(None, None)):
    from app.modules.concessions_fallback import TwoRoundCoordinationGraph

    candidates = FakeCandidates(
        first,
        second,
        first_diagnostic=diagnostics[0],
        second_diagnostic=diagnostics[1],
    )
    single_round = FakeSingleRound(
        {key: value for key, value in ((1, first), (2, second)) if value is not None},
        statuses,
        batches,
    )
    all_responses = tuple(item for batch in batches.values() for item in batch)
    concessions = FakeConcessions(apply=apply, offered=(offered_concession(),))
    chooser = FakeChoiceProvider(choice or {})
    fallback = SpyFallback()
    graph = TwoRoundCoordinationGraph(
        candidates=candidates,
        single_round=single_round,
        consensus=FakeConsensus(all_responses),
        concessions=concessions,
        reference=reference(),
        choice_provider=chooser,
        fallback=fallback,
    )
    return graph, candidates, single_round, concessions, chooser, fallback


def test_first_round_consensus_stops_without_concessions_or_regeneration() -> None:
    first = candidate_workspace("set-1", 1, "option-1")
    batch = responses(first, {role: ("option-1",) for role in ROLES})
    graph, candidates, rounds, concessions, _, fallback = build_graph(
        first, None, {1: "selected"}, {1: batch}, apply=False
    )

    result = asyncio.run(graph.run("run-1", snapshot()))

    assert result.status == "selected" and result.round_count == 1
    assert rounds.calls[0][:2] == (1, False)
    assert concessions.generate_calls == []
    assert candidates.regenerate_calls == []
    assert fallback.calls == []


def test_first_round_no_consensus_without_applied_concession_uses_fallback_once() -> None:
    first = candidate_workspace("set-1", 1, "option-1", "option-2")
    batch = responses(
        first,
        {"port": ("option-1",), "carrier": ("option-2",), "cargo_owner": ()},
    )
    graph, candidates, rounds, concessions, _, fallback = build_graph(
        first, None, {1: "no_consensus"}, {1: batch}, apply=False
    )

    result = asyncio.run(graph.run("run-1", snapshot()))

    assert result.selected_option.selection_mode == "deterministic_fallback"
    assert result.round_count == 1
    assert fallback.calls == ["set-1"]
    assert len(rounds.finalize_calls) == 1
    assert candidates.regenerate_calls == []
    assert len(concessions.apply_calls) == 1


def test_applied_concession_regenerates_once_and_second_round_reaches_consensus() -> None:
    first = candidate_workspace("set-1", 1, "option-1")
    second = candidate_workspace(
        "set-2", 2, "option-2", supersedes="set-1", concession_ids=("concession-port",)
    )
    first_batch = responses(
        first,
        {role: () for role in ROLES},
        {"port": "concession-port"},
    )
    second_batch = responses(second, {role: ("option-2",) for role in ROLES})
    graph, candidates, rounds, concessions, _, fallback = build_graph(
        first,
        second,
        {1: "no_consensus", 2: "selected"},
        {1: first_batch, 2: second_batch},
        apply=True,
    )

    result = asyncio.run(graph.run("run-1", snapshot()))

    assert result.status == "selected" and result.round_count == 2
    assert result.candidate_set_id == "set-2"
    assert result.superseded_candidate_set_id == "set-1"
    assert result.applied_concession_ids == ("concession-port",)
    assert len(candidates.regenerate_calls) == 1
    assert candidates.regenerate_calls[0] == {
        "supersedes_candidate_set_id": "set-1",
        "concession_ids": ("concession-port",),
    }
    assert [item[0] for item in rounds.calls] == [1, 2]
    context = rounds.calls[1][2]
    assert context.candidate_set_ids == ("set-1",)
    assert context.response_ids == tuple(sorted(item.response_id for item in first_batch))
    assert context.concession_ids == ("concession-port",)
    assert context.applied_concession_count == 1
    assert fallback.calls == []
    assert len(concessions.realized_calls) == 1


def test_empty_first_set_asks_only_affected_roles_then_runs_second_round() -> None:
    first = candidate_workspace("set-1", 1)
    second = candidate_workspace(
        "set-2", 2, "option-2", supersedes="set-1", concession_ids=("concession-port",)
    )
    second_batch = responses(second, {role: ("option-2",) for role in ROLES})
    graph, _, rounds, _, chooser, fallback = build_graph(
        first,
        second,
        {1: "empty_candidate_set", 2: "selected"},
        {2: second_batch},
        apply=True,
        choice={"port": "concession-port"},
        diagnostics=(infeasible_result(), None),
    )

    result = asyncio.run(graph.run("run-1", snapshot()))

    assert result.status == "selected" and result.round_count == 2
    assert [item[0] for item in chooser.calls] == ["port"]
    assert [item[0] for item in rounds.calls] == [1, 2]
    assert fallback.calls == []


def test_empty_first_or_regenerated_set_returns_typed_infeasible_result() -> None:
    first = candidate_workspace("set-1", 1)
    diagnostic = infeasible_result()
    graph, candidates, rounds, _, _, fallback = build_graph(
        first,
        None,
        {1: "empty_candidate_set"},
        {},
        apply=False,
        choice={"port": None},
        diagnostics=(diagnostic, None),
    )
    direct = asyncio.run(graph.run("run-1", snapshot()))
    assert direct.status == "infeasible" and direct.round_count == 1
    assert direct.selected_option is None and direct.result.plan is None
    assert candidates.regenerate_calls == [] and fallback.calls == []

    second = candidate_workspace(
        "set-2", 2, supersedes="set-1", concession_ids=("concession-port",)
    )
    graph, candidates, rounds, _, _, fallback = build_graph(
        first,
        second,
        {1: "empty_candidate_set"},
        {},
        apply=True,
        choice={"port": "concession-port"},
        diagnostics=(diagnostic, diagnostic),
    )
    regenerated = asyncio.run(graph.run("run-1", snapshot()))
    assert regenerated.status == "infeasible" and regenerated.round_count == 2
    assert regenerated.candidate_set_id == "set-2"
    assert regenerated.result.plan is None
    assert len(candidates.regenerate_calls) == 1
    assert [item[0] for item in rounds.calls] == [1]
    assert fallback.calls == []


def test_second_round_no_consensus_falls_back_without_third_round_or_second_batch() -> None:
    first = candidate_workspace("set-1", 1, "option-1")
    second = candidate_workspace(
        "set-2", 2, "option-2", "option-3", supersedes="set-1", concession_ids=("concession-port",)
    )
    first_batch = responses(
        first,
        {role: () for role in ROLES},
        {"port": "concession-port"},
    )
    second_batch = responses(
        second,
        {"port": ("option-2",), "carrier": ("option-3",), "cargo_owner": ()},
    )
    graph, candidates, rounds, concessions, _, fallback = build_graph(
        first,
        second,
        {1: "no_consensus", 2: "no_consensus"},
        {1: first_batch, 2: second_batch},
        apply=True,
    )

    result = asyncio.run(graph.run("run-1", snapshot()))

    assert result.selected_option.selection_mode == "deterministic_fallback"
    assert result.round_count == 2
    assert [item[0] for item in rounds.calls] == [1, 2]
    assert len(rounds.finalize_calls) == 1
    assert fallback.calls == ["set-2"]
    assert len(concessions.apply_calls) == 1
    assert len(candidates.regenerate_calls) == 1
