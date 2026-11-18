"""Настройки бота из переменных окружения и ``.env``.

Токен хранится как ``SecretStr``: не попадает в repr и логи.
"""

from __future__ import annotations

from typing import Annotated

from pydantic import SecretStr, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    telegram_bot_token: SecretStr
    # Пустое множество = доступ всем. В .env задаётся через запятую: ALLOWED_USERS=123,456
    allowed_users: Annotated[set[int], NoDecode] = set()
    max_file_size: int = 20 * 1024 * 1024  # лимит Bot API на скачивание
    log_level: str = "INFO"
    # Tesseract: языки через "+", файлы должны лежать в tessdata
    ocr_languages: str = "rus+eng"
    ocr_dpi: int = 200

    @field_validator("allowed_users", mode="before")
    @classmethod
    def _split_users(cls, v: object) -> object:
        if isinstance(v, str):
            return {int(x) for x in v.split(",") if x.strip()}
        return v
