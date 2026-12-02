from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Multi-Agent Development Workflow"

    # Gemini is the only supported LLM provider.
    gemini_api_key: str | None = None
    gemini_model: str = "gemini-3.6-flash"

    database_url: str = "sqlite:///./workflow.db"
    workspace_root: str = "./generated_projects"
    max_agent_iterations: int = 3
    max_test_repair_attempts: int = 2

    # Per-agent Gemini output budgets. These are maximums, not targets.
    planner_max_output_tokens: int = 2048
    coder_max_output_tokens: int = 8192
    repair_max_output_tokens: int = 6144
    max_output_retry_tokens: int = 12288

    max_prompt_chars: int = 20000
    max_repair_context_chars: int = 12000
    command_timeout_seconds: int = 120

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def workspace_path(self) -> Path:
        path = Path(self.workspace_root).resolve()
        path.mkdir(parents=True, exist_ok=True)
        return path


@lru_cache
def get_settings() -> Settings:
    return Settings()
