"""Tests for invoice and estimate comparison."""

from __future__ import annotations

from decimal import Decimal

from telegram_bot_starter.comparison import compare_positions, format_comparison_result
from telegram_bot_starter.models import LineItem


def test_compare_positions_reports_matches_and_differences() -> None:
    estimate = [
        LineItem("Кирпич", Decimal("10"), "шт", Decimal("25.00")),
        LineItem("Цемент", Decimal("2"), "меш", Decimal("400.00")),
    ]
    invoice = [
        LineItem("кирпич", Decimal("10"), "шт", Decimal("25.00")),
        LineItem("Цемент", Decimal("3"), "меш", Decimal("450.00")),
        LineItem("Доставка", Decimal("1"), "усл", Decimal("1000.00")),
    ]

    result = compare_positions(estimate, invoice)

    assert result.matched == ["Кирпич"]
    assert result.quantity_mismatches == ["Цемент: смета 2 меш, счёт 3 меш"]
    assert result.price_mismatches == ["Цемент: смета 400.00, счёт 450.00"]
    assert result.extra_in_invoice == ["Доставка"]


def test_format_comparison_result_for_equal_documents() -> None:
    result = compare_positions(
        [LineItem("Работа", Decimal("1"), "усл", Decimal("100.00"))],
        [LineItem("Работа", Decimal("1"), "усл", Decimal("100.00"))],
    )

    assert format_comparison_result(result).startswith("✅")
