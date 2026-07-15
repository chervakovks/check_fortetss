"""Telegram bot application setup and handlers."""

from __future__ import annotations

import tempfile
from pathlib import Path

from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters

from telegram_bot_starter.comparison import compare_positions, format_comparison_result
from telegram_bot_starter.config import BotConfig
from telegram_bot_starter.parsing import extract_pdf_text, parse_estimate_csv, parse_invoice_text

_ESTIMATE_ITEMS_KEY = "estimate_items"


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Send a short greeting when the user starts the bot."""
    del context
    user_name = update.effective_user.first_name if update.effective_user else "друг"
    if update.message:
        await update.message.reply_text(
            f"Привет, {user_name}! Пришли CSV-смету, а затем PDF-счёт — я сверю позиции."
        )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Explain available commands."""
    del context
    if update.message:
        await update.message.reply_text(
            "Как пользоваться:\n"
            "1. Отправь CSV-файл сметы с колонками name, quantity, unit, price.\n"
            "2. Затем отправь PDF счёта.\n"
            "3. Я извлеку позиции из PDF и сравню их со сметой.\n\n"
            "Команды:\n"
            "/start — начать заново\n"
            "/help — показать подсказку\n"
            "/reset — забыть загруженную смету"
        )


async def reset(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Forget the estimate stored for the current user."""
    if context.user_data is not None:
        context.user_data.pop(_ESTIMATE_ITEMS_KEY, None)
    if update.message:
        await update.message.reply_text("Готово: загруженная смета забыта.")


async def handle_document(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle uploaded CSV estimates and PDF invoices."""
    if not update.message or not update.message.document:
        return

    document = update.message.document
    file_name = document.file_name or ""
    suffix = Path(file_name).suffix.casefold()

    if suffix == ".csv":
        await _handle_estimate_csv(update, context)
        return

    if suffix == ".pdf":
        await _handle_invoice_pdf(update, context)
        return

    await update.message.reply_text("Поддерживаются только CSV-сметы и PDF-счета.")


async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Reply to plain text with workflow guidance."""
    del context
    if update.message:
        await update.message.reply_text(
            "Я работаю с файлами: сначала отправь CSV-смету, затем PDF-счёт."
        )


def build_application(config: BotConfig) -> Application:
    """Create and configure the Telegram application."""
    application = Application.builder().token(config.token).build()
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("reset", reset))
    application.add_handler(MessageHandler(filters.Document.ALL, handle_document))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))
    return application


async def _handle_estimate_csv(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    document = update.message.document
    with tempfile.TemporaryDirectory() as temp_dir:
        path = Path(temp_dir) / (document.file_name or "estimate.csv")
        telegram_file = await document.get_file()
        await telegram_file.download_to_drive(path)
        csv_text = path.read_text(encoding="utf-8-sig")

    try:
        estimate_items = parse_estimate_csv(csv_text)
    except ValueError as exc:
        await update.message.reply_text(f"Не смог прочитать смету: {exc}")
        return

    context.user_data[_ESTIMATE_ITEMS_KEY] = estimate_items
    await update.message.reply_text(
        f"Смета загружена: {len(estimate_items)} позиций. Теперь отправь PDF счёта."
    )


async def _handle_invoice_pdf(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    estimate_items = context.user_data.get(_ESTIMATE_ITEMS_KEY)
    if not estimate_items:
        await update.message.reply_text("Сначала отправь CSV-смету, потом PDF счёта.")
        return

    document = update.message.document
    with tempfile.TemporaryDirectory() as temp_dir:
        path = Path(temp_dir) / (document.file_name or "invoice.pdf")
        telegram_file = await document.get_file()
        await telegram_file.download_to_drive(path)
        pdf_text = extract_pdf_text(path)

    try:
        invoice_items = parse_invoice_text(pdf_text)
    except ValueError as exc:
        await update.message.reply_text(f"Не смог найти позиции в PDF: {exc}")
        return

    result = compare_positions(estimate_items, invoice_items)
    await update.message.reply_text(format_comparison_result(result))
