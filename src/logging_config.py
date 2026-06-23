"""JSON logging configuration for safe workflow events."""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from typing import Any


class JsonEventFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        for field in ("event_name", "ticket_id", "component", "status", "duration_ms"):
            value = getattr(record, field, None)
            if value is not None:
                payload[field] = value
        return json.dumps(payload, default=str)


class SupportFlowStreamHandler(logging.StreamHandler):
    """Marker handler used to avoid duplicate configuration."""


def configure_logging(level: str = "INFO") -> None:
    root_logger = logging.getLogger()
    if any(isinstance(handler, SupportFlowStreamHandler) for handler in root_logger.handlers):
        return
    handler = SupportFlowStreamHandler()
    handler.setFormatter(JsonEventFormatter())
    root_logger.addHandler(handler)
    root_logger.setLevel(level)
