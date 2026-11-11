"""
Application settings.

All configuration comes from environment variables (or a local .env file).
Nothing secret is ever hardcoded here.
"""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Field names map to env vars: database_url -> DATABASE_URL (case-insensitive)
    database_url: str
    base_url: str = "http://localhost:8000"

    # Mounts the deliberately VULNERABLE demo routes under /demo.
    # Only ever "true" on your laptop. Never on the server.
    demo_mode: bool = False

    # In Phase 1 the app creates tables on startup. Once Alembic migrations
    # are adopted (Phase 2), set this false so migrations own the schema.
    auto_create_tables: bool = True

    # Redis connection for the cache + click queue. Empty = both disabled (app still works).
    redis_url: str = ""

    # MongoDB for click analytics. Empty = analytics read endpoint returns disabled.
    mongo_url: str = ""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


# One shared settings object for the whole app
settings = Settings()
