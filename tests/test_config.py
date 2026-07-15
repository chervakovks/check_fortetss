"""Tests for configuration loading."""

from __future__ import annotations

import pytest

from telegram_bot_starter.config import load_config


def test_load_config_reads_token(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "123:abc")

    config = load_config()

    assert config.token == "123:abc"


def test_load_config_reads_dotenv(
    monkeypatch: pytest.MonkeyPatch, tmp_path: pytest.TempPathFactory
) -> None:
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)
    monkeypatch.chdir(tmp_path)
    tmp_path.joinpath(".env").write_text("TELEGRAM_BOT_TOKEN=456:def\n", encoding="utf-8")

    config = load_config()

    assert config.token == "456:def"


def test_load_config_rejects_missing_token(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)

    with pytest.raises(RuntimeError, match="TELEGRAM_BOT_TOKEN"):
        load_config()
