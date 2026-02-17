from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="AICODER_",
        extra="ignore",
    )

    app_name: str = "AI Coder Backend"
    app_env: str = "development"
    api_prefix: str = ""
    log_level: str = "INFO"

    llm_provider: str = "mock"
    preview_runner_image: str = "ai-coder-preview-runner:latest"
    preview_container_port: int = 3000
    preview_port_start: int = 4000
    preview_port_end: int = 4999
    preview_idle_timeout_minutes: int = 30
    preview_cleanup_interval_seconds: int = 60
    preview_projects_host_root: Path | None = None
    preview_public_base_url: str = "http://localhost"

    project_storage_root: Path = Field(
        default_factory=lambda: Path(__file__).resolve().parents[1] / "projects"
    )

    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:3000"])


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    settings = Settings()
    settings.project_storage_root.mkdir(parents=True, exist_ok=True)
    return settings
