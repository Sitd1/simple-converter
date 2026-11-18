"""Конфигурация сервера из переменных окружения и ``.env``.

Ключ хранится как ``SecretStr``: не попадает в repr, логи и ответы инструментов.
"""

from __future__ import annotations

from pathlib import Path
from typing import Literal

from pydantic import HttpUrl, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    ocr_idp_base_url: HttpUrl = HttpUrl("https://testing-audit.tedointernal.ru/staging/api/v1")
    ocr_idp_api_key: SecretStr
    ocr_idp_timeout_seconds: float = 60.0
    ocr_idp_rpm_limit: int = 90  # у ключа 100 в минуту, запас на запросы мимо сервера

    mcp_transport: Literal["streamable-http", "stdio"] = "streamable-http"
    mcp_host: str = "127.0.0.1"
    mcp_port: int = 8000
    mcp_path: str = "/mcp"

    download_dir: Path = Path("downloads")

    log_level: str = "INFO"
