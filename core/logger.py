"""
core/logger.py
--------------
Rotating file logger with console fallback.
All modules obtain a child logger via get_logger(__name__).
"""

import logging
import os
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path

from core.constants import APP_DATA_SUBDIR, APP_NAME

# ---------------------------------------------------------------------------
# Log directory — %APPDATA%\WinExplorerHook\logs\
# ---------------------------------------------------------------------------
_LOG_DIR = Path(os.environ.get("APPDATA", "~")) / APP_DATA_SUBDIR / "logs"
_LOG_FILE = _LOG_DIR / "app.log"

_LOG_FORMAT = "%(asctime)s [%(levelname)-8s] %(name)s: %(message)s"
_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

_root_configured = False


def _configure_root() -> None:
    global _root_configured
    if _root_configured:
        return
    _root_configured = True

    _LOG_DIR.mkdir(parents=True, exist_ok=True)

    root = logging.getLogger(APP_NAME)
    root.setLevel(logging.DEBUG)

    # Rotating file handler — 5 MB × 3 files
    fh = RotatingFileHandler(
        _LOG_FILE,
        maxBytes=5 * 1024 * 1024,
        backupCount=3,
        encoding="utf-8",
    )
    fh.setLevel(logging.DEBUG)
    fh.setFormatter(logging.Formatter(_LOG_FORMAT, _DATE_FORMAT))
    root.addHandler(fh)

    # Console handler — only in dev (not frozen PyInstaller build)
    if not getattr(sys, "frozen", False):
        ch = logging.StreamHandler(sys.stdout)
        ch.setLevel(logging.INFO)
        ch.setFormatter(logging.Formatter(_LOG_FORMAT, _DATE_FORMAT))
        root.addHandler(ch)

    root.propagate = False


def get_logger(name: str) -> logging.Logger:
    """
    Return a child logger under the application root.

    Usage:
        from core.logger import get_logger
        log = get_logger(__name__)
    """
    _configure_root()
    # Prefix with APP_NAME so all loggers share the same root handlers
    if not name.startswith(APP_NAME):
        name = f"{APP_NAME}.{name}"
    return logging.getLogger(name)


def get_log_file_path() -> Path:
    return _LOG_FILE
