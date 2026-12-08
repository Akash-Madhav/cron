"""Tests for environment configuration loading."""

from pathlib import Path

from app.core.config import Settings


def test_settings_loads_dotenv_file(tmp_path: Path, monkeypatch):
    for var in (
        "APP_ENV",
        "HOST",
        "PORT",
        "WORKERS",
        "DOCS_ENABLED",
        "LOG_LEVEL",
        "LOG_FORMAT",
    ):
        monkeypatch.delenv(var, raising=False)

    env_file = tmp_path / ".env"
    env_file.write_text(
        "\n".join(
            [
                "APP_ENV=production",
                "HOST=0.0.0.0",
                "PORT=9001",
                "WORKERS=4",
                "LOG_LEVEL=WARNING",
                "LOG_FORMAT=json",
            ]
        ),
        encoding="utf-8",
    )

    cfg = Settings.from_env(env_file=env_file)
    assert cfg.environment == "production"
    assert cfg.host == "0.0.0.0"
    assert cfg.port == 9001
    assert cfg.workers == 4
    assert cfg.log_level == "WARNING"
    assert cfg.log_format == "json"
    assert cfg.docs_enabled is False
