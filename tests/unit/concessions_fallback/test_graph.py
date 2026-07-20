import asyncio

import pytest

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


def test_stage_hook_observes_committed_boundaries_and_resume_skips_completed_work() -> None:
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
    graph, _, _, _, _, _ = build_graph(
        first,
        second,
        {1: "no_consensus", 2: "selected"},
        {1: first_batch, 2: second_batch},
        apply=True,
    )
    cursors = []

    async def capture(cursor):
        cursors.append(cursor)

    expected = asyncio.run(graph.run("run-1", snapshot(), stage_hook=capture))

    assert [cursor.completed_stages[-1] for cursor in cursors] == [
        "round_1_candidates",
        "round_1_complete",
        "concessions_generated",
        "concessions_applied",
        "round_2_candidates",
        "round_2_complete",
    ]
    assert cursors[-1].first_candidate_set_id == "set-1"
    assert cursors[-1].second_candidate_set_id == "set-2"

    resumed, candidates, rounds, concessions, _, _ = build_graph(
        first,
        second,
        {1: "no_consensus", 2: "selected"},
        {1: first_batch, 2: second_batch},
        apply=True,
    )
    actual = asyncio.run(
        resumed.run("run-1", snapshot(), resume_cursor=cursors[4])
    )

    assert actual == expected
    assert candidates.generate_calls == []
    assert candidates.regenerate_calls == []
    assert concessions.apply_calls == []
    assert [item[0] for item in rounds.calls] == [2]

    completed, candidates, rounds, concessions, _, _ = build_graph(
        first,
        second,
        {1: "no_consensus", 2: "selected"},
        {1: first_batch, 2: second_batch},
        apply=True,
    )
    replayed = asyncio.run(
        completed.run("run-1", snapshot(), resume_cursor=cursors[-1])
    )
    assert replayed == expected
    assert candidates.generate_calls == candidates.regenerate_calls == []
    assert rounds.calls == []
    assert concessions.apply_calls == []
    assert concessions.saved_results == []


def test_stage_hook_is_not_called_for_failed_stage_and_blocks_next_stage() -> None:
    first = candidate_workspace("set-1", 1, "option-1")
    batch = responses(first, {role: ("option-1",) for role in ROLES})
    graph, candidates, rounds, _, _, _ = build_graph(
        first, None, {1: "selected"}, {1: batch}, apply=False
    )
    observed = []

    async def fail_after_first_commit(cursor):
        observed.append(cursor.completed_stages[-1])
        raise RuntimeError("checkpoint failed")

    with pytest.raises(RuntimeError, match="checkpoint failed"):
        asyncio.run(graph.run("run-1", snapshot(), stage_hook=fail_after_first_commit))
    assert observed == ["round_1_candidates"]
    assert candidates.generate_calls == [("run-1", 1)]
    assert rounds.calls == []

    async def fail_generation(*args, **kwargs):
        raise RuntimeError("generation failed")

    candidates.generate_with_diagnostic = fail_generation
    observed.clear()
    with pytest.raises(RuntimeError, match="generation failed"):
        asyncio.run(graph.run("run-1", snapshot(), stage_hook=fail_after_first_commit))
    assert observed == []


def test_resume_cursor_rejects_invalid_order_lineage_and_missing_results_before_mutation() -> None:
    from app.modules.concessions_fallback import GraphResumeCursor
    from pydantic import ValidationError

    first = candidate_workspace("set-1", 1, "option-1")
    batch = responses(first, {role: ("option-1",) for role in ROLES})
    graph, _, _, _, _, _ = build_graph(
        first, None, {1: "selected"}, {1: batch}, apply=False
    )
    cursors = []
    async def capture(cursor):
        cursors.append(cursor)

    asyncio.run(graph.run("run-1", snapshot(), stage_hook=capture))
    valid = cursors[1].model_dump(mode="python")

    with pytest.raises(ValidationError):
        GraphResumeCursor.model_validate(
            {**valid, "completed_stages": ("round_1_complete",)}
        )
    with pytest.raises(ValidationError):
        GraphResumeCursor.model_validate(
            {**valid, "first_round_result": None}
        )
    with pytest.raises(ValidationError):
        GraphResumeCursor.model_validate({**valid, "round_index": 3})
    with pytest.raises(ValidationError):
        GraphResumeCursor.model_validate(
            {
                **valid,
                "completed_stages": (
                    "round_1_candidates",
                    "round_1_complete",
                    "concessions_generated",
                    "concessions_generated",
                ),
            }
        )

    mismatched = GraphResumeCursor.model_validate(
        {**valid, "first_candidate_set_id": "set-other"}
    )
    resumed, candidates, rounds, concessions, _, _ = build_graph(
        first, None, {1: "selected"}, {1: batch}, apply=False
    )
    with pytest.raises(ValueError, match="candidate lineage"):
        asyncio.run(resumed.run("run-1", snapshot(), resume_cursor=mismatched))
    assert candidates.generate_calls == []
    assert rounds.calls == []
    assert concessions.apply_calls == []

    class EventSeqReader:
        async def current_seq(self, run_id):
            return 8

    resumed._event_seq_reader = EventSeqReader()
    with pytest.raises(ValueError, match="event cursor mismatch"):
        asyncio.run(resumed.run("run-1", snapshot(), resume_cursor=cursors[1]))
    assert candidates.generate_calls == []
    assert rounds.calls == []
