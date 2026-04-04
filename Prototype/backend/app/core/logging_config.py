# app/core/logging_config.py
"""
Configures structured JSON logging for the entire application.

Every log record emitted by any logger in this process will be formatted as
a single JSON line — easy to parse in Render's log drain or any log aggregator.

Fields in every record:
  timestamp, level, logger, message
  + any extras passed via extra={} or LogRecord attributes
"""

import logging
import sys
from pythonjsonlogger.jsonlogger import JsonFormatter


def setup_logging():
    formatter = JsonFormatter(
        fmt="%(asctime)s %(levelname)s %(name)s %(message)s",
        rename_fields={"asctime": "timestamp", "levelname": "level", "name": "logger"},
    )

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(formatter)

    root = logging.getLogger()
    root.handlers = []
    root.addHandler(handler)
    root.setLevel(logging.INFO)

    # Quiet down noisy third-party loggers
    for noisy in ("insightface", "onnxruntime", "uvicorn.access"):
        logging.getLogger(noisy).setLevel(logging.WARNING)
