"""
logger.py
---------
Centralised logging configuration for PrimeTrade Bot.

Provides a factory function that returns a module-level logger wired to both
a rotating file handler (logs/trading.log) and a coloured console handler so
that every layer of the application shares the same format and destinations.
"""

from __future__ import annotations

import logging
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path

# ---------------------------------------------------------------------------
# ANSI colour helpers (console only)
# ---------------------------------------------------------------------------

_RESET = "\033[0m"
_LEVEL_COLOURS: dict[int, str] = {
    logging.DEBUG: "\033[36m",  # Cyan
    logging.INFO: "\033[32m",  # Green
    logging.WARNING: "\033[33m",  # Yellow
    logging.ERROR: "\033[31m",  # Red
    logging.CRITICAL: "\033[41m",  # Red background
}


class _ColouredFormatter(logging.Formatter):
    """Formatter that injects ANSI colour codes around the level name."""

    def format(self, record: logging.LogRecord) -> str:  # noqa: D401
        colour = _LEVEL_COLOURS.get(record.levelno, _RESET)
        record.levelname = f"{colour}{record.levelname:<8}{_RESET}"
        return super().format(record)


# ---------------------------------------------------------------------------
# Public factory
# ---------------------------------------------------------------------------

_LOG_DIR = Path(__file__).resolve().parent.parent / "logs"
_LOG_FILE = _LOG_DIR / "trading.log"
_MAX_BYTES = 5 * 1024 * 1024  # 5 MB per file
_BACKUP_COUNT = 3  # keep last 3 rotated files

_FILE_FMT = "%(asctime)s | %(levelname)-8s | %(name)s | %(funcName)s:%(lineno)d | %(message)s"
_CONSOLE_FMT = "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
_DATE_FMT = "%Y-%m-%d %H:%M:%S"

# Track initialised loggers so we never double-add handlers
_initialised: set[str] = set()


def get_logger(name: str, level: int = logging.DEBUG) -> logging.Logger:
    """Return (or create) a logger with file + console handlers attached.

    Args:
        name:  Logger name — use ``__name__`` in each module.
        level: Minimum log level.  Defaults to DEBUG so every record is
               written to the log file while the console respects INFO.

    Returns:
        Configured :class:`logging.Logger` instance.
    """
    logger = logging.getLogger(name)

    if name in _initialised:
        return logger

    logger.setLevel(level)

    # ---- file handler (plain, rotating) -----------------------------------
    _LOG_DIR.mkdir(parents=True, exist_ok=True)
    file_handler = RotatingFileHandler(
        _LOG_FILE, maxBytes=_MAX_BYTES, backupCount=_BACKUP_COUNT, encoding="utf-8"
    )
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(logging.Formatter(_FILE_FMT, datefmt=_DATE_FMT))

    # ---- console handler (coloured, INFO+) --------------------------------
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)
    # Suppress colour when output is redirected (e.g. piped to a file)
    use_colour = hasattr(sys.stdout, "isatty") and sys.stdout.isatty()
    fmt = (
        _ColouredFormatter(_CONSOLE_FMT, datefmt=_DATE_FMT)
        if use_colour
        else logging.Formatter(_CONSOLE_FMT, datefmt=_DATE_FMT)
    )
    console_handler.setFormatter(fmt)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    logger.propagate = False

    _initialised.add(name)
    return logger
