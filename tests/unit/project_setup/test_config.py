import pytest
from pydantic import ValidationError

from app.core.config import Settings


def test_settings_allow_startup_without_llm_api_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("LLM_API_KEY", raising=False)

    settings = Settings(_env_file=None)

    assert settings.llm_api_key is None


def test_settings_reject_invalid_log_level() -> None:
    with pytest.raises(ValidationError) as error:
        Settings(log_level="TRACE", _env_file=None)

    assert "log_level" in str(error.value)


def test_settings_repr_does_not_reveal_llm_api_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LLM_API_KEY", "top-secret-value")

    settings = Settings(_env_file=None)

    assert "top-secret-value" not in repr(settings)

