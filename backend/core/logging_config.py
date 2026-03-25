from __future__ import annotations

import logging
from logging.config import dictConfig
from pathlib import Path

from backend.core.config import BASE_DIR


def configure_logging(log_level: str = "INFO") -> None:
    """Configure console and file logging for the application."""

    log_directory = BASE_DIR / "logs"
    log_directory.mkdir(parents=True, exist_ok=True)
    log_file = log_directory / "banking_assistant.log"

    dictConfig(
        {
            "version": 1,
            "disable_existing_loggers": False,
            "formatters": {
                "standard": {
                    "format": "%(asctime)s | %(levelname)s | %(name)s | %(message)s",
                }
            },
            "handlers": {
                "console": {
                    "class": "logging.StreamHandler",
                    "formatter": "standard",
                    "level": log_level,
                },
                "file": {
                    "class": "logging.handlers.RotatingFileHandler",
                    "formatter": "standard",
                    "level": log_level,
                    "filename": str(log_file),
                    "maxBytes": 1_048_576,
                    "backupCount": 3,
                    "encoding": "utf-8",
                },
            },
            "root": {
                "handlers": ["console", "file"],
                "level": log_level,
            },
        }
    )

    logging.getLogger(__name__).info("Logging configured. Log file: %s", log_file)
