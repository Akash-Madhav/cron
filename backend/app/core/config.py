"""Environment-driven application configuration."""

from dataclasses import dataclass, field
import os
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[2]


def _load_dotenv_if_present(env_path: Path) -> None:
    """Populate os.environ from a local .env file without overriding existing vars."""
    if not env_path.is_file():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


def _parse_bool(raw: str | None, default: bool) -> bool:
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _parse_csv(raw: str | None, default: list[str]) -> list[str]:
    if not raw:
        return list(default)
    items = [item.strip() for item in raw.split(",") if item.strip()]
    return items or list(default)


@dataclass(frozen=True)
class Settings:
    """Runtime settings loaded from environment variables."""

    app_name: str = "Backend Health Service"
    app_version: str = "1.0.0"
    environment: str = "development"
    host: str = "127.0.0.1"
    port: int = 8000
    workers: int = 1
    log_level: str = "INFO"
    log_format: str = "console"
    cors_origins: list[str] = field(default_factory=lambda: ["*"])
    docs_enabled: bool = True

    @classmethod
    def from_env(cls, env_file: Path | None = None) -> "Settings":
        """Create Settings from process environment variables and optional .env file."""
        if env_file is not None:
            _load_dotenv_if_present(env_file)
        else:
            local_env = Path(".env")
            _load_dotenv_if_present(local_env if local_env.is_file() else BACKEND_ROOT / ".env")

        env_name = os.getenv("APP_ENV", "development").strip().lower()
        docs_default = env_name != "production"
        log_fmt = os.getenv("LOG_FORMAT", "console").strip().lower()
        if log_fmt not in {"console", "json"}:
            log_fmt = "console"

        return cls(
            app_name=os.getenv("APP_NAME", "Backend Health Service").strip(),
            app_version=os.getenv("APP_VERSION", "1.0.0").strip(),
            environment=env_name,
            host=os.getenv("HOST", "127.0.0.1").strip(),
            port=int(os.getenv("PORT", "8000")),
            workers=max(1, int(os.getenv("WORKERS", "1"))),
            log_level=os.getenv("LOG_LEVEL", "INFO").strip().upper(),
            log_format=log_fmt,
            cors_origins=_parse_csv(os.getenv("CORS_ORIGINS"), ["*"]),
            docs_enabled=_parse_bool(os.getenv("DOCS_ENABLED"), docs_default),
        )
