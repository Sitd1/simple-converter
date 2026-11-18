FROM python:3.12-slim-bookworm

# Tesseract с русским и английским: нужен для OCR сканов и фото.
# Папка tessdata находится автоматически через `tesseract --list-langs`.
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        tesseract-ocr tesseract-ocr-rus tesseract-ocr-eng \
    && rm -rf /var/lib/apt/lists/*

COPY --from=ghcr.io/astral-sh/uv:0.7 /uv /uvx /bin/

ENV PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy

WORKDIR /app

# Сначала только зависимости: этот слой пересобирается лишь при смене lock-файла
COPY pyproject.toml uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev --no-install-project

COPY src ./src
COPY README.md ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev

# Не делаем chown -R на /app: это удвоило бы слой с venv (~500 МБ).
# Пользователю app достаточно прав на чтение, во время работы бот пишет только в /tmp.
RUN useradd --system --create-home app
USER app

# Без uv и shell-обёртки: бот должен быть PID 1, чтобы получать SIGTERM от docker stop
CMD ["/app/.venv/bin/simple-converter"]
