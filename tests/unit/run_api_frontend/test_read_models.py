import asyncio
from pathlib import Path

import pytest
from pydantic import ValidationError


def test_row_mapping_exposes_contract_not_orm(tmp_path: Path) -> None:
    from app.modules.run_api_frontend.persistence import Database, RunRow
    from app.modules.run_api_frontend.read_models import row_to_summary

    database = Database(tmp_path / "app.db")
    row = RunRow(
        run_id="run-1",
        scenario_id="competition-main",
        strategy="fcfs",
        status="completed",
        stage="finalize_run",
        feasible=True,
        selection_mode="fcfs",
        degraded=False,
        active_slot=None,
        snapshot_json={},
        snapshot_hash="a" * 64,
        replay_mode=False,
        created_at="2026-07-19T00:00:00Z",
        updated_at="2026-07-19T00:00:01Z",
    )
    summary = row_to_summary(row)
    assert summary.model_dump()["selection_mode"] == "fcfs"
    assert not hasattr(summary, "active_slot")
    asyncio.run(database.dispose())


def test_public_exports_do_not_expose_persistence_internals() -> None:
    import app.modules.run_api_frontend as public

    assert "RunService" in public.__all__
    assert "RunEventWriter" in public.__all__
    assert "Database" not in public.__all__
    assert "RunRow" not in public.__all__


def test_run_detail_module06_fields_have_typed_empty_defaults() -> None:
    from app.modules.run_api_frontend.models import RunDetail

    fields = RunDetail.model_fields
    assert fields["concessions"].default == ()
    assert fields["concession_batch_result"].default is None
    assert fields["two_round_coordination_result"].default is None
