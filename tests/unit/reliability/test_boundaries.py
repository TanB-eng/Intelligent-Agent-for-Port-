from pathlib import Path
import subprocess


def test_module08_static_boundaries_and_dependency_drift_are_closed() -> None:
    root = Path(__file__).resolve().parents[3]
    backend = "\n".join(
        path.read_text(encoding="utf-8")
        for path in (root / "server" / "app" / "modules" / "reliability").glob("*.py")
    )
    forbidden = (
        "Repository",
        "RunRow",
        "RunEventRow",
        "FROM runs",
        "INTO runs",
        "CREATE TABLE runs",
        "concessions_fallback.persistence",
        "consensus_selection.persistence",
        "proposals_candidates.persistence",
    )
    assert not any(token in backend for token in forbidden)

    module06 = "\n".join(
        path.read_text(encoding="utf-8")
        for path in (root / "server" / "app" / "modules" / "concessions_fallback").glob("*.py")
    )
    assert "modules.reliability" not in module06

    frontend = "\n".join(
        path.read_text(encoding="utf-8")
        for path in (root / "web" / "src" / "features" / "reliability").glob("*.tsx")
    )
    assert "function ConcessionTimeline" not in frontend
    assert "function DecisionReportView" not in frontend

    changed = subprocess.run(
        ["git", "diff", "--name-only", "78ad789"],
        cwd=root,
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    ).stdout.splitlines()
    assert not any(path.startswith("server/app/modules/consensus_selection/") for path in changed)
    assert not any(path.startswith("server/app/modules/deterministic_engine/") for path in changed)
    dependency_files = {
        path
        for path in changed
        if path.endswith(("pyproject.toml", "uv.lock", "package.json", "package-lock.json"))
    }
    assert dependency_files == {"server/pyproject.toml", "server/uv.lock"}
