import ast
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]


def test_evaluation_import_boundary_and_owned_paths():
    production = ROOT / "server" / "app" / "modules" / "evaluation"
    test_root = ROOT / "tests" / "unit" / "evaluation"
    forbidden_parts = {"persistence", "repository", "rows", "graph"}
    forbidden_tables = (
        "runs",
        "run_events",
        "agent_proposals",
        "candidate_sets",
        "candidate_evaluations",
        "negotiation_responses",
        "concessions",
        "checkpoints",
    )
    for path in production.glob("*.py"):
        source = path.read_text(encoding="utf-8")
        tree = ast.parse(source)
        imports = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imports.extend(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                imports.append(node.module)
        for name in imports:
            parts = set(name.split("."))
            if name.startswith("app.modules.") and not name.startswith(
                "app.modules.evaluation"
            ):
                assert not (parts & forbidden_parts), f"forbidden internal import: {name}"
        if "sqlalchemy" in source.lower():
            assert path.name == "persistence.py"
        for table in forbidden_tables:
            assert re.search(rf"['\"]{table}['\"]", source) is None
        assert "app.modules.reliability.router" not in source
    assert production.is_dir() and test_root.is_dir()
