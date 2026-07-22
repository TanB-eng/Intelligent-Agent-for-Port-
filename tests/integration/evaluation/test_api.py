from datetime import datetime, timezone

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.modules.evaluation import (
    EvaluationMetricSummary,
    EvaluationReport,
    EvaluationRun,
    ExactRatio,
)


def report_value():
    now = datetime(2026, 7, 21, tzinfo=timezone.utc)
    run = EvaluationRun(
        evaluation_id="evaluation-1", status="completed",
        scenario_ids=tuple(f"scenario-{index}" for index in range(10)),
        fcfs_repeats=1, single_agent_repeats=3, multi_agent_repeats=3,
        model_name="evaluation-fake", actual_model_versions=("evaluation-fake-v1",),
        prompt_versions={"selection": "v1"}, engine_version="engine-1", metrics_version="metrics-1",
        evaluation_config_hash="a" * 64, estimated_model_call_upper_bound=990,
        estimated_cost_upper_bound_cents=0, real_model_confirmed=False,
        started_at=now, completed_at=now,
    )
    metrics = tuple(
        EvaluationMetricSummary(
            metric_name=name,
            strategy=strategy,
            sample_count=3,
            median_numerator=1,
            median_denominator=1,
            q1_numerator=1,
            q1_denominator=1,
            q3_numerator=1,
            q3_denominator=1,
            paired_delta_median_numerator=None,
            paired_delta_median_denominator=None,
            unit="count",
        )
        for name, strategy in (("z_metric", "multi_agent"), ("a_metric", "fcfs"))
    )
    return EvaluationReport(
        evaluation=run, metrics=metrics,
        feasibility_rates={strategy: ExactRatio(numerator=1, denominator=1) for strategy in ("fcfs", "single_agent", "multi_agent")},
        preference_set_hash_check_passed=True, coordination_hypothesis_met=False,
        efficiency_non_inferiority_met=True, allowed_claim="No superiority claim.",
        model_call_count=0, elapsed_ms=0, estimated_cost_cents=0,
        audit_artifact_path="evaluation/evaluation-1.json",
    )


def test_latest_evaluation_api_is_read_only_and_closed() -> None:
    from app.modules.evaluation.router import create_router
    from app.modules.evaluation.service import EvaluationReportService

    report = report_value()

    class Repository:
        def __init__(self):
            self.reads = 0
            self.writes = 0
            self.model_calls = 0

        async def get_latest_report(self):
            self.reads += 1
            return report

    repository = Repository()
    app = FastAPI()
    router = create_router(EvaluationReportService(repository))
    app.include_router(router, prefix="/api/v1")
    response = TestClient(app).get("/api/v1/evaluations/latest")

    assert response.status_code == 200
    expected = report.model_copy(
        update={"metrics": tuple(sorted(report.metrics, key=lambda item: (item.metric_name, item.strategy)))}
    )
    assert response.json() == expected.model_dump(mode="json")
    assert repository.reads == 1
    assert repository.writes == repository.model_calls == 0
    assert [(method, route.path) for route in router.routes for method in route.methods] == [
        ("GET", "/evaluations/latest")
    ]


def test_latest_evaluation_api_returns_api_error_when_no_completed_report() -> None:
    from app.modules.evaluation.router import create_router
    from app.modules.evaluation.service import EvaluationReportService

    class Repository:
        async def get_latest_report(self):
            return None

    app = FastAPI()
    app.include_router(
        create_router(EvaluationReportService(Repository())),
        prefix="/api/v1",
    )
    response = TestClient(app).get("/api/v1/evaluations/latest")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "NOT_FOUND"
