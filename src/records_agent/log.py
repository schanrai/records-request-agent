"""Structured logging. One JSON object per line, written to stderr.

Call `configure_logging` once at process start. Calling it again replaces
the handler, so lines are not duplicated. Library loggers are left alone.
"""

from __future__ import annotations

import json
import logging
import sys
from datetime import UTC, datetime
from typing import Any

from records_agent.config import Settings, load_settings


class StructuredFormatter(logging.Formatter):
    """Format a log record as a single JSON line."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.now(UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload, ensure_ascii=False, default=str)


def configure_logging(settings: Settings | None = None) -> logging.Logger:
    """Attach one stderr handler to the `records_agent` logger."""

    resolved = settings if settings is not None else load_settings()
    logger = logging.getLogger("records_agent")
    logger.setLevel(resolved.log_level.value)
    logger.handlers.clear()
    handler = logging.StreamHandler(sys.stderr)
    handler.setFormatter(StructuredFormatter())
    logger.addHandler(handler)
    logger.propagate = False
    return logger
