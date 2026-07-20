from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
MODULES = ROOT / "server" / "app" / "modules"


def _source(relative: str) -> str:
    return (MODULES / relative).read_text(encoding="utf-8")


def test_approved_compatibility_edges_do_not_import_private_owners() -> None:
    run_projection = "\n".join(
        _source(path)
        for path in (
            "run_api_frontend/models.py",
            "run_api_frontend/read_models.py",
            "run_api_frontend/service.py",
        )
    )
    candidate_edge = _source("proposals_candidates/candidate_service.py")
    consensus_edge = "\n".join(
        _source(path)
        for path in (
            "consensus_selection/persistence.py",
            "consensus_selection/service.py",
            "consensus_selection/workflow.py",
            "consensus_selection/router.py",
        )
    )

    assert "ConcessionRow" not in run_projection
    assert '__tablename__ = "concessions"' not in run_projection
    assert "proposals_candidates.persistence" not in candidate_edge
    assert "ProposalCandidateRepository" not in candidate_edge
    assert "concessions_fallback" not in consensus_edge
    assert '__tablename__ = "concessions"' not in consensus_edge


def test_no_earlier_production_module_depends_on_module06() -> None:
    earlier = (
        "run_api_frontend",
        "proposals_candidates",
        "consensus_selection",
    )
    offenders = []
    for module in earlier:
        for path in (MODULES / module).rglob("*.py"):
            if "app.modules.concessions_fallback" in path.read_text(encoding="utf-8"):
                offenders.append(path.relative_to(ROOT).as_posix())
    assert offenders == []


def test_module06_uses_only_public_services_and_its_owned_table() -> None:
    source = "\n".join(
        path.read_text(encoding="utf-8")
        for path in (MODULES / "concessions_fallback").rglob("*.py")
    )
    assert "proposals_candidates.persistence" not in source
    assert "consensus_selection.persistence" not in source
    assert "run_api_frontend.persistence" not in source
    assert "ProposalCandidateRepository" not in source
    assert "ConsensusRepository" not in source
    for table_name in (
        "runs",
        "run_events",
        "agent_proposals",
        "candidate_sets",
        "candidate_evaluations",
        "negotiation_responses",
        "selected_options",
        "decision_traces",
    ):
        assert f'__tablename__ = "{table_name}"' not in source
