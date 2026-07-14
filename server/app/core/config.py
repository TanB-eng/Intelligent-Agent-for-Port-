from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore",
        populate_by_name=True,
    )

    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = Field(
        default="INFO",
        validation_alias="APP_LOG_LEVEL",
    )
    serve_static: bool = Field(default=False, validation_alias="APP_SERVE_STATIC")
    web_dist_dir: Path = Field(
        default=Path("web/dist"),
        validation_alias="APP_WEB_DIST_DIR",
    )
    llm_base_url: str = Field(
        default="https://api.deepseek.com",
        validation_alias="LLM_BASE_URL",
    )
    llm_model: str = Field(default="deepseek-chat", validation_alias="LLM_MODEL")
    llm_api_key: SecretStr | None = Field(
        default=None,
        validation_alias="LLM_API_KEY",
    )

