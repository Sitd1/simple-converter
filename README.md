# simple-converter

Telegram-бот: присылаешь файл или фото документа, получаешь его в Markdown.

- PDF и картинки (png, jpg, tiff, bmp): pymupdf4llm. Разбирает layout и таблицы,
  сканы и фото распознаёт через Tesseract.
- docx, pptx, xlsx, xls, html, csv, json, xml, epub, txt: markitdown.

Размер файла: до 20 МБ (лимит Bot API).

## Запуск

```bash
cp .env.example .env   # вписать TELEGRAM_BOT_TOKEN, при желании ALLOWED_USERS
uv sync
uv run simple-converter   # или: uv run python -m converter
```

## Docker

```bash
cp .env.example .env   # вписать TELEGRAM_BOT_TOKEN
docker compose up -d --build
docker compose logs -f
```

Tesseract с русским и английским уже внутри образа. Переменные берутся из `.env`
через `env_file`, сам файл в образ не попадает.

## OCR

Для сканов и фото нужны языковые файлы Tesseract. Без них бот работает,
но сканы отдаёт пустыми и пишет об этом в лог при старте.

```bash
# macOS
brew install tesseract tesseract-lang
# Debian/Ubuntu
apt install tesseract-ocr tesseract-ocr-rus tesseract-ocr-eng
```

Папка tessdata ищется через `tesseract --list-langs`. Если бинарника нет в PATH,
задайте `TESSDATA_PREFIX=/path/to/tessdata`. Языки задаются в `.env`: `OCR_LANGUAGES=rus+eng`.

## Структура

- `src/converter/config.py` — настройки из `.env` (pydantic-settings)
- `src/converter/converter.py` — конвертация файла в Markdown, выбор движка по расширению
- `src/converter/bot.py` — Telegram-обработчики и запуск
