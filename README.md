# simple-converter

Telegram-бот: присылаешь файл, получаешь его в Markdown.

Форматы: docx, pptx, xlsx, xls, pdf, html, csv, json, xml, epub, txt (до 20 МБ).

## Запуск

```bash
uv sync
export TELEGRAM_BOT_TOKEN=...        # токен от @BotFather
export ALLOWED_USERS=123456,789012   # необязательно: id пользователей, кому разрешён доступ
uv run bot.py
```
