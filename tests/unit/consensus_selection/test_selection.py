import asyncio

from app.modules.proposals_candidates import CandidateComparisonItem, CandidateSet, ProposalCandidateWorkspace, RatioCount

from factories import option, role_counts
from fakes import ROLES, complete_response


class ScriptedCoordinator:
    def __init__(self, payloads):
        self.payloads = list(payloads)
        self.calls = []

    async def choose(self, consensus_ids, workspace, *, repair_errors=()):
        self.calls.append((consensus_ids, repair_errors))
        return self.payloads.pop(0)


def make_option(option_id: str, **metrics):
    value = option(option_id)
    current = value.result.efficiency_metrics
    updated_metrics = current.model_copy(update=metrics)
    result = value.result.model_copy(update={"efficiency_metrics": updated_metrics})
    return value.model_copy(update={"result": result})


def workspace(*options):
    current = CandidateSet(
        candidate_set_id="set-1",
        round_index=1,
        options=tuple(sorted(options, key=lambda item: item.option_id)),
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
            for item in current.options
        ),
    )


def responses(option_ids, accepted_by_role):
    return tuple(
        complete_response(role, accepted_by_role[role], option_ids) for role in ROLES
    )


def test_unique_consensus_bypasses_coordinator() -> None:
    from app.modules.consensus_selection import CoordinatorSelector

    view = workspace(make_option("option-1"), make_option("option-2"))
    batch = responses(
        ("option-1", "option-2"),
        {role: ("option-1",) for role in ROLES},
    )
    model = ScriptedCoordinator([])
    selected = asyncio.run(CoordinatorSelector(model).select(view, batch))
    assert selected.option_id == "option-1"
    assert selected.selection_mode == "consensus"
    assert selected.trigger_reason == "single_consensus"
    assert model.calls == []


def test_multiple_consensus_repairs_once_then_falls_back() -> None:
    from app.modules.consensus_selection import CoordinatorSelector

    view = workspace(make_option("option-1"), make_option("option-2"))
    batch = responses(
        ("option-1", "option-2"),
        {role: ("option-1", "option-2") for role in ROLES},
    )
    valid = ScriptedCoordinator([{"option_id": "option-2", "rationale": "平衡三方偏好"}])
    selected = asyncio.run(CoordinatorSelector(valid).select(view, batch))
    assert selected.option_id == "option-2"
    assert selected.selection_mode == "coordinator"
    assert len(valid.calls) == 1

    invalid = ScriptedCoordinator(
        [
            {"option_id": "outside", "rationale": "非法"},
            {"option_id": "outside", "rationale": "仍非法"},
        ]
    )
    fallback = asyncio.run(CoordinatorSelector(invalid).select(view, batch))
    assert fallback.selection_mode == "deterministic_fallback"
    assert fallback.trigger_reason == "invalid_coordinator_output"
    assert len(invalid.calls) == 2
    assert invalid.calls[1][1]


def test_fallback_uses_every_ordering_level() -> None:
    from app.modules.consensus_selection import DeterministicFallback

    option_ids = ("option-a", "option-b")
    all_reject = {role: () for role in ROLES}
    cases = [
        ({"urgent_missed_teu": 0}, {"urgent_missed_teu": 1}),
        ({"simulated_loss_cents": 0}, {"simulated_loss_cents": 1}),
        ({"total_vessel_delay_minutes": 0}, {"total_vessel_delay_minutes": 1}),
        ({"recovery_minutes": 0}, {"recovery_minutes": 1}),
    ]
    for left, right in cases:
        view = workspace(make_option("option-a", **left), make_option("option-b", **right))
        selected = DeterministicFallback().select(
            view.candidate_set,
            responses(option_ids, all_reject),
            "no_consensus",
        )
        assert selected.option_id == "option-a"

    view = workspace(make_option("option-a"), make_option("option-b"))
    objection_batch = responses(
        option_ids,
        {
            "port": ("option-a",),
            "carrier": (),
            "cargo_owner": (),
        },
    )
    assert DeterministicFallback().select(
        view.candidate_set, objection_batch, "no_consensus"
    ).option_id == "option-a"
    assert DeterministicFallback().select(
        view.candidate_set, responses(option_ids, all_reject), "no_consensus"
    ).option_id == "option-a"


def test_coordination_outcome_uses_selected_counts_and_integer_minimum() -> None:
    from app.modules.consensus_selection import build_coordination_outcome

    selected_option = make_option("option-1")
    view = workspace(selected_option)
    batch = responses(
        ("option-1",),
        {
            "port": ("option-1",),
            "carrier": (),
            "cargo_owner": (),
        },
    )
    from app.modules.consensus_selection import DeterministicFallback

    selected = DeterministicFallback().select(view.candidate_set, batch, "no_consensus")
    outcome = build_coordination_outcome(view, batch, selected)
    assert outcome.stakeholder_acceptance_count == 1
    assert outcome.objecting_agent_count == 2
    assert outcome.overridden_objection_count == 2
    assert outcome.forced_selection is True
    assert outcome.applied_concession_count == 0
    assert outcome.min_role_preference_satisfaction == RatioCount(numerator=1, denominator=2)


def test_coordination_outcome_records_applied_concessions() -> None:
    from app.modules.consensus_selection import DeterministicFallback, build_coordination_outcome

    view = workspace(make_option("option-1"))
    batch = responses(
        ("option-1",),
        {
            "port": ("option-1",),
            "carrier": (),
            "cargo_owner": (),
        },
    )
    selected = DeterministicFallback().select(view.candidate_set, batch, "no_consensus")

    outcome = build_coordination_outcome(
        view,
        batch,
        selected,
        applied_concession_count=2,
    )

    assert outcome.applied_concession_count == 2
