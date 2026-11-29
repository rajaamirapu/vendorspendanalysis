"""Structured logging and lightweight observability helpers for VSP."""

from contextlib import contextmanager
import json
import logging
import os
import time
from typing import Any


class JsonFormatter(logging.Formatter):
    """Format log records as single-line JSON for log aggregators."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": self.formatTime(record, self.datefmt),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        extra_fields = getattr(record, "structured_fields", None)
        if isinstance(extra_fields, dict):
            payload.update(extra_fields)
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload, default=str)


def get_logger(name: str = "vsp") -> logging.Logger:
    """Return a configured logger honoring VSP_LOG_LEVEL and VSP_LOG_JSON."""
    logger = logging.getLogger(name)
    if logger.handlers:
        return logger

    level_name = os.getenv("VSP_LOG_LEVEL", "INFO").upper()
    level = getattr(logging, level_name, logging.INFO)
    logger.setLevel(level)
    logger.propagate = False

    handler = logging.StreamHandler()
    handler.setLevel(level)
    if os.getenv("VSP_LOG_JSON", "false").lower() in ("1", "true", "yes"):
        handler.setFormatter(JsonFormatter())
    else:
        handler.setFormatter(
            logging.Formatter("%(asctime)s | %(levelname)-8s | %(name)s | %(message)s")
        )
    logger.addHandler(handler)
    return logger


def log_event(
    logger: logging.Logger,
    level: int,
    event: str,
    **fields: Any,
) -> None:
    """Emit a structured event log with key-value context."""
    suffix = " ".join(f"{k}={v}" for k, v in fields.items())
    msg = f"{event} | {suffix}" if suffix else event
    logger.log(level, msg, extra={"structured_fields": {"event": event, **fields}})


@contextmanager
def observe_operation(logger: logging.Logger, operation: str, **fields: Any):
    """Measure duration and log start, completion, and failure for an operation."""
    start = time.perf_counter()
    log_event(logger, logging.INFO, f"{operation}.started", **fields)
    try:
        yield
    except Exception as exc:
        elapsed_ms = round((time.perf_counter() - start) * 1000, 2)
        log_event(
            logger,
            logging.ERROR,
            f"{operation}.failed",
            elapsed_ms=elapsed_ms,
            error_type=type(exc).__name__,
            error=str(exc),
            **fields,
        )
        raise
    else:
        elapsed_ms = round((time.perf_counter() - start) * 1000, 2)
        log_event(
            logger,
            logging.INFO,
            f"{operation}.completed",
            elapsed_ms=elapsed_ms,
            **fields,
        )
