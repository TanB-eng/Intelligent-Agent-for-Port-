import asyncio

import pytest

from app.modules.proposals_candidates import CandidateComparisonItem, ProposalCandidateWorkspace

from factories import candidate_set, role_counts
from fakes import ROLES, complete_response


def workspace(*option_ids: str):
    current = candidate_set(*option_ids)
    return ProposalCandidateWorkspace(
        run_id="run-1",
        proposals=(),
        conflicts=(),
        candidate_set=current,
        comparison_items=tuple(
            CandidateComparisonItem(
                option=item,
                role_preference_counts=role_counts(),
                retained_slot_codes=("balanced",),
            )
            for item in current.options
        ),
    )


def test_validates_complete_role_batch_and_option_partition() -> None:
    from app.modules.consensus_selection import ResponseBatchError, validate_response_batch

    view = workspace("option-1", "option-2")
    valid = tuple(
        complete_response(role, ("option-1",), ("option-1", "option-2"))
        for role in reversed(ROLES)
    )
    ordered = validate_response_batch(view, valid)
    assert tuple(item.agent_role for item in ordered) == ROLES

    with pytest.raises(ResponseBatchError):
        validate_response_batch(view, valid[:2])
    with pytest.raises(ResponseBatchError):
        validate_response_batch(view, (valid[0], valid[0], valid[2]))

    incomplete = list(valid)
    incomplete[0] = incomplete[0].model_copy(update={"rejections": ()})
    with pytest.raises(ResponseBatchError):
        validate_response_batch(view, tuple(incomplete))


def test_rejects_stale_unknown_and_foreign_blocking_actions() -> None:
    from app.modules.consensus_selection import (
        ResponseBatchError,
        StaleCandidateSetError,
        UnknownOptionError,
        validate_response_batch,
    )

    view = workspace("option-1", "option-2")
    valid = [
        complete_response(role, ("option-1",), ("option-1", "option-2"))
        for role in ROLES
    ]
    valid[0] = valid[0].model_copy(update={"candidate_set_id": "set-stale"})
    with pytest.raises(StaleCandidateSetError):
        validate_response_batch(view, tuple(valid))

    valid[0] = complete_response("port", ("option-unknown",), ("option-1", "option-2"))
    with pytest.raises(UnknownOptionError):
        validate_response_batch(view, tuple(valid))

    foreign = complete_response("port", ("option-1",), ("option-1", "option-2"))
    foreign = foreign.model_copy(
        update={
            "rejections": (
                foreign.rejections[0].model_copy(update={"blocking_action_ids": ("foreign-action",)}),
            )
        }
    )
    valid[0] = foreign
    with pytest.raises(ResponseBatchError):
        validate_response_batch(view, tuple(valid))


def test_consensus_is_stable_intersection_not_conflict_shortcut() -> None:
    from app.modules.consensus_selection import consensus_option_ids

    option_ids = ("option-1", "option-2", "option-3")
    responses = (
        complete_response("port", ("option-2", "option-1"), option_ids),
        complete_response("carrier", ("option-1", "option-2"), option_ids),
        complete_response("cargo_owner", ("option-2", "option-1"), option_ids),
    )
    assert consensus_option_ids(responses) == ("option-1", "option-2")
    no_common = (
        complete_response("port", ("option-1",), option_ids),
        complete_response("carrier", ("option-2",), option_ids),
        complete_response("cargo_owner", ("option-3",), option_ids),
    )
    assert consensus_option_ids(no_common) == ()
