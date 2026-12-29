"""Single system configuration, read from the environment or a `.env` file."""

from functools import cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    database_url: str = "postgresql://marginalia:marginalia@localhost:5432/marginalia"
    qdrant_url: str = "http://localhost:6333"
    origins_allowed: list[str] = ["*"]


@cache
def get_settings() -> Settings:
    """Single instance read from the environment. Tests build `Settings(...)` directly."""
    return Settings()
