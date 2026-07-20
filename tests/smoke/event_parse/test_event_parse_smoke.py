from pathlib import Path
import sqlite3
import subprocess

from fastapi.testclient import TestClient

from .support import build_parse_app


def _persistence_counts(database_path: Path) -> tuple[int, int]:
    with sqlite3.connect(database_path) as connection:
        return (
            connection.execute("SELECT COUNT(*) FROM runs").fetchone()[0],
            connection.execute("SELECT COUNT(*) FROM run_events").fetchone()[0],
        )


def test_scenario_bound_parse_leaves_run_and_event_persistence_unchanged(
    tmp_path: Path,
) -> None:
    database_path = tmp_path / "app.db"
    with sqlite3.connect(database_path) as connection:
        connection.execute("CREATE TABLE runs (run_id TEXT PRIMARY KEY)")
        connection.execute(
            "CREATE TABLE run_events (run_id TEXT NOT NULL, seq INTEGER NOT NULL)"
        )
        connection.execute("INSERT INTO runs VALUES ('existing-run')")
        connection.execute("INSERT INTO run_events VALUES ('existing-run', 1)")
    before = _persistence_counts(database_path)

    with TestClient(build_parse_app()) as client:
        response = client.post(
            "/api/v1/events/parse",
            json={
                "scenario_id": "competition-main",
                "event_text": "台风封港6小时，关闭 berth-c1，保留3台岸桥",
            },
        )

    assert response.status_code == 200
    assert response.json() == {
        "scenario_id": "competition-main",
        "event_type": "TYPHOON_CLOSURE",
        "suggested_overrides": {
            "closure_minutes": 360,
            "closed_berth_ids": ["berth-c1"],
            "available_crane_count": 3,
        },
        "warnings": [],
        "source": "model_suggestion",
        "model_version": "deepseek-smoke",
        "prompt_version": "event-parse-v1",
    }
    assert _persistence_counts(database_path) == before == (1, 1)


def test_event_parse_static_boundaries_remain_one_way_and_non_persistent() -> None:
    root = Path(__file__).resolve().parents[3]
    backend = "\n".join(
        path.read_text(encoding="utf-8")
        for path in (root / "server" / "app" / "modules" / "event_parse").glob("*.py")
    )
    module_03_frontend = "\n".join(
        path.read_text(encoding="utf-8")
        for path in (root / "web" / "src" / "features" / "run_api_frontend").glob("*.tsx")
    )
    route_sources = [
        path.read_text(encoding="utf-8")
        for path in (root / "web" / "src" / "features").glob("*/routes.tsx")
    ]

    forbidden_backend_tokens = (
        "run_api_frontend.persistence",
        "run_api_frontend.repository",
        "scenario_data.repository",
        "RunRow",
        "RunEventRow",
        "CREATE TABLE",
        "__tablename__",
        "FROM runs",
        "INTO runs",
        "FROM run_events",
        "INTO run_events",
    )
    assert not any(token in backend for token in forbidden_backend_tokens)
    assert "event_parse" not in module_03_frontend
    assert sum("path: '/scenarios'" in source for source in route_sources) == 1

    changed_paths = subprocess.run(
        ["git", "diff", "--name-only", "ba523de..78ad789"],
        cwd=root,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.splitlines()
    dependency_files = {
        "package.json",
        "package-lock.json",
        "server/pyproject.toml",
        "server/uv.lock",
        "web/package.json",
        "web/package-lock.json",
    }
    assert dependency_files.isdisjoint(changed_paths)
