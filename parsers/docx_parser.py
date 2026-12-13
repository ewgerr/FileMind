from __future__ import annotations

from pathlib import Path

from docx import Document


def parse_docx(path: Path) -> tuple[str, int | None, str]:
    try:
        doc = Document(path)
        paragraphs = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
        text = "\n".join(paragraphs)
        return text, None, "ok" if text else "empty"
    except Exception:
        return "", None, "parse_error"
