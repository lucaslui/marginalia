"""Single system configuration, read from the environment or a `.env` file."""

from functools import cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    database_url: str = "postgresql://marginalia:marginalia@localhost:5432/marginalia"
    qdrant_url: str = "http://localhost:6333"
    origins_allowed: list[str] = ["*"]

    # Worker-role model (see ADR 0002/`docs/spec/decisions/models.md`) used today only
    # for Paper metadata extraction (`ingestion.metadata`) — the full three-role model
    # factory is Phase 2 scope. `None` means "no key configured": metadata extraction
    # then degrades to an empty result rather than failing ingestion (user story 19:
    # CI must pass with no paid API key at all).
    groq_api_key: str | None = None
    groq_worker_model: str = "openai/gpt-oss-20b"


@cache
def get_settings() -> Settings:
    """Single instance read from the environment. Tests build `Settings(...)` directly."""
    return Settings()
