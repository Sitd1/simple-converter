# simple-converter

Telegram-бот: присылаешь файл, получаешь его в Markdown.

Форматы: docx, pptx, xlsx, xls, pdf, html, csv, json, xml, epub, txt (до 20 МБ).

## Запуск

```bash
cp .env.example .env   # вписать TELEGRAM_BOT_TOKEN, при желании ALLOWED_USERS
uv sync
uv run simple-converter   # или: uv run python -m converter
```

## Структура

- `src/converter/config.py` — настройки из `.env` (pydantic-settings)
- `src/converter/converter.py` — конвертация файла в Markdown (markitdown)
- `src/converter/bot.py` — Telegram-обработчики и запуск
