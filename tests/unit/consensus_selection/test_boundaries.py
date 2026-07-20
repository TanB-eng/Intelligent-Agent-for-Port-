import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
MODULE_ROOT = ROOT / "server" / "app" / "modules" / "consensus_selection"
MANIFEST = Path(__file__).with_name("boundary_manifest.json")


def test_approved_boundary_manifest_is_explicit() -> None:
    data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    assert data["owned"] == [
        "server/app/modules/consensus_selection/",
        "tests/integration/consensus_selection/",
        "tests/smoke/consensus_selection/",
        "tests/unit/consensus_selection/",
        "web/src/features/consensus_selection/",
        "web/tests/smoke/consensus_selection/",
    ]
    assert data["module_03_adapter_maximum"] == [
        "server/app/modules/run_api_frontend/__init__.py",
        "server/app/modules/run_api_frontend/models.py",
        "server/app/modules/run_api_frontend/read_models.py",
        "server/app/modules/run_api_frontend/router.py",
        "server/app/modules/run_api_frontend/runner.py",
        "server/app/modules/run_api_frontend/service.py",
    ]
    assert data["module_03_adapter_actual"] == [
        "server/app/modules/run_api_frontend/__init__.py",
        "server/app/modules/run_api_frontend/models.py",
        "server/app/modules/run_api_frontend/read_models.py",
        "server/app/modules/run_api_frontend/router.py",
        "server/app/modules/run_api_frontend/service.py",
    ]
    assert data["platform_smoke_exception"] == [
        "web/tests/smoke/project_setup/routes.spec.ts"
    ]
    assert data["module_04_contract_gap_exception"] == [
        "server/app/modules/proposals_candidates/__init__.py"
    ]
    assert data["sync_targets"] == [
        "openspec/specs/consensus-persistence-replay/spec.md",
        "openspec/specs/consensus-reporting-frontend/spec.md",
        "openspec/specs/consensus-selection-fallback/spec.md",
        "openspec/specs/negotiation-response-consensus/spec.md",
        "openspec/specs/run-lifecycle-persistence/spec.md",
        "openspec/specs/scenario-run-api/spec.md",
    ]


def test_module_does_not_reach_foreign_rows_repositories_or_tables() -> None:
    assert MODULE_ROOT.exists(), "Module 05 package must exist"
    source = "\n".join(
        path.read_text(encoding="utf-8") for path in MODULE_ROOT.rglob("*.py")
    )
    forbidden = (
        "RunRow",
        "RunEventRow",
        "CandidateRepository",
        "ProposalCandidateRepository",
        '__tablename__ = "runs"',
        '__tablename__ = "run_events"',
        '__tablename__ = "agent_proposals"',
        '__tablename__ = "conflicts"',
        '__tablename__ = "candidate_sets"',
        '__tablename__ = "candidate_evaluations"',
        '__tablename__ = "reference_preference_sets"',
    )
    assert not [token for token in forbidden if token in source]
