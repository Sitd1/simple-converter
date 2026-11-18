"""Конвертация файла в Markdown.

Два движка:
- PDF и картинки: pymupdf4llm. Понимает layout, вытаскивает таблицы,
  сканы распознаёт через Tesseract (нужны языковые файлы tessdata).
- Всё остальное (docx, pptx, xlsx, html, ...): markitdown.
"""

from __future__ import annotations

import logging
from pathlib import Path

import pymupdf
import pymupdf4llm
from markitdown import MarkItDown

log = logging.getLogger(__name__)

IMAGES = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp"}
PDF_LIKE = {".pdf"} | IMAGES
PAGE_LONG_SIDE_PT = 842  # высота A4 в пунктах: картинку кладём на страницу такого размера
OFFICE = {
    ".docx", ".pptx", ".xlsx", ".xls", ".html", ".htm",
    ".csv", ".json", ".xml", ".epub", ".txt",
}
SUPPORTED = PDF_LIKE | OFFICE


def find_tessdata() -> str | None:
    """Папка с языковыми файлами Tesseract или None, если OCR недоступен."""
    try:
        return pymupdf.get_tessdata()
    except Exception:
        return None


class Converter:
    def __init__(self, ocr_languages: str = "rus+eng", ocr_dpi: int = 200) -> None:
        self.ocr_languages = ocr_languages
        self.ocr_dpi = ocr_dpi
        self.tessdata = find_tessdata()
        self._markitdown = MarkItDown()

    @property
    def ocr_available(self) -> bool:
        return self.tessdata is not None

    def convert(self, path: Path) -> str:
        ext = path.suffix.lower()
        if ext in PDF_LIKE:
            doc = _image_to_pdf(path) if ext in IMAGES else pymupdf.open(path)
            with doc:  # to_markdown не закрывает переданный документ
                text = pymupdf4llm.to_markdown(
                    doc,
                    ocr_language=self.ocr_languages,
                    ocr_dpi=self.ocr_dpi,
                    use_ocr=self.ocr_available,
                )
        else:
            text = self._markitdown.convert(str(path)).text_content
        return "\n".join(line.rstrip() for line in text.splitlines()).strip() + "\n"


def _image_to_pdf(path: Path) -> pymupdf.Document:
    """Картинка как одностраничный PDF размером с A4.

    Если отдать картинку напрямую, страница получается размером в пиксели, и
    OCR либо снижает DPI, либо вовсе ничего не находит (bmp, tiff).
    """
    pix = pymupdf.Pixmap(str(path))
    scale = PAGE_LONG_SIDE_PT / max(pix.width, pix.height)
    doc = pymupdf.open()
    page = doc.new_page(width=pix.width * scale, height=pix.height * scale)
    page.insert_image(page.rect, pixmap=pix)
    return doc
