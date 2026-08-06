import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    """Every environment variable this application reads, in one place
    (Milestone 12.3). Nothing else in the codebase should call
    `os.environ` directly for application configuration — read `settings`
    from here instead, so there is exactly one place that documents what
    can be configured and what it defaults to.
    """

    anthropic_api_key: str | None
    db_path: Path
    log_level: str
    app_env: str
    allowed_origins: tuple[str, ...]


def load_settings() -> Settings:
    return Settings(
        anthropic_api_key=os.environ.get("ANTHROPIC_API_KEY"),
        db_path=Path(os.environ.get("FOUNDERS_COPILOT_DB_PATH", "founders_copilot.db")),
        log_level=os.environ.get("LOG_LEVEL", "INFO"),
        app_env=os.environ.get("APP_ENV", "development"),
        allowed_origins=tuple(
            origin.strip()
            for origin in os.environ.get("ALLOWED_ORIGINS", "http://localhost:3000").split(",")
            if origin.strip()
        ),
    )


settings = load_settings()
