from __future__ import annotations

from pathlib import Path

import pymupdf as fitz


def parse_pdf(path: Path) -> tuple[str, int | None, str]:
    try:
        text_parts: list[str] = []
        page_count = 0
        with fitz.open(path) as doc:
            page_count = doc.page_count
            for page in doc:
                text_parts.append(page.get_text("text") or "")

        text = "\n".join(text_parts).strip()
        status = "ok" if text else "no_text_layer"
        return text, page_count, status
    except RuntimeError as exc:
        if "password" in str(exc).lower():
            return "", None, "password_protected"
        return "", None, "parse_error"
    except Exception:
        return "", None, "parse_error"
