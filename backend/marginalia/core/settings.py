"""Single system configuration, read from the environment or a `.env` file."""

from functools import cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    database_url: str = "postgresql://marginalia:marginalia@localhost:5432/marginalia"
    qdrant_url: str = "http://localhost:6333"
    origins_allowed: list[str] = ["*"]

    # Worker-role model (ADR 0002/`docs/spec/decisions/models.md`), resolved through the
    # model factory (`marginalia.core.models`) as `worker()`. `None` means "no key
    # configured": Paper metadata extraction (`ingestion.metadata`) then degrades to an
    # empty result rather than failing ingestion (user story 19: CI must pass with no
    # paid API key at all).
    groq_api_key: str | None = None
    groq_worker_model: str = "openai/gpt-oss-20b"

    # Generator-role model (ADR 0008, superseding ADR 0002 for this one role;
    # `docs/spec/decisions/models.md`), resolved through the model factory as
    # `generator()` — Researcher-facing answers and the Decision Engine's
    # structured-output calls (routing, guardrails) both ride on it. `None` means "no
    # key configured": nothing in Phase 2 calls `generator()` outside of real API wiring
    # (Task 3), so tests never need this set (seam 1 uses a fake `ModelClient` instead).
    anthropic_api_key: str | None = None
    generator_model: str = "claude-haiku-5-5"


@cache
def get_settings() -> Settings:
    """Single instance read from the environment. Tests build `Settings(...)` directly."""
    return Settings()
