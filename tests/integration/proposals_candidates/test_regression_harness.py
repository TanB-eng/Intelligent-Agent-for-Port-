import asyncio
import json

from regression_harness import ARTIFACT, generate_sizes


def test_candidate_pareto_size_artifact_matches_all_regression_scenarios() -> None:
    expected = json.loads(ARTIFACT.read_text(encoding="utf-8"))
    actual = asyncio.run(generate_sizes())
    assert len(actual) == 30
    assert list(actual) == sorted(actual)
    assert actual == expected
