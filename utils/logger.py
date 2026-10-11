import json
import logging
import sys
import contextvars
from datetime import datetime, timezone
from typing import Any

from core.config import settings

# Context variable to hold the request_id for the current request context
request_id_ctx_var: contextvars.ContextVar[str | None] = contextvars.ContextVar("request_id", default=None)


class JSONFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        # Prioritize request_id from context variable so all logs within a request scope capture it
        request_id = request_id_ctx_var.get()
        if not request_id and hasattr(record, "request_id"):
            request_id = record.request_id

        log_data: dict[str, Any] = {
            "timestamp": datetime.fromtimestamp(record.created, tz=timezone.utc).isoformat(),
            "level": record.levelname,
            "message": record.getMessage(),
            "logger": record.name,
            "request_id": request_id,
            "environment": settings.ENV,
            "project": settings.PROJECT_NAME,
        }

        # Include exception traceback if present
        if record.exc_info:
            log_data["exception"] = self.formatException(record.exc_info)

        standard_record_attrs = {
            "name", "msg", "args", "levelname", "levelno", "pathname", "filename",
            "module", "exc_info", "exc_text", "stack_info", "lineno", "funcName",
            "created", "msecs", "relativeCreated", "thread", "threadName",
            "processName", "process", "request_id"
        }
        for key, value in record.__dict__.items():
            if key not in standard_record_attrs and not key.startswith("_") and not callable(value):
                log_data[key] = value

        return json.dumps(log_data)


def get_logger(name: str) -> logging.Logger:
    """
    Configure and return a standard logger instance formatted with JSON logs.
    """
    logger = logging.getLogger(name)
    logger.setLevel(logging.DEBUG if settings.DEBUG else logging.INFO)

    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(JSONFormatter())
        logger.addHandler(handler)
        logger.propagate = False

    return logger
