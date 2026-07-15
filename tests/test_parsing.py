"""Tests for estimate and invoice parsing."""

from __future__ import annotations

from decimal import Decimal

import pytest

from telegram_bot_starter.parsing import parse_estimate_csv, parse_invoice_text


def test_parse_estimate_csv_supports_russian_headers() -> None:
    csv_text = "Наименование,Количество,Ед,Цена\nКирпич,10,шт,25.50\n"

    items = parse_estimate_csv(csv_text)

    assert len(items) == 1
    assert items[0].name == "Кирпич"
    assert items[0].quantity == Decimal("10")
    assert items[0].unit == "шт"
    assert items[0].price == Decimal("25.50")


def test_parse_invoice_text_reads_simple_position_lines() -> None:
    text = "Счет № 1\nКирпич красный 10 шт 25,50\nДоставка 1 усл 1000.00\n"

    items = parse_invoice_text(text)

    assert [item.name for item in items] == ["Кирпич красный", "Доставка"]
    assert items[0].price == Decimal("25.50")


def test_parse_invoice_text_requires_positions() -> None:
    with pytest.raises(ValueError, match="positions"):
        parse_invoice_text("Счет без табличной части")
