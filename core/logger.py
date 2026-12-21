"""Per-run log files in ``data/logs/``."""

import logging
import os
import time
from datetime import datetime
from pathlib import Path

from core.paths import LOG_DIR


def cleanup_old_logs(log_dir: Path, retention_days: int = 7) -> None:
    """Delete log files that are empty or older than retention_days."""
    now = time.time()
    for log_file in log_dir.glob("*.log"):
        if log_file.is_file():
            try:
                if log_file.stat().st_size == 0:
                    os.remove(log_file)
                    continue

                if log_file.stat().st_mtime < now - (retention_days * 86400):
                    os.remove(log_file)
            except Exception:
                pass


def setup_logger(logger_name: str, log_base_name: str) -> logging.Logger:
    """
    Setup a logger with a file handler pointing to logs/ directory.
    Creates a new log file with timestamp on each call.
    Cleans up old logs.
    """
    log_dir = LOG_DIR
    log_dir.mkdir(parents=True, exist_ok=True)

    cleanup_old_logs(log_dir)

    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    log_filename = f"{log_base_name}_{timestamp}.log"
    log_path = log_dir / log_filename

    logger = logging.getLogger(logger_name)
    logger.setLevel(logging.INFO)

    if logger.hasHandlers():
        logger.handlers.clear()

    try:
        file_handler = logging.FileHandler(log_path, encoding="utf-8")
        formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s")
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    except Exception as e:
        print(f"Failed to setup file handler for {logger_name}: {e}")

    logger.propagate = False

    return logger
