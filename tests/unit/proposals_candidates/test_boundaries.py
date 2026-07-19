from pathlib import Path


MODULE_ROOT = (
    Path(__file__).resolve().parents[3]
    / "server"
    / "app"
    / "modules"
    / "proposals_candidates"
)


def test_module_does_not_reach_run_owned_rows_or_tables() -> None:
    assert MODULE_ROOT.exists(), "Module 04 package must exist"
    source = "\n".join(
        path.read_text(encoding="utf-8")
        for path in MODULE_ROOT.rglob("*.py")
    )
    forbidden = (
        "RunRow",
        "RunEventRow",
        'Table("runs"',
        'Table("run_events"',
        '__tablename__ = "runs"',
        '__tablename__ = "run_events"',
    )
    assert not [token for token in forbidden if token in source]
