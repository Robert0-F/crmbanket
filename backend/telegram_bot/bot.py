"""python-telegram-bot v21 long-polling runner."""

from __future__ import annotations

import logging

from asgiref.sync import sync_to_async
from django.conf import settings
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters

from telegram_bot.parser import EXAMPLE
from telegram_bot.services import process_text

process_text_async = sync_to_async(process_text, thread_sensitive=True)

logger = logging.getLogger(__name__)


def _allowed(chat_id: int | str) -> bool:
    allowed = settings.TELEGRAM_ALLOWED_CHAT_IDS
    if not allowed:
        return True
    return str(chat_id) in {str(x) for x in allowed}


async def start_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.effective_chat or not _allowed(update.effective_chat.id):
        if update.message:
            await update.message.reply_text("Доступ запрещён.")
        return
    await update.message.reply_text(
        "CRMBanket бот.\nПришлите заявку текстом.\n\n" + EXAMPLE
    )


async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.effective_chat or not _allowed(update.effective_chat.id):
        if update.message:
            await update.message.reply_text("Доступ запрещён.")
        return
    await update.message.reply_text(EXAMPLE)


async def on_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message or not update.effective_chat:
        return
    if not _allowed(update.effective_chat.id):
        await update.message.reply_text("Доступ запрещён.")
        return
    text = update.message.text or ""
    try:
        reply = await process_text_async(
            text,
            chat_id=str(update.effective_chat.id),
            message_id=str(update.message.message_id),
        )
    except Exception:
        logger.exception("Telegram process failed")
        reply = "Ошибка обработки. Попробуйте ещё раз или проверьте формат.\n\n" + EXAMPLE
    await update.message.reply_text(reply)


def build_application() -> Application:
    token = settings.TELEGRAM_BOT_TOKEN
    if not token:
        raise RuntimeError("TELEGRAM_BOT_TOKEN не задан в окружении.")
    app = Application.builder().token(token).build()
    app.add_handler(CommandHandler("start", start_cmd))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_text))
    return app


def run_polling():
    app = build_application()
    logger.info("Starting Telegram long polling…")
    app.run_polling(allowed_updates=Update.ALL_TYPES)
