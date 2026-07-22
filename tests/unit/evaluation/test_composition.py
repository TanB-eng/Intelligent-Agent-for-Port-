import asyncio
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from app.core.model_client import StructuredModelRequest, StructuredModelResponse
from app.modules.evaluation.cli import EvaluationCliConfig

from test_cli import config_payload
from test_publication import publication_values


NOW = datetime(2026, 7, 21, tzinfo=timezone.utc)


class Database:
    def __init__(self, calls):
        self.calls = calls

    async def dispose(self):
        self.calls.append("dispose")


class RunService:
    def __init__(self, calls):
        self.calls = calls
        self.database = Database(calls)

    async def start(self):
        self.calls.append("start")

    async def stop(self):
        self.calls.append("stop")


class Checkpoints:
    def __init__(self, calls):
        self.calls = calls

    async def stop(self):
        self.calls.append("checkpoints-stop")


class Repository:
    def __init__(self, calls):
        self.calls = calls
        self.created = None
        self.updated = []
        self.published = None

    async def initialize(self):
        self.calls.append("repository-initialize")

    async def create_run(self, run):
        self.created = run
        self.calls.append("create-running")

    async def update_run(self, run):
        self.updated.append(run)
        self.calls.append(f"update-{run.status}")

    async def publish_completed_report(self, report, runs, observations):
        self.published = (report, runs, observations)
        self.calls.append("publish")


class AuditWriter:
    def __init__(self, calls):
        self.calls = calls
        self.artifact = None

    def write(self, artifact):
        self.artifact = artifact
        self.calls.append("audit")
        return f"evaluation/{artifact.evaluation_id}.json"


class Recorder:
    actual_model_versions = ("actual-model-v1",)
    call_count = 4
    input_tokens = 100
    output_tokens = 50
    elapsed_ms = 40


class ReportAssembler:
    def __init__(self, template):
        self.template = template

    def build(self, *, run, audit_artifact_path, model_call_count, elapsed_ms, estimated_cost_cents, **_):
        return self.template.model_copy(
            update={
                "evaluation": run,
                "audit_artifact_path": audit_artifact_path,
                "model_call_count": model_call_count,
                "elapsed_ms": elapsed_ms,
                "estimated_cost_cents": estimated_cost_cents,
            }
        )


def test_recording_model_client_keeps_only_bounded_usage_metadata() -> None:
    from app.modules.evaluation.composition import RecordingModelClient

    class Client:
        async def complete(self, request):
            return StructuredModelResponse(
                json_payload={"option_id": "option-1"},
                configured_model="configured-model",
                actual_model_version="actual-model-v1",
                input_tokens=11,
                output_tokens=7,
                elapsed_ms=13,
            )

    recorder = RecordingModelClient(Client())
    response = asyncio.run(
        recorder.complete(
            StructuredModelRequest(
                purpose="selection",
                prompt_version="v1",
                input_payload={"secret": "must-not-be-retained"},
                output_schema_name="Selection",
                max_output_tokens=10,
            )
        )
    )

    assert response.json_payload == {"option_id": "option-1"}
    assert recorder.actual_model_versions == ("actual-model-v1",)
    assert recorder.call_count == 1
    assert recorder.input_tokens == 11
    assert recorder.output_tokens == 7
    assert recorder.elapsed_ms == 13
    assert not hasattr(recorder, "requests")


def test_evaluation_lifecycle_publishes_audited_batch_and_closes_resources() -> None:
    from app.modules.evaluation.composition import EvaluationLifecycle

    calls = []
    _, runs, observations, report = publication_values()
    repository = Repository(calls)
    audit_writer = AuditWriter(calls)

    class Runner:
        async def run(self, evaluation_id, scenario_ids):
            calls.append(("run", evaluation_id, scenario_ids))
            return SimpleNamespace(runs=runs, observations=observations)

    times = iter((10.0, 10.5))
    dates = iter((NOW, NOW + timedelta(seconds=1)))
    lifecycle = EvaluationLifecycle(
        config=EvaluationCliConfig.model_validate(config_payload()),
        run_service=RunService(calls),
        checkpoints=Checkpoints(calls),
        repository=repository,
        runner=Runner(),
        model_recorder=Recorder(),
        report_assembler=ReportAssembler(report),
        audit_writer=audit_writer,
        evaluation_id_factory=lambda: "evaluation-real-1",
        clock=lambda: next(times),
        now=lambda: next(dates),
    )

    cost = asyncio.run(lifecycle.run())

    assert repository.created.status == "running"
    assert repository.updated[-1].status == "completed"
    assert repository.updated[-1].actual_model_versions == ("actual-model-v1",)
    assert repository.published[1:] == (runs, observations)
    assert audit_writer.artifact.strategy_run_ids == tuple(
        item.strategy_run_id for item in runs.runs
    )
    assert len(audit_writer.artifact.observations) == 90
    assert cost.mode == "real"
    assert cost.actual_cost_cents == 1
    assert calls[-3:] == ["checkpoints-stop", "stop", "dispose"]


def test_evaluation_lifecycle_marks_failed_and_publishes_nothing() -> None:
    from app.modules.evaluation.composition import EvaluationLifecycle

    calls = []
    _, _, _, report = publication_values()
    repository = Repository(calls)
    audit_writer = AuditWriter(calls)

    class Runner:
        async def run(self, evaluation_id, scenario_ids):
            raise RuntimeError("model failed")

    lifecycle = EvaluationLifecycle(
        config=EvaluationCliConfig.model_validate(config_payload()),
        run_service=RunService(calls),
        checkpoints=Checkpoints(calls),
        repository=repository,
        runner=Runner(),
        model_recorder=Recorder(),
        report_assembler=ReportAssembler(report),
        audit_writer=audit_writer,
        evaluation_id_factory=lambda: "evaluation-real-2",
        clock=lambda: 10.0,
        now=lambda: NOW,
    )

    with pytest.raises(RuntimeError, match="model failed"):
        asyncio.run(lifecycle.run())

    assert repository.updated[-1].status == "failed"
    assert repository.published is None
    assert audit_writer.artifact is None
    assert calls[-3:] == ["checkpoints-stop", "stop", "dispose"]
