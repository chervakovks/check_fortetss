"""Command-line entry point for the Telegram bot."""

from __future__ import annotations

from telegram_bot_starter.bot import build_application
from telegram_bot_starter.config import load_config


def main() -> None:
    """Run the bot until the process is stopped."""
    config = load_config()
    application = build_application(config)
    application.run_polling(allowed_updates=None)


if __name__ == "__main__":
    main()
