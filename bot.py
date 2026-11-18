"""Telegram-бот: присылаешь файл, получаешь его в Markdown.

Запуск:
    uv sync
    export TELEGRAM_BOT_TOKEN=...        # токен от @BotFather
    export ALLOWED_USERS=123456,789012   # необязательно: кому можно пользоваться
    uv run bot.py
"""

import asyncio
import logging
import os
import tempfile
from pathlib import Path

from markitdown import MarkItDown
from telegram import Update
from telegram.constants import ChatAction
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
ALLOWED_USERS = {
    int(x) for x in os.getenv("ALLOWED_USERS", "").split(",") if x.strip()
}
MAX_SIZE = 20 * 1024 * 1024  # больше 20 МБ бот скачать не может (лимит Bot API)
SUPPORTED = {
    ".docx", ".pptx", ".xlsx", ".xls", ".pdf", ".html", ".htm",
    ".csv", ".json", ".xml", ".epub", ".txt",
}

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("md-bot")

_markitdown = MarkItDown()


def convert(path: Path) -> str:
    """Единственное место, где выбирается конвертер.

    Чтобы перейти на Docling или Pandoc, достаточно переписать эту функцию.
    """
    return _markitdown.convert(str(path)).text_content


def is_allowed(update: Update) -> bool:
    return not ALLOWED_USERS or update.effective_user.id in ALLOWED_USERS


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_allowed(update):
        return
    formats = ", ".join(sorted(ext.lstrip(".") for ext in SUPPORTED))
    await update.message.reply_text(
        "Пришлите файл, и я верну его в Markdown.\n"
        f"Форматы: {formats}.\nРазмер: до 20 МБ."
    )


async def handle_document(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_allowed(update):
        await update.message.reply_text("У вас нет доступа к этому боту.")
        return

    doc = update.message.document
    name = Path(doc.file_name or "file").name
    ext = Path(name).suffix.lower()

    if ext not in SUPPORTED:
        await update.message.reply_text(f"Формат {ext or 'без расширения'} не поддерживается.")
        return
    if doc.file_size and doc.file_size > MAX_SIZE:
        await update.message.reply_text("Файл больше 20 МБ, бот не может его скачать.")
        return

    await update.message.chat.send_action(ChatAction.UPLOAD_DOCUMENT)

    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / name
        dst = Path(tmp) / f"{src.stem}.md"
        try:
            tg_file = await doc.get_file()
            await tg_file.download_to_drive(src)
            # Конвертация синхронная, уводим её в поток, чтобы бот не зависал
            markdown = await asyncio.to_thread(convert, src)
        except Exception:
            log.exception("Не удалось сконвертировать %s", name)
            await update.message.reply_text("Не получилось сконвертировать этот файл.")
            return

        if not markdown.strip():
            await update.message.reply_text(
                "Текста в файле не нашлось. Скорее всего, это скан, для него нужен OCR."
            )
            return

        dst.write_text(markdown, encoding="utf-8")
        with dst.open("rb") as f:
            await update.message.reply_document(document=f, filename=dst.name)

    log.info("Готово: %s (%d символов)", name, len(markdown))


async def handle_other(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if is_allowed(update):
        await update.message.reply_text("Пришлите файл как документ, я верну Markdown.")


def main() -> None:
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler(["start", "help"], start))
    # Только новые сообщения в чате: у отредактированных сообщений и постов
    # в каналах update.message пустой, обработчики бы падали.
    new_msg = filters.UpdateType.MESSAGE
    app.add_handler(MessageHandler(new_msg & filters.Document.ALL, handle_document))
    app.add_handler(MessageHandler(new_msg & ~filters.COMMAND, handle_other))
    app.run_polling()


if __name__ == "__main__":
    main()