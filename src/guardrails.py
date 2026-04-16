"""
Guardrails and structured logging for the AI Music Advisor.

Provides:
- get_logger()       — returns a named logger writing to both console and logs/advisor.log
- validate_user_input() — sanitizes and length-checks the user's text
"""

import logging
import os
import re
from pathlib import Path

# ---------------------------------------------------------------------------
# Logging setup
# ---------------------------------------------------------------------------

LOG_DIR = Path(__file__).parent.parent / "logs"
LOG_FILE = LOG_DIR / "advisor.log"

_loggers: dict = {}


def get_logger(name: str) -> logging.Logger:
    """
    Returns a named logger that writes structured output to:
      - console (INFO level)
      - logs/advisor.log (DEBUG level, persistent)

    Calling this multiple times with the same name is safe — it returns
    the same logger instance.
    """
    if name in _loggers:
        return _loggers[name]

    logger = logging.getLogger(f"music_advisor.{name}")
    logger.setLevel(logging.DEBUG)

    if not logger.handlers:
        # Console handler
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        console_fmt = logging.Formatter("[%(levelname)s] %(name)s — %(message)s")
        console_handler.setFormatter(console_fmt)

        # File handler
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        file_handler = logging.FileHandler(LOG_FILE, encoding="utf-8")
        file_handler.setLevel(logging.DEBUG)
        file_fmt = logging.Formatter(
            "%(asctime)s [%(levelname)s] %(name)s — %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
        file_handler.setFormatter(file_fmt)

        logger.addHandler(console_handler)
        logger.addHandler(file_handler)

    _loggers[name] = logger
    return logger


# ---------------------------------------------------------------------------
# Input validation
# ---------------------------------------------------------------------------

MIN_INPUT_LENGTH = 3
MAX_INPUT_LENGTH = 500

# Characters that are not part of natural language music requests
_UNSAFE_PATTERN = re.compile(r"[<>{};`]")


def validate_user_input(text: str) -> str:
    """
    Validates and lightly sanitizes a user's natural language input.

    Raises:
        ValueError: if the input is empty, too short, too long, or contains
                    characters that suggest prompt injection.

    Returns:
        The cleaned input string (stripped of leading/trailing whitespace).
    """
    if not isinstance(text, str):
        raise ValueError("Input must be a string.")

    cleaned = text.strip()

    if len(cleaned) < MIN_INPUT_LENGTH:
        raise ValueError(
            f"Input too short (minimum {MIN_INPUT_LENGTH} characters). "
            "Please describe what you want to listen to."
        )

    if len(cleaned) > MAX_INPUT_LENGTH:
        raise ValueError(
            f"Input too long (maximum {MAX_INPUT_LENGTH} characters). "
            "Please shorten your request."
        )

    if _UNSAFE_PATTERN.search(cleaned):
        raise ValueError(
            "Input contains unsupported characters. "
            "Please use plain text to describe what you want to hear."
        )

    return cleaned
