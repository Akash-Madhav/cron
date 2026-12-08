"""Production and local server entrypoint without Docker."""

from pathlib import Path
import sys

BACKEND_ROOT = Path(__file__).resolve().parent
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

import uvicorn

from app.core.config import Settings


def main() -> None:
    """Load environment settings and launch uvicorn."""
    settings = Settings.from_env()
    worker_count = settings.workers if settings.environment == "production" else 1
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        workers=worker_count,
        log_config=None,
        access_log=False,
    )


if __name__ == "__main__":
    main()
