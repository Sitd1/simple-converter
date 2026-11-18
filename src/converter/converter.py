"""Конвертация файла в Markdown.

Единственное место, где выбирается движок. Чтобы перейти на Docling, Pandoc
или добавить OCR для сканов, достаточно переписать ``convert``.
"""

from pathlib import Path

from markitdown import MarkItDown

SUPPORTED = {
    ".docx", ".pptx", ".xlsx", ".xls", ".pdf", ".html", ".htm",
    ".csv", ".json", ".xml", ".epub", ".txt",
}

_markitdown = MarkItDown()


def convert(path: Path) -> str:
    return _markitdown.convert(str(path)).text_content
