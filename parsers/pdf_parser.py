from __future__ import annotations

import os
from pathlib import Path

import pymupdf as fitz

try:
    import pytesseract
    from PIL import Image
except Exception:
    pytesseract = None
    Image = None


def _ocr_pdf(doc: fitz.Document, max_pages: int = 5) -> str:
    if pytesseract is None or Image is None:
        return ""

    cmd = os.environ.get("FILEMIND_TESSERACT_CMD", "").strip()
    if cmd and pytesseract is not None:
        pytesseract.pytesseract.tesseract_cmd = cmd

    parts: list[str] = []
    pages = min(doc.page_count, max_pages)
    for i in range(pages):
        page = doc.load_page(i)
        pix = page.get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False)
        img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
        txt = pytesseract.image_to_string(img, lang="ukr+eng")
        if txt.strip():
            parts.append(txt)
    return "\n".join(parts).strip()


def parse_pdf(path: Path) -> tuple[str, int | None, str]:
    try:
        text_parts: list[str] = []
        page_count = 0
        with fitz.open(path) as doc:
            page_count = doc.page_count
            for page in doc:
                text_parts.append(page.get_text("text") or "")

            text = "\n".join(text_parts).strip()
            if not text:
                ocr_text = _ocr_pdf(doc)
                if ocr_text:
                    return ocr_text, page_count, "ocr_ok"

        status = "ok" if text else "no_text_layer"
        return text, page_count, status
    except RuntimeError as exc:
        if "password" in str(exc).lower():
            return "", None, "password_protected"
        return "", None, "parse_error"
    except Exception:
        return "", None, "parse_error"
