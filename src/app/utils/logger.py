"""Logging configuration."""

import logging
import logging.handlers
from pathlib import Path
from app.config import Config


def configure_logging():
    """Configure application logging."""
    log_dir = Config.BASE_DIR / "logs"
    log_dir.mkdir(exist_ok=True)

    log_file = log_dir / "salary_slip_generator.log"

    # Create logger
    logger = logging.getLogger()
    logger.setLevel(logging.DEBUG if Config.DEBUG else logging.INFO)

    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.DEBUG if Config.DEBUG else logging.INFO)
    console_formatter = logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )
    console_handler.setFormatter(console_formatter)
    logger.addHandler(console_handler)

    # File handler
    file_handler = logging.handlers.RotatingFileHandler(
        log_file, maxBytes=10 * 1024 * 1024, backupCount=5
    )
    file_handler.setLevel(logging.DEBUG)
    file_formatter = logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )
    file_handler.setFormatter(file_formatter)
    logger.addHandler(file_handler)

    logger.debug(f"Logging configured. Log file: {log_file}")
