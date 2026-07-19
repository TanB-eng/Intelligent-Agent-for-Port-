from typing import Any


class RunApiError(ValueError):
    code = "VALIDATION_ERROR"
    status_code = 422

    def __init__(
        self,
        message: str,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.details = details


class RunValidationError(RunApiError):
    pass


class RunNotFoundError(RunApiError):
    code = "NOT_FOUND"
    status_code = 404


class RunAlreadyActiveError(RunApiError):
    code = "RUN_ALREADY_ACTIVE"
    status_code = 409
