import os
from datetime import datetime, timezone
from pathlib import Path
from time import monotonic
from uuid import uuid4

from app.modules.concessions_fallback import build_runtime
from app.modules.deterministic_engine import ENGINE_VERSION, METRICS_VERSION
from app.modules.proposals_candidates import OpenAIProposalModel, create_candidate_runtime
from app.modules.reliability import CheckpointAdapter, ReliabilityRunner
from app.modules.run_api_frontend.router import get_default_run_service

from .audit import AuditObservationTrace, EvaluationAuditArtifact, EvaluationAuditWriter
from .config import EvaluationConfig, evaluation_config_hash
from .cost import CostEstimator
from .fcfs import FcfsArm
from .model_adapters import OpenAISingleAgentModel
from .models import CostAudit, EvaluationRun
from .persistence import EvaluationRepository
from .reporting import EvaluationReportAssembler
from .runner import EvaluationRunner
from .single_agent import SingleAgentArm
from .source import SourcePreparer


_PROJECT_ROOT = Path(__file__).resolve().parents[4]
_SERVER_ROOT = _PROJECT_ROOT / "server"
_PROMPT_VERSIONS = {
    "proposal": "proposal-v1",
    "selection": "single-selection-v1",
    "role_evaluation": "single-role-evaluation-v1",
    "coordination": "negotiation-response-v1",
}


class RecordingModelClient:
    def __init__(self, delegate) -> None:
        self._delegate = delegate
        self._responses = []

    async def complete(self, request):
        response = await self._delegate.complete(request)
        self._responses.append(response)
        return response

    @property
    def actual_model_versions(self) -> tuple[str, ...]:
        return tuple(sorted({item.actual_model_version for item in self._responses}))

    @property
    def call_count(self) -> int:
        return len(self._responses)

    @property
    def input_tokens(self) -> int:
        return sum(item.input_tokens for item in self._responses)

    @property
    def output_tokens(self) -> int:
        return sum(item.output_tokens for item in self._responses)

    @property
    def elapsed_ms(self) -> int:
        return sum(item.elapsed_ms for item in self._responses)


class EvaluationLifecycle:
    def __init__(
        self,
        *,
        config,
        run_service,
        checkpoints,
        repository,
        runner,
        model_recorder,
        report_assembler,
        audit_writer,
        evaluation_id_factory=None,
        clock=monotonic,
        now=None,
    ) -> None:
        self._config = config
        self._run_service = run_service
        self._checkpoints = checkpoints
        self._repository = repository
        self._runner = runner
        self._models = model_recorder
        self._reports = report_assembler
        self._audit = audit_writer
        self._evaluation_id = evaluation_id_factory or (
            lambda: f"evaluation-{uuid4().hex}"
        )
        self._clock = clock
        self._now = now or (lambda: datetime.now(timezone.utc))

    async def run(self, *, manage_resources: bool = True) -> CostAudit:
        if manage_resources:
            await self._run_service.start()
        started_clock = self._clock()
        started_at = self._now()
        evaluation_id = self._evaluation_id()
        estimate = CostEstimator().estimate(self._config.cost_assumptions(), mode="real")
        normalized = EvaluationConfig(
            mode="real",
            scenario_ids=self._config.scenario_ids,
            concurrency=self._config.concurrency,
            model_name=self._config.model_name,
            prompt_versions=_PROMPT_VERSIONS,
            engine_version=ENGINE_VERSION,
            metrics_version=METRICS_VERSION,
            max_input_tokens_per_call=self._config.max_input_tokens_per_call,
            max_output_tokens_per_call=self._config.max_output_tokens_per_call,
            input_cost_cents_per_1k_tokens=self._config.input_cost_cents_per_1k_tokens,
            output_cost_cents_per_1k_tokens=self._config.output_cost_cents_per_1k_tokens,
        )
        running = EvaluationRun(
            evaluation_id=evaluation_id,
            status="running",
            scenario_ids=self._config.scenario_ids,
            fcfs_repeats=1,
            single_agent_repeats=3,
            multi_agent_repeats=3,
            model_name=self._config.model_name,
            actual_model_versions=(),
            prompt_versions=_PROMPT_VERSIONS,
            engine_version=ENGINE_VERSION,
            metrics_version=METRICS_VERSION,
            evaluation_config_hash=evaluation_config_hash(normalized),
            estimated_model_call_upper_bound=estimate.model_call_upper_bound,
            estimated_cost_upper_bound_cents=estimate.cost_upper_bound_cents,
            real_model_confirmed=True,
            started_at=started_at,
            completed_at=None,
        )
        created = False
        try:
            await self._repository.initialize()
            await self._repository.create_run(running)
            created = True
            execution = await self._runner.run(
                evaluation_id,
                self._config.scenario_ids,
            )
            versions = self._models.actual_model_versions
            if len(versions) != 1:
                raise ValueError("real evaluation requires one actual model version")
            completed = running.model_copy(
                update={
                    "status": "completed",
                    "actual_model_versions": versions,
                    "completed_at": self._now(),
                }
            )
            actual_cost = _actual_cost_cents(self._config, self._models)
            artifact = _audit_artifact(
                completed,
                execution,
                self._models,
                elapsed_ms=int((self._clock() - started_clock) * 1000),
                estimated_cost_cents=estimate.cost_upper_bound_cents,
                actual_cost_cents=actual_cost,
            )
            artifact_path = self._audit.write(artifact)
            report = self._reports.build(
                run=completed,
                observations=execution.observations,
                model_call_count=self._models.call_count,
                elapsed_ms=artifact.elapsed_ms,
                estimated_cost_cents=estimate.cost_upper_bound_cents,
                audit_artifact_path=artifact_path,
            )
            await self._repository.update_run(completed)
            await self._repository.publish_completed_report(
                report,
                execution.runs,
                execution.observations,
            )
            return CostAudit(
                mode="real",
                estimated_cost_cents=estimate.cost_upper_bound_cents,
                actual_cost_cents=actual_cost,
            )
        except Exception:
            if created:
                await self._repository.update_run(
                    running.model_copy(
                        update={
                            "status": "failed",
                            "actual_model_versions": self._models.actual_model_versions,
                        }
                    )
                )
            raise
        finally:
            if manage_resources:
                await self._checkpoints.stop()
                await self._run_service.stop()
                await self._run_service.database.dispose()


class DefaultEvaluationCommand:
    def __init__(self, config, client) -> None:
        self._config = config
        self._client = client

    async def run(self) -> CostAudit:
        run_service = get_default_run_service()
        checkpoint_setting = os.environ.get("PORT_AGENT_CHECKPOINT_DB")
        checkpoint_path = Path(checkpoint_setting) if checkpoint_setting else _SERVER_ROOT / "checkpoints.db"
        checkpoints = CheckpointAdapter(checkpoint_path)
        recorder = RecordingModelClient(self._client)
        await run_service.start()
        try:
            proposals, candidates = await create_candidate_runtime(
                run_service.persistence,
                run_service.events,
                OpenAIProposalModel(recorder),
            )
            repository = EvaluationRepository(run_service.persistence)
            multi = ReliabilityRunner(
                checkpoint_adapter=checkpoints,
                runtime_factory=lambda client: build_runtime(
                    run_service.persistence,
                    run_service.events,
                    client,
                ),
                model_client=recorder,
                clock=monotonic,
            )
            single_model = OpenAISingleAgentModel(
                recorder,
                max_output_tokens=self._config.max_output_tokens_per_call,
            )
            lifecycle = EvaluationLifecycle(
                config=self._config,
                run_service=run_service,
                checkpoints=checkpoints,
                repository=repository,
                runner=EvaluationRunner(
                    source_preparer=SourcePreparer(
                        run_service.scenarios,
                        run_service.evaluation,
                        proposals,
                    ),
                    run_port=run_service.evaluation,
                    candidate_service=candidates,
                    single_arm=SingleAgentArm(single_model, single_model),
                    multi_runner=multi,
                    fcfs_arm=FcfsArm(run_service.evaluation),
                    repository=repository,
                    concurrency=self._config.concurrency,
                ),
                model_recorder=recorder,
                report_assembler=EvaluationReportAssembler(),
                audit_writer=EvaluationAuditWriter(
                    _PROJECT_ROOT / "tests" / "artifacts"
                ),
            )
            return await lifecycle.run(manage_resources=False)
        finally:
            await checkpoints.stop()
            await run_service.stop()
            await run_service.database.dispose()


def build_default_runner(config, client) -> DefaultEvaluationCommand:
    return DefaultEvaluationCommand(config, client)


def _actual_cost_cents(config, recorder) -> int:
    weighted = (
        recorder.input_tokens * config.input_cost_cents_per_1k_tokens
        + recorder.output_tokens * config.output_cost_cents_per_1k_tokens
    )
    return (weighted + 999) // 1000


def _audit_artifact(
    run,
    execution,
    recorder,
    *,
    elapsed_ms: int,
    estimated_cost_cents: int,
    actual_cost_cents: int,
) -> EvaluationAuditArtifact:
    return EvaluationAuditArtifact(
        evaluation_id=run.evaluation_id,
        evaluation_config_hash=run.evaluation_config_hash,
        mode="real",
        configured_model=run.model_name,
        actual_model_versions=run.actual_model_versions,
        prompt_versions=run.prompt_versions,
        engine_version=run.engine_version,
        metrics_version=run.metrics_version,
        model_call_count=recorder.call_count,
        input_tokens=recorder.input_tokens,
        output_tokens=recorder.output_tokens,
        elapsed_ms=elapsed_ms,
        estimated_cost_cents=estimated_cost_cents,
        actual_cost_cents=actual_cost_cents,
        strategy_run_ids=tuple(
            item.strategy_run_id for item in execution.runs.runs
        ),
        observations=tuple(
            AuditObservationTrace(
                evaluation_result_id=item.evaluation_result_id,
                strategy_run_id=item.strategy_run_id,
                reference_preference_set_id=item.reference_preference_set_id,
                preference_set_hash=item.preference_set_hash,
                snapshot_hash=item.snapshot_hash,
                policy_hash=item.policy_hash,
                plan_hash=item.plan_hash,
                metrics_hash=item.metrics_hash,
            )
            for item in execution.observations.observations
        ),
    )
