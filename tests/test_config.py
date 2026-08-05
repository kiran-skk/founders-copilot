from pathlib import Path

import pytest

from founders_copilot.config import load_settings


def test_defaults_when_nothing_is_set(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("FOUNDERS_COPILOT_DB_PATH", raising=False)
    monkeypatch.delenv("LOG_LEVEL", raising=False)
    monkeypatch.delenv("APP_ENV", raising=False)

    settings = load_settings()

    assert settings.anthropic_api_key is None
    assert settings.db_path == Path("founders_copilot.db")
    assert settings.log_level == "INFO"
    assert settings.app_env == "development"


def test_reads_every_variable_from_the_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test-123")
    monkeypatch.setenv("FOUNDERS_COPILOT_DB_PATH", "/data/founders_copilot.db")
    monkeypatch.setenv("LOG_LEVEL", "DEBUG")
    monkeypatch.setenv("APP_ENV", "production")

    settings = load_settings()

    assert settings.anthropic_api_key == "sk-test-123"
    assert settings.db_path == Path("/data/founders_copilot.db")
    assert settings.log_level == "DEBUG"
    assert settings.app_env == "production"
