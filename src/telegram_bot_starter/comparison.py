"""Compare invoice positions with estimate positions."""

from __future__ import annotations

from decimal import Decimal

from telegram_bot_starter.models import ComparisonResult, LineItem
from telegram_bot_starter.parsing import normalize_item_name


def compare_positions(
    estimate_items: list[LineItem],
    invoice_items: list[LineItem],
    *,
    price_tolerance: Decimal = Decimal("0.01"),
) -> ComparisonResult:
    """Compare invoice items against estimate items by normalized item name."""
    estimate_by_name = {normalize_item_name(item.name): item for item in estimate_items}
    invoice_by_name = {normalize_item_name(item.name): item for item in invoice_items}

    matched: list[str] = []
    quantity_mismatches: list[str] = []
    price_mismatches: list[str] = []

    for key, estimate_item in estimate_by_name.items():
        invoice_item = invoice_by_name.get(key)
        if not invoice_item:
            continue

        line_has_mismatch = False
        if estimate_item.quantity != invoice_item.quantity:
            line_has_mismatch = True
            quantity_mismatches.append(
                f"{estimate_item.name}: смета {estimate_item.quantity} {estimate_item.unit}, "
                f"счёт {invoice_item.quantity} {invoice_item.unit}"
            )

        if abs(estimate_item.price - invoice_item.price) > price_tolerance:
            line_has_mismatch = True
            price_mismatches.append(
                f"{estimate_item.name}: смета {estimate_item.price}, счёт {invoice_item.price}"
            )

        if not line_has_mismatch:
            matched.append(estimate_item.name)

    return ComparisonResult(
        matched=matched,
        quantity_mismatches=quantity_mismatches,
        price_mismatches=price_mismatches,
        missing_in_invoice=[
            item.name for key, item in estimate_by_name.items() if key not in invoice_by_name
        ],
        extra_in_invoice=[
            item.name for key, item in invoice_by_name.items() if key not in estimate_by_name
        ],
    )


def format_comparison_result(result: ComparisonResult) -> str:
    """Format comparison result for Telegram."""
    lines: list[str] = []
    if not result.has_differences:
        lines.append("✅ Счёт совпадает со сметой.")
    else:
        lines.append("⚠️ Найдены расхождения между счётом и сметой.")

    if result.matched:
        lines.append("\nСовпали:")
        lines.extend(f"• {name}" for name in result.matched)
    if result.quantity_mismatches:
        lines.append("\nРасхождения по количеству:")
        lines.extend(f"• {line}" for line in result.quantity_mismatches)
    if result.price_mismatches:
        lines.append("\nРасхождения по цене:")
        lines.extend(f"• {line}" for line in result.price_mismatches)
    if result.missing_in_invoice:
        lines.append("\nЕсть в смете, но нет в счёте:")
        lines.extend(f"• {name}" for name in result.missing_in_invoice)
    if result.extra_in_invoice:
        lines.append("\nЕсть в счёте, но нет в смете:")
        lines.extend(f"• {name}" for name in result.extra_in_invoice)

    return "\n".join(lines)
