from __future__ import annotations

from pathlib import Path

from charset_normalizer import from_path


def parse_txt(path: Path) -> tuple[str, int | None, str]:
    try:
        match = from_path(path).best()
        if not match:
            return "", None, "decode_error"
        text = str(match)
        return text, None, "ok" if text.strip() else "empty"
    except Exception:
        return "", None, "parse_error"
