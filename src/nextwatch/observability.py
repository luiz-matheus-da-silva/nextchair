"""Logs as one JSON object per line (NFR-02, NFR-08).

Only named fields are written. Nothing here takes free text from a user.
"""

import json
import logging
from datetime import UTC, datetime

FIELDS = "fields"


def log_event(logger: logging.Logger, event: str, **fields: str | int) -> None:
    logger.info(event, extra={FIELDS: fields})


class JsonLines(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        line = {
            "time": datetime.fromtimestamp(record.created, UTC).isoformat(timespec="milliseconds"),
            "level": record.levelname.lower(),
            "logger": record.name,
            "event": record.getMessage(),
            **getattr(record, FIELDS, {}),
        }
        return json.dumps(line, ensure_ascii=False)


def configure_logging() -> None:
    """Our own logs only: other libraries keep their settings."""
    handler = logging.StreamHandler()
    handler.setFormatter(JsonLines())
    logger = logging.getLogger("nextwatch")
    logger.handlers = [handler]
    logger.setLevel(logging.INFO)
    logger.propagate = False
