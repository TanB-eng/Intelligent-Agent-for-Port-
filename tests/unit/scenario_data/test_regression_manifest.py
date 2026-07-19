import json
from pathlib import Path

from app.modules.scenario_data import ScenarioService


SCENARIO_DIRECTORY = (
    Path(__file__).resolve().parents[3] / "server" / "data" / "scenarios"
)
MANIFEST_PATH = SCENARIO_DIRECTORY / "regression-manifest.json"
EXPECTED_COUNTS = {
    "conflict": 10,
    "no-conflict": 8,
    "scarcity": 8,
    "infeasible": 4,
}


def test_official_regression_manifest_schema_and_references() -> None:
    assert MANIFEST_PATH.is_file()
    payload = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))

    assert payload["manifest_version"] == "1.0"
    assert payload["intent_counts"] == EXPECTED_COUNTS

    entries = payload["scenarios"]
    scenario_ids = [entry["scenario_id"] for entry in entries]
    assert len(entries) == 30
    assert len(scenario_ids) == len(set(scenario_ids))

    service = ScenarioService(SCENARIO_DIRECTORY)
    catalog_ids = {item.scenario_id for item in service.list_scenarios()}
    for entry in entries:
        scenario_id = entry["scenario_id"]
        assert (SCENARIO_DIRECTORY / f"{scenario_id}.json").is_file()
        assert scenario_id in catalog_ids

        threshold = entry.get("minimum_total_vessel_delay_minutes")
        if entry["intent"] == "scarcity":
            assert type(threshold) is int
            assert threshold > 0
        else:
            assert "minimum_total_vessel_delay_minutes" not in entry
