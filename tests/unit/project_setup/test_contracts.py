from app.core.contracts import ApiError, ApiErrorBody, HealthResponse


def test_api_error_uses_the_platform_envelope() -> None:
    error = ApiError(
        error=ApiErrorBody(
            code="INTERNAL_ERROR",
            message="系统内部错误",
            details=None,
            trace_id="trace-123",
        )
    )

    assert error.model_dump() == {
        "error": {
            "code": "INTERNAL_ERROR",
            "message": "系统内部错误",
            "details": None,
            "trace_id": "trace-123",
        }
    }


def test_health_response_has_exact_fields() -> None:
    response = HealthResponse()

    assert response.model_dump() == {
        "status": "ok",
        "api_version": "v1",
        "engine_version": None,
    }

