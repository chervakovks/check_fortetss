"""Configuration helpers for the Telegram bot."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class BotConfig:
    """Runtime configuration for the bot."""

    token: str


def load_config() -> BotConfig:
    """Load bot configuration from environment variables or a local .env file."""
    _load_dotenv(Path(".env"))
    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    if not token or token == "replace-me-with-token-from-botfather":
        raise RuntimeError(
            "Set TELEGRAM_BOT_TOKEN to the token that BotFather gave you."
        )

    return BotConfig(token=token)


def _load_dotenv(path: Path) -> None:
    """Load simple KEY=value pairs from a .env file without overriding env vars."""
    if not path.exists():
        return

    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, value = stripped.split("=", maxsplit=1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value
