"""Console and JSON logging configuration."""

from datetime import datetime, timezone
import json
import logging
import sys
from typing import Any


class JsonLogFormatter(logging.Formatter):
    """Format log records as single-line JSON for log aggregators."""

    _EXTRA_FIELDS = (
        "request_id",
        "method",
        "path",
        "status_code",
        "duration_ms",
        "ping_number",
        "client_ip",
        "user_agent",
        "payload",
    )

    def format(self, record: logging.LogRecord) -> str:
        """Serialize a LogRecord into structured JSON."""
        payload: dict[str, Any] = {
            "timestamp": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        for field in self._EXTRA_FIELDS:
            value = getattr(record, field, None)
            if value is not None:
                payload[field] = value
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload, default=str)


class ConsoleLogFormatter(logging.Formatter):
    """Human-readable console formatter for live terminal visibility."""

    def format(self, record: logging.LogRecord) -> str:
        """Render a clean timestamped console line."""
        ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        line = f"[{ts}] [{record.levelname}] {record.getMessage()}"
        if record.exc_info:
            line += "\n" + self.formatException(record.exc_info)
        return line


class FlushingStreamHandler(logging.StreamHandler):
    """StreamHandler that flushes every log line immediately to the console."""

    def emit(self, record: logging.LogRecord) -> None:
        super().emit(record)
        self.flush()


def configure_logging(level: str = "INFO", log_format: str = "console") -> None:
    """Configure root and uvicorn loggers to emit immediately to stdout."""
    numeric_level = getattr(logging, level.upper(), logging.INFO)
    handler = FlushingStreamHandler(sys.stdout)
    formatter = (
        JsonLogFormatter() if log_format == "json" else ConsoleLogFormatter()
    )
    handler.setFormatter(formatter)

    root_logger = logging.getLogger()
    root_logger.handlers.clear()
    root_logger.addHandler(handler)
    root_logger.setLevel(numeric_level)

    for logger_name in ("uvicorn", "uvicorn.error", "uvicorn.access"):
        uv_logger = logging.getLogger(logger_name)
        uv_logger.handlers.clear()
        uv_logger.propagate = True
        uv_logger.setLevel(numeric_level)
