from typing import Any


class EventParseError(ValueError):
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


class EventParseValidationError(EventParseError):
    pass


class ModelUnavailableError(EventParseError):
    code = "MODEL_UNAVAILABLE"
    status_code = 503
