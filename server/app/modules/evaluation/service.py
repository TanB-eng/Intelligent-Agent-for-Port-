class EvaluationReportNotFound(RuntimeError):
    code = "NOT_FOUND"


class EvaluationReportService:
    def __init__(self, repository) -> None:
        self._repository = repository

    async def latest(self):
        report = await self._repository.get_latest_report()
        if report is None:
            raise EvaluationReportNotFound("evaluation report not found")
        return report.model_copy(
            update={
                "metrics": tuple(
                    sorted(
                        report.metrics,
                        key=lambda item: (item.metric_name, item.strategy),
                    )
                )
            }
        )
