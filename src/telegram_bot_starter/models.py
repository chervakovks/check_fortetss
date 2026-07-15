"""Domain models for invoice and estimate comparison."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class LineItem:
    """A single invoice or estimate position."""

    name: str
    quantity: Decimal
    unit: str
    price: Decimal

    @property
    def total(self) -> Decimal:
        """Return the calculated line total."""
        return self.quantity * self.price


@dataclass(frozen=True)
class ComparisonResult:
    """Human-readable comparison buckets."""

    matched: list[str]
    quantity_mismatches: list[str]
    price_mismatches: list[str]
    missing_in_invoice: list[str]
    extra_in_invoice: list[str]

    @property
    def has_differences(self) -> bool:
        """Return whether any comparison bucket contains a mismatch."""
        return any(
            [
                self.quantity_mismatches,
                self.price_mismatches,
                self.missing_in_invoice,
                self.extra_in_invoice,
            ]
        )
