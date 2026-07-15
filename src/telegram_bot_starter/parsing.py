"""Parsing helpers for estimates and invoice PDF text."""

from __future__ import annotations

import csv
import re
from decimal import Decimal, InvalidOperation
from io import StringIO
from pathlib import Path

from telegram_bot_starter.models import LineItem

_FIELD_ALIASES = {
    "name": {"name", "item", "position", "title", "наименование", "позиция", "работа"},
    "quantity": {"quantity", "qty", "amount", "количество", "кол-во", "объем", "объём"},
    "unit": {"unit", "ед", "единица", "ед.изм", "единица измерения"},
    "price": {"price", "unit_price", "цена", "стоимость", "цена за единицу"},
}

_LINE_RE = re.compile(
    r"^\s*(?P<name>.+?)\s+"
    r"(?P<quantity>\d+(?:[\s.,]\d+)?)\s+"
    r"(?P<unit>[A-Za-zА-Яа-яёЁ.²³/]+)\s+"
    r"(?P<price>\d+(?:[\s.,]\d{2})?)\s*$"
)


def normalize_item_name(value: str) -> str:
    """Normalize item names for stable comparisons."""
    return " ".join(value.casefold().replace("ё", "е").split())


def parse_decimal(value: str) -> Decimal:
    """Parse decimal numbers written with spaces, commas, or dots."""
    normalized = value.strip().replace(" ", "").replace("\u00a0", "").replace(",", ".")
    try:
        return Decimal(normalized)
    except InvalidOperation as exc:
        raise ValueError(f"Cannot parse decimal value: {value!r}") from exc


def parse_estimate_csv(csv_text: str) -> list[LineItem]:
    """Parse an estimate CSV file into line items.

    Required columns may be written in English or Russian. Supported semantic
    fields are: name, quantity, unit, price.
    """
    reader = csv.DictReader(StringIO(csv_text))
    if not reader.fieldnames:
        raise ValueError("CSV file must contain a header row.")

    field_map = _build_field_map(reader.fieldnames)
    missing_fields = sorted(set(_FIELD_ALIASES) - set(field_map))
    if missing_fields:
        raise ValueError(f"CSV file is missing required columns: {', '.join(missing_fields)}")

    items: list[LineItem] = []
    for row_number, row in enumerate(reader, start=2):
        name = (row.get(field_map["name"]) or "").strip()
        if not name:
            continue
        try:
            items.append(
                LineItem(
                    name=name,
                    quantity=parse_decimal(row.get(field_map["quantity"], "")),
                    unit=(row.get(field_map["unit"]) or "").strip(),
                    price=parse_decimal(row.get(field_map["price"], "")),
                )
            )
        except ValueError as exc:
            raise ValueError(f"Invalid CSV value on row {row_number}: {exc}") from exc

    if not items:
        raise ValueError("CSV file does not contain estimate positions.")

    return items


def parse_invoice_text(text: str) -> list[LineItem]:
    """Parse invoice positions from extracted PDF text.

    Expected line format is close to: ``Name 2 шт 1500.00``. This starter parser
    is intentionally conservative; project-specific invoice templates can extend
    it later.
    """
    items: list[LineItem] = []
    for line in text.splitlines():
        match = _LINE_RE.match(line)
        if not match:
            continue
        items.append(
            LineItem(
                name=match.group("name").strip(" .-"),
                quantity=parse_decimal(match.group("quantity")),
                unit=match.group("unit"),
                price=parse_decimal(match.group("price")),
            )
        )

    if not items:
        raise ValueError("Could not find invoice positions in PDF text.")

    return items


def extract_pdf_text(path: Path) -> str:
    """Extract text from a PDF file with pypdf."""
    from pypdf import PdfReader

    reader = PdfReader(path)
    return "\n".join(page.extract_text() or "" for page in reader.pages)


def _build_field_map(fieldnames: list[str]) -> dict[str, str]:
    normalized_to_original = {normalize_item_name(field): field for field in fieldnames}
    field_map: dict[str, str] = {}
    for semantic_name, aliases in _FIELD_ALIASES.items():
        for alias in aliases:
            original = normalized_to_original.get(normalize_item_name(alias))
            if original:
                field_map[semantic_name] = original
                break
    return field_map
