"""Telegram-бот: присылаешь файл, получаешь его в Markdown.

Запуск:
    cp .env.example .env   # и вписать TELEGRAM_BOT_TOKEN
    uv sync
    uv run simple-converter
"""

import asyncio
import logging
import sys
import tempfile
from pathlib import Path

from pydantic import ValidationError
from telegram import Update
from telegram.constants import ChatAction
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

from converter.config import Settings
from converter.converter import SUPPORTED, Converter

log = logging.getLogger("md-bot")


def is_allowed(update: Update, settings: Settings) -> bool:
    return not settings.allowed_users or update.effective_user.id in settings.allowed_users


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    settings: Settings = context.bot_data["settings"]
    if not is_allowed(update, settings):
        return
    formats = ", ".join(sorted(ext.lstrip(".") for ext in SUPPORTED))
    await update.message.reply_text(
        "Пришлите файл или фото документа, и я верну его в Markdown.\n"
        f"Форматы: {formats}.\nРазмер: до {settings.max_file_size // (1024 * 1024)} МБ."
    )


async def _convert_and_reply(
    update: Update, context: ContextTypes.DEFAULT_TYPE, tg_obj, name: str
) -> None:
    """Скачать объект Telegram (документ или фото) во временную папку и ответить .md."""
    converter: Converter = context.bot_data["converter"]
    await update.message.chat.send_action(ChatAction.UPLOAD_DOCUMENT)

    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / name
        dst = Path(tmp) / f"{src.stem}.md"
        try:
            tg_file = await tg_obj.get_file()
            await tg_file.download_to_drive(src)
            # Конвертация синхронная, уводим её в поток, чтобы бот не зависал
            markdown = await asyncio.to_thread(converter.convert, src)
        except Exception:
            log.exception("Не удалось сконвертировать %s", name)
            await update.message.reply_text("Не получилось сконвертировать этот файл.")
            return

        if not markdown.strip():
            if converter.ocr_available:
                msg = "Текста в файле не нашлось."
            else:
                msg = (
                    "Текста в файле не нашлось, а OCR на сервере не настроен: "
                    "нет языковых файлов Tesseract."
                )
            await update.message.reply_text(msg)
            return

        dst.write_text(markdown, encoding="utf-8")
        with dst.open("rb") as f:
            await update.message.reply_document(document=f, filename=dst.name)

    log.info("Готово: %s (%d символов)", name, len(markdown))


async def handle_document(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    settings: Settings = context.bot_data["settings"]
    if not is_allowed(update, settings):
        await update.message.reply_text("У вас нет доступа к этому боту.")
        return

    doc = update.message.document
    name = Path(doc.file_name or "file").name
    ext = Path(name).suffix.lower()

    if ext not in SUPPORTED:
        await update.message.reply_text(f"Формат {ext or 'без расширения'} не поддерживается.")
        return
    if doc.file_size and doc.file_size > settings.max_file_size:
        await update.message.reply_text("Файл слишком большой, бот не может его скачать.")
        return

    await _convert_and_reply(update, context, doc, name)


async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Фото документа: Telegram сжимает его в jpg, распознаём через OCR."""
    if not is_allowed(update, context.bot_data["settings"]):
        await update.message.reply_text("У вас нет доступа к этому боту.")
        return
    photo = update.message.photo[-1]  # последний элемент — самое большое разрешение
    await _convert_and_reply(update, context, photo, f"photo_{photo.file_unique_id}.jpg")


async def handle_other(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if is_allowed(update, context.bot_data["settings"]):
        await update.message.reply_text("Пришлите файл как документ или фото, я верну Markdown.")


def build_app(settings: Settings) -> Application:
    app = Application.builder().token(settings.telegram_bot_token.get_secret_value()).build()
    app.bot_data["settings"] = settings
    app.bot_data["converter"] = Converter(settings.ocr_languages, settings.ocr_dpi)

    app.add_handler(CommandHandler(["start", "help"], start))
    # Только новые сообщения в чате: у отредактированных сообщений и постов
    # в каналах update.message пустой, обработчики бы падали.
    new_msg = filters.UpdateType.MESSAGE
    app.add_handler(MessageHandler(new_msg & filters.Document.ALL, handle_document))
    app.add_handler(MessageHandler(new_msg & filters.PHOTO, handle_photo))
    app.add_handler(MessageHandler(new_msg & ~filters.COMMAND, handle_other))
    return app


def main() -> None:
    try:
        settings = Settings()
    except ValidationError as e:
        missing = [str(err["loc"][0]).upper() for err in e.errors() if err["type"] == "missing"]
        if missing:
            sys.exit(f"Не заданы настройки: {', '.join(missing)}. Заполните .env (см. .env.example).")
        sys.exit(f"Ошибка в настройках:\n{e}")

    logging.basicConfig(
        level=settings.log_level.upper(), format="%(asctime)s %(levelname)s %(message)s"
    )
    app = build_app(settings)
    converter: Converter = app.bot_data["converter"]
    if converter.ocr_available:
        log.info("OCR включён: tessdata=%s, языки=%s", converter.tessdata, converter.ocr_languages)
    else:
        log.warning(
            "OCR выключен: не найдены языковые файлы Tesseract. Установите tesseract "
            "с языками или задайте TESSDATA_PREFIX. Сканы и фото распознаваться не будут."
        )
    app.run_polling()


if __name__ == "__main__":
    main()
