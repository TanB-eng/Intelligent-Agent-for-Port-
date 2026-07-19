from datetime import datetime, timezone
from pathlib import Path

import pytest
from pydantic import ValidationError

from app.modules.scenario_data import ScenarioService


SCENARIOS = Path(__file__).resolve().parents[3] / "server" / "data" / "scenarios"


def frozen_snapshot():
    return ScenarioService(SCENARIOS).get_scenario("competition-main")


def test_api_models_are_closed_and_validate_template_ranges() -> None:
    from app.modules.run_api_frontend.models import (
        AllowedOverrideRanges,
        EntitySetOverrideRange,
        IntegerOverrideRange,
        ScenarioTemplateView,
    )

    snapshot = frozen_snapshot()
    ranges = AllowedOverrideRanges(
        closure_minutes=IntegerOverrideRange(minimum=0, maximum=1440, default=480),
        closed_berth_ids=EntitySetOverrideRange(
            allowed_values=tuple(item.berth_id for item in snapshot.berths),
            default=(),
        ),
        available_crane_count=IntegerOverrideRange(
            minimum=1,
            maximum=4,
            default=4,
        ),
    )
    view = ScenarioTemplateView.from_snapshot(snapshot, ranges)

    assert "snapshot_hash" not in view.model_dump()
    assert view.allowed_override_ranges.available_crane_count.default == 4
    with pytest.raises(ValidationError):
        IntegerOverrideRange(minimum=2, maximum=4, default=1)
    with pytest.raises(ValidationError):
        ScenarioTemplateView.model_validate({**view.model_dump(), "extra": True})


def test_run_contract_shapes_and_event_constraints() -> None:
    from app.modules.run_api_frontend.models import (
        CreateRunRequest,
        CreateRunResponse,
        RunEvent,
    )

    snapshot = frozen_snapshot()
    request = CreateRunRequest(
        scenario_id=snapshot.scenario_id,
        overrides=snapshot.overrides,
        strategy="fcfs",
        reference_preference_set_id=None,
    )
    response = CreateRunResponse(
        run_id="run-1",
        snapshot_hash=snapshot.snapshot_hash,
        created_at=datetime.now(timezone.utc),
    )
    event = RunEvent(
        run_id="run-1",
        seq=1,
        stage="freeze_snapshot",
        event_type="snapshot_frozen",
        summary="快照已冻结",
        payload={"snapshot_hash": snapshot.snapshot_hash},
        created_at=response.created_at,
    )

    assert request.strategy == "fcfs"
    assert response.status == "queued"
    assert response.stage == "freeze_snapshot"
    assert event.seq == 1
    with pytest.raises(ValidationError):
        RunEvent.model_validate({**event.model_dump(), "summary": "x" * 201})
    with pytest.raises(ValidationError):
        CreateRunRequest.model_validate({**request.model_dump(), "unexpected": 1})
